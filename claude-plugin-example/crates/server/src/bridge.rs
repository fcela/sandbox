//! Hand Arrow columns to Polars without copying them.
//!
//! Two Rust libraries meet here. Arrow Flight is built on arrow-rs, so the
//! server receives `arrow::record_batch::RecordBatch` values. onceover is
//! built on Polars, which carries its own Arrow implementation
//! (`polars-arrow`). The two crates have different Rust types for the same
//! idea, so a `RecordBatch` cannot be passed to Polars directly.
//!
//! Both crates, though, speak the Arrow **C Data Interface**: a tiny,
//! language-neutral struct (`ArrowArray` + `ArrowSchema`) that holds
//! pointers to the column buffers and a `release` callback that frees them.
//! It is the same handoff pyarrow, DuckDB and R use to share Arrow data.
//!
//! The conversion of one column therefore costs no copy of its values:
//!
//! 1. arrow-rs exports the column as an `FFI_ArrowArray` / `FFI_ArrowSchema`
//!    pair. That only allocates the small structs and bumps reference counts
//!    on the existing buffers.
//! 2. The two structs are reinterpreted as polars-arrow's own structs of the
//!    same C layout.
//! 3. polars-arrow imports them and wraps the same buffers. When Polars no
//!    longer needs them it calls `release`, which drops arrow-rs's reference.
//!
//! The one place Polars does copy is UTF-8 strings: arrow-rs sends the
//! classic offsets-plus-bytes layout and Polars stores strings as "views",
//! so it rebuilds string columns on import. Numbers, booleans, dates and
//! timestamps arrive untouched.

use std::time::Instant;

use anyhow::{anyhow, Context, Result};
use arrow::array::{Array, ArrayRef};
use arrow::datatypes::SchemaRef;
use arrow::ffi::{to_ffi, FFI_ArrowArray, FFI_ArrowSchema};
use arrow::record_batch::RecordBatch;
use polars::prelude::{Column, DataFrame, Series};

/// Convert record batches (all with `schema`) into one Polars `DataFrame`.
///
/// Each batch becomes one *chunk* of every Polars column, so a 20 million
/// row upload made of 300 batches is a frame whose columns have 300 chunks.
/// Polars and onceover read chunked columns directly; nothing is
/// concatenated here.
pub fn batches_to_frame(schema: &SchemaRef, batches: &[RecordBatch]) -> Result<DataFrame> {
    let started = Instant::now();
    let mut columns = Vec::with_capacity(schema.fields().len());
    for (i, field) in schema.fields().iter().enumerate() {
        let chunks = batches
            .iter()
            .map(|batch| column_to_polars(batch.column(i)))
            .collect::<Result<Vec<_>>>()
            .with_context(|| format!("column '{}'", field.name()))?;
        let series = Series::try_from((polars::prelude::PlSmallStr::from(field.name().as_str()), chunks))
            .with_context(|| format!("building Polars column '{}'", field.name()))?;
        columns.push(Column::from(series));
    }
    let height = batches.iter().map(|b| b.num_rows()).sum();
    let frame = DataFrame::new(height, columns).context("assembling the Polars frame")?;
    tracing::debug!(
        rows = frame.height(),
        columns = frame.width(),
        ms = started.elapsed().as_millis() as u64,
        "converted Arrow batches to a Polars frame"
    );
    Ok(frame)
}

/// One arrow-rs array → one polars-arrow array, through the C Data Interface.
fn column_to_polars(array: &ArrayRef) -> Result<Box<dyn polars_arrow::array::Array>> {
    // Step 1: export. `to_ffi` moves nothing; it records pointers to the
    // buffers and keeps them alive until `release` is called.
    let (ffi_array, ffi_schema) = to_ffi(&array.to_data())?;

    // Step 2: reinterpret. `FFI_ArrowArray` and polars-arrow's `ArrowArray`
    // are both `#[repr(C)]` definitions of the struct in the Arrow
    // specification, field for field, so their bytes mean the same thing.
    // `transmute` checks at compile time that the sizes match.
    let ffi_array: polars_arrow::ffi::ArrowArray =
        unsafe { std::mem::transmute::<FFI_ArrowArray, polars_arrow::ffi::ArrowArray>(ffi_array) };
    let ffi_schema: polars_arrow::ffi::ArrowSchema = unsafe {
        std::mem::transmute::<FFI_ArrowSchema, polars_arrow::ffi::ArrowSchema>(ffi_schema)
    };

    // Step 3: import. polars-arrow reads the type from the schema struct,
    // then wraps the buffers. The schema struct is released when it goes
    // out of scope; the array's buffers are released by Polars later.
    let field = unsafe { polars_arrow::ffi::import_field_from_c(&ffi_schema) }
        .map_err(|e| anyhow!("reading the column type: {e}"))?;
    let imported = unsafe { polars_arrow::ffi::import_array_from_c(ffi_array, field.dtype().clone()) }
        .map_err(|e| anyhow!("importing the column: {e}"))?;
    Ok(imported)
}

#[cfg(test)]
mod tests {
    use super::*;
    use arrow::array::{
        BooleanArray, Date32Array, DictionaryArray, Float64Array, Int64Array, StringArray,
        TimestampMicrosecondArray,
    };
    use arrow::datatypes::{DataType, Field, Int32Type, Schema, TimeUnit};
    use polars::prelude::AnyValue;
    use std::sync::Arc;

    fn sample_batch(offset: i64) -> RecordBatch {
        let schema = Arc::new(Schema::new(vec![
            Field::new("id", DataType::Int64, false),
            Field::new("price", DataType::Float64, true),
            Field::new("region", DataType::Utf8, true),
            Field::new("flag", DataType::Boolean, true),
            Field::new("day", DataType::Date32, true),
            Field::new(
                "ts",
                DataType::Timestamp(TimeUnit::Microsecond, None),
                true,
            ),
            Field::new(
                "code",
                DataType::Dictionary(Box::new(DataType::Int32), Box::new(DataType::Utf8)),
                true,
            ),
        ]));
        let code: DictionaryArray<Int32Type> =
            vec![Some("a"), None, Some("b")].into_iter().collect();
        RecordBatch::try_new(
            schema,
            vec![
                Arc::new(Int64Array::from(vec![offset, offset + 1, offset + 2])),
                Arc::new(Float64Array::from(vec![Some(1.5), None, Some(-2.0)])),
                Arc::new(StringArray::from(vec![Some("north"), Some("south"), None])),
                Arc::new(BooleanArray::from(vec![Some(true), None, Some(false)])),
                Arc::new(Date32Array::from(vec![Some(19_000), Some(19_001), None])),
                Arc::new(TimestampMicrosecondArray::from(vec![Some(1), None, Some(3)])),
                Arc::new(code),
            ],
        )
        .unwrap()
    }

    #[test]
    fn every_value_survives_the_handoff() {
        let a = sample_batch(0);
        let b = sample_batch(3);
        let frame = batches_to_frame(&a.schema(), &[a, b]).unwrap();
        assert_eq!(frame.height(), 6);
        assert_eq!(frame.width(), 7);

        let id = frame.column("id").unwrap();
        assert_eq!(id.get(4).unwrap(), AnyValue::Int64(4));
        // One Polars chunk per Arrow batch: nothing was concatenated.
        assert_eq!(id.as_materialized_series().n_chunks(), 2);

        let price = frame.column("price").unwrap();
        assert_eq!(price.null_count(), 2);
        assert_eq!(price.get(2).unwrap(), AnyValue::Float64(-2.0));

        let region = frame.column("region").unwrap();
        assert_eq!(region.get(1).unwrap(), AnyValue::String("south"));
        assert_eq!(region.null_count(), 2);

        assert_eq!(frame.column("flag").unwrap().null_count(), 2);
        assert_eq!(frame.column("day").unwrap().null_count(), 2);
        assert_eq!(frame.column("ts").unwrap().null_count(), 2);
        assert_eq!(frame.column("code").unwrap().null_count(), 2);
    }

    #[test]
    fn numeric_buffers_are_shared_not_copied() {
        let batch = sample_batch(0);
        let arrow_ptr = batch
            .column(0)
            .as_any()
            .downcast_ref::<Int64Array>()
            .unwrap()
            .values()
            .as_ptr();
        let frame = batches_to_frame(&batch.schema(), std::slice::from_ref(&batch)).unwrap();
        let polars_ptr = frame
            .column("id")
            .unwrap()
            .as_materialized_series()
            .i64()
            .unwrap()
            .downcast_iter()
            .next()
            .unwrap()
            .values()
            .as_ptr();
        assert_eq!(arrow_ptr, polars_ptr, "the Int64 buffer should be the same memory");
    }
}

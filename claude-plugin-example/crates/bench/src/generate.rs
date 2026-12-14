//! A synthetic orders table with structure planted on purpose, so the
//! benchmark can check that the analysis finds it.
//!
//! | Column | What is planted |
//! |---|---|
//! | `amount` | exactly `quantity * unit_price` (a derived column) |
//! | `unit_price` | set by `product`, with small noise |
//! | `discount` | missing in about 30% of rows |
//! | `customer_age` | 1% of rows hold the sentinel -999 |
//! | `channel` | `web` grows from 30% to 70% of orders over time (drift) |
//! | `delivery_days` | longer in one region; 0.1% extreme outliers |
//! | `returned` | more likely when delivery took long |
//!
//! Every value is a function of the row number through a hash, so any row
//! can be computed alone and row groups are generated on all cores at once.

use std::path::Path;
use std::sync::Arc;

use anyhow::Result;
use arrow::array::{
    BooleanArray, Float64Array, Int64Array, StringArray, TimestampMicrosecondArray,
};
use arrow::datatypes::{DataType, Field, Schema, TimeUnit};
use arrow::record_batch::RecordBatch;
use parquet::arrow::ArrowWriter;
use parquet::basic::Compression;
use parquet::file::properties::WriterProperties;

const ROW_GROUP: usize = 1 << 20;
const REGIONS: [&str; 5] = ["north", "south", "east", "west", "central"];

/// splitmix64: a tiny, good-quality hash from a counter to 64 random bits.
fn mix(mut z: u64) -> u64 {
    z = z.wrapping_add(0x9E37_79B9_7F4A_7C15);
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

/// Uniform in [0, 1) from row `i` and a per-column `salt`.
fn unit(i: u64, salt: u64) -> f64 {
    (mix(i.wrapping_mul(31).wrapping_add(salt)) >> 11) as f64 / (1u64 << 53) as f64
}

pub fn schema() -> Arc<Schema> {
    Arc::new(Schema::new(vec![
        Field::new("order_id", DataType::Int64, false),
        Field::new("ordered_at", DataType::Timestamp(TimeUnit::Microsecond, None), false),
        Field::new("region", DataType::Utf8, false),
        Field::new("product", DataType::Utf8, false),
        Field::new("channel", DataType::Utf8, false),
        Field::new("quantity", DataType::Int64, false),
        Field::new("unit_price", DataType::Float64, false),
        Field::new("amount", DataType::Float64, false),
        Field::new("discount", DataType::Float64, true),
        Field::new("customer_age", DataType::Int64, false),
        Field::new("delivery_days", DataType::Float64, false),
        Field::new("returned", DataType::Boolean, false),
    ]))
}

/// Rows `start .. start + len` of a table with `total` rows.
pub fn batch(start: usize, len: usize, total: usize) -> RecordBatch {
    let rows = start as u64..(start + len) as u64;
    let t0: i64 = 1_704_067_200_000_000; // 2024-01-01T00:00:00Z in microseconds
    let span: i64 = 365 * 24 * 3600 * 1_000_000; // orders spread over a year

    let product_ix: Vec<u64> = rows.clone().map(|i| ((unit(i, 2).powi(2)) * 2000.0) as u64).collect();
    let quantity: Vec<i64> = rows.clone().map(|i| 1 + (unit(i, 3) * 12.0) as i64).collect();
    let unit_price: Vec<f64> = rows
        .clone()
        .zip(&product_ix)
        .map(|(i, p)| ((5.0 + (*p as f64 % 97.0) * 1.7) * (1.0 + (unit(i, 4) - 0.5) * 0.02) * 100.0).round() / 100.0)
        .collect();
    let amount: Vec<f64> = quantity.iter().zip(&unit_price).map(|(q, p)| *q as f64 * p).collect();
    let region_ix: Vec<usize> = rows.clone().map(|i| (unit(i, 1) * unit(i, 1) * 5.0) as usize % 5).collect();
    let delivery: Vec<f64> = rows
        .clone()
        .zip(&region_ix)
        .map(|(i, r)| {
            let base = if *r == 3 { 6.0 } else { 2.5 };
            let d = base + unit(i, 5) * 3.0;
            if unit(i, 6) < 0.001 { d * 20.0 } else { (d * 10.0).round() / 10.0 }
        })
        .collect();

    let columns: Vec<Arc<dyn arrow::array::Array>> = vec![
        Arc::new(Int64Array::from_iter_values(rows.clone().map(|i| i as i64 + 1))),
        Arc::new(TimestampMicrosecondArray::from_iter_values(
            rows.clone().map(|i| t0 + (span as f64 * i as f64 / total as f64) as i64 + (unit(i, 7) * 6e7) as i64),
        )),
        Arc::new(StringArray::from_iter_values(region_ix.iter().map(|r| REGIONS[*r]))),
        Arc::new(StringArray::from_iter_values(product_ix.iter().map(|p| format!("P{:04}", p)))),
        Arc::new(StringArray::from_iter_values(rows.clone().map(|i| {
            let web_share = 0.3 + 0.4 * i as f64 / total as f64;
            let u = unit(i, 8);
            if u < web_share { "web" } else if u < web_share + (1.0 - web_share) * 0.7 { "store" } else { "phone" }
        }))),
        Arc::new(Int64Array::from(quantity)),
        Arc::new(Float64Array::from(unit_price)),
        Arc::new(Float64Array::from(amount)),
        Arc::new(Float64Array::from_iter(
            rows.clone().map(|i| (unit(i, 9) >= 0.3).then(|| (unit(i, 10) * 30.0).round() / 100.0)),
        )),
        Arc::new(Int64Array::from_iter_values(
            rows.clone().map(|i| if unit(i, 11) < 0.01 { -999 } else { 18 + (unit(i, 12) * 62.0) as i64 }),
        )),
        Arc::new(Float64Array::from(delivery.clone())),
        Arc::new(BooleanArray::from_iter(
            rows.clone().zip(&delivery).map(|(i, d)| Some(unit(i, 13) < 0.02 + (d / 100.0).min(0.5))),
        )),
    ];
    RecordBatch::try_new(schema(), columns).expect("columns match the schema")
}

/// Write `rows` rows as Parquet in row groups of about a million rows.
/// Row groups are generated in parallel and written in order.
pub fn write(path: &Path, rows: usize) -> Result<()> {
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir)?;
    }
    let props = WriterProperties::builder()
        .set_compression(Compression::SNAPPY)
        .set_max_row_group_row_count(Some(ROW_GROUP))
        .build();
    let mut writer = ArrowWriter::try_new(std::fs::File::create(path)?, schema(), Some(props))?;
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    let groups: Vec<usize> = (0..rows).step_by(ROW_GROUP).collect();
    for wave in groups.chunks(threads) {
        let batches: Vec<RecordBatch> = std::thread::scope(|s| {
            let handles: Vec<_> = wave
                .iter()
                .map(|&start| s.spawn(move || batch(start, ROW_GROUP.min(rows - start), rows)))
                .collect();
            handles.into_iter().map(|h| h.join().unwrap()).collect()
        });
        for b in batches {
            writer.write(&b)?;
            writer.flush()?; // close the row group here
        }
    }
    writer.close()?;
    Ok(())
}

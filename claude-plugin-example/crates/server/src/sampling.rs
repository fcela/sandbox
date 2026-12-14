//! The source sample onceover takes from large inputs.
//!
//! When onceover's Python API is handed a file or a lazy frame with more
//! rows than its source row cap (200,000 by default), it does not profile
//! every row. It profiles a deterministic stratified sample: the table is
//! cut into `cap` equal strata of consecutive rows and one row is picked
//! from each stratum by a hash of the stratum index and a seed. Every part
//! of the table is represented, the choice is reproducible, and there is no
//! fixed stride that could line up with a periodic pattern in the data.
//! The report then says so: its `source` block records the sample, and every
//! finding's evidence is scoped to it.
//!
//! The server does the same thing so a remote profile matches what
//! `onceover.profile("big.parquet")` would report locally. The sample is
//! taken on the Arrow batches *before* the Polars conversion, so profiling
//! a 50 million row upload converts only the sampled rows.
//!
//! `ProfileRequest::exact = true` skips the sample and profiles every row.

use anyhow::Result;
use arrow::array::UInt32Array;
use arrow::compute::{concat_batches, take_record_batch};
use arrow::datatypes::SchemaRef;
use arrow::record_batch::RecordBatch;

/// onceover's default source row cap.
pub const DEFAULT_SOURCE_ROW_CAP: usize = 200_000;

/// Row positions of the stratified sample of `n` rows at `cap` rows.
///
/// This is a line-by-line port of `_stratified_indices` in onceover's
/// `python/onceover/_source.py` (splitmix64 hashing), so both pick the same
/// rows for the same `n`, `cap` and `seed`.
pub fn stratified_indices(n: u64, cap: u64, seed: u64) -> Vec<u64> {
    let mut out = Vec::with_capacity(cap.min(n) as usize);
    for j in 0..cap {
        // Stratum j covers rows [lo, lo + span). Integer division spreads
        // the remainder evenly when cap does not divide n.
        let lo = ((j as u128 * n as u128) / cap as u128) as u64;
        let hi = (((j + 1) as u128 * n as u128) / cap as u128) as u64;
        let span = hi - lo;
        if span == 0 {
            continue;
        }
        let mut x = j.wrapping_add(seed).wrapping_add(0x9E37_79B9_7F4A_7C15);
        x = (x ^ (x >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        x ^= x >> 31;
        out.push(lo + x % span);
    }
    out
}

/// Gather the rows at `indices` (sorted, global positions) out of `batches`.
///
/// The batches are walked once; each batch contributes the indices that fall
/// inside it, through Arrow's `take` kernel. The result is a single batch.
pub fn take_rows(schema: &SchemaRef, batches: &[RecordBatch], indices: &[u64]) -> Result<RecordBatch> {
    let mut picked = Vec::new();
    let mut next = 0usize; // position in `indices`
    let mut batch_start = 0u64; // global row number of the current batch's first row
    for batch in batches {
        let batch_end = batch_start + batch.num_rows() as u64;
        let mut local = Vec::new();
        while next < indices.len() && indices[next] < batch_end {
            local.push((indices[next] - batch_start) as u32);
            next += 1;
        }
        if !local.is_empty() {
            picked.push(take_record_batch(batch, &UInt32Array::from(local))?);
        }
        batch_start = batch_end;
    }
    Ok(concat_batches(schema, &picked)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Expected values computed with onceover's Python `_stratified_indices`.
    #[test]
    fn matches_onceover_python() {
        assert_eq!(
            stratified_indices(1000, 10, 0),
            vec![35, 165, 210, 353, 478, 518, 692, 787, 822, 928]
        );
        assert_eq!(
            stratified_indices(1_000_003, 7, 42),
            vec![59068, 145731, 361027, 434008, 659834, 836840, 890196]
        );
    }

    #[test]
    fn one_row_per_stratum_in_order() {
        let idx = stratified_indices(10_000_000, 200_000, 7);
        assert_eq!(idx.len(), 200_000);
        assert!(idx.windows(2).all(|w| w[0] < w[1]));
        assert!(*idx.last().unwrap() < 10_000_000);
    }

    #[test]
    fn take_rows_across_batches() {
        use arrow::array::{Array, Int64Array};
        use arrow::datatypes::{DataType, Field, Schema};
        use std::sync::Arc;
        let schema = Arc::new(Schema::new(vec![Field::new("x", DataType::Int64, false)]));
        let batch = |range: std::ops::Range<i64>| {
            RecordBatch::try_new(schema.clone(), vec![Arc::new(Int64Array::from_iter_values(range))]).unwrap()
        };
        let batches = vec![batch(0..5), batch(5..12), batch(12..20)];
        let out = take_rows(&schema, &batches, &[1, 4, 5, 11, 19]).unwrap();
        let x = out.column(0).as_any().downcast_ref::<Int64Array>().unwrap();
        assert_eq!(x.values().to_vec(), vec![1, 4, 5, 11, 19]);
        assert_eq!(x.len(), 5);
    }
}

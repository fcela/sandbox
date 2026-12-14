//! In-memory home of uploaded datasets.
//!
//! A dataset goes through two states:
//!
//! * **Receiving.** Chunks arrive on parallel `DoPut` streams, in any order,
//!   and are filed under their sequence number.
//! * **Committed.** The client says how many chunks it sent; the server
//!   checks none is missing, lines the batches up in file order and freezes
//!   the dataset. Only committed datasets can be profiled.
//!
//! Everything is kept as Arrow `RecordBatch`es, which are reference-counted
//! column buffers: cloning a batch or a `Vec` of them copies pointers, not
//! data. Locks are held only to file or fetch those pointers, never while
//! decoding, converting or profiling.

use std::collections::{BTreeMap, HashMap, HashSet};
use std::sync::{Arc, Mutex, RwLock};

use arrow::array::{Array, ArrayData};
use arrow::datatypes::SchemaRef;
use arrow::record_batch::RecordBatch;
use onceover::ProfileReport;
use onceover_remote_protocol::{ColumnInfo, DatasetInfo};
use polars::prelude::DataFrame;
use tonic::Status;

/// How a Polars frame was cut from the dataset. Profiles with the same
/// cut reuse the frame instead of converting again.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum FrameCut {
    Full,
    Sampled { cap: u64, seed: u64 },
}

#[derive(Default)]
struct DatasetState {
    schema: Option<SchemaRef>,
    /// Receiving: chunks by sequence number.
    chunks: BTreeMap<u64, Vec<RecordBatch>>,
    /// Committed: all batches in file order.
    batches: Option<Arc<Vec<RecordBatch>>>,
    rows: u64,
    bytes: u64,
    frame: Option<(FrameCut, Arc<DataFrame>)>,
    report: Option<Arc<ProfileReport>>,
}

pub struct Dataset {
    pub name: String,
    state: Mutex<DatasetState>,
}

/// A committed dataset's batches, handed out without holding any lock.
pub struct Committed {
    pub schema: SchemaRef,
    pub batches: Arc<Vec<RecordBatch>>,
    pub rows: u64,
}

pub struct Store {
    datasets: RwLock<HashMap<String, Arc<Dataset>>>,
    /// Upper bound on Arrow bytes held across all datasets. Uploads past it
    /// are refused with `RESOURCE_EXHAUSTED` instead of exhausting RAM.
    max_bytes: u64,
}

impl Store {
    pub fn new(max_bytes: u64) -> Self {
        Store {
            datasets: RwLock::new(HashMap::new()),
            max_bytes,
        }
    }

    pub fn max_bytes(&self) -> u64 {
        self.max_bytes
    }

    pub fn bytes_held(&self) -> u64 {
        let map = self.datasets.read().unwrap();
        map.values().map(|d| d.state.lock().unwrap().bytes).sum()
    }

    pub fn len(&self) -> usize {
        self.datasets.read().unwrap().len()
    }

    pub fn get(&self, name: &str) -> Result<Arc<Dataset>, Status> {
        self.datasets
            .read()
            .unwrap()
            .get(name)
            .cloned()
            .ok_or_else(|| Status::not_found(format!("no dataset named '{name}'")))
    }

    pub fn drop_dataset(&self, name: &str) -> bool {
        self.datasets.write().unwrap().remove(name).is_some()
    }

    pub fn list(&self) -> Vec<DatasetInfo> {
        let map = self.datasets.read().unwrap();
        let mut out: Vec<_> = map.values().map(|d| d.info()).collect();
        out.sort_by(|a, b| a.dataset.cmp(&b.dataset));
        out
    }

    /// File one decoded chunk. Creates the dataset on its first chunk.
    pub fn put_chunk(
        &self,
        name: &str,
        seq: u64,
        schema: SchemaRef,
        batches: Vec<RecordBatch>,
    ) -> Result<(u64, u64), Status> {
        let rows: u64 = batches.iter().map(|b| b.num_rows() as u64).sum();
        let bytes = held_bytes(&batches);
        if self.bytes_held() + bytes > self.max_bytes {
            return Err(Status::resource_exhausted(format!(
                "the server holds {} of its {} byte limit; drop a dataset or start the server with a larger --max-memory-gb",
                self.bytes_held(),
                self.max_bytes
            )));
        }
        let dataset = {
            let mut map = self.datasets.write().unwrap();
            map.entry(name.to_string())
                .or_insert_with(|| {
                    Arc::new(Dataset {
                        name: name.to_string(),
                        state: Mutex::new(DatasetState::default()),
                    })
                })
                .clone()
        };
        let mut st = dataset.state.lock().unwrap();
        if st.batches.is_some() {
            return Err(Status::already_exists(format!(
                "dataset '{name}' is already committed; drop it before uploading again"
            )));
        }
        match &st.schema {
            None => st.schema = Some(schema),
            Some(existing) if existing.fields() != schema.fields() => {
                return Err(Status::invalid_argument(format!(
                    "chunk {seq} of '{name}' has a different schema from the earlier chunks"
                )))
            }
            Some(_) => {}
        }
        if st.chunks.insert(seq, batches).is_some() {
            return Err(Status::already_exists(format!(
                "chunk {seq} of '{name}' was already received"
            )));
        }
        st.rows += rows;
        st.bytes += bytes;
        Ok((rows, bytes))
    }

    /// Freeze a dataset once all `expected` chunks are present.
    pub fn commit(&self, name: &str, expected: u64) -> Result<DatasetInfo, Status> {
        let dataset = self.get(name)?;
        {
            let mut st = dataset.state.lock().unwrap();
            if st.batches.is_none() {
                let missing: Vec<u64> = (0..expected).filter(|s| !st.chunks.contains_key(s)).collect();
                if !missing.is_empty() {
                    return Err(Status::failed_precondition(format!(
                        "dataset '{name}' is missing chunks {missing:?} of {expected}"
                    )));
                }
                if st.chunks.len() as u64 != expected {
                    return Err(Status::failed_precondition(format!(
                        "dataset '{name}' has {} chunks, the client announced {expected}",
                        st.chunks.len()
                    )));
                }
                // BTreeMap iterates in key order, which is file order.
                let chunks = std::mem::take(&mut st.chunks);
                let batches: Vec<RecordBatch> = chunks.into_values().flatten().collect();
                st.batches = Some(Arc::new(batches));
            }
        }
        Ok(dataset.info())
    }
}

impl Dataset {
    pub fn info(&self) -> DatasetInfo {
        let st = self.state.lock().unwrap();
        DatasetInfo {
            dataset: self.name.clone(),
            rows: st.rows,
            columns: st
                .schema
                .as_ref()
                .map(|s| {
                    s.fields()
                        .iter()
                        .map(|f| ColumnInfo {
                            name: f.name().clone(),
                            data_type: f.data_type().to_string(),
                        })
                        .collect()
                })
                .unwrap_or_default(),
            bytes: st.bytes,
            committed: st.batches.is_some(),
            profiled: st.report.is_some(),
        }
    }

    pub fn committed(&self) -> Result<Committed, Status> {
        let st = self.state.lock().unwrap();
        match (&st.schema, &st.batches) {
            (Some(schema), Some(batches)) => Ok(Committed {
                schema: schema.clone(),
                batches: batches.clone(),
                rows: st.rows,
            }),
            _ => Err(Status::failed_precondition(format!(
                "dataset '{}' is still receiving chunks; commit it first",
                self.name
            ))),
        }
    }

    pub fn cached_frame(&self, cut: &FrameCut) -> Option<Arc<DataFrame>> {
        let st = self.state.lock().unwrap();
        match &st.frame {
            Some((c, f)) if c == cut => Some(f.clone()),
            _ => None,
        }
    }

    pub fn set_frame(&self, cut: FrameCut, frame: Arc<DataFrame>) {
        self.state.lock().unwrap().frame = Some((cut, frame));
    }

    pub fn report(&self) -> Result<Arc<ProfileReport>, Status> {
        self.state.lock().unwrap().report.clone().ok_or_else(|| {
            Status::failed_precondition(format!(
                "dataset '{}' has not been profiled yet",
                self.name
            ))
        })
    }

    pub fn set_report(&self, report: Arc<ProfileReport>) {
        self.state.lock().unwrap().report = Some(report);
    }
}

/// Memory actually held by `batches`, counting each allocation once.
///
/// Arrow's own `get_array_memory_size` reports, for every column, the full
/// size of the buffer the column points into. After a zero-copy IPC decode
/// all columns of a batch point into the same received message, so summing
/// per column would count that message once per column (twelve times for a
/// twelve-column table). Here each allocation is counted once, by address.
pub fn held_bytes(batches: &[RecordBatch]) -> u64 {
    fn visit(data: &ArrayData, seen: &mut HashSet<usize>, total: &mut u64) {
        let nulls = data.nulls().map(|n| n.buffer());
        for buffer in data.buffers().iter().chain(nulls) {
            if seen.insert(buffer.data_ptr().as_ptr() as usize) {
                *total += buffer.capacity().max(buffer.len()) as u64;
            }
        }
        for child in data.child_data() {
            visit(child, seen, total);
        }
    }
    let mut seen = HashSet::new();
    let mut total = 0;
    for batch in batches {
        for column in batch.columns() {
            visit(&column.to_data(), &mut seen, &mut total);
        }
    }
    total
}

#[cfg(test)]
mod held_bytes_tests {
    use super::*;
    use arrow::array::Int64Array;
    use arrow::datatypes::{DataType, Field, Schema};

    #[test]
    fn shared_buffers_count_once() {
        let schema = Arc::new(Schema::new(vec![
            Field::new("a", DataType::Int64, false),
            Field::new("b", DataType::Int64, false),
        ]));
        let col: Arc<dyn Array> = Arc::new(Int64Array::from_iter_values(0..1000));
        let batch = RecordBatch::try_new(schema, vec![col.clone(), col]).unwrap();
        // Both columns are the same 8,000-byte allocation.
        let held = held_bytes(&[batch.clone(), batch.slice(0, 10)]);
        assert!((8000..9000).contains(&held), "{held}");
    }
}

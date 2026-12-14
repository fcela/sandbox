//! Turning a file into chunks of rows.
//!
//! An upload is a list of chunks. Each chunk is a run of consecutive rows
//! that travels on its own `DoPut` call and carries its position (`seq`),
//! so the server can put the chunks back in file order whatever order they
//! arrive in.
//!
//! How a file is cut depends on its format:
//!
//! * **Parquet** is already cut. A Parquet file is a sequence of *row
//!   groups*, each one independently compressed and decodable. One row
//!   group becomes one chunk, and several workers decode different row
//!   groups at the same time. This is the fast path: decoding Parquet is
//!   real CPU work (decompression, dictionary and run-length decoding), and
//!   it spreads over all cores.
//! * **CSV** and **Arrow IPC** are read front to back by one reader, which
//!   hands finished chunks to the workers through a small queue. CSV
//!   parsing is the slowest step of any upload; if you upload the same CSV
//!   often, convert it to Parquet once.
//! * **Batches already in memory** (tests, the benchmark, other programs)
//!   are sliced into chunks without copying: an Arrow slice is a view into
//!   the same buffers.

use std::fs::File;
use std::io::{BufReader, Seek};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;

use anyhow::{bail, Context, Result};
use arrow::datatypes::SchemaRef;
use arrow::record_batch::{RecordBatch, RecordBatchReader};
use arrow_flight::error::FlightError;
use futures::stream::{self, BoxStream, StreamExt};
use parquet::arrow::arrow_reader::{ArrowReaderMetadata, ArrowReaderOptions, ParquetRecordBatchReaderBuilder};
use tokio::sync::{mpsc, Mutex};

/// Rows per record batch inside a chunk. Flight sends each batch as one
/// gRPC message, so this sets the message size: 64 Ki rows of a few dozen
/// columns is a few megabytes, large enough that per-message overhead
/// disappears and small enough to keep memory flat.
pub const BATCH_ROWS: usize = 64 * 1024;

/// Rows per chunk for formats that are not already cut (CSV, Arrow IPC,
/// in-memory batches). One chunk is one `DoPut` call.
pub const CHUNK_ROWS: usize = 1024 * 1024;

/// File formats the client reads, chosen by file extension.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Format {
    Parquet,
    /// Delimited text with a header row.
    Csv { delimiter: u8 },
    /// Arrow IPC file format (`.arrow`, `.feather`, `.ipc`).
    ArrowFile,
    /// Arrow IPC stream format (`.arrows`).
    ArrowStream,
}

impl Format {
    pub fn from_path(path: &Path) -> Result<Format> {
        let ext = path
            .extension()
            .and_then(|e| e.to_str())
            .map(|e| e.to_ascii_lowercase())
            .unwrap_or_default();
        Ok(match ext.as_str() {
            "parquet" | "pq" => Format::Parquet,
            "csv" => Format::Csv { delimiter: b',' },
            "tsv" | "tab" => Format::Csv { delimiter: b'\t' },
            "arrow" | "feather" | "ipc" => Format::ArrowFile,
            "arrows" => Format::ArrowStream,
            _ => bail!(
                "cannot tell the format of {} from its extension; use .parquet, .csv, .tsv, .arrow, .feather or .arrows",
                path.display()
            ),
        })
    }
}

/// The rows of one chunk, as a stream of record batches. A stream rather
/// than a vector so that a Parquet row group can go out on the wire while
/// its later pages are still being decoded.
pub type BatchStream = BoxStream<'static, Result<RecordBatch, FlightError>>;

/// A chunk ready to send: its position and its rows.
pub struct Chunk {
    pub seq: u64,
    pub batches: BatchStream,
}

/// Where workers take their next chunk from. Several workers share one
/// `Chunks` and each call to [`Chunks::next`] hands out a different chunk.
pub struct Chunks {
    pub schema: SchemaRef,
    /// Rows in the whole source, when known before reading (Parquet and
    /// in-memory batches know it, CSV does not).
    pub total_rows: Option<u64>,
    work: Work,
}

enum Work {
    /// Workers claim row groups by bumping a shared counter, so a worker
    /// that drew small row groups simply takes more of them.
    Parquet {
        path: PathBuf,
        metadata: ArrowReaderMetadata,
        next: AtomicUsize,
        groups: usize,
    },
    /// A reader thread fills this queue; workers drain it.
    Queue(Mutex<mpsc::Receiver<Result<(u64, Vec<RecordBatch>)>>>),
}

impl Chunks {
    /// Open a file and prepare to cut it into chunks.
    pub fn open(path: &Path, queue_depth: usize) -> Result<Chunks> {
        let format = Format::from_path(path)?;
        match format {
            Format::Parquet => Self::parquet(path),
            Format::Csv { delimiter } => {
                let mut file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
                // Schema inference reads the first rows, then we rewind.
                let (schema, _) = arrow::csv::reader::Format::default()
                    .with_header(true)
                    .with_delimiter(delimiter)
                    .infer_schema(BufReader::new(&mut file), Some(10_000))
                    .with_context(|| format!("reading the header of {}", path.display()))?;
                file.rewind()?;
                let schema = Arc::new(schema);
                let reader = arrow::csv::ReaderBuilder::new(schema.clone())
                    .with_header(true)
                    .with_delimiter(delimiter)
                    .with_batch_size(BATCH_ROWS)
                    .build(BufReader::with_capacity(1 << 20, file))?;
                Ok(Self::sequential(schema, None, Box::new(reader), queue_depth))
            }
            Format::ArrowFile => {
                let file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
                let reader = arrow::ipc::reader::FileReader::try_new(BufReader::new(file), None)?;
                let schema = reader.schema();
                let rows = None;
                Ok(Self::sequential(schema, rows, Box::new(reader), queue_depth))
            }
            Format::ArrowStream => {
                let file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
                let reader = arrow::ipc::reader::StreamReader::try_new(BufReader::new(file), None)?;
                let schema = reader.schema();
                Ok(Self::sequential(schema, None, Box::new(reader), queue_depth))
            }
        }
    }

    fn parquet(path: &Path) -> Result<Chunks> {
        let file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
        // The footer (schema, row-group offsets, statistics) is parsed once
        // and shared by every worker.
        let metadata = ArrowReaderMetadata::load(&file, ArrowReaderOptions::new())
            .with_context(|| format!("reading the Parquet footer of {}", path.display()))?;
        let groups = metadata.metadata().num_row_groups();
        let total_rows = metadata.metadata().file_metadata().num_rows() as u64;
        Ok(Chunks {
            schema: metadata.schema().clone(),
            total_rows: Some(total_rows),
            work: Work::Parquet {
                path: path.to_path_buf(),
                metadata,
                next: AtomicUsize::new(0),
                groups,
            },
        })
    }

    /// Batches already in memory, cut every `chunk_rows` rows.
    pub fn from_batches(schema: SchemaRef, batches: Vec<RecordBatch>, chunk_rows: usize) -> Chunks {
        let total: u64 = batches.iter().map(|b| b.num_rows() as u64).sum();
        let chunks = cut(batches, chunk_rows);
        let (tx, rx) = mpsc::channel(chunks.len().max(1));
        for (seq, chunk) in chunks.into_iter().enumerate() {
            tx.try_send(Ok((seq as u64, chunk))).expect("channel sized to fit");
        }
        Chunks {
            schema,
            total_rows: Some(total),
            work: Work::Queue(Mutex::new(rx)),
        }
    }

    /// One thread reads the source front to back and queues chunks. The
    /// queue holds `depth` chunks, so a fast reader waits for the network
    /// instead of filling memory.
    fn sequential(
        schema: SchemaRef,
        total_rows: Option<u64>,
        reader: Box<dyn RecordBatchReader + Send>,
        depth: usize,
    ) -> Chunks {
        let (tx, rx) = mpsc::channel(depth.max(1));
        std::thread::spawn(move || {
            let mut seq = 0u64;
            let mut pending: Vec<RecordBatch> = Vec::new();
            let mut pending_rows = 0usize;
            for batch in reader {
                let batch = match batch {
                    Ok(b) => b,
                    Err(e) => {
                        let _ = tx.blocking_send(Err(anyhow::Error::from(e).context(format!(
                            "reading the source around row {}",
                            seq as usize * CHUNK_ROWS + pending_rows
                        ))));
                        return;
                    }
                };
                pending_rows += batch.num_rows();
                pending.push(batch);
                if pending_rows >= CHUNK_ROWS {
                    if tx.blocking_send(Ok((seq, std::mem::take(&mut pending)))).is_err() {
                        return; // the upload was abandoned
                    }
                    seq += 1;
                    pending_rows = 0;
                }
            }
            if !pending.is_empty() {
                let _ = tx.blocking_send(Ok((seq, pending)));
            }
        });
        Chunks {
            schema,
            total_rows,
            work: Work::Queue(Mutex::new(rx)),
        }
    }

    /// Hand out the next chunk, or `None` when the source is exhausted.
    pub async fn next(&self) -> Result<Option<Chunk>> {
        match &self.work {
            Work::Parquet { path, metadata, next, groups } => {
                let group = next.fetch_add(1, Ordering::Relaxed);
                if group >= *groups {
                    return Ok(None);
                }
                let batches = read_row_group(path.clone(), metadata.clone(), group)?;
                Ok(Some(Chunk { seq: group as u64, batches }))
            }
            Work::Queue(rx) => match rx.lock().await.recv().await {
                None => Ok(None),
                Some(Err(e)) => Err(e),
                Some(Ok((seq, batches))) => Ok(Some(Chunk {
                    seq,
                    batches: stream::iter(batches.into_iter().map(Ok)).boxed(),
                })),
            },
        }
    }
}

/// Decode one Parquet row group on a blocking thread, passing batches to
/// the network as they are ready. The channel holds two batches, which is
/// enough to keep both the decoder and the socket busy.
fn read_row_group(path: PathBuf, metadata: ArrowReaderMetadata, group: usize) -> Result<BatchStream> {
    let file = File::open(&path).with_context(|| format!("opening {}", path.display()))?;
    let reader = ParquetRecordBatchReaderBuilder::new_with_metadata(file, metadata)
        .with_row_groups(vec![group])
        .with_batch_size(BATCH_ROWS)
        .build()?;
    let (tx, rx) = mpsc::channel::<Result<RecordBatch, FlightError>>(2);
    tokio::task::spawn_blocking(move || {
        for batch in reader {
            let item = batch.map_err(|e| FlightError::ExternalError(Box::new(e)));
            if tx.blocking_send(item).is_err() {
                return;
            }
        }
    });
    Ok(stream::unfold(rx, |mut rx| async move { rx.recv().await.map(|b| (b, rx)) }).boxed())
}

/// Regroup batches into chunks of about `chunk_rows` rows. Slicing an Arrow
/// batch copies nothing: the slice points into the same buffers.
pub fn cut(batches: Vec<RecordBatch>, chunk_rows: usize) -> Vec<Vec<RecordBatch>> {
    let chunk_rows = chunk_rows.max(1);
    let mut chunks = Vec::new();
    let mut current = Vec::new();
    let mut room = chunk_rows;
    for batch in batches {
        let mut offset = 0;
        while offset < batch.num_rows() {
            let take = room.min(batch.num_rows() - offset);
            current.push(batch.slice(offset, take));
            offset += take;
            room -= take;
            if room == 0 {
                chunks.push(std::mem::take(&mut current));
                room = chunk_rows;
            }
        }
    }
    if !current.is_empty() {
        chunks.push(current);
    }
    chunks
}

#[cfg(test)]
mod tests {
    use super::*;
    use arrow::array::Int64Array;
    use arrow::datatypes::{DataType, Field, Schema};

    fn batch(start: i64, n: usize) -> RecordBatch {
        let schema = Arc::new(Schema::new(vec![Field::new("x", DataType::Int64, false)]));
        let values: Vec<i64> = (start..start + n as i64).collect();
        RecordBatch::try_new(schema, vec![Arc::new(Int64Array::from(values))]).unwrap()
    }

    #[test]
    fn cut_keeps_every_row_in_order() {
        let chunks = cut(vec![batch(0, 5), batch(5, 7), batch(12, 1)], 4);
        let sizes: Vec<usize> = chunks.iter().map(|c| c.iter().map(|b| b.num_rows()).sum()).collect();
        assert_eq!(sizes, vec![4, 4, 4, 1]);
        let flat: Vec<i64> = chunks
            .iter()
            .flatten()
            .flat_map(|b| b.column(0).as_any().downcast_ref::<Int64Array>().unwrap().values().to_vec())
            .collect();
        assert_eq!(flat, (0..13).collect::<Vec<_>>());
    }

    #[test]
    fn formats_from_extensions() {
        assert_eq!(Format::from_path(Path::new("a.PARQUET")).unwrap(), Format::Parquet);
        assert_eq!(Format::from_path(Path::new("a.tsv")).unwrap(), Format::Csv { delimiter: b'\t' });
        assert!(Format::from_path(Path::new("a.xlsx")).is_err());
    }
}

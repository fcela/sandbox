//! Benchmark for onceover-remote.
//!
//! ```text
//! onceover-remote-bench gen --rows 10000000 --out bench-data/orders.parquet
//! onceover-remote-server --listen 127.0.0.1:50051 &
//! onceover-remote-bench run --file bench-data/orders.parquet
//! ```
//!
//! `run` answers four questions, in this order:
//!
//! 1. How fast can this machine read the file at all? (Parquet decode, no network)
//! 2. What does Flight cost compared with the simplest possible transfer,
//!    Arrow IPC written straight onto one TCP socket?
//! 3. How do parallel streams and compression change Flight's speed?
//! 4. How long does the analysis take, sampled and on every row, and how
//!    small is the answer compared with the data?

mod generate;

use std::io::{BufReader, BufWriter};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use anyhow::Result;
use arrow::datatypes::SchemaRef;
use arrow::record_batch::RecordBatch;
use clap::{Parser, Subcommand};
use onceover_remote_client::{Client, ClientOptions, Compression, UploadOptions};
use onceover_remote_protocol::ProfileRequest;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use serde::Serialize;

#[derive(Parser)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Write a synthetic orders table with known structure.
    Gen {
        #[arg(long, default_value_t = 10_000_000)]
        rows: usize,
        #[arg(long, default_value = "bench-data/orders.parquet")]
        out: PathBuf,
    },
    /// Measure transfers and analysis against a running server.
    Run {
        #[arg(long, default_value = "bench-data/orders.parquet")]
        file: PathBuf,
        #[arg(long, env = "ONCEOVER_REMOTE_URL", default_value = "http://127.0.0.1:50051")]
        url: String,
        #[arg(long, env = "ONCEOVER_REMOTE_TOKEN")]
        token: Option<String>,
        /// Repeat each transfer and keep the fastest run.
        #[arg(long, default_value_t = 3)]
        repeat: usize,
        /// Also profile every row (slow on large files).
        #[arg(long)]
        exact: bool,
        /// Write the results as JSON here.
        #[arg(long)]
        json: Option<PathBuf>,
    },
}

#[derive(Serialize)]
struct Row {
    case: String,
    seconds: f64,
    rows_per_s: f64,
    arrow_mb_per_s: f64,
    wire_mb: f64,
}

#[tokio::main]
async fn main() -> Result<()> {
    match Cli::parse().command {
        Command::Gen { rows, out } => {
            let start = Instant::now();
            generate::write(&out, rows)?;
            let size = std::fs::metadata(&out)?.len();
            println!(
                "wrote {} rows to {} ({:.0} MB) in {:.1} s",
                rows,
                out.display(),
                size as f64 / 1e6,
                start.elapsed().as_secs_f64()
            );
        }
        Command::Run { file, url, token, repeat, exact, json } => run(&file, url, token, repeat.max(1), exact, json).await?,
    }
    Ok(())
}

async fn run(file: &Path, url: String, token: Option<String>, repeat: usize, exact: bool, json: Option<PathBuf>) -> Result<()> {
    let client = Client::connect(ClientOptions::new(url).with_token(token)).await?;
    let mut rows_out = Vec::new();

    // 1. Read the file into memory, decoding row groups on all cores.
    let start = Instant::now();
    let (schema, batches) = read_parquet(file)?;
    let decode_s = start.elapsed().as_secs_f64();
    let rows: u64 = batches.iter().map(|b| b.num_rows() as u64).sum();
    let arrow_bytes = onceover_remote_server::store::held_bytes(&batches);
    let file_mb = std::fs::metadata(file)?.len() as f64 / 1e6;
    println!(
        "{}: {} rows, {} columns, {:.0} MB Parquet, {:.0} MB as Arrow in memory\n",
        file.display(),
        rows,
        schema.fields().len(),
        file_mb,
        arrow_bytes as f64 / 1e6
    );
    let row = |case: &str, seconds: f64, wire: u64| Row {
        case: case.into(),
        seconds,
        rows_per_s: rows as f64 / seconds,
        arrow_mb_per_s: arrow_bytes as f64 / 1e6 / seconds,
        wire_mb: wire as f64 / 1e6,
    };
    rows_out.push(row("Parquet decode only, all cores, no network", decode_s, 0));

    // 2. The baseline: Arrow IPC stream on one plain TCP socket.
    let mut best = f64::MAX;
    let mut wire = 0;
    for _ in 0..repeat {
        let (s, w) = raw_ipc_over_tcp(schema.clone(), batches.clone())?;
        best = best.min(s);
        wire = w;
    }
    rows_out.push(row("Raw Arrow IPC on one TCP socket (baseline)", best, wire));

    // 3. Flight, from memory, varying streams and compression.
    let cases = [
        (1, Compression::None),
        (2, Compression::None),
        (4, Compression::None),
        (8, Compression::None),
        (4, Compression::Lz4),
        (4, Compression::Zstd),
    ];
    for (streams, compression) in cases {
        let options = UploadOptions { streams, compression, replace: true };
        let mut best = f64::MAX;
        let mut wire = 0;
        for _ in 0..repeat {
            let stats = client.upload_batches(schema.clone(), batches.clone(), "bench", options).await?;
            best = best.min(stats.seconds);
            wire = stats.wire_bytes;
        }
        rows_out.push(row(&format!("Flight from memory, {streams} streams, {compression:?}"), best, wire));
    }

    // 3b. The real path: file on disk to server, decoding while sending.
    let options = UploadOptions { streams: 4, compression: Compression::None, replace: true };
    let mut best = f64::MAX;
    let mut wire = 0;
    for _ in 0..repeat {
        let stats = client.upload_file(file, "bench", options).await?;
        best = best.min(stats.seconds);
        wire = stats.wire_bytes;
    }
    rows_out.push(row("Flight from the Parquet file, 4 streams", best, wire));

    print_table(&rows_out);

    // 4. Analysis.
    println!("\nAnalysis of the uploaded table");
    let mut analysis = Vec::new();
    let mut runs = vec![
        ("sampled (200,000 rows), quick budget", false, "quick", None),
        ("sampled (200,000 rows), standard budget", false, "standard", None),
    ];
    if exact {
        runs.push(("every row, quick budget, 300 s deadline", true, "quick", Some(300.0)));
    }
    for (label, exact, budget, deadline_seconds) in runs {
        let request = ProfileRequest {
            dataset: "bench".into(),
            exact,
            budget: Some(budget.into()),
            deadline_seconds,
            ..Default::default()
        };
        let start = Instant::now();
        let summary = client.profile(&request).await?;
        let total = start.elapsed().as_secs_f64();
        println!(
            "- {label}: {:.2} s round trip (convert {} ms, onceover {} ms), {} findings, brief {} characters",
            total,
            summary.convert_ms,
            summary.profile_ms,
            summary.findings,
            summary.brief.len()
        );
        analysis.push(serde_json::json!({
            "case": label, "seconds": total, "convert_ms": summary.convert_ms,
            "profile_ms": summary.profile_ms, "findings": summary.findings, "brief_chars": summary.brief.len(),
        }));
        if budget == "standard" {
            println!("\n--- brief ---\n{}\n--- end ---\n", summary.brief);
        }
    }
    let start = Instant::now();
    let table = client.findings_table("bench").await?;
    println!(
        "- findings table: {} rows in {:.1} ms",
        table.iter().map(|b| b.num_rows()).sum::<usize>(),
        start.elapsed().as_secs_f64() * 1000.0
    );
    client.drop_dataset("bench").await?;

    if let Some(path) = json {
        let doc = serde_json::json!({ "rows": rows, "arrow_bytes": arrow_bytes, "file_mb": file_mb,
            "transfers": rows_out, "analysis": analysis });
        std::fs::write(path, serde_json::to_vec_pretty(&doc)?)?;
    }
    Ok(())
}

fn print_table(rows: &[Row]) {
    println!("| Case | Seconds | M rows/s | Arrow MB/s | MB on the wire |");
    println!("|---|---:|---:|---:|---:|");
    for r in rows {
        println!(
            "| {} | {:.2} | {:.1} | {:.0} | {:.0} |",
            r.case,
            r.seconds,
            r.rows_per_s / 1e6,
            r.arrow_mb_per_s,
            r.wire_mb
        );
    }
}

/// Decode every row group on its own thread.
fn read_parquet(path: &Path) -> Result<(SchemaRef, Vec<RecordBatch>)> {
    let builder = ParquetRecordBatchReaderBuilder::try_new(std::fs::File::open(path)?)?;
    let schema = builder.schema().clone();
    let groups = builder.metadata().num_row_groups();
    let results: Vec<Result<Vec<RecordBatch>>> = std::thread::scope(|s| {
        let handles: Vec<_> = (0..groups)
            .map(|g| {
                s.spawn(move || -> Result<Vec<RecordBatch>> {
                    let reader = ParquetRecordBatchReaderBuilder::try_new(std::fs::File::open(path)?)?
                        .with_row_groups(vec![g])
                        .with_batch_size(64 * 1024)
                        .build()?;
                    Ok(reader.collect::<Result<Vec<_>, _>>()?)
                })
            })
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let mut batches = Vec::new();
    for r in results {
        batches.extend(r?);
    }
    Ok((schema, batches))
}

/// Write an Arrow IPC stream onto one TCP connection and decode it on the
/// other end. This is the floor: no gRPC, no HTTP/2, no chunking.
fn raw_ipc_over_tcp(schema: SchemaRef, batches: Vec<RecordBatch>) -> Result<(f64, u64)> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let addr = listener.local_addr()?;
    let receiver = std::thread::spawn(move || -> Result<Vec<RecordBatch>> {
        let (socket, _) = listener.accept()?;
        socket.set_nodelay(true)?;
        let reader = arrow::ipc::reader::StreamReader::try_new(BufReader::with_capacity(1 << 20, socket), None)?;
        Ok(reader.collect::<Result<Vec<_>, _>>()?)
    });
    let start = Instant::now();
    let socket = TcpStream::connect(addr)?;
    socket.set_nodelay(true)?;
    let counter = Arc::new(std::sync::atomic::AtomicU64::new(0));
    let mut writer = arrow::ipc::writer::StreamWriter::try_new(
        BufWriter::with_capacity(1 << 20, Counting { inner: socket, count: counter.clone() }),
        &schema,
    )?;
    for batch in &batches {
        writer.write(batch)?;
    }
    writer.finish()?;
    drop(writer);
    let received = receiver.join().unwrap()?;
    let seconds = start.elapsed().as_secs_f64();
    assert_eq!(
        received.iter().map(|b| b.num_rows()).sum::<usize>(),
        batches.iter().map(|b| b.num_rows()).sum::<usize>()
    );
    Ok((seconds, counter.load(std::sync::atomic::Ordering::Relaxed)))
}

struct Counting<W> {
    inner: W,
    count: Arc<std::sync::atomic::AtomicU64>,
}

impl<W: std::io::Write> std::io::Write for Counting<W> {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        let n = self.inner.write(buf)?;
        self.count.fetch_add(n as u64, std::sync::atomic::Ordering::Relaxed);
        Ok(n)
    }
    fn flush(&mut self) -> std::io::Result<()> {
        self.inner.flush()
    }
}

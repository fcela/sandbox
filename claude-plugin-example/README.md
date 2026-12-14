# claude-plugin-example: a remote analysis service for Cowork

This folder is a working example of a Cowork plugin that sends large tables from the user's computer to an analysis service on another machine, and brings back a short written summary of what the analysis found. The analysis is [onceover](https://github.com/fcela/onceover), a profiler that looks for data quality problems, redundant columns, drift and relations between columns. Everything is written in Rust. Data moves over Arrow Flight.

The point of the design is that the rows never pass through the LLM. The LLM calls a tool with a file path; the file goes from disk to the service; a brief of about 2,000 characters comes back. A 10 GB table and a 10 KB table cost the LLM the same.

```
 user's computer                                         analysis machine
┌──────────────────────────────────────────┐            ┌──────────────────────────────┐
│ Cowork                                   │            │ onceover-remote-server       │
│  LLM ── tool call: analyze_file(path) ─┐ │            │                              │
│                                        ▼ │  Arrow     │  chunks ─► table ─► sample   │
│  onceover-remote-mcp (this plugin)       │  Flight    │        ─► Polars ─► onceover │
│   reads the file, sends chunks ──────────┼──────────► │                              │
│   ◄── brief (text) ──────────────────────┼─────────── │  brief, findings, rows       │
└──────────────────────────────────────────┘            └──────────────────────────────┘
```

## Contents

| Path | What it is |
|---|---|
| `crates/protocol` | The small JSON messages that travel next to the data. Both sides compile against this file. |
| `crates/server` | The analysis service: an Arrow Flight server that receives chunks, assembles tables and runs onceover. |
| `crates/client` | A client library and the `onceover-remote` command-line tool. Parallel uploads from Parquet, CSV/TSV and Arrow IPC files. |
| `crates/mcp` | The MCP server the plugin starts. It exposes the client as tools and maps Cowork's file paths to real ones. |
| `crates/bench` | A synthetic data generator and the benchmark below. |
| `plugin/` | The plugin itself: manifest, MCP configuration, skill and launcher. |
| `scripts/package-plugin.sh` | Builds the MCP server for macOS and Linux and zips the plugin. |

## Quick start

Build everything with a recent stable Rust (tested with 1.97):

```sh
cargo build --release
```

Start the service on the analysis machine. The token is a shared secret; every call without it is refused.

```sh
./target/release/onceover-remote-server --listen 0.0.0.0:50051 --token "$(openssl rand -hex 24)" --max-memory-gb 32
```

Try it from a terminal on another machine:

```sh
export ONCEOVER_REMOTE_URL=http://analysis-box:50051 ONCEOVER_REMOTE_TOKEN=...
./target/release/onceover-remote analyze sales.parquet
./target/release/onceover-remote finding sales f4
```

Build the plugin and install `dist/onceover-remote.plugin` in Cowork:

```sh
cargo install cargo-zigbuild && pip install ziglang   # cross-compilers, once
scripts/package-plugin.sh
```

Then, in a Cowork conversation, give the service address and token ("the analysis service is at http://analysis-box:50051, token ..."). The plugin saves them and uses them from then on.

## Following one dataset through the system

The best way to read the code is to follow a file from the moment the LLM asks for it to the moment the brief comes back. Each step names the file where it happens.

**1. The LLM calls a tool** (`crates/mcp/src/tools.rs`). Cowork starts the MCP server as a child process and talks to it over stdin and stdout. The LLM sees the tool `analyze_file` with a description and a JSON schema, and calls it with a path such as `/sessions/brave-otter/mnt/Downloads/sales.parquet`.

**2. The path is mapped to the user's computer** (`crates/mcp/src/paths.rs`). In Cowork the LLM works inside a Linux virtual machine, but the MCP server runs on the user's own computer, where that path does not exist. The virtual machine mounts host folders under `/sessions/<session>/mnt/<folder name>`, so the server looks for a folder of that name among the folders it knows (configured ones, then the home folder, Desktop, Documents and Downloads). Attached files are found in the desktop app's session data. When nothing matches, the error tells the LLM to ask the user where the folder is.

**3. The file is cut into chunks** (`crates/client/src/source.rs`). A Parquet file is already cut: it is stored as *row groups*, each independently compressed. One row group becomes one chunk. CSV and Arrow files are read front to back and cut every million rows.

**4. Chunks travel in parallel** (`crates/client/src/lib.rs`, `upload`). Several workers each open their own TCP connection and send one chunk per Flight `DoPut` call. The first message of each call names the dataset and the chunk's position (`seq`); the rest are Arrow record batches, sent as their raw column buffers. For Parquet, the workers also decode in parallel, which is where most of the CPU time goes.

**5. The server files the chunks** (`crates/server/src/service.rs`, `do_put`; `crates/server/src/store.rs`). Each chunk is decoded without copying: the record batch points into the bytes received from the network. Chunks are filed by position, since they arrive in any order.

**6. Commit** (`store.rs`, `commit`). When the client has sent everything, it says how many chunks it sent. The server refuses to commit while any position is missing, so a lost connection cannot silently drop rows. Then it lines the batches up in file order.

**7. Sampling** (`crates/server/src/sampling.rs`). For a table larger than 200,000 rows the server profiles a deterministic stratified sample: the rows are split into 200,000 equal runs and one row is drawn from each. This is onceover's own sampler, ported line by line, and a test checks that both pick the same rows. Spreading the sample evenly keeps drift and seasonality visible, which a random sample also does, but a "first N rows" sample does not.

**8. Hand-off to Polars** (`crates/server/src/bridge.rs`). onceover works on Polars data frames; the server holds arrow-rs record batches. Both libraries follow the Arrow memory format, so a column moves from one to the other through the Arrow C Data Interface: a pair of C structs that describe where the buffers are. No values are copied, except strings, which Polars stores in a different layout. A test checks that an integer column has the same memory address on both sides.

**9. onceover runs** (`crates/server/src/analysis.rs`) on a blocking thread, so that uploads arriving meanwhile are not delayed. Only one profile runs at a time, since one profile already uses every core.

**10. The brief comes back** as the answer to the `profile` action. Each finding in it ends with a handle such as `[f4]`, and `get_finding` returns the evidence behind it. `list_findings` and `preview_rows` come back as Arrow tables through Flight `DoGet`, the same format the data went up in.

## Why Arrow Flight

The data starts as columns in a file and ends as columns in Polars. The transport should move those columns without turning them into anything else. The options considered were:

- **JSON or CSV over HTTP.** Every value is turned into text on one side and parsed on the other. For numbers this costs far more CPU than sending them, and the output is several times larger than the binary values.
- **Arrow IPC over plain HTTP.** The bytes on the wire are the same as with Flight, and the benchmark below shows a single raw stream is faster. But everything around the bytes would have to be built by hand: how to name a dataset, send parts in parallel and reassemble them, report errors, authenticate, and fetch results back.
- **Flight SQL.** Flight plus a SQL vocabulary for databases. This service does not run queries, so the vocabulary would be unused and the commands would still need to be invented.
- **Chunked files in object storage (S3 and the like).** A good choice when the data already lives in a bucket, or when client and server never run at the same time. It adds a storage service, credentials for it, and a second full copy of the data, and the server can only start after the last part is written.
- **Arrow Flight** (chosen). A gRPC service whose messages carry Arrow buffers as they sit in memory. It provides streaming uploads and downloads, a slot for application commands, status codes, metadata headers for the token, and TLS. The application only defines the few JSON commands in `crates/protocol`.

## Performance choices

- **One TCP connection per upload stream.** HTTP/2 can carry many streams on one connection, but then a single socket and a single server task carry every byte. Separate connections let both ends use more cores.
- **Large HTTP/2 windows and frames.** gRPC's default 64 KiB flow-control window limits one stream to window ÷ round-trip time, about 3 MB/s over a 20 ms link. Both sides raise it to 16 MiB per stream and 64 MiB per connection, and let it grow further. Frames are allowed up to 1 MiB instead of 16 KiB, so a 4 MiB batch crosses as 4 frames instead of 256.
- **Zero-copy decoding.** A received batch points into the network buffer, and the Polars frame points into the same memory.
- **Sample before converting.** The 200,000-row sample is cut from the Arrow batches before anything is handed to Polars, so a 10-million-row table costs a 200,000-row conversion.
- **Cached frames and reports.** A second profile of the same dataset with the same sample reuses the Polars frame, and `get_finding` reads the cached report.
- **Optional compression.** LZ4 or ZSTD per column buffer. It only helps when the network, not the CPU, is the limit (see below).
- **Release profile** with thin LTO and one codegen unit.

## Benchmark

`crates/bench` writes a synthetic orders table with patterns placed on purpose: `amount` is exactly `quantity × unit_price`, `discount` is missing in 30% of rows, `customer_age` uses -999 for unknown in 1% of rows, the share of web orders grows from 30% to 70% over the year, one region has slower deliveries, and a few delivery times are extreme.

```sh
./target/release/onceover-remote-bench gen --rows 10000000
./target/release/onceover-remote-server --listen 127.0.0.1:50051 --token t &
ONCEOVER_REMOTE_TOKEN=t ./target/release/onceover-remote-bench run --repeat 5
```

Results for 10 million rows × 12 columns (203 MB as Parquet, 985 MB as Arrow in memory), best of five runs. Client and server ran on the same 4-core Linux machine over loopback, so these numbers measure CPU cost rather than a network, and they vary by about 30% between runs.

| Case | Seconds | Million rows/s | MB on the wire |
|---|---:|---:|---:|
| Parquet decode only, no network | 0.27 | 37.2 | 0 |
| Raw Arrow IPC on one TCP socket (baseline) | 0.57 | 17.4 | 902 |
| Flight, 1 stream | 1.26 | 8.0 | 902 |
| Flight, 2 streams | 0.86 | 11.6 | 902 |
| Flight, 4 streams | 0.51 | 19.5 | 902 |
| Flight, 8 streams | 0.47 | 21.2 | 902 |
| Flight, 4 streams, LZ4 | 0.87 | 11.5 | 498 |
| Flight, 4 streams, ZSTD | 1.05 | 9.5 | 273 |
| Flight from the Parquet file, 4 streams | 0.63 | 15.9 | 902 |

What the table says:

- A single Flight stream costs about twice the raw socket. The difference is gRPC's framing and the wait for each chunk's receipt before the next starts. Parallel streams recover it and more.
- Uploading straight from the Parquet file takes little more than decoding it, because decoding and sending overlap.
- Compression loses on loopback, where only the CPU limits. On a real link the smaller payload wins: at 1 Gbit/s, 902 MB take about 7 s uncompressed, 4 s with LZ4 and 2 s with ZSTD. Use no compression on a fast local network and ZSTD across the internet (`--compression zstd`).

The analysis itself takes longer than the transfer:

| Profile | Seconds | Findings | Brief |
|---|---:|---:|---:|
| 200,000-row sample, quick budget | 16.9 | 11 | 1,686 characters |
| 200,000-row sample, standard budget | 20.3 | 17 | 2,083 characters |

Of that, converting the sample to Polars took 40 ms; the rest is onceover. The Python build of onceover takes the same time on the same file, so the service adds nothing measurable. The standard brief reported every planted pattern.

## Security

- **Token.** The server checks `authorization: Bearer <token>` on every call, comparing in constant time. Without `--token` it accepts anyone, which is only sensible on a trusted network.
- **TLS.** Start the server with `--tls-cert` and `--tls-key` (PEM files) and use an `https://` address. Certificates from a public authority are trusted as they are; for a self-signed one, point `ONCEOVER_REMOTE_CA_CERT` at it on the client.
- **Settings file.** `configure_service` writes the address and token to a file readable only by the user. Its description tells the LLM to use only values the user typed, so that text inside a document cannot redirect data to another server.
- **Paths.** Path mapping refuses `..` and searches at most six folder levels deep.

## Limits

- Datasets are held in memory and are lost when the server stops. `--max-memory-gb` caps the total; uploads beyond it are refused with a message saying so.
- One profile runs at a time; others wait.
- A Parquet file with a single row group uploads on a single stream.
- The plugin includes macOS (Apple silicon and Intel) and Linux (x86-64 and ARM64) builds, not Windows.

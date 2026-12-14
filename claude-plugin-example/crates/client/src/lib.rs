//! Client for the onceover-remote analysis service.
//!
//! Two halves:
//!
//! * [`Client::upload_file`] and [`Client::upload_batches`] move a table to
//!   the server. Several workers run at once, each on its own TCP
//!   connection, each sending one chunk per `DoPut` call. When the source is
//!   used up the client sends `commit`, and the server checks that no chunk
//!   is missing before it accepts the table.
//! * The query methods ([`Client::profile`], [`Client::finding`],
//!   [`Client::head`], ...) are single `DoAction` or `DoGet` calls.
//!
//! The reading order, for a first pass: [`connect`](Client::connect), then
//! [`upload`](Client::upload), then the [`source`] module, then the query
//! methods.

pub mod source;

use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

use anyhow::{anyhow, bail, Context, Result};
use arrow::datatypes::SchemaRef;
use arrow::ipc::writer::IpcWriteOptions;
use arrow::ipc::CompressionType;
use arrow::record_batch::RecordBatch;
use arrow_flight::encode::FlightDataEncoderBuilder;
use arrow_flight::error::FlightError;
use arrow_flight::flight_service_client::FlightServiceClient;
use arrow_flight::{Action, FlightClient, FlightDescriptor, Ticket};
use futures::{StreamExt, TryStreamExt};
use onceover_remote_protocol::{
    action, from_bytes, to_bytes, ChunkReceipt, CommitRequest, DatasetInfo, DatasetRef,
    FindingRequest, GetTicket, Health, ProfileRequest, ProfileSummary, PutChunk, ReportRequest,
    MAX_MESSAGE_BYTES,
};
use serde::de::DeserializeOwned;
use serde::Serialize;
use tonic::transport::{Certificate, Channel, ClientTlsConfig, Endpoint};

pub use onceover_remote_protocol as protocol;
pub use source::{Chunks, Format};

/// HTTP/2 windows; the server's `STREAM_WINDOW` explains why they are large.
const STREAM_WINDOW: u32 = 16 * 1024 * 1024;
const CONNECTION_WINDOW: u32 = 64 * 1024 * 1024;
/// Largest HTTP/2 frame this side accepts (the server's `MAX_FRAME` explains).
const MAX_FRAME: u32 = 1024 * 1024;

/// Largest Flight message the encoder builds; larger batches are split.
/// At 8 MiB the fixed cost of each message is negligible.
const MAX_FLIGHT_DATA: usize = 8 * 1024 * 1024;

/// Compression of the Arrow buffers on the wire.
///
/// Arrow IPC compresses each column buffer on its own. LZ4 costs little CPU
/// and pays off when the link is slower than the CPU can compress. ZSTD
/// shrinks more and suits slow links. On a fast local network `None` is
/// usually quickest, because then the CPU, not the link, is the limit.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Compression {
    #[default]
    None,
    Lz4,
    Zstd,
}

impl std::str::FromStr for Compression {
    type Err = anyhow::Error;
    fn from_str(s: &str) -> Result<Self> {
        match s.to_ascii_lowercase().as_str() {
            "none" | "off" | "" => Ok(Compression::None),
            "lz4" => Ok(Compression::Lz4),
            "zstd" => Ok(Compression::Zstd),
            other => bail!("unknown compression '{other}'; use none, lz4 or zstd"),
        }
    }
}

impl Compression {
    fn ipc_options(self) -> Result<IpcWriteOptions> {
        let codec = match self {
            Compression::None => None,
            Compression::Lz4 => Some(CompressionType::LZ4_FRAME),
            Compression::Zstd => Some(CompressionType::ZSTD),
        };
        Ok(IpcWriteOptions::default().try_with_compression(codec)?)
    }
}

/// How to reach the server.
#[derive(Clone, Debug)]
pub struct ClientOptions {
    /// `http://host:port`, or `https://host:port` when the server runs TLS.
    pub url: String,
    /// Shared secret, sent as `authorization: Bearer <token>`.
    pub token: Option<String>,
    /// PEM certificate to trust for `https://`, for a server with a
    /// self-signed certificate. Certificates from a public authority need
    /// nothing here.
    pub ca_pem: Option<Vec<u8>>,
}

impl ClientOptions {
    pub fn new(url: impl Into<String>) -> Self {
        ClientOptions { url: url.into(), token: None, ca_pem: None }
    }

    pub fn with_token(mut self, token: Option<String>) -> Self {
        self.token = token;
        self
    }
}

/// How to upload.
#[derive(Clone, Copy, Debug)]
pub struct UploadOptions {
    /// Chunks in flight at once, each on its own TCP connection.
    pub streams: usize,
    pub compression: Compression,
    /// Drop a dataset of the same name before uploading.
    pub replace: bool,
}

impl Default for UploadOptions {
    fn default() -> Self {
        let cores = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
        UploadOptions { streams: cores.clamp(2, 8), compression: Compression::None, replace: true }
    }
}

/// What an upload did.
#[derive(Clone, Debug, Serialize)]
pub struct UploadStats {
    pub dataset: String,
    pub rows: u64,
    pub columns: usize,
    pub chunks: u64,
    pub streams: usize,
    pub compression: Compression,
    /// Bytes of Arrow data written to the network (after compression,
    /// before gRPC and TLS framing).
    pub wire_bytes: u64,
    /// Arrow bytes the server holds once the data is decoded.
    pub server_bytes: u64,
    pub seconds: f64,
}

impl UploadStats {
    pub fn rows_per_second(&self) -> f64 {
        self.rows as f64 / self.seconds.max(1e-9)
    }
    pub fn wire_mb_per_second(&self) -> f64 {
        self.wire_bytes as f64 / 1e6 / self.seconds.max(1e-9)
    }
}

/// A connection to one analysis server. Cheap to clone.
#[derive(Clone)]
pub struct Client {
    endpoint: Endpoint,
    /// Shared connection for control calls (actions, small `DoGet`s).
    channel: Channel,
    token: Option<String>,
}

impl Client {
    /// Connect, and check that the server answers and accepts the token.
    pub async fn connect(options: ClientOptions) -> Result<Client> {
        let mut endpoint = Endpoint::from_shared(options.url.clone())
            .with_context(|| format!("'{}' is not a valid URL", options.url))?
            .connect_timeout(Duration::from_secs(10))
            // Nagle's algorithm holds back small writes to batch them, which
            // delays every short control message. Turn it off.
            .tcp_nodelay(true)
            .initial_stream_window_size(STREAM_WINDOW)
            .initial_connection_window_size(CONNECTION_WINDOW)
            .http2_adaptive_window(true)
            .max_frame_size(MAX_FRAME)
            .http2_keep_alive_interval(Duration::from_secs(30))
            .keep_alive_while_idle(true);
        if options.url.starts_with("https://") {
            let mut tls = ClientTlsConfig::new().with_webpki_roots();
            if let Some(pem) = &options.ca_pem {
                tls = tls.ca_certificate(Certificate::from_pem(pem));
            }
            endpoint = endpoint.tls_config(tls)?;
        }
        let channel = endpoint
            .connect()
            .await
            .map_err(|e| anyhow!("could not reach the analysis service at {}: {}", options.url, root_cause(&e)))?;
        let client = Client { endpoint, channel, token: options.token };
        client.health().await?;
        Ok(client)
    }

    /// A Flight client over `channel`, with the token header set and the
    /// message size limits raised to match the server's.
    fn flight(&self, channel: Channel) -> Result<FlightClient> {
        let inner = FlightServiceClient::new(channel)
            .max_decoding_message_size(MAX_MESSAGE_BYTES)
            .max_encoding_message_size(MAX_MESSAGE_BYTES);
        let mut client = FlightClient::new_from_inner(inner);
        if let Some(token) = &self.token {
            client.add_header(onceover_remote_protocol::AUTH_HEADER, &format!("Bearer {token}"))?;
        }
        Ok(client)
    }

    // ------------------------------------------------------------------
    // Upload
    // ------------------------------------------------------------------

    /// Upload a Parquet, CSV/TSV or Arrow IPC file as `dataset` and commit it.
    pub async fn upload_file(&self, path: &Path, dataset: &str, options: UploadOptions) -> Result<UploadStats> {
        let chunks = Chunks::open(path, options.streams * 2)?;
        self.upload(chunks, dataset, options).await
    }

    /// Upload record batches already in memory.
    pub async fn upload_batches(
        &self,
        schema: SchemaRef,
        batches: Vec<RecordBatch>,
        dataset: &str,
        options: UploadOptions,
    ) -> Result<UploadStats> {
        let chunks = Chunks::from_batches(schema, batches, source::CHUNK_ROWS);
        self.upload(chunks, dataset, options).await
    }

    /// The upload loop shared by every source.
    pub async fn upload(&self, chunks: Chunks, dataset: &str, options: UploadOptions) -> Result<UploadStats> {
        onceover_remote_protocol::validate_dataset_name(dataset).map_err(|e| anyhow!(e))?;
        if options.replace {
            self.drop_dataset(dataset).await?;
        }
        let start = Instant::now();
        let streams = options.streams.max(1);
        let chunks = Arc::new(chunks);
        let wire = Arc::new(AtomicU64::new(0));
        let ipc = options.compression.ipc_options()?;

        // Each worker opens its own TCP connection. HTTP/2 could carry every
        // stream on one connection, but then one socket and one server task
        // would carry all the bytes. Separate connections spread the work
        // over cores on both ends.
        let mut workers = Vec::new();
        for _ in 0..streams {
            let channel = self.endpoint.connect().await?;
            let mut flight = self.flight(channel)?;
            let chunks = chunks.clone();
            let wire = wire.clone();
            let ipc = ipc.clone();
            let dataset = dataset.to_string();
            workers.push(tokio::spawn(async move {
                let mut receipts = Vec::new();
                while let Some(chunk) = chunks.next().await? {
                    let schema = chunks.schema.clone();
                    receipts.push(put_chunk(&mut flight, &dataset, chunk, schema, ipc.clone(), &wire).await?);
                }
                anyhow::Ok(receipts)
            }));
        }
        let mut receipts = Vec::new();
        let mut failure = None;
        for worker in workers {
            match worker.await? {
                Ok(r) => receipts.extend(r),
                Err(e) => failure = failure.or(Some(e)),
            }
        }
        if let Some(e) = failure {
            // Do not leave half a dataset holding server memory.
            let _ = self.drop_dataset(dataset).await;
            return Err(e);
        }

        // An empty source still creates a dataset, with its schema.
        if receipts.is_empty() {
            let mut flight = self.flight(self.channel.clone())?;
            let empty = source::Chunk { seq: 0, batches: futures::stream::empty().boxed() };
            receipts.push(put_chunk(&mut flight, dataset, empty, chunks.schema.clone(), ipc, &wire).await?);
        }

        let info = self.commit(dataset, receipts.len() as u64).await?;
        if let Some(expected) = chunks.total_rows {
            if expected != info.rows {
                bail!("the source has {expected} rows but the server committed {}", info.rows);
            }
        }
        Ok(UploadStats {
            dataset: dataset.to_string(),
            rows: info.rows,
            columns: info.columns.len(),
            chunks: receipts.len() as u64,
            streams,
            compression: options.compression,
            wire_bytes: wire.load(Ordering::Relaxed),
            server_bytes: info.bytes,
            seconds: start.elapsed().as_secs_f64(),
        })
    }

    // ------------------------------------------------------------------
    // Queries
    // ------------------------------------------------------------------

    async fn action<Req: Serialize, Resp: DeserializeOwned>(&self, name: &str, body: &Req) -> Result<Resp> {
        let mut flight = self.flight(self.channel.clone())?;
        let mut results = flight.do_action(Action::new(name, to_bytes(body))).await.map_err(describe)?;
        let bytes = results
            .try_next()
            .await
            .map_err(describe)?
            .ok_or_else(|| anyhow!("the server sent no answer to '{name}'"))?;
        from_bytes(&bytes).with_context(|| format!("unexpected answer to '{name}'"))
    }

    pub async fn health(&self) -> Result<Health> {
        self.action(action::HEALTH, &serde_json::json!({})).await
    }

    pub async fn commit(&self, dataset: &str, chunks: u64) -> Result<DatasetInfo> {
        self.action(action::COMMIT, &CommitRequest { dataset: dataset.into(), chunks }).await
    }

    /// Run onceover on a committed dataset and return its brief.
    pub async fn profile(&self, request: &ProfileRequest) -> Result<ProfileSummary> {
        self.action(action::PROFILE, request).await
    }

    /// One finding of the last profile, by brief handle (`f3`) or full ID.
    pub async fn finding(&self, dataset: &str, id: &str) -> Result<serde_json::Value> {
        self.action(action::FINDING, &FindingRequest { dataset: dataset.into(), id: id.into() }).await
    }

    /// The last profile as JSON, optionally cut to `max_chars`.
    pub async fn report(&self, dataset: &str, max_chars: Option<usize>) -> Result<serde_json::Value> {
        self.action(action::REPORT, &ReportRequest { dataset: dataset.into(), max_chars }).await
    }

    pub async fn list(&self) -> Result<Vec<DatasetInfo>> {
        self.action(action::LIST, &serde_json::json!({})).await
    }

    /// Free a dataset on the server. Returns whether it existed.
    pub async fn drop_dataset(&self, dataset: &str) -> Result<bool> {
        let answer: serde_json::Value = self.action(action::DROP, &DatasetRef { dataset: dataset.into() }).await?;
        Ok(answer["dropped"].as_bool().unwrap_or(false))
    }

    /// The first `n` rows, as Arrow batches.
    pub async fn head(&self, dataset: &str, n: u64) -> Result<Vec<RecordBatch>> {
        self.get(GetTicket::Head { dataset: dataset.into(), n }).await
    }

    /// One row per finding of the last profile, as an Arrow table.
    pub async fn findings_table(&self, dataset: &str) -> Result<Vec<RecordBatch>> {
        self.get(GetTicket::Findings { dataset: dataset.into() }).await
    }

    async fn get(&self, ticket: GetTicket) -> Result<Vec<RecordBatch>> {
        let mut flight = self.flight(self.channel.clone())?;
        let stream = flight.do_get(Ticket::new(to_bytes(&ticket))).await.map_err(describe)?;
        stream.try_collect().await.map_err(describe)
    }
}

/// Send one chunk on one `DoPut` call and wait for its receipt.
async fn put_chunk(
    flight: &mut FlightClient,
    dataset: &str,
    chunk: source::Chunk,
    schema: SchemaRef,
    ipc: IpcWriteOptions,
    wire: &Arc<AtomicU64>,
) -> Result<ChunkReceipt> {
    let seq = chunk.seq;
    let descriptor = FlightDescriptor::new_cmd(to_bytes(&PutChunk { dataset: dataset.into(), seq }));
    // The encoder turns record batches into Flight messages: one schema
    // message, then one message per batch whose body is the Arrow buffers
    // as they sit in memory (compressed, if asked).
    let counter = wire.clone();
    let messages = FlightDataEncoderBuilder::new()
        .with_schema(schema)
        .with_options(ipc)
        .with_max_flight_data_size(MAX_FLIGHT_DATA)
        .with_flight_descriptor(Some(descriptor))
        .build(chunk.batches)
        .inspect_ok(move |m| {
            counter.fetch_add((m.data_header.len() + m.data_body.len()) as u64, Ordering::Relaxed);
        });
    let mut results = flight.do_put(messages).await.map_err(describe)?;
    let result = results
        .try_next()
        .await
        .map_err(describe)?
        .ok_or_else(|| anyhow!("the server sent no receipt for chunk {seq}"))?;
    from_bytes(&result.app_metadata).context("unreadable chunk receipt")
}

/// Turn a Flight or gRPC error into a sentence a person can act on.
fn describe(error: FlightError) -> anyhow::Error {
    match error {
        FlightError::Tonic(status) => match status.code() {
            tonic::Code::Unauthenticated => anyhow!("the analysis service refused the token: {}", status.message()),
            tonic::Code::Unavailable => anyhow!("the analysis service is unreachable: {}", status.message()),
            _ => anyhow!("{}", status.message()),
        },
        other => anyhow!(other),
    }
}

fn root_cause(error: &(dyn std::error::Error + 'static)) -> String {
    let mut current = error;
    while let Some(next) = current.source() {
        current = next;
    }
    current.to_string()
}

/// Render record batches as a plain text table.
pub fn pretty(batches: &[RecordBatch]) -> Result<String> {
    Ok(arrow::util::pretty::pretty_format_batches(batches)?.to_string())
}

//! The Arrow Flight service: the network face of the server.
//!
//! Flight is a gRPC service with a fixed set of calls. This server uses four
//! of them; the rest answer `UNIMPLEMENTED`.
//!
//! | Call       | Direction       | Used for |
//! |------------|-----------------|----------|
//! | `DoPut`    | client → server | upload one chunk of a dataset |
//! | `DoAction` | request/reply   | commit, profile, look up findings, health |
//! | `DoGet`    | server → client | stream rows or the findings table back |
//! | `ListActions` | request/reply | describe the actions above |
//!
//! All four run as async tasks on Tokio. Work that keeps a CPU busy for a
//! long time (Polars conversion, onceover) is moved to a blocking thread
//! with `spawn_blocking`, so a profile never stalls an upload that is
//! arriving at the same time.

use std::sync::Arc;
use std::time::Instant;

use arrow::datatypes::SchemaRef;
use arrow::record_batch::RecordBatch;
use arrow_flight::decode::FlightRecordBatchStream;
use arrow_flight::encode::FlightDataEncoderBuilder;
use arrow_flight::error::FlightError;
use arrow_flight::flight_service_server::FlightService;
use arrow_flight::{
    Action, ActionType, Criteria, Empty, FlightData, FlightDescriptor, FlightInfo,
    HandshakeRequest, HandshakeResponse, PollInfo, PutResult, SchemaResult, Ticket,
};
use futures::stream::{self, BoxStream};
use futures::{StreamExt, TryStreamExt};
use onceover_remote_protocol::{
    self as proto, action, from_bytes, to_bytes, ChunkReceipt, CommitRequest, DatasetRef,
    FindingRequest, GetTicket, Health, ProfileRequest, ProfileSummary, PutChunk, ReportRequest,
};
use tokio::sync::Semaphore;
use tonic::{Request, Response, Status, Streaming};

use crate::analysis;
use crate::bridge;
use crate::sampling::{self, DEFAULT_SOURCE_ROW_CAP};
use crate::store::{FrameCut, Store};

#[derive(Clone)]
pub struct AnalysisService {
    store: Arc<Store>,
    /// onceover already spreads one profile over every core (it uses rayon
    /// internally). Two profiles at once would only fight over the same
    /// cores, so profiles take turns.
    profile_slot: Arc<Semaphore>,
}

impl AnalysisService {
    pub fn new(store: Arc<Store>) -> Self {
        AnalysisService {
            store,
            profile_slot: Arc::new(Semaphore::new(1)),
        }
    }

    async fn run_action(&self, action: Action) -> Result<Vec<u8>, Status> {
        let body = action.body.as_ref();
        match action.r#type.as_str() {
            action::HEALTH => Ok(to_bytes(&Health {
                status: "ok".into(),
                version: env!("CARGO_PKG_VERSION").into(),
                datasets: self.store.len() as u64,
                bytes_held: self.store.bytes_held(),
                max_bytes: self.store.max_bytes(),
            })),
            action::COMMIT => {
                let req: CommitRequest = parse(body)?;
                let info = self.store.commit(&req.dataset, req.chunks)?;
                tracing::info!(dataset = %info.dataset, rows = info.rows, bytes = info.bytes, "committed");
                Ok(to_bytes(&info))
            }
            action::PROFILE => {
                let req: ProfileRequest = parse(body)?;
                Ok(to_bytes(&self.profile(req).await?))
            }
            action::FINDING => {
                let req: FindingRequest = parse(body)?;
                let report = self.store.get(&req.dataset)?.report()?;
                let finding = analysis::finding_json(&report, &req.id).ok_or_else(|| {
                    Status::not_found(format!("no finding '{}' in the last profile", req.id))
                })?;
                Ok(serde_json::to_vec(&finding).expect("json"))
            }
            action::REPORT => {
                let req: ReportRequest = parse(body)?;
                let report = self.store.get(&req.dataset)?.report()?;
                let json = analysis::report_json(&report, req.max_chars)
                    .map_err(|e| Status::invalid_argument(e.to_string()))?;
                Ok(json.into_bytes())
            }
            action::LIST => Ok(to_bytes(&self.store.list())),
            action::DROP => {
                let req: DatasetRef = parse(body)?;
                let dropped = self.store.drop_dataset(&req.dataset);
                Ok(serde_json::to_vec(&serde_json::json!({ "dropped": dropped })).expect("json"))
            }
            other => Err(Status::invalid_argument(format!(
                "unknown action '{other}'; ListActions lists the supported ones"
            ))),
        }
    }

    /// Sample (or not), convert to Polars, run onceover.
    async fn profile(&self, req: ProfileRequest) -> Result<ProfileSummary, Status> {
        let dataset = self.store.get(&req.dataset)?;
        let committed = dataset.committed()?;
        let cap = req.source_row_cap.unwrap_or(DEFAULT_SOURCE_ROW_CAP as u64);
        if cap == 0 {
            return Err(Status::invalid_argument("source_row_cap must be positive"));
        }
        let cut = if req.exact || committed.rows <= cap {
            FrameCut::Full
        } else {
            FrameCut::Sampled { cap, seed: req.sample_seed }
        };

        let _turn = self.profile_slot.acquire().await.expect("semaphore never closes");

        // 1. A Polars frame for this cut: reuse the cached one or build it.
        let convert_started = Instant::now();
        let frame = match dataset.cached_frame(&cut) {
            Some(frame) => frame,
            None => {
                let (schema, batches, cut2) = (committed.schema.clone(), committed.batches.clone(), cut.clone());
                let frame = tokio::task::spawn_blocking(move || build_frame(&schema, &batches, &cut2, committed.rows))
                    .await
                    .map_err(|e| Status::internal(e.to_string()))?
                    .map_err(|e| Status::internal(format!("{e:#}")))?;
                let frame = Arc::new(frame);
                dataset.set_frame(cut.clone(), frame.clone());
                frame
            }
        };
        let convert_ms = convert_started.elapsed().as_millis() as u64;

        // 2. The report's `source` block states the basis of every finding.
        let source = onceover_report::SourceInfo {
            kind: "ipc".into(),
            rows: committed.rows as usize,
            rows_profiled: frame.height(),
            basis: match cut {
                FrameCut::Full => "full".into(),
                FrameCut::Sampled { .. } => "sampled".into(),
            },
            sample: match cut {
                FrameCut::Full => None,
                FrameCut::Sampled { cap, seed } => Some(onceover_report::SourceSample {
                    method: "stratified".into(),
                    seed,
                    cap: cap as usize,
                }),
            },
        };
        let config = analysis::config_for(&req, Some(source.clone()))
            .map_err(|e| Status::invalid_argument(e.to_string()))?;

        // 3. onceover, on a blocking thread.
        let profile_started = Instant::now();
        let frame_for_profile = frame.clone();
        let report = tokio::task::spawn_blocking(move || analysis::profile(&frame_for_profile, &config))
            .await
            .map_err(|e| Status::internal(format!("the profile panicked: {e}")))?;
        let profile_ms = profile_started.elapsed().as_millis() as u64;

        let brief = analysis::brief(&report, req.brief_chars.unwrap_or(analysis::DEFAULT_BRIEF_CHARS));
        let findings = report.findings.len() as u64;
        dataset.set_report(Arc::new(report));
        tracing::info!(dataset = %req.dataset, rows = source.rows_profiled, findings, convert_ms, profile_ms, "profiled");

        Ok(ProfileSummary {
            dataset: req.dataset,
            rows: committed.rows,
            rows_profiled: source.rows_profiled as u64,
            basis: source.basis,
            columns: frame.width() as u64,
            findings,
            convert_ms,
            profile_ms,
            brief,
        })
    }
}

fn build_frame(
    schema: &SchemaRef,
    batches: &[RecordBatch],
    cut: &FrameCut,
    rows: u64,
) -> anyhow::Result<polars::prelude::DataFrame> {
    match cut {
        FrameCut::Full => bridge::batches_to_frame(schema, batches),
        FrameCut::Sampled { cap, seed } => {
            let indices = sampling::stratified_indices(rows, *cap, *seed);
            let sample = sampling::take_rows(schema, batches, &indices)?;
            bridge::batches_to_frame(schema, std::slice::from_ref(&sample))
        }
    }
}

fn parse<'a, T: serde::Deserialize<'a>>(body: &'a [u8]) -> Result<T, Status> {
    from_bytes(body).map_err(|e| Status::invalid_argument(format!("malformed request body: {e}")))
}

/// Encode record batches as a Flight data stream (schema message first,
/// then one message per batch).
fn flight_stream(schema: SchemaRef, batches: Vec<RecordBatch>) -> BoxStream<'static, Result<FlightData, Status>> {
    FlightDataEncoderBuilder::new()
        .with_schema(schema)
        .build(stream::iter(batches.into_iter().map(Ok)))
        .map_err(Status::from)
        .boxed()
}

#[tonic::async_trait]
impl FlightService for AnalysisService {
    type HandshakeStream = BoxStream<'static, Result<HandshakeResponse, Status>>;
    type ListFlightsStream = BoxStream<'static, Result<FlightInfo, Status>>;
    type DoGetStream = BoxStream<'static, Result<FlightData, Status>>;
    type DoPutStream = BoxStream<'static, Result<PutResult, Status>>;
    type DoActionStream = BoxStream<'static, Result<arrow_flight::Result, Status>>;
    type ListActionsStream = BoxStream<'static, Result<ActionType, Status>>;
    type DoExchangeStream = BoxStream<'static, Result<FlightData, Status>>;

    /// Receive one chunk.
    ///
    /// The first `FlightData` message carries the descriptor (our
    /// [`PutChunk`]) and the Arrow schema. Every message after it is one
    /// record batch. Decoding an IPC message mostly means pointing Arrow
    /// buffers at the bytes gRPC already received: the column values are not
    /// parsed one by one, as CSV or JSON would require.
    async fn do_put(
        &self,
        request: Request<Streaming<FlightData>>,
    ) -> Result<Response<Self::DoPutStream>, Status> {
        let mut incoming = request.into_inner();
        let first = incoming
            .message()
            .await?
            .ok_or_else(|| Status::invalid_argument("DoPut stream was empty"))?;
        let descriptor = first
            .flight_descriptor
            .clone()
            .ok_or_else(|| Status::invalid_argument("the first DoPut message needs a descriptor"))?;
        let chunk: PutChunk = parse(&descriptor.cmd)?;
        proto::validate_dataset_name(&chunk.dataset).map_err(Status::invalid_argument)?;

        // Put the first message back in front of the rest and decode the
        // whole sequence into record batches.
        let messages = stream::once(async { Ok(first) }).chain(incoming.map_err(FlightError::from));
        let mut decoder = FlightRecordBatchStream::new_from_flight_data(messages);
        let mut batches = Vec::new();
        while let Some(batch) = decoder.try_next().await.map_err(Status::from)? {
            batches.push(batch);
        }
        let schema = match (decoder.schema(), batches.first()) {
            (Some(s), _) => s.clone(),
            (None, Some(b)) => b.schema(),
            (None, None) => return Err(Status::invalid_argument("DoPut carried no schema")),
        };

        let (rows, bytes) = self.store.put_chunk(&chunk.dataset, chunk.seq, schema, batches)?;
        tracing::debug!(dataset = %chunk.dataset, seq = chunk.seq, rows, bytes, "chunk received");
        let receipt = ChunkReceipt { dataset: chunk.dataset, seq: chunk.seq, rows, bytes };
        let result = PutResult { app_metadata: to_bytes(&receipt).into() };
        Ok(Response::new(stream::once(async { Ok(result) }).boxed()))
    }

    async fn do_action(
        &self,
        request: Request<Action>,
    ) -> Result<Response<Self::DoActionStream>, Status> {
        let body = self.run_action(request.into_inner()).await?;
        let result = arrow_flight::Result { body: body.into() };
        Ok(Response::new(stream::once(async { Ok(result) }).boxed()))
    }

    /// Send rows back. Results travel in the same Arrow format as uploads.
    async fn do_get(
        &self,
        request: Request<Ticket>,
    ) -> Result<Response<Self::DoGetStream>, Status> {
        let ticket: GetTicket = parse(&request.into_inner().ticket)?;
        match ticket {
            GetTicket::Head { dataset, n } => {
                let committed = self.store.get(&dataset)?.committed()?;
                // Slicing a batch is O(1): it adjusts offsets, it copies nothing.
                let mut left = n as usize;
                let mut out = Vec::new();
                for batch in committed.batches.iter() {
                    if left == 0 {
                        break;
                    }
                    let take = left.min(batch.num_rows());
                    out.push(batch.slice(0, take));
                    left -= take;
                }
                Ok(Response::new(flight_stream(committed.schema, out)))
            }
            GetTicket::Findings { dataset } => {
                let report = self.store.get(&dataset)?.report()?;
                let batch = analysis::findings_batch(&report).map_err(|e| Status::internal(e.to_string()))?;
                Ok(Response::new(flight_stream(batch.schema(), vec![batch])))
            }
        }
    }

    async fn list_actions(
        &self,
        _request: Request<Empty>,
    ) -> Result<Response<Self::ListActionsStream>, Status> {
        let describe = |name: &str, description: &str| ActionType {
            r#type: name.into(),
            description: description.into(),
        };
        let actions = vec![
            describe(action::HEALTH, "Server status and memory use"),
            describe(action::COMMIT, "Assemble uploaded chunks: {dataset, chunks}"),
            describe(action::PROFILE, "Run onceover: {dataset, budget?, target?, exact?, ...}"),
            describe(action::FINDING, "One finding of the last profile: {dataset, id}"),
            describe(action::REPORT, "The last profile as JSON: {dataset, max_chars?}"),
            describe(action::LIST, "Datasets held by the server"),
            describe(action::DROP, "Free a dataset: {dataset}"),
        ];
        Ok(Response::new(stream::iter(actions.into_iter().map(Ok)).boxed()))
    }

    async fn handshake(
        &self,
        _request: Request<Streaming<HandshakeRequest>>,
    ) -> Result<Response<Self::HandshakeStream>, Status> {
        Err(Status::unimplemented("authentication uses a bearer token header, not Handshake"))
    }

    async fn list_flights(&self, _request: Request<Criteria>) -> Result<Response<Self::ListFlightsStream>, Status> {
        Err(Status::unimplemented("use the 'list' action"))
    }

    async fn get_flight_info(&self, _request: Request<FlightDescriptor>) -> Result<Response<FlightInfo>, Status> {
        Err(Status::unimplemented("use the 'list' action"))
    }

    async fn poll_flight_info(&self, _request: Request<FlightDescriptor>) -> Result<Response<PollInfo>, Status> {
        Err(Status::unimplemented("not used by this service"))
    }

    async fn get_schema(&self, _request: Request<FlightDescriptor>) -> Result<Response<SchemaResult>, Status> {
        Err(Status::unimplemented("use the 'list' action"))
    }

    async fn do_exchange(
        &self,
        _request: Request<Streaming<FlightData>>,
    ) -> Result<Response<Self::DoExchangeStream>, Status> {
        Err(Status::unimplemented("not used by this service"))
    }
}

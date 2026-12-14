//! The small JSON messages that travel next to the data.
//!
//! Arrow Flight moves two kinds of traffic:
//!
//! * **Data**: Arrow record batches, sent as raw column buffers. This is
//!   the bulk of the bytes and is never turned into JSON.
//! * **Control**: who the data belongs to and what to do with it. Flight
//!   leaves the format of these messages to the application, as opaque
//!   bytes in a few places of the protocol. This crate defines them as
//!   JSON, which keeps them readable when you debug the protocol.
//!
//! Where each message goes in the Flight protocol:
//!
//! | Flight call | Field carrying our JSON | Message type |
//! |-------------|-------------------------|--------------|
//! | `DoPut`     | `FlightDescriptor.cmd`  | [`PutChunk`] |
//! | `DoPut`     | `PutResult.app_metadata`| [`ChunkReceipt`] |
//! | `DoAction`  | `Action.type` + `Action.body` | [`action`] names + request types below |
//! | `DoGet`     | `Ticket.ticket`         | [`GetTicket`] |
//!
//! Keeping these types in their own crate means the client and the server
//! cannot disagree about a field name: both compile against this file.

use serde::{Deserialize, Serialize};

/// Default TCP port for the analysis service.
pub const DEFAULT_PORT: u16 = 50051;

/// Largest gRPC message either side accepts. Flight sends one record batch
/// per message, so this caps the size of a single batch on the wire. 256 MiB
/// leaves plenty of room for wide batches; the client keeps batches much
/// smaller than this anyway.
pub const MAX_MESSAGE_BYTES: usize = 256 * 1024 * 1024;

/// Header used for the shared-secret token (`authorization: Bearer <token>`).
pub const AUTH_HEADER: &str = "authorization";

/// Names of the `DoAction` calls the server understands.
pub mod action {
    /// Liveness check. Body: empty. Returns [`super::Health`].
    pub const HEALTH: &str = "health";
    /// Assemble the uploaded chunks into one table. Body: [`super::CommitRequest`].
    /// Returns [`super::DatasetInfo`].
    pub const COMMIT: &str = "commit";
    /// Run onceover on a committed dataset. Body: [`super::ProfileRequest`].
    /// Returns [`super::ProfileSummary`].
    pub const PROFILE: &str = "profile";
    /// Fetch one finding of the last profile. Body: [`super::FindingRequest`].
    /// Returns the finding as JSON.
    pub const FINDING: &str = "finding";
    /// Fetch the last profile as JSON, cut to a size budget.
    /// Body: [`super::ReportRequest`].
    pub const REPORT: &str = "report";
    /// List datasets held by the server. Body: empty. Returns `Vec<DatasetInfo>`.
    pub const LIST: &str = "list";
    /// Free a dataset. Body: [`super::DatasetRef`]. Returns `{"dropped": bool}`.
    pub const DROP: &str = "drop";
}

/// Sent with every `DoPut` call: which dataset this chunk belongs to and
/// where it sits.
///
/// A large file is cut into chunks of consecutive rows. The client sends
/// several chunks at once, each on its own `DoPut` stream, so chunks can
/// arrive in any order. `seq` lets the server put them back in file order,
/// which matters for any analysis that reads rows as a sequence (time
/// series, change points, appended backfills).
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct PutChunk {
    pub dataset: String,
    /// Position of this chunk in the file, starting at 0.
    pub seq: u64,
}

/// The server's answer to one `DoPut` chunk.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct ChunkReceipt {
    pub dataset: String,
    pub seq: u64,
    pub rows: u64,
    /// Bytes held in memory for this chunk (Arrow buffer sizes).
    pub bytes: u64,
}

/// Body of the `commit` action.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct CommitRequest {
    pub dataset: String,
    /// How many chunks the client sent. The server refuses to commit while
    /// any of `0..chunks` is missing, so a lost stream cannot silently drop
    /// rows.
    pub chunks: u64,
}

/// Names a dataset in a request.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct DatasetRef {
    pub dataset: String,
}

/// What the server knows about a dataset.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct DatasetInfo {
    pub dataset: String,
    pub rows: u64,
    pub columns: Vec<ColumnInfo>,
    /// Arrow buffer bytes held for the dataset.
    pub bytes: u64,
    pub committed: bool,
    /// True when a profile has been run and its report is cached.
    pub profiled: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct ColumnInfo {
    pub name: String,
    /// Arrow data type, as Arrow prints it (`Int64`, `Utf8`, ...).
    pub data_type: String,
}

/// Body of the `profile` action. Every field but `dataset` is optional and
/// maps to the matching onceover setting.
#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct ProfileRequest {
    pub dataset: String,
    /// `quick`, `standard` (default) or `deep`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub budget: Option<String>,
    /// Column to treat as the outcome of interest.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub target: Option<String>,
    /// Wall-clock limit for the profile. onceover stops cooperatively and
    /// marks the work it skipped as capped.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub deadline_seconds: Option<f64>,
    /// Explicit detector IDs; the default set runs when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub detectors: Vec<String>,
    /// Size of the text brief returned, in characters (default 4000).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub brief_chars: Option<usize>,
    /// Profile every row. By default the server profiles a deterministic
    /// stratified sample of `source_row_cap` rows when the dataset is
    /// larger, exactly as onceover does for large files.
    #[serde(default)]
    pub exact: bool,
    /// Rows to profile when sampling (default 200,000, onceover's default).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub source_row_cap: Option<u64>,
    /// Seed of the stratified sample (default 0).
    #[serde(default)]
    pub sample_seed: u64,
}

/// Result of the `profile` action: the compact brief an agent reads, plus
/// enough numbers to tell how big the job was.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct ProfileSummary {
    pub dataset: String,
    /// Rows held by the server.
    pub rows: u64,
    /// Rows onceover profiled: `rows`, or the sample size.
    pub rows_profiled: u64,
    /// `full` or `sampled`.
    pub basis: String,
    pub columns: u64,
    pub findings: u64,
    /// Time spent sampling and converting Arrow batches to a Polars frame.
    /// Zero when a previous profile already built the same frame.
    pub convert_ms: u64,
    /// Time spent inside onceover.
    pub profile_ms: u64,
    /// onceover's text brief, with `[f1]`-style handles that
    /// [`FindingRequest`] accepts.
    pub brief: String,
}

/// Body of the `finding` action.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct FindingRequest {
    pub dataset: String,
    /// A short handle from the brief (`f1`, `g2`) or a full finding ID.
    pub id: String,
}

/// Body of the `report` action.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct ReportRequest {
    pub dataset: String,
    /// Upper bound on the JSON size in characters. `None` returns the
    /// compact report in full.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub max_chars: Option<usize>,
}

/// Result of the `health` action.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Health {
    pub status: String,
    pub version: String,
    pub datasets: u64,
    pub bytes_held: u64,
    pub max_bytes: u64,
}

/// What a `DoGet` call asks for. Results come back as Arrow record batches,
/// the same format the data went up in.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum GetTicket {
    /// The first `n` rows of the dataset.
    Head { dataset: String, n: u64 },
    /// One row per finding of the last profile: handle, category, claim,
    /// rank, columns. Lets a client filter findings as a table.
    Findings { dataset: String },
}

/// Encode any message as the JSON bytes Flight carries.
pub fn to_bytes<T: Serialize>(value: &T) -> Vec<u8> {
    serde_json::to_vec(value).expect("protocol messages always serialize")
}

/// Decode a message from the JSON bytes Flight carried.
pub fn from_bytes<'a, T: Deserialize<'a>>(bytes: &'a [u8]) -> Result<T, serde_json::Error> {
    serde_json::from_slice(bytes)
}

/// Dataset names become map keys and appear in logs, so keep them simple.
pub fn validate_dataset_name(name: &str) -> Result<(), String> {
    let ok = !name.is_empty()
        && name.len() <= 128
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'-' | b'.'));
    if ok {
        Ok(())
    } else {
        Err(format!(
            "dataset name '{name}' must be 1-128 characters of letters, digits, '_', '-' or '.'"
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ticket_json_is_tagged() {
        let t = GetTicket::Head { dataset: "sales".into(), n: 10 };
        let json = String::from_utf8(to_bytes(&t)).unwrap();
        assert_eq!(json, r#"{"kind":"head","dataset":"sales","n":10}"#);
        assert_eq!(from_bytes::<GetTicket>(json.as_bytes()).unwrap(), t);
    }

    #[test]
    fn dataset_names() {
        assert!(validate_dataset_name("sales_2026.v2").is_ok());
        assert!(validate_dataset_name("").is_err());
        assert!(validate_dataset_name("../etc").is_err());
        assert!(validate_dataset_name("a b").is_err());
    }
}

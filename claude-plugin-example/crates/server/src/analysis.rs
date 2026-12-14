//! The analysis itself: onceover on a Polars frame.
//!
//! onceover is a Rust library, so the server calls it as a function. There
//! is no Python interpreter or subprocess involved. This file turns a
//! [`ProfileRequest`] into onceover's `ProfileConfig`, runs the profile, and
//! shapes the report into the two forms a client asks for: a text brief for
//! a language model, and an Arrow table of findings.

use std::collections::BTreeSet;
use std::sync::Arc;
use std::time::Duration;

use anyhow::{anyhow, Result};
use arrow::array::{Float64Array, RecordBatch, StringArray};
use arrow::datatypes::{DataType, Field, Schema};
use onceover::{Budget, ProfileConfig, ProfileReport};
use onceover_remote_protocol::ProfileRequest;
use polars::prelude::DataFrame;

pub const DEFAULT_BRIEF_CHARS: usize = 4_000;

/// Build onceover's configuration from the request.
pub fn config_for(req: &ProfileRequest, source: Option<onceover_report::SourceInfo>) -> Result<ProfileConfig> {
    let mut config = ProfileConfig::default();
    if let Some(budget) = &req.budget {
        config.budget = Budget::parse(budget).map_err(|e| anyhow!(e))?;
    }
    config.target = req.target.clone();
    if let Some(secs) = req.deadline_seconds {
        if !(secs.is_finite() && secs > 0.0) {
            return Err(anyhow!("deadline_seconds must be a positive number"));
        }
        config.deadline = Some(Duration::from_secs_f64(secs));
    }
    if !req.detectors.is_empty() {
        config.detectors = Some(req.detectors.iter().cloned().collect::<BTreeSet<_>>());
    }
    config.source = source;
    Ok(config)
}

/// Run the profile. This is CPU-bound and can take seconds to minutes, so
/// the caller runs it on a blocking thread, away from the network tasks.
pub fn profile(frame: &DataFrame, config: &ProfileConfig) -> ProfileReport {
    onceover::profile(frame, config)
}

/// onceover's compact brief: a schema strip and the top findings, each
/// tagged with a short handle (`[f1]`) that [`finding_json`] resolves.
pub fn brief(report: &ProfileReport, chars: usize) -> String {
    let on_request = onceover::on_request_detector_ids();
    let ids: Vec<&str> = on_request.iter().map(String::as_str).collect();
    report.to_brief(chars, &ids)
}

/// One finding, looked up by handle or full ID, as JSON.
pub fn finding_json(report: &ProfileReport, id: &str) -> Option<serde_json::Value> {
    report
        .finding(id)
        .map(|f| serde_json::to_value(f).expect("findings serialize"))
}

/// The report as compact JSON, optionally cut to `max_chars`.
pub fn report_json(report: &ProfileReport, max_chars: Option<usize>) -> Result<String> {
    match max_chars {
        Some(n) => report.to_json_budgeted(n, true).map_err(|e| anyhow!(e)),
        None => Ok(report.to_json_compact()),
    }
}

/// The findings as an Arrow table, one row per finding.
pub fn findings_batch(report: &ProfileReport) -> Result<RecordBatch> {
    let value = serde_json::to_value(report)?;
    let findings = value["findings"].as_array().cloned().unwrap_or_default();
    let text = |f: &serde_json::Value, key: &str| f[key].as_str().map(str::to_string);
    let handles: Vec<String> = (1..=findings.len()).map(|i| format!("f{i}")).collect();
    let schema = Arc::new(Schema::new(vec![
        Field::new("handle", DataType::Utf8, false),
        Field::new("id", DataType::Utf8, true),
        Field::new("category", DataType::Utf8, true),
        Field::new("type", DataType::Utf8, true),
        Field::new("claim", DataType::Utf8, true),
        Field::new("columns", DataType::Utf8, true),
        Field::new("interestingness", DataType::Float64, true),
    ]));
    let columns = findings.iter().map(|f| {
        f["subject"]["columns"].as_array().map(|cols| {
            cols.iter()
                .filter_map(|c| c.as_str())
                .collect::<Vec<_>>()
                .join(", ")
        })
    });
    Ok(RecordBatch::try_new(
        schema,
        vec![
            Arc::new(StringArray::from(handles)),
            Arc::new(StringArray::from_iter(findings.iter().map(|f| text(f, "id")))),
            Arc::new(StringArray::from_iter(findings.iter().map(|f| text(f, "category")))),
            Arc::new(StringArray::from_iter(findings.iter().map(|f| text(f, "type")))),
            Arc::new(StringArray::from_iter(findings.iter().map(|f| text(f, "claim")))),
            Arc::new(StringArray::from_iter(columns)),
            Arc::new(Float64Array::from_iter(
                findings.iter().map(|f| f["interestingness"].as_f64()),
            )),
        ],
    )?)
}

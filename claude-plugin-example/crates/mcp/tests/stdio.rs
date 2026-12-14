//! Run the MCP server as the desktop app does: as a child process speaking
//! JSON-RPC over stdin and stdout.

use std::sync::Arc;

use arrow::array::{Float64Array, Int64Array};
use arrow::datatypes::{DataType, Field, Schema};
use arrow::record_batch::RecordBatch;
use rmcp::model::{CallToolRequestParams, CallToolResult};
use rmcp::service::RunningService;
use rmcp::transport::{ConfigureCommandExt, TokioChildProcess};
use rmcp::{RoleClient, ServiceExt};
use tokio::net::TcpListener;

async fn start_server() -> String {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap());
    let options = onceover_remote_server::ServerOptions { token: Some("t0ken".into()), tls: None, max_bytes: 1 << 30 };
    tokio::spawn(onceover_remote_server::serve(listener, options, std::future::pending()));
    url
}

fn write_parquet(path: &std::path::Path, rows: i64) {
    let x: Vec<i64> = (0..rows).collect();
    let y: Vec<f64> = x.iter().map(|v| (*v as f64) * 2.5 + 1.0).collect();
    let schema = Arc::new(Schema::new(vec![
        Field::new("x", DataType::Int64, false),
        Field::new("y", DataType::Float64, false),
    ]));
    let batch = RecordBatch::try_new(schema.clone(), vec![Arc::new(Int64Array::from(x)), Arc::new(Float64Array::from(y))]).unwrap();
    let mut w = parquet::arrow::ArrowWriter::try_new(std::fs::File::create(path).unwrap(), schema, None).unwrap();
    w.write(&batch).unwrap();
    w.close().unwrap();
}

async fn spawn_mcp(home: &std::path::Path, url: &str) -> RunningService<RoleClient, ()> {
    let transport = TokioChildProcess::new(
        tokio::process::Command::new(env!("CARGO_BIN_EXE_onceover-remote-mcp")).configure(|cmd| {
            cmd.env("HOME", home)
                .env("ONCEOVER_REMOTE_CONFIG", home.join("config.json"))
                .env("ONCEOVER_REMOTE_URL", url)
                .env("ONCEOVER_REMOTE_TOKEN", "t0ken")
                .env_remove("ONCEOVER_REMOTE_DATA_ROOTS");
        }),
    )
    .unwrap();
    ().serve(transport).await.unwrap()
}

async fn call(client: &RunningService<RoleClient, ()>, name: &'static str, args: serde_json::Value) -> CallToolResult {
    let params = CallToolRequestParams::new(name).with_arguments(args.as_object().unwrap().clone());
    client.call_tool(params).await.unwrap()
}

fn text(result: &CallToolResult) -> String {
    result
        .content
        .iter()
        .filter_map(|c| c.as_text().map(|t| t.text.clone()))
        .collect::<Vec<_>>()
        .join("\n")
}

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn cowork_flow_over_stdio() {
    let url = start_server().await;
    let home = tempfile::tempdir().unwrap();
    std::fs::create_dir_all(home.path().join("Downloads")).unwrap();
    write_parquet(&home.path().join("Downloads/sales.parquet"), 20_000);
    let client = spawn_mcp(home.path(), &url).await;

    let info = client.peer_info().unwrap();
    assert_eq!(info.server_info.as_ref().unwrap().name, "onceover-remote");
    assert!(info.instructions.as_deref().unwrap_or("").contains("never enter this conversation"));

    let tools = client.list_all_tools().await.unwrap();
    let names: Vec<&str> = tools.iter().map(|t| t.name.as_ref()).collect();
    for expected in ["analyze_file", "get_finding", "service_status", "configure_service", "preview_rows"] {
        assert!(names.contains(&expected), "missing {expected} in {names:?}");
    }
    let analyze = tools.iter().find(|t| t.name == "analyze_file").unwrap();
    let schema = serde_json::to_string(&analyze.input_schema).unwrap();
    assert!(schema.contains("\"path\"") && schema.contains("\"budget\""), "{schema}");

    // The path the LLM sees in Cowork's virtual machine.
    let result = call(
        &client,
        "analyze_file",
        serde_json::json!({ "path": "/sessions/calm-heron/mnt/Downloads/sales.parquet", "budget": "quick" }),
    )
    .await;
    let out = text(&result);
    assert_ne!(result.is_error, Some(true), "{out}");
    assert!(out.contains("Uploaded 'sales': 20000 rows x 2 columns"), "{out}");
    assert!(out.contains("[f1]"), "{out}");

    let finding = call(&client, "get_finding", serde_json::json!({ "dataset": "sales", "id": "f1" })).await;
    assert!(text(&finding).contains("\"claim\""), "{}", text(&finding));

    let preview = call(&client, "preview_rows", serde_json::json!({ "dataset": "sales", "rows": 3 })).await;
    assert!(text(&preview).contains("| x "), "{}", text(&preview));

    let status = call(&client, "service_status", serde_json::json!({})).await;
    assert!(text(&status).contains("Status: answering"), "{}", text(&status));

    // Errors come back as tool errors the LLM can read, not crashes.
    let missing = call(&client, "analyze_file", serde_json::json!({ "path": "/sessions/x/mnt/Elsewhere/a.csv" })).await;
    assert_eq!(missing.is_error, Some(true));
    assert!(text(&missing).contains("configure_service"), "{}", text(&missing));

    let bad = call(&client, "configure_service", serde_json::json!({ "url": "analysis-box:50051" })).await;
    assert_eq!(bad.is_error, Some(true));

    let roots = call(
        &client,
        "configure_service",
        serde_json::json!({ "data_roots": [home.path().join("Downloads").to_str().unwrap()] }),
    )
    .await;
    assert_ne!(roots.is_error, Some(true), "{}", text(&roots));
    let saved = std::fs::read_to_string(home.path().join("config.json")).unwrap();
    assert!(saved.contains("Downloads") && !saved.contains("t0ken"), "environment values stay out of the file: {saved}");

    client.cancel().await.unwrap();
}

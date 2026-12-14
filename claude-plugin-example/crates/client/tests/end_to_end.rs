//! A real server on a local port, a real client, real files.

use std::sync::Arc;

use arrow::array::{Array, Float64Array, Int64Array, StringArray};
use arrow::datatypes::{DataType, Field, Schema};
use arrow::record_batch::RecordBatch;
use onceover_remote_client::{Client, ClientOptions, Compression, UploadOptions};
use onceover_remote_protocol::ProfileRequest;
use onceover_remote_server::{serve, ServerOptions};
use parquet::arrow::ArrowWriter;
use parquet::file::properties::WriterProperties;
use tokio::net::TcpListener;

const TOKEN: &str = "test-token";

async fn start_server() -> String {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap());
    let options = ServerOptions { token: Some(TOKEN.into()), tls: None, max_bytes: 2 << 30 };
    tokio::spawn(serve(listener, options, std::future::pending()));
    url
}

/// A table with structure for onceover to find: `amount` is exactly
/// `quantity * price`, and `discount` is missing in a third of the rows.
fn table(rows: usize) -> RecordBatch {
    let quantity: Vec<i64> = (0..rows).map(|i| (i * 7919 % 13) as i64 + 1).collect();
    let price: Vec<f64> = (0..rows).map(|i| ((i * 104729) % 1000) as f64 / 10.0 + 1.0).collect();
    let amount: Vec<f64> = quantity.iter().zip(&price).map(|(q, p)| *q as f64 * p).collect();
    let region: Vec<&str> = (0..rows).map(|i| ["north", "south", "east", "west"][i % 4]).collect();
    let discount: Vec<Option<f64>> = (0..rows).map(|i| (i % 3 != 0).then_some((i % 20) as f64 / 100.0)).collect();
    let schema = Arc::new(Schema::new(vec![
        Field::new("quantity", DataType::Int64, false),
        Field::new("price", DataType::Float64, false),
        Field::new("amount", DataType::Float64, false),
        Field::new("region", DataType::Utf8, false),
        Field::new("discount", DataType::Float64, true),
    ]));
    RecordBatch::try_new(
        schema,
        vec![
            Arc::new(Int64Array::from(quantity)),
            Arc::new(Float64Array::from(price)),
            Arc::new(Float64Array::from(amount)),
            Arc::new(StringArray::from(region)),
            Arc::new(Float64Array::from(discount)),
        ],
    )
    .unwrap()
}

fn write_parquet(path: &std::path::Path, batch: &RecordBatch, row_group_rows: usize) {
    let props = WriterProperties::builder().set_max_row_group_row_count(Some(row_group_rows)).build();
    let mut writer = ArrowWriter::try_new(std::fs::File::create(path).unwrap(), batch.schema(), Some(props)).unwrap();
    writer.write(batch).unwrap();
    writer.close().unwrap();
}

fn write_csv(path: &std::path::Path, batch: &RecordBatch) {
    let mut writer = arrow::csv::Writer::new(std::fs::File::create(path).unwrap());
    writer.write(batch).unwrap();
}

async fn connect(url: &str) -> Client {
    Client::connect(ClientOptions::new(url).with_token(Some(TOKEN.into()))).await.unwrap()
}

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn parquet_upload_profile_and_lookups() {
    let url = start_server().await;
    let client = connect(&url).await;
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("sales.parquet");
    let rows = 50_000;
    write_parquet(&path, &table(rows), 7_000); // 8 row groups -> 8 chunks

    let options = UploadOptions { streams: 3, compression: Compression::Lz4, replace: true };
    let stats = client.upload_file(&path, "sales", options).await.unwrap();
    assert_eq!(stats.rows, rows as u64);
    assert_eq!(stats.chunks, 8);
    assert_eq!(stats.columns, 5);

    // Chunks travelled out of order on three connections; the server put
    // them back. The first rows must be the first rows of the file.
    let head = client.head("sales", 5).await.unwrap();
    let q = head[0].column(0).as_any().downcast_ref::<Int64Array>().unwrap();
    let expected = table(5);
    let e = expected.column(0).as_any().downcast_ref::<Int64Array>().unwrap();
    assert_eq!(q.values(), e.values());

    let summary = client
        .profile(&ProfileRequest { dataset: "sales".into(), budget: Some("quick".into()), ..Default::default() })
        .await
        .unwrap();
    assert_eq!(summary.rows, rows as u64);
    assert_eq!(summary.basis, "full", "50,000 rows is under the sampling cap");
    assert!(summary.findings > 0);
    assert!(summary.brief.contains("[f1]"), "brief: {}", summary.brief);

    // The findings table and the finding lookup agree on handles.
    let table = client.findings_table("sales").await.unwrap();
    let ids = table[0].column(1).as_any().downcast_ref::<StringArray>().unwrap();
    let f1 = client.finding("sales", "f1").await.unwrap();
    assert_eq!(f1["id"].as_str(), Some(ids.value(0)));

    let listed = client.list().await.unwrap();
    assert!(listed.iter().any(|d| d.dataset == "sales" && d.profiled));
    assert!(client.drop_dataset("sales").await.unwrap());
    assert!(client.list().await.unwrap().is_empty());
}

#[tokio::test(flavor = "multi_thread", worker_threads = 4)]
async fn csv_and_sampling() {
    let url = start_server().await;
    let client = connect(&url).await;
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("big.csv");
    let rows = 2_500_000; // more than one CSV chunk and over the sampling cap
    write_csv(&path, &table(rows));

    let stats = client.upload_file(&path, "big", UploadOptions::default()).await.unwrap();
    assert_eq!(stats.rows, rows as u64);
    assert_eq!(stats.chunks, 3);

    let sampled = client
        .profile(&ProfileRequest { dataset: "big".into(), budget: Some("quick".into()), ..Default::default() })
        .await
        .unwrap();
    assert_eq!(sampled.basis, "sampled");
    assert_eq!(sampled.rows_profiled, 200_000);

    // Same request again: the sampled frame is cached, so no conversion.
    let again = client
        .profile(&ProfileRequest { dataset: "big".into(), budget: Some("quick".into()), ..Default::default() })
        .await
        .unwrap();
    assert_eq!(again.convert_ms, 0);
    assert_eq!(again.brief, sampled.brief, "the sample is deterministic");
}

#[tokio::test]
async fn in_memory_batches_and_empty_tables() {
    let url = start_server().await;
    let client = connect(&url).await;
    let batch = table(10_000);
    let schema = batch.schema();
    let stats = client
        .upload_batches(schema.clone(), vec![batch.slice(0, 4000), batch.slice(4000, 6000)], "mem", UploadOptions::default())
        .await
        .unwrap();
    assert_eq!(stats.rows, 10_000);

    let empty = client.upload_batches(schema, vec![], "empty", UploadOptions::default()).await.unwrap();
    assert_eq!(empty.rows, 0);
    assert_eq!(empty.columns, 5);
    let head = client.head("empty", 3).await.unwrap();
    assert_eq!(head.iter().map(|b| b.num_rows()).sum::<usize>(), 0);
}

#[tokio::test]
async fn wrong_token_is_refused() {
    let url = start_server().await;
    let err = Client::connect(ClientOptions::new(&url).with_token(Some("wrong".into())))
        .await
        .err()
        .expect("connect must fail");
    assert!(err.to_string().contains("refused the token"), "{err}");
    let err = Client::connect(ClientOptions::new(&url)).await.err().expect("no token must fail");
    assert!(err.to_string().contains("refused the token"), "{err}");
}

#[tokio::test]
async fn unreachable_service_says_so() {
    let err = Client::connect(ClientOptions::new("http://127.0.0.1:1")).await.err().unwrap();
    assert!(err.to_string().contains("could not reach"), "{err}");
}

#[test]
fn nulls_survive() {
    // Guard for the fixture itself: a third of discount is missing.
    let t = table(30);
    assert_eq!(t.column(4).null_count(), 10);
}

//! `onceover-remote`: the client from a terminal.
//!
//! ```text
//! onceover-remote --url http://analysis-box:50051 analyze sales.parquet
//! onceover-remote finding sales f3
//! ```

use std::path::PathBuf;

use anyhow::Result;
use clap::{Parser, Subcommand};
use onceover_remote_client::{pretty, Client, ClientOptions, Compression, UploadOptions};
use onceover_remote_protocol::ProfileRequest;

#[derive(Parser)]
#[command(about = "Send tables to an onceover-remote analysis service and read the results")]
struct Cli {
    /// Address of the analysis service.
    #[arg(long, env = "ONCEOVER_REMOTE_URL", default_value = "http://127.0.0.1:50051")]
    url: String,
    /// Shared secret the service expects.
    #[arg(long, env = "ONCEOVER_REMOTE_TOKEN", hide_env_values = true)]
    token: Option<String>,
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Check that the service answers.
    Health,
    /// Upload a file without profiling it.
    Upload(UploadArgs),
    /// Upload a file and profile it.
    Analyze {
        #[command(flatten)]
        upload: UploadArgs,
        #[command(flatten)]
        profile: ProfileArgs,
    },
    /// Profile a dataset that is already on the server.
    Profile {
        dataset: String,
        #[command(flatten)]
        profile: ProfileArgs,
    },
    /// Show one finding of the last profile, by handle (f3) or ID.
    Finding { dataset: String, id: String },
    /// Show the findings of the last profile as a table.
    Findings { dataset: String },
    /// Show the first rows of a dataset.
    Head {
        dataset: String,
        #[arg(short, default_value_t = 10)]
        n: u64,
    },
    /// List the datasets on the server.
    List,
    /// Free a dataset on the server.
    Drop { dataset: String },
}

#[derive(clap::Args)]
struct UploadArgs {
    /// Parquet, CSV, TSV or Arrow IPC file.
    path: PathBuf,
    /// Name on the server (default: the file name without extension).
    #[arg(long)]
    dataset: Option<String>,
    /// Parallel upload streams.
    #[arg(long)]
    streams: Option<usize>,
    /// none, lz4 or zstd.
    #[arg(long, default_value = "none")]
    compression: Compression,
}

#[derive(clap::Args)]
struct ProfileArgs {
    /// quick, standard or deep.
    #[arg(long)]
    budget: Option<String>,
    /// Column to treat as the outcome of interest.
    #[arg(long)]
    target: Option<String>,
    /// Profile every row instead of a 200,000-row stratified sample.
    #[arg(long)]
    exact: bool,
    /// Characters of brief to print.
    #[arg(long)]
    brief_chars: Option<usize>,
}

impl ProfileArgs {
    fn request(self, dataset: String) -> ProfileRequest {
        ProfileRequest {
            dataset,
            budget: self.budget,
            target: self.target,
            exact: self.exact,
            brief_chars: self.brief_chars,
            ..Default::default()
        }
    }
}

#[tokio::main]
async fn main() -> Result<()> {
    let cli = Cli::parse();
    let client = Client::connect(ClientOptions::new(cli.url).with_token(cli.token)).await?;
    match cli.command {
        Command::Health => println!("{}", serde_json::to_string_pretty(&client.health().await?)?),
        Command::Upload(args) => {
            upload(&client, args).await?;
        }
        Command::Analyze { upload: args, profile } => {
            let dataset = upload(&client, args).await?;
            print_profile(&client, profile.request(dataset)).await?;
        }
        Command::Profile { dataset, profile } => print_profile(&client, profile.request(dataset)).await?,
        Command::Finding { dataset, id } => {
            println!("{}", serde_json::to_string_pretty(&client.finding(&dataset, &id).await?)?)
        }
        Command::Findings { dataset } => println!("{}", pretty(&client.findings_table(&dataset).await?)?),
        Command::Head { dataset, n } => println!("{}", pretty(&client.head(&dataset, n).await?)?),
        Command::List => {
            for d in client.list().await? {
                println!(
                    "{:<32} {:>12} rows {:>4} columns {:>10.1} MB {}",
                    d.dataset,
                    d.rows,
                    d.columns.len(),
                    d.bytes as f64 / 1e6,
                    if d.profiled { "profiled" } else { "" }
                );
            }
        }
        Command::Drop { dataset } => println!("dropped: {}", client.drop_dataset(&dataset).await?),
    }
    Ok(())
}

async fn upload(client: &Client, args: UploadArgs) -> Result<String> {
    let dataset = match args.dataset {
        Some(d) => d,
        None => dataset_name(&args.path),
    };
    let mut options = UploadOptions { compression: args.compression, ..Default::default() };
    if let Some(s) = args.streams {
        options.streams = s;
    }
    let stats = client.upload_file(&args.path, &dataset, options).await?;
    eprintln!(
        "uploaded {} rows x {} columns as '{}' in {:.2} s: {} chunks over {} streams, {:.1} MB on the wire ({:.0} MB/s, {:.1} M rows/s)",
        stats.rows,
        stats.columns,
        stats.dataset,
        stats.seconds,
        stats.chunks,
        stats.streams,
        stats.wire_bytes as f64 / 1e6,
        stats.wire_mb_per_second(),
        stats.rows_per_second() / 1e6,
    );
    Ok(dataset)
}

async fn print_profile(client: &Client, request: ProfileRequest) -> Result<()> {
    let s = client.profile(&request).await?;
    eprintln!(
        "profiled {} of {} rows ({}), {} findings; convert {} ms, onceover {} ms",
        s.rows_profiled, s.rows, s.basis, s.findings, s.convert_ms, s.profile_ms
    );
    println!("{}", s.brief);
    Ok(())
}

/// `~/data/Sales 2026.parquet` becomes `Sales_2026`.
fn dataset_name(path: &std::path::Path) -> String {
    let stem = path.file_stem().and_then(|s| s.to_str()).unwrap_or("dataset");
    let name: String = stem
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '_' | '-' | '.') { c } else { '_' })
        .take(128)
        .collect();
    if name.is_empty() { "dataset".into() } else { name }
}

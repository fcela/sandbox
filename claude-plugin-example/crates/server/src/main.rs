//! `onceover-remote-server`: run the analysis service.
//!
//! ```text
//! onceover-remote-server --listen 0.0.0.0:50051 --token "$ONCEOVER_REMOTE_TOKEN"
//! ```

use std::net::SocketAddr;

use clap::Parser;
use onceover_remote_server::{serve, ServerOptions};
use tracing_subscriber::EnvFilter;

#[derive(Parser, Debug)]
#[command(version, about = "Arrow Flight service that profiles uploaded tables with onceover")]
struct Args {
    /// Address and port to listen on.
    #[arg(long, default_value = "0.0.0.0:50051")]
    listen: SocketAddr,
    /// Shared secret clients must present. Leave unset only on a trusted network.
    #[arg(long, env = "ONCEOVER_REMOTE_TOKEN", hide_env_values = true)]
    token: Option<String>,
    /// PEM certificate chain for TLS. Requires --tls-key.
    #[arg(long, requires = "tls_key")]
    tls_cert: Option<std::path::PathBuf>,
    /// PEM private key for TLS. Requires --tls-cert.
    #[arg(long, requires = "tls_cert")]
    tls_key: Option<std::path::PathBuf>,
    /// Memory budget for uploaded data, in GiB.
    #[arg(long, default_value_t = 8.0)]
    max_memory_gb: f64,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info")))
        .with_writer(std::io::stderr)
        .init();
    let args = Args::parse();
    let tls = match (&args.tls_cert, &args.tls_key) {
        (Some(c), Some(k)) => Some((std::fs::read(c)?, std::fs::read(k)?)),
        _ => None,
    };
    if args.token.is_none() {
        tracing::warn!("no --token set: any client that can reach this port can upload and read data");
    }
    let options = ServerOptions {
        token: args.token,
        tls,
        max_bytes: (args.max_memory_gb * 1024.0 * 1024.0 * 1024.0) as u64,
    };
    let listener = tokio::net::TcpListener::bind(args.listen).await?;
    tracing::info!(addr = %listener.local_addr()?, tls = options.tls.is_some(), "listening");
    serve(listener, options, async {
        let _ = tokio::signal::ctrl_c().await;
        tracing::info!("shutting down");
    })
    .await
}

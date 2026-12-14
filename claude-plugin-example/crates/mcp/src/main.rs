//! Entry point. The desktop app starts this program and speaks MCP with it
//! over stdin and stdout, so stdout carries protocol messages only: every
//! log line goes to stderr, which the app saves in its MCP logs.

use onceover_remote_mcp::{config, tools::AnalysisTools};
use rmcp::ServiceExt;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .with_writer(std::io::stderr)
        .with_ansi(false)
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env().unwrap_or_else(|_| "warn".into()),
        )
        .init();

    let file = config::config_file(config::home_dir().as_deref());
    let server = AnalysisTools::new(file).serve(rmcp::transport::stdio()).await?;
    server.waiting().await?;
    Ok(())
}

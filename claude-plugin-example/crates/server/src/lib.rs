//! onceover-remote server: receives large tables over Arrow Flight and
//! profiles them with onceover.
//!
//! Reading order, if you want to follow one dataset through the server:
//!
//! 1. [`service`]: the Flight calls, starting with `do_put`.
//! 2. [`store`]: where chunks wait and how they are put back in order.
//! 3. [`sampling`]: the stratified sample taken before profiling.
//! 4. [`bridge`]: the zero-copy handoff from arrow-rs to Polars.
//! 5. [`analysis`]: the onceover call and the shapes of its output.
//! 6. [`serve`] below: networking, HTTP/2 tuning and the token check.

pub mod analysis;
pub mod bridge;
pub mod sampling;
pub mod service;
pub mod store;

use std::future::Future;
use std::sync::Arc;

use arrow_flight::flight_service_server::FlightServiceServer;
use onceover_remote_protocol::MAX_MESSAGE_BYTES;
use tokio::net::TcpListener;
use tokio_stream::wrappers::TcpListenerStream;
use tonic::transport::{Identity, Server, ServerTlsConfig};
use tonic::{Request, Status};

pub use service::AnalysisService;
pub use store::Store;

/// Everything the server needs besides a socket.
#[derive(Clone, Debug)]
pub struct ServerOptions {
    /// Shared secret clients must send as `authorization: Bearer <token>`.
    /// `None` disables the check (only sensible on a trusted network).
    pub token: Option<String>,
    /// PEM certificate chain and private key. With them the server speaks
    /// TLS and clients connect with `https://`.
    pub tls: Option<(Vec<u8>, Vec<u8>)>,
    /// Cap on Arrow bytes held in memory across datasets.
    pub max_bytes: u64,
}

/// HTTP/2 flow-control windows, in bytes.
///
/// HTTP/2 lets a receiver say how much unacknowledged data the sender may
/// have in flight. gRPC's default window is 64 KiB, which on a link with
/// 20 ms of round-trip time caps one stream at about 64 KiB / 20 ms = 3 MB/s
/// no matter how fast the link is. Bulk transfer needs windows close to
/// bandwidth × round-trip time, so both sides raise them, and the adaptive
/// setting lets hyper grow them further when it measures a larger
/// bandwidth-delay product.
pub const STREAM_WINDOW: u32 = 16 * 1024 * 1024;
pub const CONNECTION_WINDOW: u32 = 64 * 1024 * 1024;

/// Largest HTTP/2 frame this side accepts. HTTP/2 cuts every message into
/// frames of at most 16 KiB unless the receiver allows more, so a 4 MiB
/// batch would cross the socket as 256 frames, each with its own header
/// and bookkeeping. Allowing 1 MiB frames cuts that work by a factor of 64.
pub const MAX_FRAME: u32 = 1024 * 1024;

/// Serve on an already bound listener until `shutdown` resolves.
///
/// Tests and the benchmark bind port 0 and pass the listener in, which
/// avoids picking a port that might be taken.
pub async fn serve(
    listener: TcpListener,
    options: ServerOptions,
    shutdown: impl Future<Output = ()> + Send + 'static,
) -> anyhow::Result<()> {
    let store = Arc::new(Store::new(options.max_bytes));
    let flight = FlightServiceServer::new(AnalysisService::new(store))
        .max_decoding_message_size(MAX_MESSAGE_BYTES)
        .max_encoding_message_size(MAX_MESSAGE_BYTES);
    let checked = tonic::service::interceptor::InterceptedService::new(flight, token_check(options.token));

    let mut builder = Server::builder()
        .tcp_nodelay(true)
        .initial_stream_window_size(STREAM_WINDOW)
        .initial_connection_window_size(CONNECTION_WINDOW)
        .http2_adaptive_window(Some(true))
        .max_frame_size(Some(MAX_FRAME));
    if let Some((cert, key)) = options.tls {
        builder = builder.tls_config(ServerTlsConfig::new().identity(Identity::from_pem(cert, key)))?;
    }
    builder
        .add_service(checked)
        .serve_with_incoming_shutdown(TcpListenerStream::new(listener), shutdown)
        .await?;
    Ok(())
}

/// A gRPC interceptor: runs on every call before the service sees it.
fn token_check(token: Option<String>) -> impl FnMut(Request<()>) -> Result<Request<()>, Status> + Clone {
    let expected = token.map(|t| format!("Bearer {t}").into_bytes());
    move |request: Request<()>| {
        let Some(expected) = &expected else { return Ok(request) };
        let given = request
            .metadata()
            .get(onceover_remote_protocol::AUTH_HEADER)
            .map(|v| v.as_bytes())
            .unwrap_or_default();
        if constant_time_eq(given, expected) {
            Ok(request)
        } else {
            Err(Status::unauthenticated("missing or wrong token"))
        }
    }
}

/// Compare without stopping at the first differing byte, so response time
/// does not reveal how much of a guessed token was right.
fn constant_time_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    a.iter().zip(b).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

# onceover-remote plugin

Profiles large tables on a separate analysis machine. In Cowork, ask for an analysis of a Parquet, CSV, TSV or Arrow file; the file goes from your computer to the analysis service, and the conversation gets back a short brief of what the service found. The rows never enter the conversation.

## Setup

1. Run the analysis service on the machine that will do the work (see the repository README):

   ```sh
   onceover-remote-server --listen 0.0.0.0:50051 --token "<a long random secret>"
   ```

2. Install this plugin in Cowork.
3. In a conversation, give the service address and token, for example "the analysis service is at http://analysis-box:50051, token ...". They are saved with the `configure_service` tool. With no settings the plugin looks for a service on your own computer at port 50051.

Settings can also come from environment variables: `ONCEOVER_REMOTE_URL`, `ONCEOVER_REMOTE_TOKEN`, `ONCEOVER_REMOTE_DATA_ROOTS` (folders separated by `:`) and `ONCEOVER_REMOTE_CA_CERT`.

## Platforms

The plugin includes builds for macOS on Apple silicon and Intel, and for Linux on x86-64 and ARM64. Windows is not included.

## Tools

| Tool | What it does |
|---|---|
| `analyze_file` | Upload a file and profile it |
| `upload_dataset` | Upload without profiling |
| `profile_dataset` | Profile again with other settings |
| `get_finding` | Evidence behind one finding |
| `list_findings` | All findings as a table |
| `preview_rows` | First rows of a dataset (at most 50) |
| `list_datasets`, `drop_dataset` | Manage what the service holds |
| `service_status`, `configure_service` | Check and change the connection |

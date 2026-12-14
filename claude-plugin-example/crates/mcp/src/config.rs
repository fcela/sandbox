//! Where the MCP server finds the analysis service.
//!
//! Settings come from three places. Later ones win:
//!
//! 1. Built-in defaults: a service on this computer at port 50051.
//! 2. A JSON file written by the `configure_service` tool, so a setting
//!    made once in a conversation survives the next one. On a Mac it is
//!    `~/Library/Application Support/onceover-remote/config.json`.
//! 3. Environment variables, for people who launch the server themselves:
//!    `ONCEOVER_REMOTE_URL`, `ONCEOVER_REMOTE_TOKEN`,
//!    `ONCEOVER_REMOTE_DATA_ROOTS` (folders separated by `:`) and
//!    `ONCEOVER_REMOTE_CA_CERT` (a PEM file to trust for `https://`).

use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

pub const DEFAULT_URL: &str = "http://127.0.0.1:50051";

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct Config {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub url: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub token: Option<String>,
    /// Host folders that hold data shared with Cowork.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub data_roots: Vec<PathBuf>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ca_cert: Option<PathBuf>,
}

impl Config {
    pub fn url(&self) -> &str {
        self.url.as_deref().unwrap_or(DEFAULT_URL)
    }

    /// Read the file, then apply environment variables on top.
    pub fn load(file: &Path) -> Config {
        let mut config: Config = std::fs::read(file)
            .ok()
            .and_then(|bytes| serde_json::from_slice(&bytes).ok())
            .unwrap_or_default();
        config.apply_env(|k| std::env::var(k).ok());
        config
    }

    fn apply_env(&mut self, var: impl Fn(&str) -> Option<String>) {
        let set = |v: Option<String>| v.filter(|s| !s.trim().is_empty());
        if let Some(url) = set(var("ONCEOVER_REMOTE_URL")) {
            self.url = Some(url);
        }
        if let Some(token) = set(var("ONCEOVER_REMOTE_TOKEN")) {
            self.token = Some(token);
        }
        if let Some(roots) = set(var("ONCEOVER_REMOTE_DATA_ROOTS")) {
            self.data_roots.extend(std::env::split_paths(&roots));
        }
        if let Some(ca) = set(var("ONCEOVER_REMOTE_CA_CERT")) {
            self.ca_cert = Some(PathBuf::from(ca));
        }
    }

    /// Write the file readable by its owner only: it may hold the token.
    pub fn save(&self, file: &Path) -> std::io::Result<()> {
        if let Some(dir) = file.parent() {
            std::fs::create_dir_all(dir)?;
        }
        let json = serde_json::to_vec_pretty(self).expect("config serializes");
        let tmp = file.with_extension("json.tmp");
        {
            use std::io::Write;
            let mut options = std::fs::OpenOptions::new();
            options.write(true).create(true).truncate(true);
            #[cfg(unix)]
            {
                use std::os::unix::fs::OpenOptionsExt;
                options.mode(0o600);
            }
            let mut f = options.open(&tmp)?;
            f.write_all(&json)?;
        }
        std::fs::rename(tmp, file)
    }
}

/// The settings file for this user.
pub fn config_file(home: Option<&Path>) -> PathBuf {
    if let Some(path) = std::env::var_os("ONCEOVER_REMOTE_CONFIG") {
        return PathBuf::from(path);
    }
    let base = if cfg!(target_os = "macos") {
        home.map(|h| h.join("Library/Application Support"))
    } else {
        std::env::var_os("XDG_CONFIG_HOME")
            .map(PathBuf::from)
            .or_else(|| home.map(|h| h.join(".config")))
    };
    base.unwrap_or_else(std::env::temp_dir).join("onceover-remote/config.json")
}

pub fn home_dir() -> Option<PathBuf> {
    std::env::var_os("HOME").map(PathBuf::from).filter(|p| p.is_absolute())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn environment_overrides_file() {
        let mut c = Config { url: Some("http://file:1".into()), ..Default::default() };
        c.apply_env(|k| match k {
            "ONCEOVER_REMOTE_URL" => Some("http://env:2".into()),
            "ONCEOVER_REMOTE_TOKEN" => Some("".into()),
            _ => None,
        });
        assert_eq!(c.url(), "http://env:2");
        assert_eq!(c.token, None, "an empty variable sets nothing");
    }

    #[test]
    fn save_and_load_round_trip() {
        let dir = tempfile::tempdir().unwrap();
        let file = dir.path().join("sub/config.json");
        let c = Config { url: Some("http://box:50051".into()), token: Some("s".into()), ..Default::default() };
        c.save(&file).unwrap();
        let back: Config = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
        assert_eq!(back, c);
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            assert_eq!(std::fs::metadata(&file).unwrap().permissions().mode() & 0o777, 0o600);
        }
    }
}

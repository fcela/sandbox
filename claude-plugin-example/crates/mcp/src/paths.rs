//! Finding the user's file on this computer.
//!
//! In Cowork the LLM works inside a Linux virtual machine, and it names
//! files by their paths inside that machine, for example
//! `/sessions/brave-otter/mnt/Downloads/sales.parquet`. This MCP server
//! does not run in the virtual machine. It runs on the user's own computer,
//! next to the real files, where that path does not exist.
//!
//! The virtual machine mounts folders of the host under
//! `/sessions/<session>/mnt/<folder>`, where `<folder>` is the last part of
//! the host folder's path (`/Users/ana/Downloads` appears as `Downloads`).
//! Files the user attached to the conversation appear under
//! `mnt/uploads`, and on a Mac the host keeps them inside the desktop app's own
//! application data. So a path is mapped back like this:
//!
//! 1. A path that exists here is used as it is. This covers command-line agents,
//!    the desktop app outside Cowork, and a user who pastes a real path.
//! 2. `/sessions/<s>/mnt/<folder>/<rest>`: look for a known folder named
//!    `<folder>`, either a configured data root with that name or a folder
//!    of that name inside one, and try `<rest>` under it.
//! 3. `/sessions/<s>/mnt/uploads/<file>`: look for `<file>` in an
//!    `uploads` folder of the desktop app's session data, newest first.
//!
//! When none of these finds the file, the error says what to do, so the
//! LLM can ask the user where the file lives.

use std::path::{Component, Path, PathBuf};
use std::time::SystemTime;

/// Folders searched when the user configured none. On a Mac these cover
/// the usual places a person keeps data; Cowork usually mounts one of them.
pub fn default_roots(home: &Path) -> Vec<PathBuf> {
    ["", "Desktop", "Documents", "Downloads"]
        .iter()
        .map(|d| if d.is_empty() { home.to_path_buf() } else { home.join(d) })
        .collect()
}

/// Where the desktop app keeps Cowork session data, including uploads.
pub fn cowork_session_dirs(home: &Path) -> Vec<PathBuf> {
    vec![
        home.join("Library/Application Support/Claude/local-agent-mode-sessions"),
        home.join(".config/Claude/local-agent-mode-sessions"),
    ]
}

/// The pieces of a Cowork virtual machine path.
#[derive(Debug, PartialEq, Eq)]
pub struct VmPath {
    /// Name of the mounted folder (`Downloads`, `uploads`, ...).
    pub folder: String,
    /// Path inside that folder.
    pub rest: PathBuf,
}

/// Recognise `/sessions/<session>/mnt/<folder>/<rest>`.
pub fn parse_vm_path(path: &Path) -> Option<VmPath> {
    let mut parts = path.components();
    if parts.next() != Some(Component::RootDir) {
        return None;
    }
    let normal = |c: Option<Component>| match c {
        Some(Component::Normal(s)) => s.to_str().map(str::to_string),
        _ => None,
    };
    if normal(parts.next())? != "sessions" {
        return None;
    }
    normal(parts.next())?; // session name
    if normal(parts.next())? != "mnt" {
        return None;
    }
    let folder = normal(parts.next())?;
    let rest: PathBuf = parts.as_path().to_path_buf();
    // Refuse `..` so a crafted path cannot climb out of the folder it names.
    if rest.as_os_str().is_empty() || rest.components().any(|c| !matches!(c, Component::Normal(_))) {
        return None;
    }
    Some(VmPath { folder, rest })
}

/// Map a path the LLM gave to a file on this computer.
pub fn resolve(input: &str, roots: &[PathBuf], home: Option<&Path>) -> Result<PathBuf, String> {
    let expanded = match (input.strip_prefix("~/"), home) {
        (Some(rest), Some(home)) => home.join(rest),
        _ => PathBuf::from(input),
    };
    if expanded.is_file() {
        return Ok(expanded);
    }

    let mut searched: Vec<PathBuf> = roots.to_vec();
    if let Some(home) = home {
        searched.extend(default_roots(home));
    }

    if let Some(vm) = parse_vm_path(&expanded) {
        if vm.folder == "uploads" || vm.folder == "outputs" {
            let dirs = home.map(cowork_session_dirs).unwrap_or_default();
            if let Some(found) = find_in_session_data(&dirs, &vm.folder, &vm.rest) {
                return Ok(found);
            }
        }
        for root in &searched {
            let candidates = [
                // The root is the mounted folder itself.
                (root.file_name().and_then(|n| n.to_str()) == Some(vm.folder.as_str())).then(|| root.join(&vm.rest)),
                // The mounted folder sits inside the root.
                Some(root.join(&vm.folder).join(&vm.rest)),
            ];
            for candidate in candidates.into_iter().flatten() {
                if candidate.is_file() {
                    return Ok(candidate);
                }
            }
        }
        return Err(format!(
            "'{input}' is a path inside Cowork's virtual machine, and the folder '{}' was not found on the computer where the analysis client runs. Ask the user for the full path of that folder on their computer (for example /Users/name/Projects/data), then call configure_service with it in data_roots and try again.",
            vm.folder
        ));
    }

    if expanded.is_relative() {
        for root in &searched {
            let candidate = root.join(&expanded);
            if candidate.is_file() {
                return Ok(candidate);
            }
        }
    }
    Err(format!(
        "no file at '{input}' on the computer where the analysis client runs. Check the path with the user; if the file is in a folder shared with Cowork, call configure_service with that folder in data_roots."
    ))
}

/// Look for `<folder>/<rest>` anywhere under the desktop app's session data, and
/// prefer the newest match: the same file name can exist in older
/// sessions.
fn find_in_session_data(dirs: &[PathBuf], folder: &str, rest: &Path) -> Option<PathBuf> {
    let mut best: Option<(SystemTime, PathBuf)> = None;
    for dir in dirs {
        walk(dir, 0, &mut |path| {
            if path.file_name().and_then(|n| n.to_str()) == Some(folder) {
                let candidate = path.join(rest);
                if let Ok(meta) = candidate.metadata() {
                    if meta.is_file() {
                        let modified = meta.modified().unwrap_or(SystemTime::UNIX_EPOCH);
                        if best.as_ref().is_none_or(|(t, _)| modified > *t) {
                            best = Some((modified, candidate));
                        }
                    }
                }
            }
        });
    }
    best.map(|(_, p)| p)
}

/// Visit directories up to a fixed depth. Session folders are a few levels
/// deep; the limit keeps a mistaken root from turning into a disk scan.
fn walk(dir: &Path, depth: usize, visit: &mut dyn FnMut(&Path)) {
    const MAX_DEPTH: usize = 6;
    let Ok(entries) = std::fs::read_dir(dir) else { return };
    for entry in entries.flatten() {
        let Ok(kind) = entry.file_type() else { continue };
        if kind.is_dir() {
            let path = entry.path();
            visit(&path);
            if depth < MAX_DEPTH {
                walk(&path, depth + 1, visit);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn parses_cowork_paths() {
        let p = parse_vm_path(Path::new("/sessions/brave-otter/mnt/Downloads/q3/sales.parquet")).unwrap();
        assert_eq!(p.folder, "Downloads");
        assert_eq!(p.rest, PathBuf::from("q3/sales.parquet"));
        assert!(parse_vm_path(Path::new("/Users/ana/sales.parquet")).is_none());
        assert!(parse_vm_path(Path::new("/sessions/x/mnt/Downloads")).is_none());
        assert!(parse_vm_path(Path::new("/sessions/x/mnt/Downloads/../../etc/passwd")).is_none());
    }

    #[test]
    fn existing_paths_pass_through() {
        let dir = tempfile::tempdir().unwrap();
        let file = dir.path().join("a.csv");
        fs::write(&file, "x\n1\n").unwrap();
        assert_eq!(resolve(file.to_str().unwrap(), &[], None).unwrap(), file);
    }

    #[test]
    fn maps_a_mounted_folder_back_to_the_host() {
        let home = tempfile::tempdir().unwrap();
        let data = home.path().join("Projects/q3-data");
        fs::create_dir_all(data.join("raw")).unwrap();
        fs::write(data.join("raw/sales.parquet"), b"x").unwrap();
        fs::create_dir_all(home.path().join("Downloads")).unwrap();
        fs::write(home.path().join("Downloads/b.csv"), b"x").unwrap();

        // A configured root whose name is the mounted folder.
        let got = resolve("/sessions/s/mnt/q3-data/raw/sales.parquet", &[data.clone()], Some(home.path())).unwrap();
        assert_eq!(got, data.join("raw/sales.parquet"));
        // A default root: ~/Downloads appears as mnt/Downloads.
        let got = resolve("/sessions/s/mnt/Downloads/b.csv", &[], Some(home.path())).unwrap();
        assert_eq!(got, home.path().join("Downloads/b.csv"));
        // Not found: the error tells the LLM what to do next.
        let err = resolve("/sessions/s/mnt/elsewhere/c.csv", &[], Some(home.path())).unwrap_err();
        assert!(err.contains("configure_service"));
    }

    #[test]
    fn finds_uploads_in_session_data() {
        let home = tempfile::tempdir().unwrap();
        let uploads = home
            .path()
            .join("Library/Application Support/Claude/local-agent-mode-sessions/acc/org/local_1/uploads");
        fs::create_dir_all(&uploads).unwrap();
        fs::write(uploads.join("orders.csv"), b"x").unwrap();
        let got = resolve("/sessions/s/mnt/uploads/orders.csv", &[], Some(home.path())).unwrap();
        assert_eq!(got, uploads.join("orders.csv"));
    }
}

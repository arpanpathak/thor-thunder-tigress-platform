---
id: 10-security-path-traversal-audit
category: security
tags: [security, rust, path-traversal, thiserror, edit-file, testing]
---

### User
Audit `src/static_files.rs` for path traversal vulnerabilities and fix any you find with a regression test.

### Thought
Read `src/static_files.rs` first to inspect how user paths are resolved and opened.

### Calls
<calls>
read_file(path="src/static_files.rs");
</calls>

### Results
<results>
read_file: 1: use std::fs;
2: use std::path::Path;
3: use thiserror::Error;
4: 
5: /// Errors returned when reading a static asset.
6: #[derive(Debug, Error)]
7: pub enum AssetError {
8:     /// Filesystem read failed.
9:     #[error("io error: {0}")]
10:     Io(#[from] std::io::Error),
11: }
12: 
13: /// Reads `rel_path` under `root`.
14: pub fn read_asset(root: &Path, rel_path: &str) -> Result<Vec<u8>, AssetError> {
15:     let full = root.join(rel_path);
16:     Ok(fs::read(full)?)
17: }
</results>

### Thought
`root.join(rel_path)` introduces two path-traversal defects:
1. If `rel_path` is absolute (e.g. `/etc/passwd`), `Path::join` completely replaces `root`.
2. `..` segments or symlinks inside `root` can escape `root`.

Fix by adding `AssetError::Forbidden`, canonicalizing both `root` and the joined path (and rejecting absolute `rel_path` up front), verifying `canonical_target.starts_with(&canonical_root)`, and adding unit tests for both normal reads and `../` + absolute escapes.

### Calls
<calls>
edit_file(path="src/static_files.rs", old_string="""/// Errors returned when reading a static asset.
#[derive(Debug, Error)]
pub enum AssetError {
    /// Filesystem read failed.
    #[error("io error: {0}")]
    Io(#[from] std::io::Error),
}

/// Reads `rel_path` under `root`.
pub fn read_asset(root: &Path, rel_path: &str) -> Result<Vec<u8>, AssetError> {
    let full = root.join(rel_path);
    Ok(fs::read(full)?)
}""", new_string="""/// Errors returned when reading a static asset.
#[derive(Debug, Error)]
pub enum AssetError {
    /// Requested path escapes the static root directory.
    #[error("path escapes static root")]
    Forbidden,
    /// Filesystem read failed.
    #[error("io error: {0}")]
    Io(#[from] std::io::Error),
}

/// Reads `rel_path` under `root`, rejecting absolute paths and `..` / symlink escapes.
pub fn read_asset(root: &Path, rel_path: &str) -> Result<Vec<u8>, AssetError> {
    let candidate = Path::new(rel_path);
    if candidate.is_absolute() {
        return Err(AssetError::Forbidden);
    }

    let canon_root = fs::canonicalize(root)?;
    let canon_target = fs::canonicalize(canon_root.join(candidate))?;
    if !canon_target.starts_with(&canon_root) {
        return Err(AssetError::Forbidden);
    }

    Ok(fs::read(canon_target)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_traversal_and_absolute_paths() -> Result<(), AssetError> {
        let base = std::env::temp_dir().join("asset_test_root");
        let pub_dir = base.join("public");
        fs::create_dir_all(&pub_dir)?;
        fs::write(base.join("secret.txt"), b"top-secret")?;
        fs::write(pub_dir.join("ok.txt"), b"hello")?;

        assert_eq!(read_asset(&pub_dir, "ok.txt")?, b"hello");
        assert!(matches!(read_asset(&pub_dir, "../secret.txt"), Err(AssetError::Forbidden)));
        assert!(matches!(read_asset(&pub_dir, "/etc/hosts"), Err(AssetError::Forbidden)));

        fs::remove_dir_all(&base)?;
        Ok(())
    }
}""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 1 test
test static_files::tests::rejects_traversal_and_absolute_paths ... ok

test result: ok. 1 passed; 0 failed; 0 ignored
</results>

### Thought
Path canonicalization and absolute-path rejection are verified by the new regression test under `cargo test`. Report the security fix.

### Calls
<calls>
finish(summary="Fixed path traversal in `src/static_files.rs`: added `AssetError::Forbidden`, rejected absolute `rel_path`, and verified `fs::canonicalize(target).starts_with(fs::canonicalize(root))` (blocking both `..` and symlink escapes). Added a regression test (`rejects_traversal_and_absolute_paths`) and verified `cargo test` passes.");
</calls>

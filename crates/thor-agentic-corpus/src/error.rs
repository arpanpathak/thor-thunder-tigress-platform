//! Typed error definitions for trajectory parsing, LL(1) call validation, and export.

use std::path::PathBuf;
use thiserror::Error;

/// Errors returned while reading, validating, or exporting agentic trajectories.
#[derive(Debug, Error)]
pub enum CorpusError {
    /// Filesystem read or write failure.
    #[error("i/o error at {path}: {source}")]
    Io {
        /// Path associated with the failed operation.
        path: PathBuf,
        /// Underlying operating-system error.
        source: std::io::Error,
    },
    /// JSON serialization failure.
    #[error("json serialization error: {0}")]
    Json(#[from] serde_json::Error),
    /// Syntactic fault inside a `<calls>` block.
    #[error("invalid <calls> block at offset {offset}: {detail}")]
    CallSyntax {
        /// Byte offset inside the block where parsing failed.
        offset: usize,
        /// Description of the expected grammar construct.
        detail: String,
    },
    /// Unknown tool name or invalid argument schema for a parsed call.
    #[error("invalid tool call `{tool}`: {detail}")]
    ToolSchema {
        /// Name of the invoked tool.
        tool: String,
        /// Description of the missing, extra, or mistyped argument.
        detail: String,
    },
    /// Structural error in a trajectory Markdown document.
    #[error("invalid trajectory {path}: {detail}")]
    Trajectory {
        /// Source trajectory file path.
        path: PathBuf,
        /// Description of the structural violation.
        detail: String,
    },
}

/// Convenience result alias for [`CorpusError`].
pub type CorpusResult<T> = Result<T, CorpusError>;

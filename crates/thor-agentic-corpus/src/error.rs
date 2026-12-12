//! Typed error hierarchy for trajectory ingestion, LL(1) `<calls>` parsing, and JSONL export.
//!
//! Every fallible operation in this crate returns [`CorpusResult`] rather than stringly-typed
//! errors or `Box<dyn std::error::Error>`, allowing callers and tests to match structurally on
//! filesystem, syntax, schema, and document-layout failures.

use std::path::PathBuf;
use thiserror::Error;

/// Failures encountered while reading, validating, or exporting agentic training trajectories.
#[derive(Debug, Error)]
pub enum CorpusError {
    /// An operating-system I/O operation failed while reading a trajectory or writing JSONL output.
    #[error("i/o error at {path}: {source}")]
    Io {
        /// Filesystem path associated with the failed operation.
        path: PathBuf,
        /// Underlying OS error reported by `std::fs` or `std::io`.
        source: std::io::Error,
    },
    /// Serializing a validated [`crate::trajectory::TrajectoryRecord`] to JSON failed.
    #[error("json serialization error: {0}")]
    Json(#[from] serde_json::Error),
    /// A `<calls>...</calls>` block violated the LL(1) lexical or syntactic grammar.
    #[error("invalid <calls> block at offset {offset}: {detail}")]
    CallSyntax {
        /// Zero-based UTF-8 byte offset within the `<calls>` block where parsing halted.
        offset: usize,
        /// Human-readable description of the expected token or delimiter.
        detail: String,
    },
    /// A syntactically valid call referenced an unknown tool or violated its typed parameter contract.
    #[error("invalid tool call `{tool}`: {detail}")]
    ToolSchema {
        /// Identifier of the tool that failed validation.
        tool: String,
        /// Description of the missing, unexpected, or mistyped parameter.
        detail: String,
    },
    /// A trajectory Markdown file violated the frontmatter or turn-ordering structure.
    #[error("invalid trajectory {path}: {detail}")]
    Trajectory {
        /// Path to the malformed Markdown trajectory file.
        path: PathBuf,
        /// Description of the violated structural invariant.
        detail: String,
    },
}

/// Result alias parameterized by [`CorpusError`].
pub type CorpusResult<T> = Result<T, CorpusError>;

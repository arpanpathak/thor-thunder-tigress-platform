//! LL(1) recursive-descent parser and closed-enum validator for `<calls>` blocks.
//!
//! Training trajectories invoke tools using plain-text programming-language syntax rather than
//! JSON schemas so that server-side tool parsers cannot strip calls and multi-line source files
//! require zero escaping inside triple-quoted verbatim strings (`"""..."""`).
//!
//! # Grammar
//!
//! Over a longest-match lexer, the grammar is LL(1), unambiguous, and parses in $O(n)$ time:
//!
//! ```text
//! block    = "<calls>" , call , { call } , "</calls>" ;
//! call     = ident , "(" , [ arg , { "," , arg } , [ "," ] ] , ")" , [ ";" ] ;
//! arg      = ident , "=" , value ;
//! value    = verbatim | string | list | int | bool ;
//! ```
//!
//! Every parsed call is lowered into the closed 11-variant [`ToolCall`] enum; unknown tool names,
//! missing required arguments, mistyped literals, and unexpected extra arguments are rejected
//! before any record reaches training output.

use std::collections::BTreeMap;

use crate::error::{CorpusError, CorpusResult};

const BLOCK_OPEN: &str = "<calls>";
const BLOCK_CLOSE: &str = "</calls>";

/// A typed literal value accepted in argument position by the `<calls>` LL(1) grammar.
///
/// The grammar intentionally omits floating-point numbers, `null`, and nested maps because none
/// of the 11 closed tool signatures require them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CallValue {
    /// Standard escaped double-quoted string or unescaped triple-quoted verbatim string.
    Str(String),
    /// Signed 64-bit decimal integer literal.
    Int(i64),
    /// Boolean keyword literal (`true` or `false`).
    Bool(bool),
    /// Bracketed list of literal values, supporting an optional trailing comma.
    List(Vec<CallValue>),
}

/// An untyped function call produced by the syntactic pass before [`ToolCall`] validation.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RawCall {
    /// Tool identifier as written in the `<calls>` block.
    pub name: String,
    /// Named arguments keyed by parameter identifier; repeated keys resolve to the last value.
    pub args: BTreeMap<String, CallValue>,
}

/// Closed 11-tool action enum enforcing typed boundary soundness over the agent harness.
///
/// Each variant carries strictly the parameters accepted by the corresponding tool, preventing
/// stringly-typed dispatch and guaranteeing exhaustive matching across callers.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ToolCall {
    /// Recursively lists files inside the workspace under `path` (or `.` when omitted).
    ListFiles {
        /// Optional relative directory path within the workspace root.
        path: Option<String>,
    },
    /// Reads whole lines of a UTF-8 text file inside the workspace.
    ReadFile {
        /// Required workspace-relative path of the file to inspect.
        path: String,
        /// Optional 1-based starting line number.
        offset: Option<i64>,
        /// Optional maximum number of lines to return.
        limit: Option<i64>,
        /// Optional character budget capping the returned observation.
        max_chars: Option<i64>,
    },
    /// Executes a regular-expression search across workspace files.
    GrepFiles {
        /// Regular expression pattern matched against file contents.
        pattern: String,
        /// Optional relative directory or file restricting the search scope.
        path: Option<String>,
        /// Optional upper bound on returned match lines.
        max_results: Option<i64>,
    },
    /// Queries a local web-search gateway for up-to-date documentation or release notes.
    WebSearch {
        /// Focused natural-language or keyword search query.
        query: String,
    },
    /// Fetches and extracts readable text from a public documentation URL.
    WebRead {
        /// Target HTTPS URL returned by search or cited by the user.
        url: String,
    },
    /// Creates a new workspace file with complete contents.
    WriteFile {
        /// Workspace-relative destination path for the new file.
        path: String,
        /// Full UTF-8 contents to write verbatim.
        content: String,
    },
    /// Appends additional UTF-8 text to an existing workspace file.
    AppendFile {
        /// Workspace-relative path of the existing file.
        path: String,
        /// Verbatim text appended to the end of the file.
        content: String,
    },
    /// Applies a deterministic exact-match replacement inside an existing file.
    EditFile {
        /// Workspace-relative path of the file to modify.
        path: String,
        /// Exact substring copied from a prior `read_file` observation.
        old_string: String,
        /// Drop-in replacement text for `old_string`.
        new_string: String,
        /// When `true`, replaces every occurrence instead of requiring a unique match.
        replace_all: bool,
    },
    /// Runs a shell command inside the harness sandbox (for builds, tests, or linters).
    RunCommand {
        /// Command line executed by the sandboxed shell.
        command: String,
    },
    /// Pauses the agent loop to ask the user a clarifying or policy question.
    AskUser {
        /// Concise question presented to the user.
        question: String,
        /// Optional discrete choices the user may select from.
        options: Vec<String>,
        /// When `true`, permits selecting more than one entry from `options`.
        multiple: bool,
    },
    /// Terminates the current task and delivers the final user-facing response.
    Finish {
        /// Complete technical answer, diagram, or verified change summary.
        summary: String,
    },
}

/// Parses a `<calls>...</calls>` block and validates every call against the closed [`ToolCall`] schema.
///
/// # Errors
///
/// Returns [`CorpusError::CallSyntax`] if the block is malformed, empty, missing `</calls>`, or
/// followed by trailing text. Returns [`CorpusError::ToolSchema`] if any call names an unknown
/// tool, omits a required parameter, passes an unexpected parameter, or supplies a wrong type.
///
/// # Examples
///
/// ```
/// use thor_agentic_corpus::call_block::{ToolCall, parse_and_validate};
///
/// let block = "<calls>\nweb_search(query=\"rust edition 2024\");\n</calls>";
/// let calls = parse_and_validate(block)?;
/// assert_eq!(
///     calls,
///     vec![ToolCall::WebSearch {
///         query: "rust edition 2024".to_string(),
///     }]
/// );
/// # Ok::<(), thor_agentic_corpus::error::CorpusError>(())
/// ```
pub fn parse_and_validate(block: &str) -> CorpusResult<Vec<ToolCall>> {
    Parser::new(block)
        .parse_block()?
        .into_iter()
        .map(ToolCall::try_from)
        .collect()
}

struct Parser<'a> {
    src: &'a str,
    pos: usize,
}

impl<'a> Parser<'a> {
    fn new(src: &'a str) -> Self {
        Self { src, pos: 0 }
    }

    fn rest(&self) -> &'a str {
        &self.src[self.pos..]
    }

    fn peek(&self) -> Option<u8> {
        self.rest().as_bytes().first().copied()
    }

    fn syntax_err(&self, detail: impl Into<String>) -> CorpusError {
        CorpusError::CallSyntax {
            offset: self.pos,
            detail: detail.into(),
        }
    }

    fn skip_ws(&mut self) {
        self.pos += self
            .rest()
            .bytes()
            .take_while(u8::is_ascii_whitespace)
            .count();
    }

    fn expect_tag(&mut self, tag: &str, detail: &str) -> CorpusResult<()> {
        self.skip_ws();
        match self.rest().starts_with(tag) {
            true => {
                self.pos += tag.len();
                Ok(())
            }
            false => Err(self.syntax_err(detail)),
        }
    }

    fn consume_if(&mut self, byte: u8) -> bool {
        self.skip_ws();
        match self.peek() {
            Some(b) if b == byte => {
                self.pos += 1;
                true
            }
            _ => false,
        }
    }

    fn parse_block(&mut self) -> CorpusResult<Vec<RawCall>> {
        self.expect_tag(BLOCK_OPEN, "block must start with <calls>")?;
        let mut calls = Vec::new();
        loop {
            self.skip_ws();
            match self.rest() {
                "" => return Err(self.syntax_err("missing closing </calls>")),
                r if r.starts_with(BLOCK_CLOSE) => {
                    self.pos += BLOCK_CLOSE.len();
                    break;
                }
                _ => {
                    calls.push(self.parse_call()?);
                    self.consume_if(b';');
                }
            }
        }
        self.skip_ws();
        match (self.rest().is_empty(), calls.is_empty()) {
            (false, _) => Err(self.syntax_err("unexpected trailing text after </calls>")),
            (true, true) => Err(self.syntax_err("<calls> block contains no call")),
            (true, false) => Ok(calls),
        }
    }

    fn parse_ident(&mut self) -> CorpusResult<String> {
        self.skip_ws();
        match self.peek() {
            Some(b) if b.is_ascii_alphabetic() || b == b'_' => {
                let len = self
                    .rest()
                    .bytes()
                    .take_while(|b| b.is_ascii_alphanumeric() || *b == b'_')
                    .count();
                let ident = self.rest()[..len].to_string();
                self.pos += len;
                Ok(ident)
            }
            _ => Err(self.syntax_err("expected identifier")),
        }
    }

    fn parse_call(&mut self) -> CorpusResult<RawCall> {
        let name = self.parse_ident()?;
        self.expect_tag("(", &format!("expected `(` after `{name}`"))?;
        let mut args = BTreeMap::new();
        loop {
            if self.consume_if(b')') {
                return Ok(RawCall { name, args });
            }
            let (key, value) = self.parse_arg()?;
            args.insert(key, value);
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b')') => {}
                _ => return Err(self.syntax_err(format!("expected `,` or `)` in `{name}`"))),
            }
        }
    }

    fn parse_arg(&mut self) -> CorpusResult<(String, CallValue)> {
        let key = self.parse_ident()?;
        self.expect_tag("=", &format!("expected `=` after argument `{key}`"))?;
        Ok((key, self.parse_value()?))
    }

    fn parse_value(&mut self) -> CorpusResult<CallValue> {
        self.skip_ws();
        match self.rest() {
            r if r.starts_with("\"\"\"") => self.parse_verbatim().map(CallValue::Str),
            r if r.starts_with('"') => self.parse_string().map(CallValue::Str),
            r if r.starts_with('[') => self.parse_list().map(CallValue::List),
            r if r.starts_with("true") => {
                self.pos += 4;
                Ok(CallValue::Bool(true))
            }
            r if r.starts_with("false") => {
                self.pos += 5;
                Ok(CallValue::Bool(false))
            }
            _ if matches!(self.peek(), Some(b'-' | b'0'..=b'9')) => {
                self.parse_int().map(CallValue::Int)
            }
            _ => Err(self.syntax_err("unexpected value token")),
        }
    }

    fn parse_verbatim(&mut self) -> CorpusResult<String> {
        self.pos += 3;
        let end = self
            .rest()
            .find("\"\"\"")
            .ok_or_else(|| self.syntax_err("unterminated triple-quoted string"))?;
        let content = self.rest()[..end].to_string();
        self.pos += end + 3;
        Ok(content)
    }

    fn parse_string(&mut self) -> CorpusResult<String> {
        self.pos += 1;
        let mut out = String::new();
        let mut chars = self.rest().char_indices();
        while let Some((idx, ch)) = chars.next() {
            match ch {
                '"' => {
                    self.pos += idx + 1;
                    return Ok(out);
                }
                '\\' => out.push(decode_escape(chars.next().map(|(_, c)| c), self.pos + idx)?),
                other => out.push(other),
            }
        }
        Err(self.syntax_err("unterminated string literal"))
    }

    fn parse_list(&mut self) -> CorpusResult<Vec<CallValue>> {
        self.pos += 1;
        let mut items = Vec::new();
        loop {
            if self.consume_if(b']') {
                return Ok(items);
            }
            items.push(self.parse_value()?);
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b']') => {}
                _ => return Err(self.syntax_err("expected `,` or `]` in list")),
            }
        }
    }

    fn parse_int(&mut self) -> CorpusResult<i64> {
        let sign = usize::from(self.peek() == Some(b'-'));
        let digits = self.rest().as_bytes()[sign..]
            .iter()
            .take_while(|b| b.is_ascii_digit())
            .count();
        match digits {
            0 => Err(self.syntax_err("expected integer digits")),
            n => {
                let slice = &self.rest()[..sign + n];
                let value = slice
                    .parse::<i64>()
                    .map_err(|_| self.syntax_err(format!("invalid integer `{slice}`")))?;
                self.pos += sign + n;
                Ok(value)
            }
        }
    }
}

impl TryFrom<RawCall> for ToolCall {
    type Error = CorpusError;

    fn try_from(raw: RawCall) -> CorpusResult<Self> {
        let tool = raw.name.as_str();
        let mut args = raw.args;
        let call = match tool {
            "list_files" | "read_file" | "grep_files" | "web_search" | "web_read" => {
                build_read_call(tool, &mut args)?
            }
            "write_file" | "append_file" | "edit_file" => build_write_call(tool, &mut args)?,
            "run_command" | "ask_user" | "finish" => build_control_call(tool, &mut args)?,
            other => return Err(schema_err(other, "unknown tool name")),
        };
        reject_extra_args(&args, tool)?;
        Ok(call)
    }
}

fn decode_escape(next: Option<char>, offset: usize) -> CorpusResult<char> {
    match next {
        Some('n') => Ok('\n'),
        Some('t') => Ok('\t'),
        Some('"') => Ok('"'),
        Some('\\') => Ok('\\'),
        Some(other) => Err(CorpusError::CallSyntax {
            offset,
            detail: format!("unknown escape `\\{other}`"),
        }),
        None => Err(CorpusError::CallSyntax {
            offset,
            detail: "unterminated escape sequence".to_string(),
        }),
    }
}

fn build_read_call(tool: &str, args: &mut BTreeMap<String, CallValue>) -> CorpusResult<ToolCall> {
    match tool {
        "list_files" => Ok(ToolCall::ListFiles {
            path: opt_str(args, tool, "path")?,
        }),
        "read_file" => Ok(ToolCall::ReadFile {
            path: req_str(args, tool, "path")?,
            offset: opt_int(args, tool, "offset")?,
            limit: opt_int(args, tool, "limit")?,
            max_chars: opt_int(args, tool, "max_chars")?,
        }),
        "grep_files" => Ok(ToolCall::GrepFiles {
            pattern: req_str(args, tool, "pattern")?,
            path: opt_str(args, tool, "path")?,
            max_results: opt_int(args, tool, "max_results")?,
        }),
        "web_search" => Ok(ToolCall::WebSearch {
            query: req_str(args, tool, "query")?,
        }),
        _ => Ok(ToolCall::WebRead {
            url: req_str(args, tool, "url")?,
        }),
    }
}

fn build_write_call(tool: &str, args: &mut BTreeMap<String, CallValue>) -> CorpusResult<ToolCall> {
    match tool {
        "write_file" => Ok(ToolCall::WriteFile {
            path: req_str(args, tool, "path")?,
            content: req_str(args, tool, "content")?,
        }),
        "append_file" => Ok(ToolCall::AppendFile {
            path: req_str(args, tool, "path")?,
            content: req_str(args, tool, "content")?,
        }),
        _ => Ok(ToolCall::EditFile {
            path: req_str(args, tool, "path")?,
            old_string: req_str(args, tool, "old_string")?,
            new_string: req_str(args, tool, "new_string")?,
            replace_all: opt_bool(args, tool, "replace_all")?.unwrap_or(false),
        }),
    }
}

fn build_control_call(
    tool: &str,
    args: &mut BTreeMap<String, CallValue>,
) -> CorpusResult<ToolCall> {
    match tool {
        "run_command" => Ok(ToolCall::RunCommand {
            command: req_str(args, tool, "command")?,
        }),
        "ask_user" => Ok(ToolCall::AskUser {
            question: req_str(args, tool, "question")?,
            options: opt_str_list(args, tool, "options")?,
            multiple: opt_bool(args, tool, "multiple")?.unwrap_or(false),
        }),
        _ => Ok(ToolCall::Finish {
            summary: req_str(args, tool, "summary")?,
        }),
    }
}

fn schema_err(tool: &str, detail: impl Into<String>) -> CorpusError {
    CorpusError::ToolSchema {
        tool: tool.to_string(),
        detail: detail.into(),
    }
}

fn req_str(args: &mut BTreeMap<String, CallValue>, tool: &str, key: &str) -> CorpusResult<String> {
    opt_str(args, tool, key)?.ok_or_else(|| schema_err(tool, format!("missing required `{key}`")))
}

fn opt_str(
    args: &mut BTreeMap<String, CallValue>,
    tool: &str,
    key: &str,
) -> CorpusResult<Option<String>> {
    match args.remove(key) {
        None => Ok(None),
        Some(CallValue::Str(val)) => Ok(Some(val)),
        Some(_) => Err(schema_err(tool, format!("`{key}` must be a string"))),
    }
}

fn opt_int(
    args: &mut BTreeMap<String, CallValue>,
    tool: &str,
    key: &str,
) -> CorpusResult<Option<i64>> {
    match args.remove(key) {
        None => Ok(None),
        Some(CallValue::Int(val)) => Ok(Some(val)),
        Some(_) => Err(schema_err(tool, format!("`{key}` must be an integer"))),
    }
}

fn opt_bool(
    args: &mut BTreeMap<String, CallValue>,
    tool: &str,
    key: &str,
) -> CorpusResult<Option<bool>> {
    match args.remove(key) {
        None => Ok(None),
        Some(CallValue::Bool(val)) => Ok(Some(val)),
        Some(_) => Err(schema_err(tool, format!("`{key}` must be a boolean"))),
    }
}

fn opt_str_list(
    args: &mut BTreeMap<String, CallValue>,
    tool: &str,
    key: &str,
) -> CorpusResult<Vec<String>> {
    match args.remove(key) {
        None => Ok(Vec::new()),
        Some(CallValue::List(items)) => items
            .into_iter()
            .map(|item| match item {
                CallValue::Str(s) => Ok(s),
                _ => Err(schema_err(
                    tool,
                    format!("`{key}` elements must be strings"),
                )),
            })
            .collect(),
        Some(_) => Err(schema_err(
            tool,
            format!("`{key}` must be a list of strings"),
        )),
    }
}

fn reject_extra_args(args: &BTreeMap<String, CallValue>, tool: &str) -> CorpusResult<()> {
    match args.keys().next() {
        Some(extra) => Err(schema_err(tool, format!("unexpected argument `{extra}`"))),
        None => Ok(()),
    }
}

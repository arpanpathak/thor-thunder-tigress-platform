//! LL(1) recursive-descent parser and closed-enum validator for `<calls>` blocks.

use std::collections::BTreeMap;

use crate::error::{CorpusError, CorpusResult};

const BLOCK_OPEN: &str = "<calls>";
const BLOCK_CLOSE: &str = "</calls>";

/// A typed literal value permitted by the `<calls>` LL(1) grammar.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CallValue {
    /// Escaped or triple-quoted UTF-8 string.
    Str(String),
    /// Signed 64-bit integer.
    Int(i64),
    /// Boolean literal (`true` or `false`).
    Bool(bool),
    /// Homogeneous or mixed list of values.
    List(Vec<CallValue>),
}

/// A raw parsed function call before typed schema dispatch.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RawCall {
    /// Identifier of the invoked tool.
    pub name: String,
    /// Named arguments preserved in declaration order.
    pub args: BTreeMap<String, CallValue>,
}

/// Closed 11-tool action enum matching the deterministic `openbatrangs` contract.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ToolCall {
    /// Lists files under an optional relative directory.
    ListFiles {
        /// Target directory path, defaulting to `.`.
        path: Option<String>,
    },
    /// Reads lines from a file inside the workspace.
    ReadFile {
        /// Relative file path.
        path: String,
        /// Optional starting line offset.
        offset: Option<i64>,
        /// Optional line limit.
        limit: Option<i64>,
        /// Optional character cap.
        max_chars: Option<i64>,
    },
    /// Searches files with a regular expression.
    GrepFiles {
        /// Regex pattern.
        pattern: String,
        /// Optional directory scope.
        path: Option<String>,
        /// Optional match cap.
        max_results: Option<i64>,
    },
    /// Queries local web search.
    WebSearch {
        /// Focused search query.
        query: String,
    },
    /// Fetches a public documentation URL.
    WebRead {
        /// Document URL.
        url: String,
    },
    /// Creates a new file with verbatim contents.
    WriteFile {
        /// Target relative path.
        path: String,
        /// Complete file text.
        content: String,
    },
    /// Appends text to an existing file.
    AppendFile {
        /// Target relative path.
        path: String,
        /// Text to append.
        content: String,
    },
    /// Applies a deterministic exact-match replacement.
    EditFile {
        /// Target relative path.
        path: String,
        /// Exact substring to locate.
        old_string: String,
        /// Replacement text.
        new_string: String,
        /// Whether to replace every match.
        replace_all: bool,
    },
    /// Executes a shell command in the sandbox.
    RunCommand {
        /// Command line string.
        command: String,
    },
    /// Pauses execution to ask the user a clarifying question.
    AskUser {
        /// Concise question text.
        question: String,
        /// Optional selectable choices.
        options: Vec<String>,
        /// Whether multiple options may be selected.
        multiple: bool,
    },
    /// Terminates the task with the user-facing summary.
    Finish {
        /// Final answer or summary text.
        summary: String,
    },
}

/// Parses and validates a complete `<calls>...</calls>` block into typed [`ToolCall`] items.
pub fn parse_and_validate(block: &str) -> CorpusResult<Vec<ToolCall>> {
    let raw_calls = Parser::new(block).parse_block()?;
    raw_calls.into_iter().map(ToolCall::try_from).collect()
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

    fn syntax_err(&self, detail: impl Into<String>) -> CorpusError {
        CorpusError::CallSyntax {
            offset: self.pos,
            detail: detail.into(),
        }
    }

    fn skip_ws(&mut self) {
        let skipped = self
            .rest()
            .bytes()
            .take_while(u8::is_ascii_whitespace)
            .count();
        self.pos += skipped;
    }

    fn parse_block(&mut self) -> CorpusResult<Vec<RawCall>> {
        self.skip_ws();
        if !self.rest().starts_with(BLOCK_OPEN) {
            return Err(self.syntax_err("block must start with <calls>"));
        }
        self.pos += BLOCK_OPEN.len();

        let mut calls = Vec::new();
        loop {
            self.skip_ws();
            if self.rest().is_empty() {
                return Err(self.syntax_err("missing closing </calls>"));
            }
            if self.rest().starts_with(BLOCK_CLOSE) {
                self.pos += BLOCK_CLOSE.len();
                break;
            }
            calls.push(self.parse_call()?);
            self.skip_ws();
            if self.rest().starts_with(';') {
                self.pos += 1;
            }
        }

        self.skip_ws();
        if !self.rest().is_empty() {
            return Err(self.syntax_err("unexpected trailing text after </calls>"));
        }
        if calls.is_empty() {
            return Err(self.syntax_err("<calls> block contains no call"));
        }
        Ok(calls)
    }

    fn parse_ident(&mut self) -> CorpusResult<String> {
        self.skip_ws();
        let bytes = self.rest().as_bytes();
        let Some(&first) = bytes.first() else {
            return Err(self.syntax_err("expected identifier"));
        };
        if !(first.is_ascii_alphabetic() || first == b'_') {
            return Err(self.syntax_err("expected identifier"));
        }
        let len = bytes
            .iter()
            .take_while(|&&b| b.is_ascii_alphanumeric() || b == b'_')
            .count();
        let ident = self.rest()[..len].to_string();
        self.pos += len;
        Ok(ident)
    }

    fn parse_call(&mut self) -> CorpusResult<RawCall> {
        let name = self.parse_ident()?;
        self.skip_ws();
        if !self.rest().starts_with('(') {
            return Err(self.syntax_err(format!("expected `(` after `{name}`")));
        }
        self.pos += 1;

        let mut args = BTreeMap::new();
        loop {
            self.skip_ws();
            if self.rest().starts_with(')') {
                self.pos += 1;
                return Ok(RawCall { name, args });
            }
            let (key, value) = self.parse_arg()?;
            args.insert(key, value);
            self.skip_ws();
            if self.rest().starts_with(',') {
                self.pos += 1;
            } else if !self.rest().starts_with(')') {
                return Err(self.syntax_err(format!("expected `,` or `)` in `{name}`")));
            }
        }
    }

    fn parse_arg(&mut self) -> CorpusResult<(String, CallValue)> {
        let key = self.parse_ident()?;
        self.skip_ws();
        if !self.rest().starts_with('=') {
            return Err(self.syntax_err(format!("expected `=` after argument `{key}`")));
        }
        self.pos += 1;
        Ok((key, self.parse_value()?))
    }

    fn parse_value(&mut self) -> CorpusResult<CallValue> {
        self.skip_ws();
        let rest = self.rest();
        if rest.starts_with("\"\"\"") {
            return self.parse_verbatim().map(CallValue::Str);
        }
        if rest.starts_with('"') {
            return self.parse_string().map(CallValue::Str);
        }
        if rest.starts_with('[') {
            return self.parse_list().map(CallValue::List);
        }
        if rest.starts_with("true") {
            self.pos += 4;
            return Ok(CallValue::Bool(true));
        }
        if rest.starts_with("false") {
            self.pos += 5;
            return Ok(CallValue::Bool(false));
        }
        if rest
            .as_bytes()
            .first()
            .is_some_and(|&b| b == b'-' || b.is_ascii_digit())
        {
            return self.parse_int().map(CallValue::Int);
        }
        Err(self.syntax_err("unexpected value token"))
    }

    fn parse_verbatim(&mut self) -> CorpusResult<String> {
        self.pos += 3;
        let Some(end) = self.rest().find("\"\"\"") else {
            return Err(self.syntax_err("unterminated triple-quoted string"));
        };
        let content = self.rest()[..end].to_string();
        self.pos += end + 3;
        Ok(content)
    }

    fn parse_string(&mut self) -> CorpusResult<String> {
        self.pos += 1;
        let mut out = String::new();
        let mut chars = self.rest().char_indices();
        while let Some((idx, ch)) = chars.next() {
            if ch == '"' {
                self.pos += idx + 1;
                return Ok(out);
            }
            let decoded = if ch == '\\' {
                decode_escape(chars.next().map(|(_, c)| c), self.pos + idx)?
            } else {
                ch
            };
            out.push(decoded);
        }
        Err(self.syntax_err("unterminated string literal"))
    }

    fn parse_list(&mut self) -> CorpusResult<Vec<CallValue>> {
        self.pos += 1;
        let mut items = Vec::new();
        loop {
            self.skip_ws();
            if self.rest().starts_with(']') {
                self.pos += 1;
                return Ok(items);
            }
            items.push(self.parse_value()?);
            self.skip_ws();
            if self.rest().starts_with(',') {
                self.pos += 1;
                continue;
            }
            if self.rest().starts_with(']') {
                self.pos += 1;
                return Ok(items);
            }
            return Err(self.syntax_err("expected `,` or `]` in list"));
        }
    }

    fn parse_int(&mut self) -> CorpusResult<i64> {
        let bytes = self.rest().as_bytes();
        let sign = usize::from(bytes.first() == Some(&b'-'));
        let digits = bytes[sign..]
            .iter()
            .take_while(|&&b| b.is_ascii_digit())
            .count();
        if digits == 0 {
            return Err(self.syntax_err("expected integer digits"));
        }
        let slice = &self.rest()[..sign + digits];
        let value = slice
            .parse::<i64>()
            .map_err(|_| self.syntax_err(format!("invalid integer `{slice}`")))?;
        self.pos += sign + digits;
        Ok(value)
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

fn build_control_call(tool: &str, args: &mut BTreeMap<String, CallValue>) -> CorpusResult<ToolCall> {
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
    let Some(val) = args.remove(key) else {
        return Ok(Vec::new());
    };
    let CallValue::List(items) = val else {
        return Err(schema_err(tool, format!("`{key}` must be a list of strings")));
    };
    items
        .into_iter()
        .map(|item| match item {
            CallValue::Str(s) => Ok(s),
            _ => Err(schema_err(tool, format!("`{key}` elements must be strings"))),
        })
        .collect()
}

fn reject_extra_args(args: &BTreeMap<String, CallValue>, tool: &str) -> CorpusResult<()> {
    if let Some(extra) = args.keys().next() {
        return Err(schema_err(tool, format!("unexpected argument `{extra}`")));
    }
    Ok(())
}

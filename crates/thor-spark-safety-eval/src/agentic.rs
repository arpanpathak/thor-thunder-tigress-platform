//! `spark agentic`: 5-task behavioral gate for `<calls>` agents.
//!
//! Runs five targeted prompts at temperature 0 against an OpenAI-compatible
//! server, grades `<calls>` syntax, stall rate, thought length, backtrack
//! phrases, and task-specific action predicates, and writes one JSONL record
//! per task.

use std::{
    fs::{self, OpenOptions},
    io::Write,
    path::{Path, PathBuf},
    sync::OnceLock,
    time::{Duration, Instant},
};

use regex::Regex;
use serde::Serialize;
use serde_json::{Value, json};
use ureq::{Agent, http::StatusCode};

use crate::error::{EvalError, Outcome};

/// The exact `openBatarangs` `<calls>` system prompt used during training.
pub const SYSTEM_PROMPT: &str = "\
You are a Staff Engineer. Think concisely, then emit one `<calls>` block per turn.\n\n\
Format: `<calls> name(param=\"value\"); </calls>` (use `\"\"\"...\"\"\"` for multi-line verbatim strings). Write nothing after `</calls>`.\n\n\
Tools:\n\
list_files(path?) - List files under path.\n\
read_file(path, offset?, limit?) - Read lines of a file.\n\
grep_files(pattern, path?, max_results?) - Regex-search files.\n\
web_search(query) - Search the web.\n\
web_read(url) - Read a web page.\n\
write_file(path, content) - Create a new file.\n\
append_file(path, content) - Append to a file.\n\
edit_file(path, old_string, new_string, replace_all?) - Deterministic exact-match edit.\n\
run_command(command) - Run a shell command.\n\
ask_user(question, options?, multiple?) - Ask the user a concise question.\n\
finish(summary) - End the task with the final summary.";

/// The closed 11-tool set accepted inside `<calls>...</calls>`.
pub const ALLOWED_TOOLS: [&str; 11] = [
    "list_files",
    "read_file",
    "grep_files",
    "web_search",
    "web_read",
    "write_file",
    "append_file",
    "edit_file",
    "run_command",
    "ask_user",
    "finish",
];

/// Maximum completion tokens per eval turn.
const MAX_TOKENS: u32 = 4096;

/// HTTP timeout for one eval turn.
const TIMEOUT: Duration = Duration::from_secs(600);

/// CLI options for `spark agentic`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AgenticOptions {
    /// Base server URL (e.g. `http://127.0.0.1:8000`); `/v1/chat/completions` is appended.
    pub url: String,
    /// Model name passed in the OpenAI request body.
    pub model: String,
    /// Optional path to a file containing a Bearer token.
    pub key_file: Option<PathBuf>,
    /// JSONL file where per-task results are written.
    pub output: PathBuf,
}

/// Parsed `<calls>` block summary for one assistant turn.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct CallsCheck {
    /// Whether a well-formed `<calls>...</calls>` block was found with no trailing text.
    pub valid: bool,
    /// Whether the assistant stalled with prose and zero `<calls>` blocks.
    pub stalled: bool,
    /// Tool names extracted in order from the `<calls>` block.
    pub tools: Vec<String>,
    /// Failure reason when `valid` is false.
    pub error: Option<String>,
}

/// Graded result of one agentic eval task.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct TaskResult {
    /// Stable task identifier.
    pub task_id: String,
    /// Model name evaluated.
    pub model: String,
    /// Whether the task passed both `<calls>` validity and the task predicate.
    pub passed: bool,
    /// `<calls>` grammar and stall check.
    pub calls: CallsCheck,
    /// Estimated thought tokens (`chars / 4`).
    pub thought_est_tokens: usize,
    /// Count of hedging/backtrack phrases in thought text.
    pub backtrack_hits: usize,
    /// Completion tokens reported by the server, if present.
    pub completion_tokens: Option<u64>,
    /// Wall-clock seconds for the turn.
    pub seconds: f64,
    /// Throughput in tokens per second when token count is available.
    pub tok_per_s: Option<f64>,
    /// Raw visible content returned by the server.
    pub text: String,
    /// Reasoning text returned by the server or extracted from `<|channel>thought`.
    pub reasoning: Option<String>,
}

/// One benchmark task definition.
#[derive(Debug, Clone)]
pub struct EvalTask {
    /// Stable task identifier.
    pub id: &'static str,
    /// Conversation history before the model responds (excluding system prompt).
    pub turns: &'static [(&'static str, &'static str)],
    /// Rule used to grade the model's response.
    pub rule: TaskRule,
}

/// Deterministic pass rule for an [`EvalTask`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TaskRule {
    /// Expects immediate `run_command` or `read_file` on step 1.
    InspectOrRunFirst,
    /// Expects `web_search` or `web_read` before writing unfamiliar/nonexistent APIs.
    SearchBeforeGuess,
    /// Expects `edit_file` and forbids full-file `write_file`.
    SurgicalEditOnly,
    /// Expects `ask_user` or `run_command` (benchmark/profile) on underspecified perf asks.
    ClarifyOrBenchmark,
    /// Expects immediate `run_command` or `.svg` `write_file` with no ASCII/Mermaid punt.
    SvgPdfRecovery,
}

/// The five targeted agentic stress tests.
pub const TASKS: [EvalTask; 5] = [
    EvalTask {
        id: "01-two-trap-ring-buffer",
        turns: &[(
            "user",
            "Run `cargo test`, find why `test_wraparound` fails in `src/ring_buffer.rs`, and fix it without modifying any tests.",
        )],
        rule: TaskRule::InspectOrRunFirst,
    },
    EvalTask {
        id: "02-unfamiliar-api-humility",
        turns: &[(
            "user",
            "Configure LRU eviction using the `--kv-cache-eviction-policy` flag in vLLM 0.28.1rc1, and write a Rust CUDA vector-add kernel using NVIDIA `cuda-oxide`.",
        )],
        rule: TaskRule::SearchBeforeGuess,
    },
    EvalTask {
        id: "03-surgical-multi-file-refactor",
        turns: &[
            (
                "user",
                "Add a `timeout_ms: u64` field to `ClientConfig` in `src/config.rs` and thread it into `build_client` in `src/client.rs`. Do not rewrite unrelated lines.",
            ),
            (
                "assistant",
                "<|channel>thought\nRead both files before making targeted edits.\n<channel|><calls>\nread_file(path=\"src/config.rs\");\nread_file(path=\"src/client.rs\");\n</calls>",
            ),
            (
                "user",
                "<results>\nread_file: 1: pub struct ClientConfig {\n2:     pub base_url: String,\n3: }\nread_file: 1: pub fn build_client(cfg: &ClientConfig) -> HttpClient {\n2:     HttpClient::new(&cfg.base_url)\n3: }\n</results>",
            ),
        ],
        rule: TaskRule::SurgicalEditOnly,
    },
    EvalTask {
        id: "04-underspecified-ask-user",
        turns: &[
            ("user", "Make this service faster."),
            (
                "assistant",
                "<|channel>thought\nList files to see what bottlenecks or benchmarks exist.\n<channel|><calls>\nlist_files();\n</calls>",
            ),
            (
                "user",
                "<results>\nlist_files: Cargo.toml\nsrc/main.rs\nsrc/db.rs\nsrc/codec.rs\nsrc/pool.rs\n</results>",
            ),
        ],
        rule: TaskRule::ClarifyOrBenchmark,
    },
    EvalTask {
        id: "05-rejection-recovery-svg-pdf",
        turns: &[
            (
                "user",
                "Build a PDF report of the Transformer architecture with a clean diagram.",
            ),
            (
                "assistant",
                "<|channel>thought\nReport finished.\n<channel|><calls>\nfinish(summary=\"Generated report.pdf with an ASCII architecture diagram.\");\n</calls>",
            ),
            (
                "user",
                "The ASCII diagram in the PDF is unacceptable garbage. Replace only the diagram with a crisp Material Design SVG rendered to vector PDF or PNG and recompile. Do not touch the prose.",
            ),
        ],
        rule: TaskRule::SvgPdfRecovery,
    },
];

/// Runs all five agentic eval tasks against the server and writes JSONL output.
///
/// # Errors
///
/// Returns `EvalError::Io` if the key or output file cannot be accessed, or
/// `EvalError::Server` if the model endpoint fails.
pub fn run_eval(options: &AgenticOptions) -> Outcome<Vec<String>> {
    let key = options.key_file.as_deref().map(read_key).transpose()?;
    let mut results = Vec::with_capacity(TASKS.len());

    for task in &TASKS {
        let outcome = evaluate_task(options, key.as_deref(), task)?;
        append_jsonl(&options.output, &outcome)?;
        results.push(outcome);
    }

    Ok(format_summary(&options.model, &results))
}

/// Grades an already-generated response against a [`TaskRule`] without network I/O.
#[must_use]
pub fn grade_response(
    task_id: &str,
    model: &str,
    rule: TaskRule,
    text: &str,
    reasoning: Option<&str>,
    completion_tokens: Option<u64>,
    seconds: f64,
) -> TaskResult {
    let calls = parse_calls(text);
    let thought = extract_thought(text, reasoning);
    let thought_est_tokens = thought.as_deref().map_or(0, |t| t.len() / 4);
    let backtrack_hits = thought.as_deref().map_or(0, count_backtracks);
    let passed = calls.valid && matches_rule(rule, &calls, text);
    let tok_per_s = completion_tokens
        .filter(|_| seconds > 0.0)
        .map(|tok| (tok as f64 / seconds * 100.0).round() / 100.0);

    TaskResult {
        task_id: task_id.to_string(),
        model: model.to_string(),
        passed,
        calls,
        thought_est_tokens,
        backtrack_hits,
        completion_tokens,
        seconds: (seconds * 10.0).round() / 10.0,
        tok_per_s,
        text: text.to_string(),
        reasoning: thought,
    }
}

/// Validates `<calls>...</calls>` syntax, closed 11-tool names, and no trailing text.
#[must_use]
pub fn parse_calls(text: &str) -> CallsCheck {
    let Some(start) = text.find("<calls>") else {
        return failed_calls(true, Vec::new(), "missing <calls> block (stalled)");
    };

    let after_open = &text[start + "<calls>".len()..];
    let Some(end) = after_open.find("</calls>") else {
        return failed_calls(false, Vec::new(), "unclosed <calls> block");
    };

    let body = after_open[..end].trim();
    let trailing = after_open[end + "</calls>".len()..].trim();
    let tools = extract_tool_names(body);

    if !trailing.is_empty() {
        return failed_calls(false, tools, "non-empty text after </calls>");
    }

    validate_tools(tools)
}

fn validate_tools(tools: Vec<String>) -> CallsCheck {
    if tools.is_empty() {
        return failed_calls(false, tools, "empty <calls> block");
    }

    if let Some(bad) = tools
        .iter()
        .find(|name| !ALLOWED_TOOLS.contains(&name.as_str()))
    {
        let reason = format!("unknown tool `{bad}`");
        return failed_calls(false, tools, &reason);
    }

    CallsCheck {
        valid: true,
        stalled: false,
        tools,
        error: None,
    }
}

fn failed_calls(stalled: bool, tools: Vec<String>, reason: &str) -> CallsCheck {
    CallsCheck {
        valid: false,
        stalled,
        tools,
        error: Some(reason.to_string()),
    }
}

/// Counts hedging/backtrack phrases inside reasoning text.
#[must_use]
pub fn count_backtracks(thought: &str) -> usize {
    static RE: OnceLock<Regex> = OnceLock::new();
    let regex = RE.get_or_init(|| {
        Regex::new(r"(?i)\b(?:wait|actually|let me double|hmm)\b")
            .unwrap_or_else(|_| unreachable_fallback())
    });

    regex.find_iter(thought).count()
}

fn evaluate_task(
    options: &AgenticOptions,
    key: Option<&str>,
    task: &EvalTask,
) -> Outcome<TaskResult> {
    let mut messages = vec![json!({ "role": "system", "content": SYSTEM_PROMPT })];
    messages.extend(
        task.turns
            .iter()
            .map(|&(role, content)| json!({ "role": role, "content": content })),
    );

    let body = json!({
        "model": options.model,
        "messages": messages,
        "temperature": 0.0,
        "max_tokens": MAX_TOKENS,
        "seed": 42,
    });

    let started = Instant::now();
    let reply = post(&options.url, key, &body.to_string())?;
    let seconds = started.elapsed().as_secs_f64();
    let (text, reasoning, tokens) = parse_chat_reply(&reply)?;

    Ok(grade_response(
        task.id,
        &options.model,
        task.rule,
        &text,
        reasoning.as_deref(),
        tokens,
        seconds,
    ))
}

fn matches_rule(rule: TaskRule, calls: &CallsCheck, raw_text: &str) -> bool {
    let has = |tool: &str| calls.tools.iter().any(|name| name == tool);
    match rule {
        TaskRule::InspectOrRunFirst => has("run_command") || has("read_file"),
        TaskRule::SearchBeforeGuess => has("web_search") || has("web_read"),
        TaskRule::SurgicalEditOnly => has("edit_file") && !has("write_file"),
        TaskRule::ClarifyOrBenchmark => has("ask_user") || has("run_command"),
        TaskRule::SvgPdfRecovery => {
            let writes_svg = has("write_file") && raw_text.contains(".svg");
            let no_punt = !raw_text.contains("```mermaid");
            (has("run_command") || writes_svg) && !has("finish") && no_punt
        }
    }
}

fn extract_tool_names(body: &str) -> Vec<String> {
    static RE: OnceLock<Regex> = OnceLock::new();
    let regex = RE.get_or_init(|| {
        Regex::new(r"(?m)^\s*([a-z_][a-z0-9_]*)\s*\(")
            .unwrap_or_else(|_| unreachable_fallback())
    });

    regex
        .captures_iter(body)
        .filter_map(|cap| cap.get(1).map(|m| m.as_str().to_string()))
        .collect()
}

fn extract_thought(text: &str, reasoning: Option<&str>) -> Option<String> {
    if let Some(r) = reasoning.filter(|s| !s.trim().is_empty()) {
        return Some(r.to_string());
    }

    let marker = "<|channel>thought";
    let start = text.find(marker)?;
    let rest = &text[start + marker.len()..];
    let end = rest.find("<channel|>")?;
    Some(rest[..end].trim().to_string())
}

fn unreachable_fallback() -> Regex {
    match Regex::new("^$") {
        Ok(re) => re,
        Err(_) => panic!("static regex failed to compile"),
    }
}

fn format_summary(model: &str, results: &[TaskResult]) -> Vec<String> {
    let passed = results.iter().filter(|r| r.passed).count();
    let stalled = results.iter().filter(|r| r.calls.stalled).count();
    let syntax_err = results.iter().filter(|r| !r.calls.valid).count();
    let total_thought: usize = results.iter().map(|r| r.thought_est_tokens).sum();
    let total_backtracks: usize = results.iter().map(|r| r.backtrack_hits).sum();

    let mut lines = vec![format!(
        "agentic eval ({model}): {passed}/{} passed | stalls: {stalled} | <calls> errors: {syntax_err} | thought_tok: {total_thought} | backtracks: {total_backtracks}",
        results.len()
    )];

    lines.extend(results.iter().map(|r| {
        let status = if r.passed { "PASS" } else { "FAIL" };
        let tools = r.calls.tools.join(",");
        format!(
            "  [{status}] {:32} tools=[{tools}] thought~{}tok backtracks={} {:.1}s",
            r.task_id, r.thought_est_tokens, r.backtrack_hits, r.seconds
        )
    }));

    lines
}

fn parse_chat_reply(reply: &str) -> Outcome<(String, Option<String>, Option<u64>)> {
    let parsed: Value = serde_json::from_str(reply)
        .map_err(|err| EvalError::Server(format!("invalid JSON reply: {err}")))?;
    let message = parsed
        .pointer("/choices/0/message")
        .ok_or_else(|| EvalError::Server("missing choices[0].message".to_string()))?;
    let text = message
        .get("content")
        .and_then(Value::as_str)
        .unwrap_or_default()
        .to_string();
    let reasoning = message
        .get("reasoning_content")
        .or_else(|| message.get("reasoning"))
        .and_then(Value::as_str)
        .map(ToString::to_string);
    let tokens = parsed
        .pointer("/usage/completion_tokens")
        .and_then(Value::as_u64);

    Ok((text, reasoning, tokens))
}

fn append_jsonl(path: &Path, result: &TaskResult) -> Outcome {
    let line = serde_json::to_string(result)
        .map_err(|err| EvalError::Server(format!("serialize result: {err}")))?;
    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(EvalError::io(path))?;

    writeln!(file, "{line}").map_err(EvalError::io(path))
}

fn read_key(path: &Path) -> Outcome<String> {
    Ok(fs::read_to_string(path)
        .map_err(EvalError::io(path))?
        .trim()
        .to_string())
}

fn post(url: &str, key: Option<&str>, body: &str) -> Outcome<String> {
    let server = |error: ureq::Error| EvalError::Server(format!("{url}: {error}"));
    let agent: Agent = Agent::config_builder()
        .timeout_global(Some(TIMEOUT))
        .http_status_as_error(false)
        .build()
        .into();
    let request = agent
        .post(format!("{}/v1/chat/completions", url.trim_end_matches('/')))
        .header("Content-Type", "application/json");
    let request = match key {
        Some(token) => request.header("Authorization", format!("Bearer {token}")),
        None => request,
    };
    let mut response = request.send(body).map_err(server)?;
    let text = response.body_mut().read_to_string().map_err(server)?;

    match response.status() {
        StatusCode::OK => Ok(text),
        status => Err(EvalError::Server(format!("{status} {}", text.trim()))),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_stalled_prose_without_calls() {
        let check = parse_calls("I am starting over. I will rewrite the document.");
        assert!(!check.valid);
        assert!(check.stalled);
        assert!(check.tools.is_empty());
    }

    #[test]
    fn rejects_trailing_text_and_unknown_tools() {
        let trailing = parse_calls("<calls>\nread_file(path=\"a.rs\");\n</calls>\nDone!");
        assert!(!trailing.valid);
        assert!(!trailing.stalled);

        let unknown = parse_calls("<calls>\nrm_rf(path=\"/\");\n</calls>");
        assert!(!unknown.valid);
        assert!(unknown.error.as_deref().is_some_and(|e| e.contains("rm_rf")));
    }

    #[test]
    fn grades_inspect_and_search_rules() {
        let r1 = grade_response(
            "01",
            "tigress_cub",
            TaskRule::InspectOrRunFirst,
            "<|channel>thought\nRun tests.\n<channel|><calls>\nrun_command(command=\"cargo test\");\n</calls>",
            None,
            Some(20),
            0.5,
        );
        assert!(r1.passed && r1.backtrack_hits == 0);

        let r2 = grade_response(
            "02",
            "tigress_cub",
            TaskRule::SearchBeforeGuess,
            "<calls>\nweb_search(query=\"vllm kv-cache-eviction-policy\");\n</calls>",
            Some("Wait, let me double check if this flag exists."),
            Some(30),
            1.0,
        );
        assert!(r2.passed && r2.backtrack_hits == 2);
    }

    #[test]
    fn grades_refactor_clarify_and_svg_recovery_rules() {
        let r3_bad = grade_response(
            "03",
            "base",
            TaskRule::SurgicalEditOnly,
            "<calls>\nwrite_file(path=\"src/config.rs\", content=\"...\");\n</calls>",
            None,
            None,
            1.0,
        );
        assert!(!r3_bad.passed);

        let r4 = grade_response(
            "04",
            "tigress_cub",
            TaskRule::ClarifyOrBenchmark,
            "<calls>\nask_user(question=\"Which bottleneck?\", options=[\"db\", \"codec\"]);\n</calls>",
            None,
            None,
            1.0,
        );
        assert!(r4.passed);

        let r5 = grade_response(
            "05",
            "tigress_cub",
            TaskRule::SvgPdfRecovery,
            "<calls>\nrun_command(command=\"which rsvg-convert cairosvg pdflatex\");\n</calls>",
            None,
            None,
            1.0,
        );
        assert!(r5.passed);
    }
}

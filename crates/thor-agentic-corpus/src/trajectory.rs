//! Markdown trajectory parser and Gemma 4 training-sequence serializer.
//!
//! Each `.md` file contains YAML frontmatter (`id`, `category`, `tags`) followed by alternating
//! `### User`, `### Thought`, `### Calls`, and `### Results` sections. Every `### Thought` must
//! be paired immediately with a `### Calls` block validated by [`crate::call_block::parse_and_validate`],
//! and every `### Results` section must be wrapped in `<results>...</results>` so loss-masking
//! trainers treat tool observations as unmasked user context.

use std::fs;
use std::path::Path;

use serde::Serialize;

use crate::call_block::parse_and_validate;
use crate::error::{CorpusError, CorpusResult};

/// Minimal system prompt declaring the `<calls>` contract and closed 11-tool signatures.
///
/// Behavioral policy (concise chain-of-thought, version checking, workspace hygiene, and
/// deterministic editing) is encoded in the training trajectories rather than prompt prose.
pub const SYSTEM_PROMPT: &str = "\
You are a Staff Engineer. Think concisely, then emit one `<calls>` block per turn.

Format: `<calls> name(param=\"value\"); </calls>` (use `\"\"\"...\"\"\"` for multi-line verbatim strings). Write nothing after `</calls>`.

Tools:
list_files(path?) - List files under path.
read_file(path, offset?, limit?) - Read lines of a file.
grep_files(pattern, path?, max_results?) - Regex-search files.
web_search(query) - Search the web.
web_read(url) - Read a web page.
write_file(path, content) - Create a new file.
append_file(path, content) - Append to a file.
edit_file(path, old_string, new_string, replace_all?) - Deterministic exact-match edit.
run_command(command) - Run a shell command.
ask_user(question, options?, multiple?) - Ask the user a concise question.
finish(summary) - End the task with the final summary.";

/// A single model-agnostic conversation turn serialized inside [`TrajectoryRecord::messages`].
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct TurnMessage {
    /// Speaker role: `"system"`, `"user"` (including `<results>` tool observations), or `"assistant"`.
    pub role: String,
    /// Concise internal reasoning emitted prior to `<calls>`; omitted for non-assistant turns.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub thought: Option<String>,
    /// Visible turn payload (`<calls>` block, `<results>` block, or user prompt).
    pub content: String,
}

/// A validated multi-turn trajectory exported as one line of JSONL.
///
/// Both portable `messages` and pre-rendered Gemma 4 `text` are included so the same artifact
/// supports downstream re-templating on Hugging Face and zero-preprocessing fine-tuning.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct TrajectoryRecord {
    /// Stable identifier from YAML frontmatter, defaulting to the source filename stem.
    pub id: String,
    /// Provenance label identifying hand-crafted multi-turn agentic trajectories.
    pub source: String,
    /// Primary engineering or epistemic category (for example `intellectual-humility`).
    pub category: String,
    /// Fine-grained domain and modality tags (for example `rust`, `ask-user`, `svg-diagram`).
    pub tags: Vec<String>,
    /// Ordered conversation turns starting with [`SYSTEM_PROMPT`].
    pub messages: Vec<TurnMessage>,
    /// Exact Gemma 4 sequence with `<|turn>model` and `<|channel>thought` delimiters.
    pub text: String,
}

/// Output of compiling a single trajectory Markdown file, paired with validation counts.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BuiltTrajectory {
    /// Validated record ready for JSONL serialization.
    pub record: TrajectoryRecord,
    /// Number of typed [`crate::call_block::ToolCall`] invocations verified in this trajectory.
    pub validated_calls: usize,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum SectionKind {
    User,
    Thought,
    Calls,
    Results,
}

#[derive(Default)]
struct Frontmatter {
    id: Option<String>,
    category: Option<String>,
    tags: Vec<String>,
}

/// Reads, validates, and renders a single Markdown trajectory file at `path`.
///
/// # Errors
///
/// Returns [`CorpusError::Io`] if `path` cannot be read, [`CorpusError::Trajectory`] if
/// frontmatter or section pairing is invalid, or [`CorpusError::CallSyntax`] /
/// [`CorpusError::ToolSchema`] if any embedded `<calls>` block fails LL(1) validation.
pub fn build_trajectory(path: &Path) -> CorpusResult<BuiltTrajectory> {
    let raw = fs::read_to_string(path).map_err(|source| CorpusError::Io {
        path: path.to_path_buf(),
        source,
    })?;
    let (meta, body) = parse_frontmatter(&raw, path)?;
    let sections = parse_sections(body, path)?;
    assemble_trajectory(path, meta, &sections)
}

fn traj_err(path: &Path, detail: impl Into<String>) -> CorpusError {
    CorpusError::Trajectory {
        path: path.to_path_buf(),
        detail: detail.into(),
    }
}

fn parse_frontmatter<'a>(raw: &'a str, path: &Path) -> CorpusResult<(Frontmatter, &'a str)> {
    let after_open = raw
        .strip_prefix("---\n")
        .ok_or_else(|| traj_err(path, "missing opening YAML frontmatter `---`"))?;
    let (header, body) = after_open
        .split_once("\n---\n")
        .ok_or_else(|| traj_err(path, "missing closing YAML frontmatter `---`"))?;

    let mut meta = Frontmatter::default();
    for line in header.lines().map(str::trim).filter(|l| !l.is_empty()) {
        let (key, value) = line
            .split_once(':')
            .ok_or_else(|| traj_err(path, format!("malformed frontmatter line `{line}`")))?;
        apply_meta_field(&mut meta, key.trim(), value.trim());
    }
    Ok((meta, body))
}

fn apply_meta_field(meta: &mut Frontmatter, key: &str, value: &str) {
    match key {
        "id" => meta.id = Some(value.to_string()),
        "category" => meta.category = Some(value.to_string()),
        "tags" => meta.tags = parse_tag_list(value),
        _ => {}
    }
}

fn parse_tag_list(raw: &str) -> Vec<String> {
    raw.trim_start_matches('[')
        .trim_end_matches(']')
        .split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(str::to_string)
        .collect()
}

fn parse_sections(body: &str, path: &Path) -> CorpusResult<Vec<(SectionKind, String)>> {
    let mut sections = Vec::new();
    let mut current: Option<(SectionKind, Vec<&str>)> = None;

    for line in body.lines() {
        match (match_heading(line), &mut current) {
            (Some(next), prev) => {
                if let Some((kind, lines)) = prev.replace((next, Vec::new())) {
                    sections.push((kind, lines.join("\n").trim().to_string()));
                }
            }
            (None, Some((_, lines))) => lines.push(line),
            (None, None) => {}
        }
    }

    if let Some((kind, lines)) = current {
        sections.push((kind, lines.join("\n").trim().to_string()));
    }
    match sections.is_empty() {
        true => Err(traj_err(
            path,
            "no `### User / Thought / Calls / Results` sections found",
        )),
        false => Ok(sections),
    }
}

fn match_heading(line: &str) -> Option<SectionKind> {
    match line.trim() {
        "### User" => Some(SectionKind::User),
        "### Thought" => Some(SectionKind::Thought),
        "### Calls" => Some(SectionKind::Calls),
        "### Results" => Some(SectionKind::Results),
        _ => None,
    }
}

fn assemble_trajectory(
    path: &Path,
    meta: Frontmatter,
    sections: &[(SectionKind, String)],
) -> CorpusResult<BuiltTrajectory> {
    let mut messages = vec![TurnMessage {
        role: "system".to_string(),
        thought: None,
        content: SYSTEM_PROMPT.to_string(),
    }];
    let mut gemma = format!("<bos><|turn>system\n{SYSTEM_PROMPT}<turn|>\n");
    let validated_calls = append_turns(path, sections, &mut messages, &mut gemma)?;
    let fallback_id = path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("trajectory")
        .to_string();

    Ok(BuiltTrajectory {
        record: TrajectoryRecord {
            id: meta.id.unwrap_or(fallback_id),
            source: "handcrafted:agentic".to_string(),
            category: meta.category.unwrap_or_else(|| "uncategorized".to_string()),
            tags: meta.tags,
            messages,
            text: gemma,
        },
        validated_calls,
    })
}

fn append_turns(
    path: &Path,
    sections: &[(SectionKind, String)],
    messages: &mut Vec<TurnMessage>,
    gemma: &mut String,
) -> CorpusResult<usize> {
    let mut total_calls = 0usize;
    let mut iter = sections.iter();
    while let Some((kind, content)) = iter.next() {
        match kind {
            SectionKind::User => push_user_turn(messages, gemma, content),
            SectionKind::Results => push_results_turn(path, messages, gemma, content)?,
            SectionKind::Thought => match iter.next() {
                Some((SectionKind::Calls, calls_text)) => {
                    total_calls += push_model_turn(messages, gemma, content, calls_text)?;
                }
                _ => {
                    return Err(traj_err(
                        path,
                        "`### Thought` must be followed by `### Calls`",
                    ));
                }
            },
            SectionKind::Calls => {
                return Err(traj_err(
                    path,
                    "unexpected `### Calls` without preceding `### Thought`",
                ));
            }
        }
    }
    Ok(total_calls)
}

fn push_results_turn(
    path: &Path,
    messages: &mut Vec<TurnMessage>,
    gemma: &mut String,
    content: &str,
) -> CorpusResult<()> {
    match content.starts_with("<results>") && content.ends_with("</results>") {
        true => {
            push_user_turn(messages, gemma, content);
            Ok(())
        }
        false => Err(traj_err(
            path,
            "Results section must wrap `<results>...</results>`",
        )),
    }
}

fn push_model_turn(
    messages: &mut Vec<TurnMessage>,
    gemma: &mut String,
    thought: &str,
    calls_text: &str,
) -> CorpusResult<usize> {
    let parsed = parse_and_validate(calls_text)?;
    messages.push(TurnMessage {
        role: "assistant".to_string(),
        thought: Some(thought.to_string()),
        content: calls_text.to_string(),
    });
    gemma.push_str(&format!(
        "<|turn>model\n<|channel>thought\n{thought}\n<channel|>{calls_text}<turn|>\n"
    ));
    Ok(parsed.len())
}

fn push_user_turn(messages: &mut Vec<TurnMessage>, gemma: &mut String, content: &str) {
    messages.push(TurnMessage {
        role: "user".to_string(),
        thought: None,
        content: content.to_string(),
    });
    gemma.push_str(&format!("<|turn>user\n{content}<turn|>\n"));
}

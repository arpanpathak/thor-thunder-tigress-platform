//! Trajectory Markdown parser and Gemma 4 JSONL serializer.

use std::fs;
use std::path::Path;

use serde::Serialize;

use crate::call_block::parse_and_validate;
use crate::error::{CorpusError, CorpusResult};

/// Lean Staff Engineer system prompt shared across exported trajectories.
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

/// One structured conversation turn exported in JSONL.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct TurnMessage {
    /// Conversation role (`system`, `user`, or `assistant`).
    pub role: String,
    /// Optional chain-of-thought reasoning emitted by the model.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub thought: Option<String>,
    /// Turn content (`<calls>` block, `<results>` payload, or prose).
    pub content: String,
}

/// Complete validated trajectory record serialized as one JSONL row.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct TrajectoryRecord {
    /// Unique identifier from frontmatter or filename stem.
    pub id: String,
    /// Provenance tag (`handcrafted:agentic`).
    pub source: String,
    /// Primary engineering category.
    pub category: String,
    /// Fine-grained topic and modality tags.
    pub tags: Vec<String>,
    /// Portable structured conversation turns.
    pub messages: Vec<TurnMessage>,
    /// Pre-rendered Gemma 4 training sequence with thought channels.
    pub text: String,
}

/// Summary statistics returned after parsing one trajectory file.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BuiltTrajectory {
    /// Serialized record ready for JSONL output.
    pub record: TrajectoryRecord,
    /// Total number of LL(1)-validated tool calls inside the trajectory.
    pub validated_calls: usize,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum SectionKind {
    User,
    Thought,
    Calls,
    Results,
}

struct Frontmatter {
    id: Option<String>,
    category: Option<String>,
    tags: Vec<String>,
}

/// Parses, validates, and renders a single trajectory Markdown file.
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
    let Some(after_open) = raw.strip_prefix("---\n") else {
        return Err(traj_err(path, "missing opening YAML frontmatter `---`"));
    };
    let Some((header, body)) = after_open.split_once("\n---\n") else {
        return Err(traj_err(path, "missing closing YAML frontmatter `---`"));
    };

    let mut meta = Frontmatter {
        id: None,
        category: None,
        tags: Vec::new(),
    };
    for line in header.lines().map(str::trim).filter(|l| !l.is_empty()) {
        let Some((key, value)) = line.split_once(':') else {
            return Err(traj_err(path, format!("malformed frontmatter line `{line}`")));
        };
        let val = value.trim();
        match key.trim() {
            "id" => meta.id = Some(val.to_string()),
            "category" => meta.category = Some(val.to_string()),
            "tags" => meta.tags = parse_tag_list(val),
            _ => {}
        }
    }
    Ok((meta, body))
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
    let mut sections: Vec<(SectionKind, String)> = Vec::new();
    let mut current: Option<(SectionKind, Vec<&str>)> = None;

    for line in body.lines() {
        if let Some(next_kind) = match_heading(line) {
            if let Some((kind, lines)) = current.take() {
                sections.push((kind, lines.join("\n").trim().to_string()));
            }
            current = Some((next_kind, Vec::new()));
        } else if let Some((_, lines)) = current.as_mut() {
            lines.push(line);
        }
    }

    if let Some((kind, lines)) = current {
        sections.push((kind, lines.join("\n").trim().to_string()));
    }
    if sections.is_empty() {
        return Err(traj_err(path, "no `### User / Thought / Calls / Results` sections found"));
    }
    Ok(sections)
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
            SectionKind::Thought => {
                let Some((SectionKind::Calls, calls_text)) = iter.next() else {
                    return Err(traj_err(path, "`### Thought` must be followed by `### Calls`"));
                };
                total_calls += push_model_turn(messages, gemma, content, calls_text)?;
            }
            SectionKind::Calls => {
                return Err(traj_err(path, "unexpected `### Calls` without preceding `### Thought`"));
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
    if !(content.starts_with("<results>") && content.ends_with("</results>")) {
        return Err(traj_err(path, "Results section must wrap `<results>...</results>`"));
    }
    push_user_turn(messages, gemma, content);
    Ok(())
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

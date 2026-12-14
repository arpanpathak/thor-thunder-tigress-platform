//! LL(1)-validated agentic chain-of-thought dataset compiler and exporter.

pub mod call_block;
pub mod error;
pub mod trajectory;

use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};

use crate::error::{CorpusError, CorpusResult};
use crate::trajectory::{BuiltTrajectory, build_trajectory};

/// Compiles and validates every trajectory `.md` file in `input_dir`, writing JSONL to `output_path`.
pub fn build_directory(input_dir: &Path, output_path: &Path) -> CorpusResult<Vec<BuiltTrajectory>> {
    let mut paths = collect_markdown_files(input_dir)?;
    paths.sort();

    let built: Vec<BuiltTrajectory> = paths
        .iter()
        .map(|path| build_trajectory(path))
        .collect::<CorpusResult<_>>()?;

    if let Some(parent) = output_path.parent() {
        fs::create_dir_all(parent).map_err(|source| CorpusError::Io {
            path: parent.to_path_buf(),
            source,
        })?;
    }

    let file = File::create(output_path).map_err(|source| CorpusError::Io {
        path: output_path.to_path_buf(),
        source,
    })?;
    let mut writer = BufWriter::new(file);
    for item in &built {
        serde_json::to_writer(&mut writer, &item.record)?;
        writeln!(writer).map_err(|source| CorpusError::Io {
            path: output_path.to_path_buf(),
            source,
        })?;
    }
    writer.flush().map_err(|source| CorpusError::Io {
        path: output_path.to_path_buf(),
        source,
    })?;

    Ok(built)
}

fn collect_markdown_files(dir: &Path) -> CorpusResult<Vec<PathBuf>> {
    let entries = fs::read_dir(dir).map_err(|source| CorpusError::Io {
        path: dir.to_path_buf(),
        source,
    })?;
    let mut files = Vec::new();
    for entry in entries {
        let entry = entry.map_err(|source| CorpusError::Io {
            path: dir.to_path_buf(),
            source,
        })?;
        let path = entry.path();
        let is_md = path.extension().is_some_and(|ext| ext == "md");
        let is_readme = path.file_name().is_some_and(|name| name == "README.md");
        if is_md && !is_readme {
            files.push(path);
        }
    }
    Ok(files)
}

#[cfg(test)]
mod tests {
    use super::build_directory;
    use super::call_block::{ToolCall, parse_and_validate};
    use super::error::CorpusError;
    use super::trajectory::build_trajectory;
    use std::env;
    use std::fs;
    use std::path::Path;

    #[test]
    fn parses_read_and_write_tool_variants() -> Result<(), CorpusError> {
        let block = concat!(
            "<calls>\n",
            "list_files();\n",
            "read_file(path=\"a.rs\", offset=1, limit=50, max_chars=-1);\n",
            "grep_files(pattern=\"fn\\tmain\\n\\\"\\\\\", path=\"src\", max_results=5);\n",
            "web_search(query=\"q\");\n",
            "web_read(url=\"https://example.com\");\n",
            "write_file(path=\"n.rs\", content=\"\"\"line1\nline2\"\"\");\n",
            "append_file(path=\"n.rs\", content=\"tail\");\n",
            "edit_file(path=\"n.rs\", old_string=\"a\", new_string=\"b\", replace_all=true);\n",
            "</calls>"
        );
        let calls = parse_and_validate(block)?;
        assert_eq!(calls.len(), 8);
        assert!(matches!(
            calls.first(),
            Some(ToolCall::ListFiles { path: None })
        ));
        assert!(matches!(
            calls.get(7),
            Some(ToolCall::EditFile {
                replace_all: true,
                ..
            })
        ));
        Ok(())
    }

    #[test]
    fn parses_control_tool_variants() -> Result<(), CorpusError> {
        let block = concat!(
            "<calls>\n",
            "run_command(command=\"cargo test\");\n",
            "ask_user(question=\"ok?\", options=[\"y\", \"n\",], multiple=false);\n",
            "finish(summary=\"done\");\n",
            "</calls>"
        );
        let calls = parse_and_validate(block)?;
        assert_eq!(calls.len(), 3);
        assert!(matches!(
            calls.get(1),
            Some(ToolCall::AskUser {
                multiple: false,
                ..
            })
        ));
        Ok(())
    }

    #[test]
    fn rejects_syntax_and_escape_errors() {
        let invalid = [
            "web_search(query=\"q\");</calls>",
            "<calls>\nweb_search(query=\"q\");",
            "<calls>\nweb_search(query=\"q\");\n</calls> trailing",
            "<calls>\n</calls>",
            "<calls>\n123();\n</calls>",
            "<calls>\nweb_search query=\"q\");\n</calls>",
            "<calls>\nweb_search(query \"q\");\n</calls>",
            "<calls>\nweb_search(query=\"q\" extra=\"x\");\n</calls>",
            "<calls>\nweb_search(query=@);\n</calls>",
            "<calls>\nweb_search(query=\"\"\"unterminated);\n</calls>",
            "<calls>\nweb_search(query=\"unterminated);\n</calls>",
            "<calls>\nweb_search(query=\"\\x\");\n</calls>",
            "<calls>\nweb_search(query=\"\\",
            "<calls>\nask_user(question=\"q\", options=[\"a\" \"b\"]);\n</calls>",
            "<calls>\nread_file(path=\"a\", offset=-);\n</calls>",
            "<calls>\nread_file(path=\"a\", offset=9999999999999999999999999);\n</calls>",
        ];
        for case in invalid {
            assert!(
                parse_and_validate(case).is_err(),
                "expected err for: {case}"
            );
        }
    }

    #[test]
    fn rejects_schema_and_type_errors() {
        let invalid = [
            "<calls>\nunknown_tool(x=\"1\");\n</calls>",
            "<calls>\nweb_search(query=\"q\", bogus=\"1\");\n</calls>",
            "<calls>\nweb_search();\n</calls>",
            "<calls>\nweb_search(query=42);\n</calls>",
            "<calls>\nread_file(path=\"a\", offset=\"bad\");\n</calls>",
            "<calls>\nedit_file(path=\"a\", old_string=\"x\", new_string=\"y\", replace_all=\"yes\");\n</calls>",
            "<calls>\nask_user(question=\"q\", options=\"not-a-list\");\n</calls>",
            "<calls>\nask_user(question=\"q\", options=[1, 2]);\n</calls>",
        ];
        for case in invalid {
            assert!(
                parse_and_validate(case).is_err(),
                "expected err for: {case}"
            );
        }
        assert!(
            parse_and_validate("<calls>\nask_user(question=\"q\", options=[]);\n</calls>").is_ok()
        );
    }

    fn io_err(path: &Path, source: std::io::Error) -> CorpusError {
        CorpusError::Io {
            path: path.to_path_buf(),
            source,
        }
    }

    fn reset_dir(dir: &Path) -> Result<(), CorpusError> {
        if dir.exists() {
            fs::remove_dir_all(dir).map_err(|e| io_err(dir, e))?;
        }
        fs::create_dir_all(dir).map_err(|e| io_err(dir, e))
    }

    #[test]
    fn rejects_malformed_trajectories() -> Result<(), CorpusError> {
        let dir = env::temp_dir().join("thor_agentic_bad_traj_test");
        reset_dir(&dir)?;

        let bad_cases = [
            "no frontmatter",
            "---\nid: x\nno closing",
            "---\nbadline\n---\n### User\nhi\n",
            "---\nid: x\nextra: ignored\n---\nno headings",
            "---\nid: x\n---\n### Thought\nonly thought\n",
            "---\nid: x\n---\n### Calls\n<calls>finish(summary=\"x\");</calls>\n",
            "---\nid: x\n---\n### Results\nmissing tags\n",
        ];

        for (i, content) in bad_cases.iter().enumerate() {
            let p = dir.join(format!("bad_{i}.md"));
            fs::write(&p, content).map_err(|e| io_err(&p, e))?;
            assert!(build_trajectory(&p).is_err());
            fs::remove_file(&p).map_err(|e| io_err(&p, e))?;
        }

        fs::remove_dir_all(&dir).map_err(|e| io_err(&dir, e))
    }

    #[test]
    fn builds_directory_and_skips_readme() -> Result<(), CorpusError> {
        let dir = env::temp_dir().join("thor_agentic_dir_ok_test");
        reset_dir(&dir)?;

        for (name, body) in [
            ("README.md", "# ignored"),
            ("notes.txt", "ignored"),
            (
                "01-valid.md",
                "---\ncategory: test\ntags: [a, b]\n---\n\n### User\nhi\n\n### Thought\ncheck\n\n### Calls\n<calls>\nlist_files();\n</calls>\n\n### Results\n<results>\nok\n</results>\n",
            ),
        ] {
            let p = dir.join(name);
            fs::write(&p, body).map_err(|e| io_err(&p, e))?;
        }

        let out_jsonl = dir.join("nested/train.jsonl");
        let built = build_directory(&dir, &out_jsonl)?;

        assert_eq!(built.len(), 1);
        assert!(out_jsonl.is_file());
        assert!(build_directory(&dir.join("missing"), &out_jsonl).is_err());

        fs::remove_dir_all(&dir).map_err(|e| io_err(&dir, e))
    }

    #[test]
    fn validates_canonical_repository_examples() -> Result<(), CorpusError> {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../train/agentic");
        let built = build_trajectory(&dir.join("01-cuda-oxide-search-and-ask.md"))?;
        assert_eq!(built.validated_calls, 11);
        assert!(built.record.text.contains("<|channel>thought"));
        Ok(())
    }
}

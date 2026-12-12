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
    use super::call_block::{ToolCall, parse_and_validate};
    use super::trajectory::build_trajectory;
    use std::path::Path;

    #[test]
    fn parses_verbatim_and_list_arguments() -> Result<(), super::error::CorpusError> {
        let block = concat!(
            "<calls>\n",
            "ask_user(question=\"Where?\", options=[\"a\", \"b\"]);\n",
            "edit_file(path=\"src/lib.rs\", old_string=\"\"\"fn a() {}\"\"\", new_string=\"\"\"fn b() {}\"\"\");\n",
            "</calls>"
        );
        let calls = parse_and_validate(block)?;
        assert_eq!(calls.len(), 2);
        assert!(matches!(calls.first(), Some(ToolCall::AskUser { .. })));
        assert!(matches!(calls.get(1), Some(ToolCall::EditFile { .. })));
        Ok(())
    }

    #[test]
    fn rejects_unknown_tool_and_extra_args() {
        assert!(parse_and_validate("<calls>\nunknown_tool(x=\"1\");\n</calls>").is_err());
        assert!(
            parse_and_validate("<calls>\nweb_search(query=\"q\", bogus=\"1\");\n</calls>").is_err()
        );
        assert!(parse_and_validate("<calls>\n</calls>").is_err());
    }

    #[test]
    fn validates_canonical_repository_examples() -> Result<(), super::error::CorpusError> {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../train/agentic");
        let built = build_trajectory(&dir.join("01-cuda-oxide-search-and-ask.md"))?;
        assert_eq!(built.validated_calls, 11);
        assert!(built.record.text.contains("<|channel>thought"));
        Ok(())
    }
}

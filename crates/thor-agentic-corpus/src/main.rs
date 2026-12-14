//! CLI entry point for validating and exporting agentic CoT trajectories.

use std::env;
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use thor_agentic_corpus::build_directory;
use thor_agentic_corpus::error::{CorpusError, CorpusResult};
use thor_agentic_corpus::trajectory::BuiltTrajectory;

fn main() -> ExitCode {
    run_with_args(env::args().skip(1), &mut io::stdout(), &mut io::stderr())
}

fn run_with_args(
    mut args: impl Iterator<Item = String>,
    out: &mut impl Write,
    err: &mut impl Write,
) -> ExitCode {
    let input_dir = args
        .next()
        .map_or_else(|| PathBuf::from("train/agentic"), PathBuf::from);
    let output_path = args
        .next()
        .map_or_else(|| input_dir.join("dist/train.jsonl"), PathBuf::from);

    match build_directory(&input_dir, &output_path) {
        Ok(built) => match write_summary(&built, &output_path, out) {
            Ok(()) => ExitCode::SUCCESS,
            Err(_) => ExitCode::FAILURE,
        },
        Err(error) => {
            drop(writeln!(err, "error: {error}"));
            ExitCode::FAILURE
        }
    }
}

fn write_summary(
    built: &[BuiltTrajectory],
    out_path: &Path,
    out: &mut impl Write,
) -> CorpusResult<()> {
    let total_calls: usize = built.iter().map(|b| b.validated_calls).sum();
    let map_io = |source: io::Error| CorpusError::Io {
        path: out_path.to_path_buf(),
        source,
    };

    for item in built {
        writeln!(
            out,
            "OK  {}: {} messages, {} validated calls",
            item.record.id,
            item.record.messages.len(),
            item.validated_calls
        )
        .map_err(map_io)?;
    }

    writeln!(
        out,
        "\nWrote {} trajectories ({total_calls} typed tool calls) -> {}",
        built.len(),
        out_path.display()
    )
    .map_err(map_io)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn io_err(path: &Path, source: io::Error) -> CorpusError {
        CorpusError::Io {
            path: path.to_path_buf(),
            source,
        }
    }

    #[test]
    fn cli_writes_summary_and_returns_success() -> CorpusResult<()> {
        let dir = env::temp_dir().join("thor_agentic_cli_ok");
        if dir.exists() {
            fs::remove_dir_all(&dir).map_err(|e| io_err(&dir, e))?;
        }
        fs::create_dir_all(&dir).map_err(|e| io_err(&dir, e))?;

        let out_file = dir.join("out.jsonl");
        let sample_path = dir.join("01-sample.md");
        let sample = "---\nid: cli-ok\ncategory: test\ntags: [rust]\n---\n\n### User\nhi\n\n### Thought\ndone\n\n### Calls\n<calls>\nfinish(summary=\"ok\");\n</calls>\n";
        fs::write(&sample_path, sample).map_err(|e| io_err(&sample_path, e))?;

        let mut stdout = Vec::new();
        let mut stderr = Vec::new();
        let args = [
            dir.to_string_lossy().into_owned(),
            out_file.to_string_lossy().into_owned(),
        ];

        let code = run_with_args(args.into_iter(), &mut stdout, &mut stderr);

        assert_eq!(code, ExitCode::SUCCESS);
        let text = String::from_utf8_lossy(&stdout);
        assert!(text.contains("OK  cli-ok"));
        assert!(text.contains("Wrote 1 trajectories"));
        assert!(stderr.is_empty());

        fs::remove_dir_all(&dir).map_err(|e| io_err(&dir, e))
    }

    #[test]
    fn cli_reports_error_on_missing_directory() {
        let mut stdout = Vec::new();
        let mut stderr = Vec::new();
        let args = ["/nonexistent/thor-agentic-corpus-missing".to_string()];

        let code = run_with_args(args.into_iter(), &mut stdout, &mut stderr);

        assert_eq!(code, ExitCode::FAILURE);
        assert!(stdout.is_empty());
        assert!(String::from_utf8_lossy(&stderr).contains("error:"));
    }
}

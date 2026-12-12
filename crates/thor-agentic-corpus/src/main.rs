//! CLI entry point for validating and exporting agentic CoT trajectories.

use std::env;
use std::path::PathBuf;
use std::process::ExitCode;

use thor_agentic_corpus::build_directory;

fn main() -> ExitCode {
    let mut args = env::args().skip(1);
    let input_dir = args
        .next()
        .map_or_else(|| PathBuf::from("train/agentic"), PathBuf::from);
    let output_path = args
        .next()
        .map_or_else(|| input_dir.join("dist/train.jsonl"), PathBuf::from);

    match build_directory(&input_dir, &output_path) {
        Ok(built) => {
            print_summary(&built, &output_path);
            ExitCode::SUCCESS
        }
        Err(err) => {
            eprintln!("error: {err}");
            ExitCode::FAILURE
        }
    }
}

fn print_summary(
    built: &[thor_agentic_corpus::trajectory::BuiltTrajectory],
    out: &std::path::Path,
) {
    let total_calls: usize = built.iter().map(|b| b.validated_calls).sum();
    for item in built {
        println!(
            "OK  {}: {} messages, {} validated calls",
            item.record.id,
            item.record.messages.len(),
            item.validated_calls
        );
    }
    println!(
        "\nWrote {} trajectories ({total_calls} typed tool calls) -> {}",
        built.len(),
        out.display()
    );
}

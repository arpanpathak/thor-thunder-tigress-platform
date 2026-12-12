---
license: apache-2.0
task_categories:
  - text-generation
language:
  - en
tags:
  - agentic
  - chain-of-thought
  - tool-use
  - rust
  - cuda-oxide
  - gemma-4
  - openbatrangs
pretty_name: Sovereign Agent Concise CoT & Typed Call-Block Dataset
---

# Sovereign Agent CoT Dataset (`train/agentic/`)

Hand-crafted, KISS multi-turn agentic coding trajectories for fine-tuning local models (starting with **Gemma 4 26B-A4B**) to reason concisely, admit ignorance, search documentation before guessing, respect workspace hygiene with `ask_user`, and write idiomatic, low-cognitive-complexity Rust.

## Design principles

1. **Concise Chain-of-Thought (`<|channel>thought`):** 1–4 short sentences per turn. Decide the next tool call and stop thinking. No second-guessing or gaslighting the user.
2. **Honest unknown → Search first:** When an API, crate, or CLI is unfamiliar (e.g. NVIDIA `cuda-oxide`), admit it and call `web_search` + `web_read` before touching files.
3. **Workspace hygiene via `ask_user`:** Inspect the workspace before scaffolding. Never pollute an existing repository; ask the user with concrete `options`.
4. **Typed LL(1) `<calls>` blocks:** Every tool invocation uses the `openbatrangs` programming-language call grammar (`name(param="value");` with `"""..."""` verbatim strings) over the closed 11-tool set (`enum Tool`).
5. **Idiomatic, low-complexity Rust:** Every Rust snippet passes all five `spark` rules — no `unwrap`/`expect`, typed error enums or `anyhow`, `///` doc comments on `pub` items, no comments inside function bodies, and no index loops.

## Authoring format (KISS Markdown)

Each `.md` file in `train/agentic/` holds one multi-turn conversation:

```markdown
---
id: 01-example
category: search-and-ask
tags: [cuda-oxide, web-search, ask-user, rust]
---

### User
...

### Thought
...

### Calls
<calls>
...
</calls>

### Results
<results>
...
</results>
```

## Build, validate, and export

```bash
cargo run -p thor-agentic-corpus -- train/agentic
```

This validates every `<calls>` block against the LL(1) grammar and closed 11-tool set, checks embedded Rust code with `target/release/spark` (when available), and writes `train/agentic/dist/train.jsonl`.

Each JSONL line includes:
- `id`, `category`, `tags`
- `messages`: portable structured turns (`role`, `thought`, `content`) for any model on Hugging Face
- `text`: exact Gemma 4 `<bos><|turn>...<|channel>thought...<channel|><calls>...</calls><turn|>` format ready for `gemma-finetune`

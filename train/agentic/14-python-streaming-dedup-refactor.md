---
id: 14-python-streaming-dedup-refactor
category: perf-refactor
tags: [python, performance, streaming, typing, edit-file]
---

### User
`scripts/dedup_jsonl.py` OOMs and takes forever on 2M-line datasets. Make it streaming, $O(n)$, and pass `mypy --strict`.

### Thought
Read `scripts/dedup_jsonl.py` first to see why it is slow and memory-heavy.

### Calls
<calls>
read_file(path="scripts/dedup_jsonl.py");
</calls>

### Results
<results>
read_file: 1: import json
2: import sys
3: 
4: def dedup(src, dst):
5:     rows = [json.loads(line) for line in open(src)]
6:     unique = []
7:     for row in rows:
8:         if row["text"] not in [u["text"] for u in unique]:
9:             unique.append(row)
10:     with open(dst, "w") as out:
11:         for row in unique:
12:             out.write(json.dumps(row) + "\n")
13: 
14: if __name__ == "__main__":
15:     dedup(sys.argv[1], sys.argv[2])
</results>

### Thought
Two obvious bugs:
1. Loads the entire file into `rows` and rebuilds `[u["text"] for u in unique]` on every line — $O(n^2)$ time and $O(n)$ full-text RAM.
2. No context manager for `open(src)` and no type annotations.

Refactor via `edit_file` to stream line-by-line, track 16-byte BLAKE2b digests in a `set[bytes]` ($O(n)$ time, ~32 MB for 2M lines), and add strict type annotations. Then run `pytest` and `mypy --strict`.

### Calls
<calls>
edit_file(path="scripts/dedup_jsonl.py", old_string="""import json
import sys

def dedup(src, dst):
    rows = [json.loads(line) for line in open(src)]
    unique = []
    for row in rows:
        if row["text"] not in [u["text"] for u in unique]:
            unique.append(row)
    with open(dst, "w") as out:
        for row in unique:
            out.write(json.dumps(row) + "\n")

if __name__ == "__main__":
    dedup(sys.argv[1], sys.argv[2])""", new_string="""import hashlib
import json
import sys
from pathlib import Path


def text_digest(text: str) -> bytes:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=16).digest()


def dedup(src: Path, dst: Path) -> tuple[int, int]:
    seen: set[bytes] = set()
    kept = 0
    total = 0

    with src.open(encoding="utf-8") as fin, dst.open("w", encoding="utf-8") as fout:
        for raw in fin:
            if not raw.strip():
                continue
            total += 1
            row = json.loads(raw)
            digest = text_digest(str(row["text"]))
            if digest in seen:
                continue
            seen.add(digest)
            fout.write(raw if raw.endswith("\n") else f"{raw}\n")
            kept += 1

    return kept, total


if __name__ == "__main__":
    kept, total = dedup(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Kept {kept}/{total} unique rows")""");
run_command(command="pytest && mypy --strict scripts/dedup_jsonl.py");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
3 passed in 0.08s
Success: no issues found in 1 source file
</results>

### Thought
The streaming BLAKE2b deduplicator passes both `pytest` and `mypy --strict`. Report the time and memory complexity improvements.

### Calls
<calls>
finish(summary="Refactored `scripts/dedup_jsonl.py` to stream line-by-line and deduplicate with a `set[bytes]` of 16-byte BLAKE2b digests ($O(n)$ time, constant-per-row memory instead of loading all rows and doing $O(n^2)$ list scans). `pytest` (3/3) and `mypy --strict` pass.");
</calls>

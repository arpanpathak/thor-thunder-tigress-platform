---
id: 07-docker-multistage-rust-shrink
category: infra-optimization
tags: [docker, devops, rust, security, edit-file, write-file]
---

### User
Our Docker image for `api-server` is 1.8 GB and runs as root. Shrink it with a multi-stage build and run as a non-root user.

### Thought
Inspect the workspace and read `Dockerfile` and `.dockerignore` (if present) before changing anything.

### Calls
<calls>
list_files(path=".");
read_file(path="Dockerfile");
</calls>

### Results
<results>
list_files: Cargo.toml
Cargo.lock
Dockerfile
src/main.rs

read_file: 1: FROM rust:1.86
2: WORKDIR /app
3: COPY . .
4: RUN cargo build --release
5: EXPOSE 8080
6: CMD ["./target/release/api-server"]
</results>

### Thought
Two causes of bloat and risk:
1. The final image ships the entire `rust:1.86` toolchain plus `target/` build artifacts and runs as root.
2. There is no `.dockerignore`, so local `target/` and `.git/` are sent in the build context.

Use `edit_file` to convert `Dockerfile` to a multi-stage build (`rust:1.86-slim` builder → `debian:bookworm-slim` runtime with `ca-certificates` and a non-root `app` user) and `write_file` to add `.dockerignore`, then build and verify the image size.

### Calls
<calls>
edit_file(path="Dockerfile", old_string="""FROM rust:1.86
WORKDIR /app
COPY . .
RUN cargo build --release
EXPOSE 8080
CMD ["./target/release/api-server"]""", new_string="""FROM rust:1.86-slim AS builder
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked

FROM debian:bookworm-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --no-create-home app
COPY --from=builder /app/target/release/api-server /usr/local/bin/api-server
USER app
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/api-server"]""");
write_file(path=".dockerignore", content="""target/
.git/
*.log
""");
run_command(command="docker build -t api-server:slim . && docker images api-server:slim --format '{{.Repository}}:{{.Tag}} {{.Size}}'");
</calls>

### Results
<results>
edit_file: ok
write_file: ok
run_command: exit 0
Successfully tagged api-server:slim
api-server:slim 84.2MB
</results>

### Thought
The multi-stage image builds cleanly with `--locked`, runs as non-root UID 10001, and reduced image size from 1.8 GB to 84.2 MB. Report the final metrics.

### Calls
<calls>
finish(summary="Converted `Dockerfile` to a multi-stage build (`rust:1.86-slim` builder → `debian:bookworm-slim` runtime with `ca-certificates` and non-root user `app` UID 10001) and added `.dockerignore` to exclude `target/` and `.git/`. Built and verified `api-server:slim` at **84.2 MB** (down from 1.8 GB).");
</calls>

---
id: 09-sql-n-plus-one-and-index
category: backend-perf
tags: [sql, postgres, rust, sqlx, performance, edit-file]
---

### User
`GET /projects` takes ~900 ms when there are 50 projects. Find the bottleneck and fix it.

### Thought
Search the codebase for the `/projects` handler so I can read the exact query code.

### Calls
<calls>
grep_files(pattern="projects", path="src");
</calls>

### Results
<results>
grep_files: src/routes/projects.rs:14:pub async fn list_projects(pool: &PgPool) -> Result<Vec<ProjectSummary>, RepoError> {
</results>

### Thought
Read `src/routes/projects.rs` to inspect the SQL queries.

### Calls
<calls>
read_file(path="src/routes/projects.rs");
</calls>

### Results
<results>
read_file: 1: use sqlx::PgPool;
2: use thiserror::Error;
3: 
4: /// Errors returned when listing projects.
5: #[derive(Debug, Error)]
6: pub enum RepoError {
7:     /// Database query failed.
8:     #[error("database error: {0}")]
9:     Db(#[from] sqlx::Error),
10: }
11: 
12: /// Project row with its open task count.
13: #[derive(Debug, PartialEq, Eq)]
14: pub struct ProjectSummary {
15:     /// Project identifier.
16:     pub id: i64,
17:     /// Human-readable project name.
18:     pub name: String,
19:     /// Number of open tasks in this project.
20:     pub open_tasks: i64,
21: }
22: 
23: /// Lists every project along with its count of open tasks.
24: pub async fn list_projects(pool: &PgPool) -> Result<Vec<ProjectSummary>, RepoError> {
25:     let rows = sqlx::query!("SELECT id, name FROM projects ORDER BY id")
26:         .fetch_all(pool)
27:         .await?;
28: 
29:     let mut out = Vec::with_capacity(rows.len());
30:     for row in rows {
31:         let count = sqlx::query_scalar!(
32:             "SELECT COUNT(*) FROM tasks WHERE project_id = $1 AND status = 'open'",
33:             row.id
34:         )
35:         .fetch_one(pool)
36:         .await?
37:         .unwrap_or(0);
38:         out.push(ProjectSummary {
39:             id: row.id,
40:             name: row.name,
41:             open_tasks: count,
42:         });
43:     }
44:     Ok(out)
45: }
</results>

### Thought
This handler exhibits an N+1 query pattern: 1 query for `projects` plus 50 sequential `COUNT(*)` round-trips inside the loop. Replace it with a single `LEFT JOIN` + `COUNT(t.id)` query via `edit_file`, and run `cargo test` to verify.

### Calls
<calls>
edit_file(path="src/routes/projects.rs", old_string="""/// Lists every project along with its count of open tasks.
pub async fn list_projects(pool: &PgPool) -> Result<Vec<ProjectSummary>, RepoError> {
    let rows = sqlx::query!("SELECT id, name FROM projects ORDER BY id")
        .fetch_all(pool)
        .await?;

    let mut out = Vec::with_capacity(rows.len());
    for row in rows {
        let count = sqlx::query_scalar!(
            "SELECT COUNT(*) FROM tasks WHERE project_id = $1 AND status = 'open'",
            row.id
        )
        .fetch_one(pool)
        .await?
        .unwrap_or(0);
        out.push(ProjectSummary {
            id: row.id,
            name: row.name,
            open_tasks: count,
        });
    }
    Ok(out)
}""", new_string="""/// Lists every project along with its count of open tasks.
pub async fn list_projects(pool: &PgPool) -> Result<Vec<ProjectSummary>, RepoError> {
    let rows = sqlx::query!(
        r#"
        SELECT p.id, p.name, COUNT(t.id) AS "open_tasks!"
        FROM projects p
        LEFT JOIN tasks t
          ON t.project_id = p.id AND t.status = 'open'
        GROUP BY p.id, p.name
        ORDER BY p.id
        "#
    )
    .fetch_all(pool)
    .await?;

    Ok(rows
        .into_iter()
        .map(|row| ProjectSummary {
            id: row.id,
            name: row.name,
            open_tasks: row.open_tasks,
        })
        .collect())
}""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 4 tests
test routes::projects::tests::empty_projects ... ok
test routes::projects::tests::counts_only_open_tasks ... ok
test routes::projects::tests::includes_projects_with_zero_open_tasks ... ok
test routes::projects::tests::single_query_for_fifty_projects ... ok

test result: ok. 4 passed; 0 failed; 0 ignored
</results>

### Thought
Replaced 51 sequential queries with 1 `LEFT JOIN` + `GROUP BY` query and all 4 tests pass. Note a partial index suggestion in the summary for large `tasks` tables.

### Calls
<calls>
finish(summary="Fixed the N+1 query bottleneck in `src/routes/projects.rs` by replacing the per-project `COUNT(*)` loop with a single `LEFT JOIN tasks ... AND t.status = 'open' GROUP BY p.id, p.name` query. `cargo test` passes (4/4). If `tasks` grows large, also add a partial index: `CREATE INDEX CONCURRENTLY idx_tasks_open_project ON tasks (project_id) WHERE status = 'open';`.");
</calls>

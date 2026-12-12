---
id: 36-k8s-api-deprecation-version-check
category: intellectual-humility
tags: [kubernetes, version-check, web-search, migration, edit-file, ask-user]
---

### User
Check whether our manifests under `deploy/` have any deprecated Kubernetes APIs before we upgrade the cluster to 1.32, and update them.

### Thought
Check `kubectl version`, list `deploy/`, and search the official Kubernetes 1.32 API deprecation guide so I verify removals against current upstream docs instead of guessing.

### Calls
<calls>
list_files(path="deploy");
web_search(query="Kubernetes 1.32 deprecated removed APIs migration guide");
</calls>

### Results
<results>
list_files: deploy/hpa.yaml
deploy/deployment.yaml

web_search: 1. Deprecated API Migration Guide — Kubernetes Docs
   https://kubernetes.io/docs/reference/using-api/deprecation-guide/
   `autoscaling/v2beta2` HorizontalPodAutoscaler was removed; use `autoscaling/v2`. `flowcontrol.apiserver.k8s.io/v1beta3` removed in 1.32; use `v1`.
</results>

### Thought
Read both manifests under `deploy/` to check every `apiVersion`.

### Calls
<calls>
read_file(path="deploy/hpa.yaml");
read_file(path="deploy/deployment.yaml");
</calls>

### Results
<results>
read_file: 1: apiVersion: autoscaling/v2beta2
2: kind: HorizontalPodAutoscaler
3: metadata:
4:   name: api-hpa
5: spec:
6:   scaleTargetRef:
7:     apiVersion: apps/v1
8:     kind: Deployment
9:     name: api
10:   minReplicas: 2
11:   maxReplicas: 10
12:   metrics:
13:     - type: Resource
14:       resource:
15:         name: cpu
16:         target:
17:           type: Utilization
18:           averageUtilization: 70

read_file: 1: apiVersion: apps/v1
2: kind: Deployment
3: metadata:
4:   name: api
5: spec:
6:   replicas: 2
</results>

### Thought
`deploy/hpa.yaml` uses removed `autoscaling/v2beta2` (`deploy/deployment.yaml` is already `apps/v1`). Update `deploy/hpa.yaml` to `autoscaling/v2` via `edit_file` and validate with `kubectl apply --dry-run=client`.

### Calls
<calls>
edit_file(path="deploy/hpa.yaml", old_string="""apiVersion: autoscaling/v2beta2""", new_string="""apiVersion: autoscaling/v2""");
run_command(command="kubectl apply --dry-run=client -f deploy/hpa.yaml");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
horizontalpodautoscaler.autoscaling/api-hpa configured (dry run)
</results>

### Thought
Updated and validated cleanly. Summarize the audit findings and cite the official Kubernetes deprecation guide.

### Calls
<calls>
finish(summary="""Audited `deploy/` against the Kubernetes 1.32 deprecation guide (https://kubernetes.io/docs/reference/using-api/deprecation-guide/):
- **`deploy/hpa.yaml`:** Migrated `HorizontalPodAutoscaler` from removed `autoscaling/v2beta2` to `autoscaling/v2` via `edit_file` and verified with `kubectl apply --dry-run=client`.
- **`deploy/deployment.yaml`:** Already on `apps/v1` — no changes required.""");
</calls>

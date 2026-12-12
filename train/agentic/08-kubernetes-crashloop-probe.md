---
id: 08-kubernetes-crashloop-probe
category: infra-debug
tags: [kubernetes, k8s, probes, debugging, edit-file, ops]
---

### User
The `inference-gw` pod in namespace `ml` is stuck in `CrashLoopBackOff` after yesterday's manifest edit. Find the cause and fix `deploy/inference-gw.yaml`.

### Thought
Inspect the pod events and previous container logs first so I diagnose from facts instead of guessing.

### Calls
<calls>
run_command(command="kubectl -n ml describe pod -l app=inference-gw | tail -n 25 && kubectl -n ml logs -l app=inference-gw --previous --tail=20");
</calls>

### Results
<results>
run_command: exit 0
Events:
  Warning  Unhealthy  1m (x9 over 5m)  kubelet  Liveness probe failed: dial tcp 10.244.1.18:8080: connect: connection refused
  Normal   Killing    1m (x3 over 5m)  kubelet  Container gw failed liveness probe, will be restarted

2026-12-11T14:21:02Z INFO inference_gw: listening on 0.0.0.0:8000
2026-12-11T14:21:22Z INFO inference_gw: received SIGTERM, shutting down
</results>

### Thought
The server listens on port `8000`, while the liveness probe is dialing `8080` and killing the container every 20 seconds. Read `deploy/inference-gw.yaml` to check `containerPort` and both probes.

### Calls
<calls>
read_file(path="deploy/inference-gw.yaml");
</calls>

### Results
<results>
read_file: 1: apiVersion: apps/v1
2: kind: Deployment
3: metadata:
4:   name: inference-gw
5:   namespace: ml
6: spec:
7:   replicas: 2
8:   selector:
9:     matchLabels:
10:       app: inference-gw
11:   template:
12:     metadata:
13:       labels:
14:         app: inference-gw
15:     spec:
16:       containers:
17:         - name: gw
18:           image: registry.local/inference-gw:0.4.2
19:           ports:
20:             - name: http
21:               containerPort: 8000
22:           readinessProbe:
23:             httpGet:
24:               path: /healthz
25:               port: 8080
26:           livenessProbe:
27:             httpGet:
28:               path: /healthz
29:               port: 8080
30:             initialDelaySeconds: 5
31:             periodSeconds: 5
</results>

### Thought
Both `readinessProbe` and `livenessProbe` point to hardcoded port `8080` instead of the named port `http` (`8000`). Edit `deploy/inference-gw.yaml` to reference `port: http` so it can never drift from `containerPort`, and validate with `kubectl apply --dry-run=client`.

### Calls
<calls>
edit_file(path="deploy/inference-gw.yaml", old_string="""          readinessProbe:
            httpGet:
              path: /healthz
              port: 8080
          livenessProbe:
            httpGet:
              path: /healthz
              port: 8080""", new_string="""          readinessProbe:
            httpGet:
              path: /healthz
              port: http
          livenessProbe:
            httpGet:
              path: /healthz
              port: http""");
run_command(command="kubectl apply --dry-run=client -f deploy/inference-gw.yaml");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
deployment.apps/inference-gw configured (dry run)
</results>

### Thought
Manifest fixed and passes client dry-run validation. Summarize concisely and include the apply command without mutating the live cluster unasked.

### Calls
<calls>
finish(summary="Root cause: `inference-gw` listens on port `8000`, but both `readinessProbe` and `livenessProbe` in `deploy/inference-gw.yaml` dialed `8080`, causing kubelet to send `SIGTERM`. Updated both probes to use the named port `http` (`containerPort: 8000`) and verified with `kubectl apply --dry-run=client`. Deploy with `kubectl apply -f deploy/inference-gw.yaml`.");
</calls>

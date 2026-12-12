---
id: 05-linux-systemd-oom-debug
category: infra-debug
tags: [linux, systemd, oom, ask-user, edit-file, ops]
---

### User
Our `thor-agent.service` keeps restarting every few minutes on this box. Find out why and fix it.

### Thought
Check `systemctl status` and recent `journalctl` logs for `thor-agent.service` to see the exact exit status or signal.

### Calls
<calls>
run_command(command="systemctl status thor-agent.service --no-pager -n 15 && journalctl -u thor-agent.service -n 20 --no-pager");
</calls>

### Results
<results>
run_command: exit 0
● thor-agent.service - Thor Tigress Agent
     Active: active (running) since Fri 2026-12-11 14:40:12 PST; 12s ago
   Main PID: 48210 (thor-agent)
     Memory: 498.2M (max: 512.0M)

Dec 11 14:40:09 thor systemd[1]: thor-agent.service: A process of this unit has been killed by the OOM killer.
Dec 11 14:40:09 thor systemd[1]: thor-agent.service: Main process exited, code=killed, status=9/KILL
Dec 11 14:40:09 thor systemd[1]: thor-agent.service: Failed with result 'oom-kill'.
Dec 11 14:40:12 thor systemd[1]: Started Thor Tigress Agent.
</results>

### Thought
The cgroup OOM killer is terminating `thor-agent.service` because it hits `MemoryMax=512M` (currently at 498M right after startup). Read the unit file in the repo to check its configured limits.

### Calls
<calls>
read_file(path="deploy/thor-agent.service");
</calls>

### Results
<results>
read_file: 1: [Unit]
2: Description=Thor Tigress Agent
3: After=network-online.target
4: 
5: [Service]
6: ExecStart=/usr/local/bin/thor-agent --config /etc/thor/agent.toml
7: Restart=always
8: RestartSec=3
9: MemoryMax=512M
10: MemoryHigh=448M
11: 
12: [Install]
13: WantedBy=multi-user.target
</results>

### Thought
`MemoryMax=512M` is too tight for a service using ~500M at steady state. Changing a production memory cap is a policy decision — ask the user what limit they want before editing the unit file.

### Calls
<calls>
ask_user(question="thor-agent.service is being OOM-killed at its 512M cgroup cap (498M right after start). What limit should I set in deploy/thor-agent.service?", options=["Raise to MemoryHigh=1536M / MemoryMax=2G", "Raise to MemoryHigh=3G / MemoryMax=4G", "Leave cap at 512M and profile memory usage instead"]);
</calls>

### Results
<results>
ask_user: Raise to MemoryHigh=1536M / MemoryMax=2G
</results>

### Thought
Apply the deterministic `edit_file` update to `deploy/thor-agent.service` and validate the unit syntax with `systemd-analyze verify`.

### Calls
<calls>
edit_file(path="deploy/thor-agent.service", old_string="""MemoryMax=512M
MemoryHigh=448M""", new_string="""MemoryHigh=1536M
MemoryMax=2G""");
run_command(command="systemd-analyze verify deploy/thor-agent.service");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
</results>

### Thought
Unit file updated and verified cleanly. Note that installing and reloading systemd requires sudo on the host, so report the exact next command clearly.

### Calls
<calls>
finish(summary="Root cause: `thor-agent.service` was hitting its cgroup `MemoryMax=512M` limit (`status=9/KILL`, `oom-kill`) with ~498M baseline usage. Updated `deploy/thor-agent.service` to `MemoryHigh=1536M` / `MemoryMax=2G` and verified syntax with `systemd-analyze verify`. Apply on the host with `sudo cp deploy/thor-agent.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl restart thor-agent.service`.");
</calls>

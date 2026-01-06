#+#+#+#+###############################################################################
# Multi‑Tomcat architecture overview
#+#+#+#+###############################################################################

Tomcat Doctor is built for **enterprise reality**:

- One host can run **multiple Tomcat instances**
- Each instance has its **own JVM**, ports, thread pool, and workload
- There’s no time for dashboards during incidents — we want **clear diagnosis**

This architecture is intentionally simple and operational:

1) **Java agent per Tomcat JVM** collects facts and emits **JSON snapshots** to disk.
2) A **central Python analyzer** reads snapshots from many tomcats/hosts, correlates them, and produces:
	 - `diagnosis.json` and `diagnosis.md`
	 - Short, actionable email alerts

## Components

### 1) Java agent (per JVM)

**Attach:** `-javaagent:...=doctor.properties`

Each agent instance must identify itself with:

- `tomcat.name`
- `jvm.pid`
- `host.name`

**Responsibilities (phase 1):**

- Collect every N seconds:
	- Thread dump:
		- thread id/name/state
		- stack trace
		- per-thread CPU time (best-effort)
		- blocked/waited time (best-effort)
	- Long-running detection:
		- “long-running” = **same stack trace signature persists** beyond threshold
	- JVM stats:
		- heap used/max
		- GC count & total time

**Output:** JSON snapshots to disk:

```
/var/log/tomcat-doctor/
	└── <tomcat.name>/
			└── snapshot-<timestamp>.json
```

### 2) Analyzer engine (central)

The analyzer is responsible for *diagnosis-first correlation* across snapshots.

**Inputs:** snapshots from multiple tomcats and hosts.

**Grouping keys:**

- by `host.name`
- by `tomcat.name`
- by `timestamp` (and time windows)

**Outputs (per tomcat):**

- `diagnosis.json`
- `diagnosis.md`
- email alerts on unhealthy conditions

## Data flow

1. Each Tomcat JVM writes snapshots to local disk.
2. A collector mechanism (later: rsync/shared volume/S3/etc.) makes snapshots available to analyzer.
3. Analyzer reads snapshots, computes derived facts (ratios, deltas), evaluates rules, and emits diagnosis.

## Why this design

- **Isolation:** one slow tomcat doesn’t affect other agents.
- **Low dependency footprint:** JVM + Jackson only.
- **Incident-friendly:** snapshots are self-contained, human-readable JSON.
- **Explainability:** rule engine produces explicit root cause + evidence, not charts.


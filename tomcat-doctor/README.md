# Tomcat Doctor

**Tagline:** “Why is my Java web application slow RIGHT NOW?”

Tomcat Doctor is a diagnosis-first incident tool for enterprise Tomcat setups:

- Multiple Tomcat instances
- Same host or different hosts
- No APM
- No guesswork during incidents

It is built around:

1) A **Java agent per Tomcat JVM** that emits JSON snapshots to disk.
2) A **central Python analyzer** that correlates snapshots and produces an opinionated diagnosis + alerts.

> This repo is intentionally rule-based and explainable. No dashboards-first, no ML-first.

## Repo layout

```
tomcat-doctor/
├── agent/                 # Java 17 -javaagent
├── analyzer/              # (next phase) Python correlation + rules + alerting
├── docs/
├── samples/
├── quickstart.sh
└── README.md
```

## Build & run the Java agent

### 1) Configure agent

Copy and edit the example config:

- `tomcat-doctor/agent/config/doctor.properties.example`

Key settings:
- `tomcat.name`
- `snapshot.intervalSeconds`
- `snapshot.outputDir`
- `thread.longRunningSeconds`

### 2) Build

From repo root:

```bash
./quickstart.sh
```

### 3) Attach to Tomcat

Add the generated jar to your Catalina startup options:

```bash
-javaagent:/path/to/tomcat-doctor-agent-0.1.0-SNAPSHOT.jar=/path/to/doctor.properties
```

Snapshots are written to:

```
<snapshot.outputDir>/<tomcat.name>/snapshot-<timestamp>.json
```

## Snapshot schema (v1)

Each snapshot contains:

- `agent`: `{ tomcat.name, jvm.pid, host.name, intervalSeconds, longRunningSeconds }`
- `jvm`: heap/non-heap usage and total GC count/time
- `tomcat`: placeholders for now
- `requests`: placeholder for servlet filter timing (next step)
- `threadSummary`: counts by state + longRunning
- `threads`: per-thread state, stack, cpu time, blocked/waited time, long-running markers

See example:
- `tomcat-doctor/samples/sample-snapshots/snapshot-2026-01-06T12-30-00Z.json`

## Run the Python analyzer (phase 1)

The analyzer reads snapshots from many tomcats/hosts and produces:

- `diagnosis.json`
- `diagnosis.md`

### Local run against sample snapshots

```bash
cd tomcat-doctor
python3 analyzer/engine.py \
	--snapshots-root samples/sample-snapshots \
	--output-dir analyzer/output
```

Outputs will be written under:

```
tomcat-doctor/analyzer/output/<tomcat.name>/diagnosis.json
tomcat-doctor/analyzer/output/<tomcat.name>/diagnosis.md
```

### Smoke-check the rule set (samples)

This prints the root cause the analyzer would pick for each sample tomcat:

```bash
cd tomcat-doctor
python3 analyzer/smoke_run_samples.py
```

Sample set intentional coverage:

- `payments-service` triggers **Thread pool exhaustion**
- `catalog-service` triggers **Memory pressure causing GC stalls** (requires *two* snapshots so GC delta exists)
- `auth-service` triggers **Stuck thread detected**

### Email alerting (optional)

Email only sends when a rule marks the tomcat as `unhealthy` and SMTP config is provided.

```bash
python3 analyzer/engine.py \
	--snapshots-root /var/log/tomcat-doctor \
	--output-dir analyzer/output \
	--smtp-host smtp.example.com \
	--smtp-port 587 \
	--smtp-user user \
	--smtp-password '***' \
	--email-from tomcat-doctor@example.com \
	--email-to oncall@example.com
```

## Docs

- `docs/multi-tomcat-architecture.md`
- `docs/diagnosis-rules.md`
- `docs/limitations.md`

## Development order (strict)

1. Java agent bootstrap ✅
2. Thread dump + long-running thread detection ✅
3. JSON snapshot schema ✅
4. Python analyzer with 3 rules (next)
5. Diagnosis report generation (next)
6. Email alerting (next)
7. More sample data + docs (ongoing)

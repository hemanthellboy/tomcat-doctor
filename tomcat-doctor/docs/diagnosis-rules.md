# Diagnosis rules (explainable, non-negotiable)

Tomcat Doctor is **diagnosis-first**.

Snapshots provide raw facts (thread states, stack traces, JVM heap, GC totals, etc.).
The analyzer converts facts into an **explicit root cause** with evidence.

## Terminology

- **Blocked thread**: thread state is `BLOCKED`.
- **Long-running thread**: same stack trace signature persists for longer than `thread.longRunningSeconds`.
- **Stuck thread**: the analyzer treats “long-running + same stack duration > threshold” as stuck.

## Required correlation dimensions

Analyzer must group data by:

- `host.name`
- `tomcat.name`
- `timestamp`

## Minimal rule set (phase 1)

These are the initial non-negotiable rules.

### Rule 1: Thread pool exhaustion / contention

IF:
- `blocked_threads_ratio > 0.70`
- AND `avg_request_time_ms > 2000`

THEN:
- `ROOT_CAUSE = "Thread pool exhaustion"`

Evidence examples:
- "84% threads BLOCKED"
- "Avg request time 4.1s"

Recommended actions:
- Check DB pool saturation
- Check synchronized hotspots
- Capture repeated snapshots and compare top stack signatures

### Rule 2: Memory pressure / GC stalls

IF:
- `long_running_threads > 5`
- AND `gc_pause_time_ms > gc_threshold_ms`

THEN:
- `ROOT_CAUSE = "Memory pressure causing GC stalls"`

Evidence examples:
- "7 long-running threads"
- "GC time 18.2s over window" (phase 1 uses totals; phase 2 will use deltas)

Recommended actions:
- Check heap usage trend
- Check allocation hotspots
- Consider heap dump if safe

### Rule 3: Stuck thread (same stack too long)

IF:
- `same_stacktrace_duration_seconds > stuck_threshold_seconds`

THEN:
- `ROOT_CAUSE = "Stuck thread detected"`

Evidence examples:
- "Thread http-nio-8080-exec-197 same stack 212s"
- "Stack shows waiting on HikariPool"

Recommended actions:
- Identify dependency in stack trace (DB, HTTP client, lock contention)
- Mitigate dependency
- Restart only if immediate relief is required

## Logging requirement

For every diagnosis, the analyzer must log:

- Which rules were evaluated
- Which rule fired
- Which facts were used as evidence
- Any threshold values

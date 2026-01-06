"""Rule engine (explicit and explainable).

Phase 1 rules (non-negotiable):
1) Thread pool exhaustion (blocked ratio + latency)
2) Memory pressure causing GC stalls (long-running + GC time)
3) Stuck thread detected (same stack too long)

Rules return:
- rootCause (string)
- evidence (list of short bullets)
- recommendedActions (list of bullets)
- triggeredAlerts (bool)

The engine always logs which rule fired.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from correlation import TomcatTimeSeries


@dataclass
class Diagnosis:
    schemaVersion: str
    host: str
    tomcat: str
    timestamp: str

    rootCause: str
    evidence: List[str]
    recommendedActions: List[str]

    # For alerting
    unhealthy: bool
    alertSummary: Optional[str]

    # Debug/traceability
    ruleEvaluations: List[Dict[str, Any]]


def evaluate_rules(ts: TomcatTimeSeries) -> Diagnosis:
    latest = ts.latest
    d = latest.derived

    host = ts.key.host_name
    tomcat = ts.key.tomcat_name

    blocked_ratio = float(d.get("blockedRatio") or 0.0)
    long_running = int((d.get("threadCounts") or {}).get("longRunning") or 0)
    max_same_stack = int(d.get("maxSameStackSeconds") or 0)

    req_avg_ms = float(((d.get("requestLatency") or {}).get("avgMs") or 0.0))

    gc_delta_ms = (d.get("gc") or {}).get("collectionTimeDeltaMs")
    gc_total_ms = int((d.get("gc") or {}).get("collectionTimeTotalMs") or 0)

    # Thresholds (phase 1: static, later configurable)
    TH_BLOCKED_RATIO = 0.70
    TH_AVG_REQ_MS = 2000.0
    TH_LONG_RUNNING = 5
    TH_GC_DELTA_MS = 5000  # 5s of GC time between snapshots
    TH_STUCK_S = 180

    evals: List[Dict[str, Any]] = []

    # --- Rule 1: Thread pool exhaustion
    r1_fired = blocked_ratio > TH_BLOCKED_RATIO and req_avg_ms > TH_AVG_REQ_MS
    evals.append(
        {
            "rule": "thread_pool_exhaustion",
            "fired": r1_fired,
            "facts": {
                "blockedRatio": blocked_ratio,
                "avgRequestMs": req_avg_ms,
                "thresholdBlockedRatio": TH_BLOCKED_RATIO,
                "thresholdAvgRequestMs": TH_AVG_REQ_MS,
            },
        }
    )
    if r1_fired:
        evidence = [
            f"{blocked_ratio:.0%} threads BLOCKED",
            f"Avg request time {req_avg_ms/1000.0:.1f}s",
        ]
        actions = [
            "Check DB pool usage and timeouts (connection starvation often shows as BLOCKED/WAITING)",
            "Look for synchronized hotspots or lock contention in top stack traces",
            "Increase pool sizes only with understanding of downstream capacity",
            "If immediate relief required: restart Tomcat (last resort)",
        ]
        return Diagnosis(
            schemaVersion="1",
            host=host,
            tomcat=tomcat,
            timestamp=latest.timestamp.isoformat(),
            rootCause="Thread pool exhaustion",
            evidence=evidence,
            recommendedActions=actions,
            unhealthy=True,
            alertSummary="Thread pool exhaustion due to high BLOCKED threads and slow requests",
            ruleEvaluations=evals,
        )

    # --- Rule 2: Memory pressure causing GC stalls
    gc_window_ms = gc_delta_ms if gc_delta_ms is not None else 0
    r2_fired = long_running > TH_LONG_RUNNING and gc_window_ms > TH_GC_DELTA_MS
    evals.append(
        {
            "rule": "memory_pressure_gc_stalls",
            "fired": r2_fired,
            "facts": {
                "longRunningThreads": long_running,
                "gcTimeDeltaMs": gc_delta_ms,
                "gcTimeTotalMs": gc_total_ms,
                "thresholdLongRunningThreads": TH_LONG_RUNNING,
                "thresholdGcDeltaMs": TH_GC_DELTA_MS,
            },
        }
    )
    if r2_fired:
        evidence = [
            f"{long_running} long-running threads",
            f"GC time {gc_window_ms/1000.0:.1f}s in last snapshot window",
        ]
        actions = [
            "Inspect heap usage trend and allocation churn",
            "Check for memory leak indicators (heap keeps rising)",
            "Consider tuning GC or reducing allocation pressure",
            "If service is wedged: restart after capturing evidence (thread dumps + snapshot)",
        ]
        return Diagnosis(
            schemaVersion="1",
            host=host,
            tomcat=tomcat,
            timestamp=latest.timestamp.isoformat(),
            rootCause="Memory pressure causing GC stalls",
            evidence=evidence,
            recommendedActions=actions,
            unhealthy=True,
            alertSummary="GC stalls correlated with long-running threads",
            ruleEvaluations=evals,
        )

    # --- Rule 3: Stuck thread detected
    r3_fired = max_same_stack > TH_STUCK_S
    evals.append(
        {
            "rule": "stuck_thread_detected",
            "fired": r3_fired,
            "facts": {
                "maxSameStackSeconds": max_same_stack,
                "thresholdStuckSeconds": TH_STUCK_S,
            },
        }
    )
    if r3_fired:
        # Pick up to 3 long-running threads for evidence.
        lr_threads = (d.get("longRunningThreads") or [])[:3]
        evidence = [f"Max same-stack duration {max_same_stack}s"]
        for t in lr_threads:
            evidence.append(f"{t.get('name')} stuck {t.get('sameStackSeconds')}s at {t.get('topFrame')}")
        actions = [
            "Identify dependency from stack trace (DB pool, HTTP client, locks)",
            "Mitigate the dependency (timeouts, pool sizing, downstream health)",
            "If immediate relief required: restart Tomcat (last resort)",
        ]
        return Diagnosis(
            schemaVersion="1",
            host=host,
            tomcat=tomcat,
            timestamp=latest.timestamp.isoformat(),
            rootCause="Stuck thread detected",
            evidence=evidence,
            recommendedActions=actions,
            unhealthy=True,
            alertSummary="One or more threads stuck on same stack for too long",
            ruleEvaluations=evals,
        )

    # Default: no rule fired
    evidence = [
        f"blockedRatio={blocked_ratio:.0%}",
        f"longRunningThreads={long_running}",
        f"maxSameStackSeconds={max_same_stack}",
    ]
    if req_avg_ms > 0:
        evidence.append(f"avgRequestMs={req_avg_ms:.0f}")

    return Diagnosis(
        schemaVersion="1",
        host=host,
        tomcat=tomcat,
        timestamp=latest.timestamp.isoformat(),
        rootCause="No acute issue detected (phase-1 rules)",
        evidence=evidence,
        recommendedActions=[
            "If users report slowness, collect more snapshots to establish a trend",
            "Enable request timing filter and Tomcat JMX collectors for better correlation",
        ],
        unhealthy=False,
        alertSummary=None,
        ruleEvaluations=evals,
    )

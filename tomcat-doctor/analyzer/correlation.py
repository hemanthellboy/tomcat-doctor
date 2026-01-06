"""Snapshot loading, grouping, and derived metrics.

Inputs:
- Snapshot JSON files emitted by each agent
  /var/log/tomcat-doctor/<tomcat.name>/snapshot-<timestamp>.json

Outputs:
- A per-tomcat time series of the latest snapshot + derived counters/ratios.

Design goals:
- Minimal dependencies (stdlib only)
- Explainable derived metrics (no ML)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional


@dataclass(frozen=True)
class TomcatKey:
    host_name: str
    tomcat_name: str


@dataclass
class SnapshotPoint:
    timestamp: datetime
    raw: Dict[str, Any]

    derived: Dict[str, Any]


@dataclass
class TomcatTimeSeries:
    key: TomcatKey
    points: List[SnapshotPoint]

    @property
    def latest(self) -> SnapshotPoint:
        return self.points[-1]


def _parse_ts(ts: str) -> datetime:
    # Agent emits Instant.toString() => ISO8601 with Z.
    # Example: 2026-01-06T12:30:00Z
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    return datetime.fromisoformat(ts).astimezone(timezone.utc)


def find_snapshot_files(snapshots_root: Path) -> List[Path]:
    if not snapshots_root.exists():
        return []
    return sorted(snapshots_root.rglob("snapshot-*.json"))


def load_snapshots(snapshots_root: Path) -> Dict[TomcatKey, List[Dict[str, Any]]]:
    """Loads all snapshots grouped by (host.name, tomcat.name)."""
    by: Dict[TomcatKey, List[Dict[str, Any]]] = {}

    for fp in find_snapshot_files(snapshots_root):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue

        agent = (data.get("agent") or {})
        host = str(agent.get("host.name") or "unknown")
        tomcat = str(agent.get("tomcat.name") or fp.parent.name)

        key = TomcatKey(host_name=host, tomcat_name=tomcat)
        by.setdefault(key, []).append(data)

    # sort each group by timestamp
    for k, snaps in by.items():
        snaps.sort(key=lambda s: _parse_ts(str(s.get("timestamp") or "1970-01-01T00:00:00Z")))

    return by


def _safe_int(v: Any, default: int = 0) -> int:
    try:
        return int(v)
    except Exception:
        return default


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except Exception:
        return default


def derive_metrics(snapshot: Mapping[str, Any], prev_snapshot: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    threads = snapshot.get("threads") or []
    summary_counts = ((snapshot.get("threadSummary") or {}).get("counts") or {})

    total = _safe_int(summary_counts.get("total"), len(threads) or 0)
    blocked = _safe_int(summary_counts.get("blocked"), 0)
    runnable = _safe_int(summary_counts.get("runnable"), 0)
    waiting = _safe_int(summary_counts.get("waiting"), 0)
    timed_waiting = _safe_int(summary_counts.get("timedWaiting"), 0)
    long_running = _safe_int(summary_counts.get("longRunning"), 0)

    blocked_ratio = (blocked / total) if total > 0 else 0.0

    # Stuck thread view: max sameStackSeconds
    max_same_stack_s = 0
    stuck_threads = []
    for t in threads:
        sss = _safe_int(t.get("sameStackSeconds"), 0)
        if sss > max_same_stack_s:
            max_same_stack_s = sss
        if bool(t.get("isLongRunning")):
            stuck_threads.append(
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "state": t.get("state"),
                    "sameStackSeconds": sss,
                    "topFrame": (t.get("stack") or [None])[0],
                }
            )

    # Request latency (if servlet filter is added later)
    reqs = snapshot.get("requests") or []
    latencies = [_safe_float(r.get("executionTimeMs"), 0.0) for r in reqs if r.get("executionTimeMs") is not None]
    avg_req_ms = (sum(latencies) / len(latencies)) if latencies else 0.0
    p95_req_ms = 0.0
    if latencies:
        lat_sorted = sorted(latencies)
        idx = int(0.95 * (len(lat_sorted) - 1))
        p95_req_ms = lat_sorted[idx]

    # JVM GC totals + deltas.
    jvm = snapshot.get("jvm") or {}
    gc = jvm.get("gc") or {}
    gc_count_total = _safe_int(gc.get("collectionCount"), 0)
    gc_time_total_ms = _safe_int(gc.get("collectionTimeMs"), 0)

    gc_count_delta = None
    gc_time_delta_ms = None
    if prev_snapshot:
        prev_gc = ((prev_snapshot.get("jvm") or {}).get("gc") or {})
        prev_count = _safe_int(prev_gc.get("collectionCount"), 0)
        prev_time = _safe_int(prev_gc.get("collectionTimeMs"), 0)
        gc_count_delta = max(0, gc_count_total - prev_count)
        gc_time_delta_ms = max(0, gc_time_total_ms - prev_time)

    return {
        "threadCounts": {
            "total": total,
            "blocked": blocked,
            "runnable": runnable,
            "waiting": waiting,
            "timedWaiting": timed_waiting,
            "longRunning": long_running,
        },
        "blockedRatio": blocked_ratio,
        "maxSameStackSeconds": max_same_stack_s,
        "longRunningThreads": stuck_threads,
        "requestLatency": {
            "count": len(latencies),
            "avgMs": avg_req_ms,
            "p95Ms": p95_req_ms,
        },
        "gc": {
            "collectionCountTotal": gc_count_total,
            "collectionTimeTotalMs": gc_time_total_ms,
            "collectionCountDelta": gc_count_delta,
            "collectionTimeDeltaMs": gc_time_delta_ms,
        },
    }


def build_time_series(key: TomcatKey, snapshots: List[Dict[str, Any]]) -> TomcatTimeSeries:
    points: List[SnapshotPoint] = []
    prev = None

    for s in snapshots:
        ts = _parse_ts(str(s.get("timestamp") or "1970-01-01T00:00:00Z"))
        derived = derive_metrics(s, prev)
        points.append(SnapshotPoint(timestamp=ts, raw=s, derived=derived))
        prev = s

    return TomcatTimeSeries(key=key, points=points)

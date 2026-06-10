"""
Collector bot for runtime telemetry:
- progress/phase/checkpoint events
- web latency probes
- click/error telemetry
- trace log + checkpoint + fallback + backup friendly storage
"""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

import requests
import urllib3


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_name(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in value).strip("_")


@dataclass(frozen=True)
class ProbeTarget:
    name: str
    url: str
    method: str = "GET"
    timeout_seconds: float = 8.0
    verify_ssl: bool = True
    max_retries: int = 1
    retry_delay_seconds: float = 0.75


@dataclass(frozen=True)
class DecisionOption:
    key: str
    score: float
    label: str
    reason: str


@dataclass(frozen=True)
class DecisionPlan:
    mode: str
    selected: dict[str, Any] | None
    alternatives: list[dict[str, Any]]
    comparison: dict[str, Any]
    confidence: float


class CollectorBot:
    """Thread-safe collector with local persistence and periodic probes."""

    def __init__(
        self,
        run_name: str = "monitor",
        base_dir: str | Path = "runtime_monitor",
        probe_targets: list[ProbeTarget] | None = None,
        probe_interval_seconds: float = 8.0,
        checkpoint_interval_seconds: float = 5.0,
        decision_mode: str = "hybrid",
        keep_recent_events: int = 2000,
    ) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.run_id = f"{timestamp}_{safe_name(run_name) or 'monitor'}"
        self.run_dir = self.base_dir / self.run_id
        self.run_dir.mkdir(parents=True, exist_ok=False)

        # Trace and fallback artifacts.
        self.trace_path = self.run_dir / "collector_trace.jsonl"
        self.fallback_trace_path = self.run_dir / "collector_fallback.jsonl"
        self.checkpoint_path = self.run_dir / "collector_checkpoint.json"
        self.meta_path = self.run_dir / "collector_meta.json"
        self.report_path = self.run_dir / "collector_report.json"
        self.report_md_path = self.run_dir / "collector_report.md"
        self.history_path = self.base_dir / "collector_history.jsonl"
        self.latest_decision_path = self.base_dir / "collector_latest_decision.json"

        self._lock = threading.Lock()
        self._recent_events: deque[dict[str, Any]] = deque(maxlen=max(200, keep_recent_events))
        self._pending_fallback: list[dict[str, Any]] = []
        self._stop_event = threading.Event()
        self._finalized = False
        self._last_report: dict[str, Any] | None = None

        self._probe_targets = list(probe_targets or [])
        self._probe_interval_seconds = max(1.0, probe_interval_seconds)
        self._checkpoint_interval_seconds = max(1.0, checkpoint_interval_seconds)
        self.decision_mode = decision_mode.strip().lower() or "hybrid"
        if self.decision_mode not in {"user", "hybrid", "bot"}:
            self.decision_mode = "hybrid"
        self._started_at_dt = datetime.now(timezone.utc)

        self._probe_thread: threading.Thread | None = None
        self._checkpoint_thread: threading.Thread | None = None

        self._stats: dict[str, Any] = {
            "run_id": self.run_id,
            "run_name": run_name,
            "started_at": utc_now_iso(),
            "last_updated_at": utc_now_iso(),
            "events_total": 0,
            "errors_total": 0,
            "click_errors_total": 0,
            "checkpoints_total": 0,
            "last_phase_code": None,
            "last_phase_name": None,
            "last_phase_status": None,
            "last_progress_pct": 0,
            "decision_mode": self.decision_mode,
            "last_decision": None,
            "latency": {},
        }

        self.meta_path.write_text(
            json.dumps(
                {
                    "run_id": self.run_id,
                    "run_name": run_name,
                    "run_dir": str(self.run_dir.resolve()),
                    "trace_path": str(self.trace_path.resolve()),
                    "fallback_trace_path": str(self.fallback_trace_path.resolve()),
                    "checkpoint_path": str(self.checkpoint_path.resolve()),
                    "probe_targets": [target.__dict__ for target in self._probe_targets],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def start(self) -> None:
        if self._probe_thread is None:
            self._probe_thread = threading.Thread(
                target=self._probe_loop,
                name=f"collector-probe-{self.run_id}",
                daemon=True,
            )
            self._probe_thread.start()
        if self._checkpoint_thread is None:
            self._checkpoint_thread = threading.Thread(
                target=self._checkpoint_loop,
                name=f"collector-checkpoint-{self.run_id}",
                daemon=True,
            )
            self._checkpoint_thread.start()
        self.record_log("collector", "Collector started")

    def stop(self, finalize: bool = True) -> dict[str, Any] | None:
        self.record_log("collector", "Collector stopping" if finalize else "Collector pausing")
        self._stop_event.set()
        if self._probe_thread is not None:
            self._probe_thread.join(timeout=3.0)
        if self._checkpoint_thread is not None:
            self._checkpoint_thread.join(timeout=3.0)
        self._flush_checkpoint()
        report = self.finalize_run() if finalize else None
        self.record_log("collector", "Collector stopped" if finalize else "Collector paused")
        return report

    def finalize_run(self) -> dict[str, Any]:
        if self._finalized and self._last_report is not None:
            return self._last_report

        snapshot = self.get_snapshot()
        report = self.build_run_report(snapshot=snapshot)
        self._write_run_artifacts(report)
        self._last_report = report
        self._finalized = True
        return report

    def record_workflow_event(self, event: dict[str, Any]) -> None:
        event_type = str(event.get("event_type") or "workflow_event")
        payload = dict(event)
        payload.pop("event_type", None)
        self.emit(event_type, **payload)

    def record_phase(
        self,
        phase_code: str,
        phase_name: str,
        status: str,
        progress_pct: int | None = None,
        message: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "phase_code": phase_code,
            "phase_name": phase_name,
            "status": status,
        }
        if progress_pct is not None:
            payload["progress_pct"] = int(progress_pct)
        if message:
            payload["message"] = message
        self.emit("phase", **payload)

    def record_checkpoint(
        self,
        checkpoint: str,
        status: str,
        message: str | None = None,
        phase_code: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "checkpoint": checkpoint,
            "status": status,
        }
        if message:
            payload["message"] = message
        if phase_code:
            payload["phase_code"] = phase_code
        self.emit("checkpoint", **payload)

    def record_log(self, source: str, message: str, level: str = "info") -> None:
        self.emit("log", source=source, level=level, message=message)

    def record_error(
        self,
        source: str,
        message: str,
        phase_code: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "source": source,
            "message": message,
            "level": "error",
        }
        if phase_code:
            payload["phase_code"] = phase_code
        if context:
            payload["context"] = context
        self.emit("error", **payload)

    def record_click(
        self,
        selector: str,
        status: str,
        message: str = "",
        latency_ms: float | None = None,
        page_url: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "selector": selector,
            "status": status,
            "message": message,
        }
        if latency_ms is not None:
            payload["latency_ms"] = round(float(latency_ms), 2)
        if page_url:
            payload["page_url"] = page_url
        self.emit("click", **payload)

    def record_latency(
        self,
        target: str,
        url: str,
        latency_ms: float,
        ok: bool,
        status_code: int | None = None,
        error: str | None = None,
        retries_used: int = 0,
    ) -> None:
        payload: dict[str, Any] = {
            "target": target,
            "url": url,
            "latency_ms": round(float(latency_ms), 2),
            "ok": bool(ok),
            "retries_used": max(0, int(retries_used)),
        }
        if status_code is not None:
            payload["status_code"] = int(status_code)
        if error:
            payload["error"] = error
        self.emit("latency", **payload)

    def _should_retry_probe_response(
        self, status_code: int, attempt: int, target: ProbeTarget
    ) -> bool:
        if attempt > target.max_retries:
            return False
        return status_code >= 500

    def _sleep_probe_retry(self, target: ProbeTarget, attempt: int) -> None:
        delay_seconds = max(0.1, float(target.retry_delay_seconds)) * max(1, attempt)
        self._stop_event.wait(delay_seconds)

    def _log_probe_retry(self, target: ProbeTarget, attempt: int, reason: str) -> None:
        self.record_log(
            "collector",
            (
                f"Probe retry for {target.name}: "
                f"attempt={attempt}/{target.max_retries + 1}, reason={reason}"
            ),
            level="warning",
        )

    def emit(self, event_type: str, **payload: Any) -> None:
        event = {
            "timestamp": utc_now_iso(),
            "event_type": event_type,
            **payload,
        }
        with self._lock:
            self._recent_events.append(event)
            self._update_stats_locked(event)
            self._write_event_locked(event)

    def drain_recent_events(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock:
            if not self._recent_events:
                return []
            size = min(max(1, limit), len(self._recent_events))
            events = list(self._recent_events)[-size:]
            self._recent_events.clear()
            return events

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "stats": json.loads(json.dumps(self._stats)),
                "run_dir": str(self.run_dir.resolve()),
                "trace_path": str(self.trace_path.resolve()),
                "fallback_trace_path": str(self.fallback_trace_path.resolve()),
                "checkpoint_path": str(self.checkpoint_path.resolve()),
            }

    def _update_stats_locked(self, event: dict[str, Any]) -> None:
        self._stats["events_total"] += 1
        self._stats["last_updated_at"] = event["timestamp"]

        progress_pct = event.get("progress_pct")
        if isinstance(progress_pct, (int, float)):
            self._stats["last_progress_pct"] = max(0, min(100, int(progress_pct)))

        event_type = str(event.get("event_type", ""))
        if event_type in {"error"} or str(event.get("level", "")).lower() == "error":
            self._stats["errors_total"] += 1

        if event_type == "phase":
            self._stats["last_phase_code"] = event.get("phase_code")
            self._stats["last_phase_name"] = event.get("phase_name")
            self._stats["last_phase_status"] = event.get("status")

        if event_type == "checkpoint":
            self._stats["checkpoints_total"] += 1

        if event_type == "click" and str(event.get("status", "")).lower() != "success":
            self._stats["click_errors_total"] += 1

        if event_type == "latency":
            target = str(event.get("target") or "unknown")
            latency_ms = float(event.get("latency_ms") or 0.0)
            ok = bool(event.get("ok"))
            target_stats = self._stats["latency"].setdefault(
                target,
                {
                    "count": 0,
                    "errors": 0,
                    "last_ms": 0.0,
                    "min_ms": None,
                    "max_ms": None,
                    "avg_ms": 0.0,
                    "last_status_code": None,
                    "last_error": None,
                    "updated_at": None,
                },
            )
            target_stats["count"] += 1
            if not ok:
                target_stats["errors"] += 1
            target_stats["last_ms"] = round(latency_ms, 2)
            target_stats["updated_at"] = event["timestamp"]
            status_code = event.get("status_code")
            if status_code is not None:
                target_stats["last_status_code"] = int(status_code)
            target_stats["last_error"] = event.get("error")

            min_ms = target_stats["min_ms"]
            max_ms = target_stats["max_ms"]
            target_stats["min_ms"] = round(
                latency_ms if min_ms is None else min(min_ms, latency_ms), 2
            )
            target_stats["max_ms"] = round(
                latency_ms if max_ms is None else max(max_ms, latency_ms), 2
            )

            prev_total = target_stats["avg_ms"] * (target_stats["count"] - 1)
            target_stats["avg_ms"] = round((prev_total + latency_ms) / target_stats["count"], 2)

    def _write_event_locked(self, event: dict[str, Any]) -> None:
        line = json.dumps(event, ensure_ascii=False, default=str) + "\n"
        try:
            with self.trace_path.open("a", encoding="utf-8") as file:
                file.write(line)
            if self._pending_fallback:
                with self.trace_path.open("a", encoding="utf-8") as file:
                    for pending in self._pending_fallback:
                        file.write(json.dumps(pending, ensure_ascii=False, default=str) + "\n")
                self._pending_fallback.clear()
        except Exception:
            self._pending_fallback.append(event)
            with self.fallback_trace_path.open("a", encoding="utf-8") as file:
                file.write(line)

    def _flush_checkpoint(self) -> None:
        snapshot = self.get_snapshot()
        self.checkpoint_path.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )

    def _probe_loop(self) -> None:
        if not self._probe_targets:
            return
        session = requests.Session()
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        while not self._stop_event.is_set():
            for target in self._probe_targets:
                if self._stop_event.is_set():
                    break
                started = time.perf_counter()
                total_attempts = max(1, int(target.max_retries) + 1)
                last_status_code: int | None = None
                last_error: str | None = None
                ok = False
                retries_used = 0
                for attempt in range(1, total_attempts + 1):
                    try:
                        response = session.request(
                            method=target.method.upper(),
                            url=target.url,
                            timeout=target.timeout_seconds,
                            verify=target.verify_ssl,
                            allow_redirects=False,
                        )
                        last_status_code = response.status_code
                        if self._should_retry_probe_response(response.status_code, attempt, target):
                            retries_used = attempt
                            self._log_probe_retry(target, attempt, f"HTTP {response.status_code}")
                            self._sleep_probe_retry(target, attempt)
                            continue
                        ok = response.status_code < 500
                        last_error = None if ok else f"HTTP {response.status_code}"
                        retries_used = attempt - 1
                        break
                    except requests.RequestException as exc:
                        last_error = str(exc)
                        if attempt >= total_attempts:
                            retries_used = attempt - 1
                            break
                        retries_used = attempt
                        self._log_probe_retry(target, attempt, last_error)
                        self._sleep_probe_retry(target, attempt)
                elapsed_ms = (time.perf_counter() - started) * 1000
                self.record_latency(
                    target=target.name,
                    url=target.url,
                    latency_ms=elapsed_ms,
                    ok=ok,
                    status_code=last_status_code,
                    error=last_error,
                    retries_used=retries_used,
                )
            self._stop_event.wait(self._probe_interval_seconds)

    def _checkpoint_loop(self) -> None:
        while not self._stop_event.is_set():
            self._stop_event.wait(self._checkpoint_interval_seconds)
            self._flush_checkpoint()

    def build_run_report(self, snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
        snapshot = snapshot or self.get_snapshot()
        stats = snapshot["stats"]
        started_at = self._parse_iso(str(stats["started_at"]))
        ended_at = datetime.now(timezone.utc)
        latency_overview = self._build_latency_overview(stats.get("latency", {}))
        summary = {
            "run_id": stats["run_id"],
            "run_name": stats["run_name"],
            "decision_mode": self.decision_mode,
            "started_at": stats["started_at"],
            "started_hour_local": started_at.astimezone().hour,
            "ended_at": ended_at.isoformat(),
            "duration_seconds": round((ended_at - started_at).total_seconds(), 2),
            "events_total": stats["events_total"],
            "errors_total": stats["errors_total"],
            "click_errors_total": stats["click_errors_total"],
            "checkpoints_total": stats["checkpoints_total"],
            "last_phase_code": stats["last_phase_code"],
            "last_phase_name": stats["last_phase_name"],
            "last_phase_status": stats["last_phase_status"],
            "last_progress_pct": stats["last_progress_pct"],
            "latency": stats.get("latency", {}),
            "latency_overview": latency_overview,
            "run_score": self._score_summary(stats, latency_overview),
        }
        history = self.load_history(self.base_dir)
        comparison = self.compare_runs(summary, history)
        decision = self.decide(summary, comparison, history)
        summary["comparison"] = comparison
        summary["decision"] = {
            "mode": decision.mode,
            "selected": decision.selected,
            "alternatives": decision.alternatives,
            "comparison": decision.comparison,
            "confidence": decision.confidence,
        }
        stats["last_decision"] = summary["decision"]
        return summary

    def _write_run_artifacts(self, report: dict[str, Any]) -> None:
        self.report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        self.report_md_path.write_text(self._render_markdown_report(report), encoding="utf-8")
        self.latest_decision_path.write_text(
            json.dumps(report["decision"], ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        self._append_history_record(report)

    def _append_history_record(self, report: dict[str, Any]) -> None:
        record = {
            "run_id": report["run_id"],
            "run_name": report["run_name"],
            "started_at": report["started_at"],
            "started_hour_local": report["started_hour_local"],
            "ended_at": report["ended_at"],
            "duration_seconds": report["duration_seconds"],
            "decision_mode": report["decision_mode"],
            "run_score": report["run_score"],
            "events_total": report["events_total"],
            "errors_total": report["errors_total"],
            "click_errors_total": report["click_errors_total"],
            "checkpoints_total": report["checkpoints_total"],
            "latency_overview": report["latency_overview"],
            "decision": report["decision"],
        }
        line = json.dumps(record, ensure_ascii=False, default=str)
        with self.history_path.open("a", encoding="utf-8") as file:
            file.write(line + "\n")

    @classmethod
    def load_history(cls, base_dir: str | Path = "runtime_monitor") -> list[dict[str, Any]]:
        history_path = Path(base_dir) / "collector_history.jsonl"
        if not history_path.exists():
            return []
        records: list[dict[str, Any]] = []
        for line in history_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return records

    def compare_runs(
        self,
        current_report: dict[str, Any],
        history: list[dict[str, Any]],
        limit: int = 10,
    ) -> dict[str, Any]:
        recent = history[-max(limit, 1) :]
        current_score = current_report["run_score"]
        ranked_recent = sorted(recent, key=lambda item: float(item.get("run_score", 0.0)))
        best_previous = ranked_recent[0] if ranked_recent else None
        previous_best_score = (
            float(best_previous.get("run_score", current_score)) if best_previous else current_score
        )
        trend = "stable"
        if current_score + 1 < previous_best_score:
            trend = "better"
        elif current_score > previous_best_score + 1:
            trend = "worse"

        hourly_candidates = self._build_hour_windows(history, window_hours=2)
        best_window = hourly_candidates[0] if hourly_candidates else None

        return {
            "history_size": len(history),
            "recent_sample_size": len(recent),
            "current_score": current_score,
            "previous_best_score": previous_best_score,
            "trend": trend,
            "best_previous_run": best_previous,
            "best_window": best_window,
            "top_windows": hourly_candidates[:5],
        }

    def decide(
        self,
        current_report: dict[str, Any],
        comparison: dict[str, Any],
        history: list[dict[str, Any]],
    ) -> DecisionPlan:
        latency = current_report["latency_overview"]
        portal = latency["targets"].get("portal") or latency["targets"].get("api") or {}
        portal_avg = float(portal.get("avg_ms", 0.0) or 0.0)
        portal_error_rate = float(portal.get("error_rate", 0.0) or 0.0)
        click_error_rate = self._rate(
            current_report["click_errors_total"], current_report["events_total"]
        )
        error_rate = self._rate(current_report["errors_total"], current_report["events_total"])
        current_score = float(current_report["run_score"])
        latency_penalty = min(portal_avg / 40.0, 25.0)

        options: list[DecisionOption] = []
        auto_score = max(
            0.0, 100.0 - (current_score / 30.0) - (error_rate * 250.0) - latency_penalty
        )
        options.append(
            DecisionOption(
                key="auto_execute_now",
                score=auto_score,
                label="Auto execute now",
                reason="Latency and error profile are acceptable for direct execution.",
            )
        )

        best_window = comparison.get("best_window")
        window_score = 50.0
        window_reason = "No history yet, use a guarded schedule."
        if best_window:
            window_score = max(
                0.0, 90.0 - float(best_window.get("average_score", current_score)) / 25.0
            )
            window_reason = f"Best historical window: {best_window.get('label')}."
        options.append(
            DecisionOption(
                key="defer_to_best_window",
                score=window_score,
                label="Defer to best window",
                reason=window_reason,
            )
        )

        review_penalty = current_score / 20.0 + portal_error_rate * 300.0 + click_error_rate * 250.0
        review_score = max(0.0, 70.0 + review_penalty)
        options.append(
            DecisionOption(
                key="require_user_review",
                score=review_score,
                label="Require user review",
                reason="Errors or click instability suggest a manual gate before execution.",
            )
        )

        options = sorted(options, key=lambda option: option.score, reverse=True)
        selected: dict[str, Any] | None = None
        if self.decision_mode == "user":
            selected = {
                "key": "user_choice_required",
                "label": "User chooses",
                "reason": "Collector only recommends; user must decide.",
                "score": 0.0,
            }
        else:
            best = options[0]
            confidence = self._decision_confidence(current_report, comparison, history, options)
            selected = {
                "key": best.key,
                "label": best.label,
                "reason": best.reason,
                "score": round(best.score, 2),
                "confidence": confidence,
            }
            if self.decision_mode == "hybrid" and confidence < 0.7:
                selected = {
                    "key": "user_confirmation_required",
                    "label": "User confirmation required",
                    "reason": "Collector has a recommendation, but history is still thin or unstable.",
                    "score": round(best.score, 2),
                    "confidence": confidence,
                }

        return DecisionPlan(
            mode=self.decision_mode,
            selected=selected,
            alternatives=[
                {
                    "key": option.key,
                    "label": option.label,
                    "score": round(option.score, 2),
                    "reason": option.reason,
                }
                for option in options
            ],
            comparison=comparison,
            confidence=self._decision_confidence(current_report, comparison, history, options),
        )

    def _build_latency_overview(self, latency_map: dict[str, Any]) -> dict[str, Any]:
        targets: dict[str, Any] = {}
        total_count = 0
        weighted_avg_sum = 0.0
        total_errors = 0
        for name, value in latency_map.items():
            count = int(value.get("count", 0) or 0)
            avg_ms = float(value.get("avg_ms", 0.0) or 0.0)
            errors = int(value.get("errors", 0) or 0)
            error_rate = self._rate(errors, count)
            targets[name] = {
                "count": count,
                "avg_ms": round(avg_ms, 2),
                "min_ms": value.get("min_ms"),
                "max_ms": value.get("max_ms"),
                "errors": errors,
                "error_rate": round(error_rate, 4),
                "last_ms": value.get("last_ms"),
                "last_status_code": value.get("last_status_code"),
                "last_error": value.get("last_error"),
            }
            total_count += count
            total_errors += errors
            weighted_avg_sum += avg_ms * count
        overall_avg = weighted_avg_sum / total_count if total_count else 0.0
        return {
            "targets": targets,
            "overall_avg_ms": round(overall_avg, 2),
            "overall_error_rate": round(self._rate(total_errors, total_count), 4),
            "sample_count": total_count,
        }

    def _score_summary(self, stats: dict[str, Any], latency_overview: dict[str, Any]) -> float:
        portal = (
            latency_overview["targets"].get("portal")
            or latency_overview["targets"].get("api")
            or {}
        )
        portal_avg = float(portal.get("avg_ms", 0.0) or 0.0)
        portal_error_rate = float(portal.get("error_rate", 0.0) or 0.0)
        overall_error_rate = float(latency_overview.get("overall_error_rate", 0.0) or 0.0)
        click_error_rate = self._rate(
            stats.get("click_errors_total", 0), stats.get("events_total", 0)
        )
        error_rate = self._rate(stats.get("errors_total", 0), stats.get("events_total", 0))
        score = (
            portal_avg * 0.45
            + latency_overview.get("overall_avg_ms", 0.0) * 0.20
            + (portal_error_rate + overall_error_rate) * 2500.0
            + error_rate * 1800.0
            + click_error_rate * 1500.0
        )
        return round(score, 2)

    def _build_hour_windows(
        self,
        history: list[dict[str, Any]],
        window_hours: int = 2,
    ) -> list[dict[str, Any]]:
        hourly: dict[int, list[float]] = {hour: [] for hour in range(24)}
        for record in history:
            hour = record.get("started_hour_local")
            if hour is None:
                continue
            hourly.setdefault(int(hour), []).append(float(record.get("run_score", 0.0) or 0.0))

        windows: list[dict[str, Any]] = []
        for start_hour in range(24):
            bucket_scores: list[float] = []
            bucket_hours: list[int] = []
            for offset in range(window_hours):
                hour = (start_hour + offset) % 24
                scores = hourly.get(hour) or []
                if not scores:
                    continue
                bucket_scores.extend(scores)
                bucket_hours.append(hour)
            if not bucket_scores:
                continue
            average_score = round(mean(bucket_scores), 2)
            windows.append(
                {
                    "start_hour": start_hour,
                    "end_hour": (start_hour + window_hours) % 24,
                    "label": f"{start_hour:02d}:00-{(start_hour + window_hours) % 24:02d}:00",
                    "average_score": average_score,
                    "sample_count": len(bucket_scores),
                    "hours": bucket_hours,
                }
            )

        windows.sort(key=lambda item: (item["average_score"], -item["sample_count"]))
        return windows

    def _decision_confidence(
        self,
        current_report: dict[str, Any],
        comparison: dict[str, Any],
        history: list[dict[str, Any]],
        options: list[DecisionOption],
    ) -> float:
        history_factor = min(0.35, len(history) / 30.0)
        spread_factor = 0.0
        if len(options) >= 2:
            spread = max(0.0, options[0].score - options[1].score)
            spread_factor = min(0.25, spread / 100.0)
        stability_factor = 0.0
        best_window = comparison.get("best_window")
        if best_window and best_window.get("sample_count", 0) >= 2:
            stability_factor = 0.15
        raw = 0.45 + history_factor + spread_factor + stability_factor
        return round(min(0.95, max(0.25, raw)), 2)

    def _render_markdown_report(self, report: dict[str, Any]) -> str:
        decision = report.get("decision", {})
        comparison = report.get("comparison", {})
        latency = report.get("latency_overview", {})
        lines = [
            "# Collector Report",
            "",
            f"- Run: `{report['run_id']}`",
            f"- Mode: `{report['decision_mode']}`",
            f"- Duration: `{report['duration_seconds']}s`",
            f"- Score: `{report['run_score']}`",
            "",
            "## Decision",
            f"- Selected: `{(decision.get('selected') or {}).get('label', 'n/a')}`",
            f"- Confidence: `{decision.get('confidence', 0.0)}`",
            "",
            "## Best Window",
            f"- `{(comparison.get('best_window') or {}).get('label', 'n/a')}`",
            "",
            "## Latency",
        ]
        for name, value in latency.get("targets", {}).items():
            lines.append(
                f"- `{name}` avg={value.get('avg_ms')}ms, errors={value.get('errors')}, error_rate={value.get('error_rate')}"
            )
        return "\n".join(lines) + "\n"

    @staticmethod
    def _parse_iso(value: str) -> datetime:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    @staticmethod
    def _rate(numerator: int | float, denominator: int | float) -> float:
        denominator = float(denominator or 0)
        if denominator <= 0:
            return 0.0
        return float(numerator or 0) / denominator

    @classmethod
    def review_history(
        cls,
        base_dir: str | Path = "runtime_monitor",
        decision_mode: str = "hybrid",
        limit: int = 10,
    ) -> dict[str, Any]:
        history = cls.load_history(base_dir)
        if not history:
            return {
                "history_size": 0,
                "comparison": {},
                "decision": {"mode": decision_mode, "selected": None, "alternatives": []},
            }

        scratch = cls.__new__(cls)
        scratch.base_dir = Path(base_dir)
        scratch.decision_mode = decision_mode

        latest = history[-1]
        recent_history = history[:-1] if len(history) > 1 else history
        comparison = scratch.compare_runs(latest, recent_history, limit=limit)
        decision = scratch.decide(latest, comparison, recent_history)
        return {
            "history_size": len(history),
            "latest_run": latest,
            "comparison": comparison,
            "decision": {
                "mode": decision.mode,
                "selected": decision.selected,
                "alternatives": decision.alternatives,
                "confidence": decision.confidence,
            },
        }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Collector bot utilities.")
    parser.add_argument("--base-dir", default="runtime_monitor", help="Collector history folder.")
    parser.add_argument(
        "--decision-mode",
        default="hybrid",
        choices=["user", "hybrid", "bot"],
        help="Decision policy for review output.",
    )
    parser.add_argument(
        "--review-history",
        action="store_true",
        help="Review history and print a JSON recommendation.",
    )
    args = parser.parse_args()

    if not args.review_history:
        parser.print_help()
        return 0

    report = CollectorBot.review_history(args.base_dir, decision_mode=args.decision_mode)
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
Mini runtime dashboard (Tkinter) for this project.

Features:
- Live phase/progress monitor for workflow_runner
- Event log viewer (trace/checkpoint/error)
- Latency table for API/portal endpoints
- Collector bot integration (trace log + checkpoint + fallback files)
"""

from __future__ import annotations

import argparse
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any

from collector_bot import CollectorBot, ProbeTarget

PHASE_LABELS = {
    "phase_1": "Phase 1 - Bia ho so + Noi dung ho so",
    "phase_2": "Phase 2 - Phieu tiep nhan dau vao",
    "phase_3": "Phase 3 - Cua so tra cuu portal",
    "phase_4": "Phase 4 - Ban quan tri nghiep vu",
    "phase_5": "Phase 5 - Quay nop ho so online",
    "phase_6": "Phase 6 - Phong dieu hanh",
}


class MonitorApp:
    def __init__(self, root: tk.Tk, default_file: Path | None = None) -> None:
        self.root = root
        self.root.title("Business Workflow Monitor")
        self.root.geometry("1220x760")

        self.collector: CollectorBot | None = None
        self.worker_thread: threading.Thread | None = None
        self.worker_result_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self.stop_requested = False
        self.latency_rows: dict[str, str] = {}

        self.file_var = tk.StringVar(value=str(default_file.resolve()) if default_file else "")
        self.api_url_var = tk.StringVar(value="http://localhost:8000/api/stats/overview")
        self.portal_url_var = tk.StringVar(value="https://example.com")
        self.commit_var = tk.BooleanVar(value=False)

        self.phase_var = tk.StringVar(value="Chua bat dau")
        self.status_var = tk.StringVar(value="Idle")
        self.progress_var = tk.IntVar(value=0)
        self.events_var = tk.StringVar(value="Events: 0")
        self.errors_var = tk.StringVar(value="Errors: 0")
        self.click_errors_var = tk.StringVar(value="Click Errors: 0")
        self.checkpoints_var = tk.StringVar(value="Checkpoints: 0")
        self.run_dir_var = tk.StringVar(value="Run dir: -")
        self.summary_var = tk.StringVar(value="Summary: -")
        self.decision_var = tk.StringVar(value="Decision: -")

        self._build_layout()
        self.root.after(400, self._ui_tick)

    def _build_layout(self) -> None:
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        top = ttk.LabelFrame(frame, text="Run Control", padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Markdown File").grid(row=0, column=0, sticky="w")
        entry_file = ttk.Entry(top, textvariable=self.file_var, width=90)
        entry_file.grid(row=0, column=1, padx=8, sticky="we")
        ttk.Button(top, text="Browse", command=self._pick_file).grid(row=0, column=2, padx=4)

        ttk.Label(top, text="API Probe URL").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.api_url_var, width=90).grid(
            row=1, column=1, padx=8, pady=(8, 0), sticky="we"
        )

        ttk.Label(top, text="Portal Probe URL").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.portal_url_var, width=90).grid(
            row=2, column=1, padx=8, pady=(8, 0), sticky="we"
        )

        ttk.Checkbutton(top, text="Commit to Supabase", variable=self.commit_var).grid(
            row=3, column=1, sticky="w", pady=(8, 0)
        )
        ttk.Button(top, text="Start", command=self.start_run).grid(
            row=3, column=2, padx=4, pady=(8, 0), sticky="e"
        )
        ttk.Button(top, text="Pause Collector", command=self.stop_run).grid(
            row=3, column=3, padx=4, pady=(8, 0), sticky="e"
        )
        top.columnconfigure(1, weight=1)

        status = ttk.LabelFrame(frame, text="Phase Progress", padding=10)
        status.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(status, textvariable=self.phase_var).pack(anchor="w")
        ttk.Label(status, textvariable=self.status_var).pack(anchor="w", pady=(2, 0))
        ttk.Progressbar(status, variable=self.progress_var, maximum=100).pack(fill=tk.X, pady=8)
        stats_row = ttk.Frame(status)
        stats_row.pack(fill=tk.X)
        ttk.Label(stats_row, textvariable=self.events_var).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(stats_row, textvariable=self.errors_var).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(stats_row, textvariable=self.click_errors_var).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(stats_row, textvariable=self.checkpoints_var).pack(side=tk.LEFT)
        ttk.Label(status, textvariable=self.run_dir_var).pack(anchor="w", pady=(6, 0))
        ttk.Label(status, textvariable=self.summary_var).pack(anchor="w", pady=(2, 0))
        ttk.Label(status, textvariable=self.decision_var).pack(anchor="w", pady=(2, 0))

        bottom = ttk.Panedwindow(frame, orient=tk.HORIZONTAL)
        bottom.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        latency_box = ttk.LabelFrame(bottom, text="Latency Monitor", padding=8)
        log_box = ttk.LabelFrame(bottom, text="Trace Log", padding=8)
        bottom.add(latency_box, weight=1)
        bottom.add(log_box, weight=2)

        self.latency_tree = ttk.Treeview(
            latency_box,
            columns=("target", "last_ms", "avg_ms", "min_ms", "max_ms", "errors", "status"),
            show="headings",
            height=18,
        )
        for col, width in [
            ("target", 140),
            ("last_ms", 90),
            ("avg_ms", 90),
            ("min_ms", 90),
            ("max_ms", 90),
            ("errors", 80),
            ("status", 120),
        ]:
            self.latency_tree.heading(col, text=col)
            self.latency_tree.column(col, width=width, anchor="center")
        self.latency_tree.pack(fill=tk.BOTH, expand=True)

        self.log_text = ScrolledText(log_box, wrap=tk.WORD, font=("Consolas", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.configure(state="disabled")

    def _pick_file(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Select Markdown workflow file",
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")],
        )
        if chosen:
            self.file_var.set(chosen)

    def start_run(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            messagebox.showwarning("Running", "Workflow is already running.")
            return

        markdown_path = Path(self.file_var.get().strip() or "")
        if not markdown_path.exists():
            messagebox.showerror("Missing file", "Markdown file not found.")
            return

        self._reset_ui_for_new_run()
        self.stop_requested = False

        targets: list[ProbeTarget] = []
        api_url = self.api_url_var.get().strip()
        portal_url = self.portal_url_var.get().strip()
        if api_url:
            targets.append(ProbeTarget(name="api", url=api_url))
        if portal_url:
            targets.append(ProbeTarget(name="portal", url=portal_url))

        self.collector = CollectorBot(
            run_name=markdown_path.stem,
            probe_targets=targets,
            probe_interval_seconds=5.0,
            checkpoint_interval_seconds=4.0,
        )
        self.collector.start()
        self.collector.record_phase(
            "phase_0", "Ban do tong quan", "started", 0, "Monitor run started"
        )
        self.run_dir_var.set(f"Run dir: {self.collector.run_dir.resolve()}")

        commit_mode = self.commit_var.get()
        self.worker_thread = threading.Thread(
            target=self._run_workflow_worker,
            args=(markdown_path, commit_mode),
            name="workflow-runner-thread",
            daemon=True,
        )
        self.worker_thread.start()

    def stop_run(self) -> None:
        self.stop_requested = True
        if self.collector:
            self.collector.record_log(
                "monitor",
                "Pause requested by user. Background probes will stop; workflow may still finish its current step.",
                level="warning",
            )
            self.collector.stop(finalize=False)
        self.status_var.set("Collector paused")

    def _run_workflow_worker(self, markdown_path: Path, commit_mode: bool) -> None:
        assert self.collector is not None
        collector = self.collector
        summary: dict[str, Any] | None = None
        error_text: str | None = None
        try:
            from workflow_runner import run_workflow

            collector.record_log("workflow_runner", f"Starting workflow for {markdown_path}")
            summary = run_workflow(
                markdown_path,
                dry_run=not commit_mode,
                event_hook=collector.record_workflow_event,
            )
            collector.record_log("workflow_runner", "Workflow completed")
        except Exception as exc:
            error_text = str(exc)
            collector.record_error("workflow_runner", error_text, phase_code="phase_6")
        finally:
            report = collector.stop(finalize=True)
            if error_text is None:
                self.worker_result_queue.put(
                    {"ok": True, "summary": summary or {}, "report": report}
                )
            else:
                self.worker_result_queue.put({"ok": False, "error": error_text, "report": report})

    def _reset_ui_for_new_run(self) -> None:
        self.phase_var.set("Dang khoi tao run moi")
        self.status_var.set("Running")
        self.progress_var.set(0)
        self.summary_var.set("Summary: -")
        self.decision_var.set("Decision: -")
        self.latency_rows.clear()
        for item in self.latency_tree.get_children():
            self.latency_tree.delete(item)
        self._append_log_line("=== New run started ===")

    def _append_log_line(self, text: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def _ui_tick(self) -> None:
        self._consume_worker_result()
        self._consume_collector_events()
        self.root.after(400, self._ui_tick)

    def _consume_worker_result(self) -> None:
        try:
            result = self.worker_result_queue.get_nowait()
        except queue.Empty:
            return
        if result["ok"]:
            summary = result["summary"]
            self.status_var.set("Completed")
            self.progress_var.set(100)
            self.summary_var.set(
                "Summary: rows={rows}, queued={queued}, violations={violations}, failed={failed}".format(
                    rows=summary.get("total_rows"),
                    queued=summary.get("queued_actions"),
                    violations=summary.get("violations"),
                    failed=summary.get("failed_rows", 0),
                )
            )
            decision = (result.get("report") or {}).get("decision", {}).get("selected") or {}
            if decision:
                self.decision_var.set(
                    f"Decision: {decision.get('label', '-')}"
                    f" | confidence={decision.get('confidence', '-')}"
                )
        else:
            self.status_var.set("Failed")
            self.summary_var.set(f"Summary: ERROR - {result['error']}")
            self._append_log_line(f"[ERROR] {result['error']}")

    def _consume_collector_events(self) -> None:
        if self.collector is None:
            return

        events = self.collector.drain_recent_events(limit=400)
        for event in events:
            self._handle_event(event)

        snapshot = self.collector.get_snapshot()
        stats = snapshot["stats"]
        self.events_var.set(f"Events: {stats.get('events_total', 0)}")
        self.errors_var.set(f"Errors: {stats.get('errors_total', 0)}")
        self.click_errors_var.set(f"Click Errors: {stats.get('click_errors_total', 0)}")
        self.checkpoints_var.set(f"Checkpoints: {stats.get('checkpoints_total', 0)}")
        last_decision = stats.get("last_decision")
        if isinstance(last_decision, dict) and last_decision.get("selected"):
            selected = last_decision["selected"]
            self.decision_var.set(
                f"Decision: {selected.get('label', '-')}"
                f" | confidence={selected.get('confidence', '-')}"
            )

        for target, values in stats.get("latency", {}).items():
            self._upsert_latency_row(target, values)

    def _upsert_latency_row(self, target: str, values: dict[str, Any]) -> None:
        row = (
            target,
            values.get("last_ms"),
            values.get("avg_ms"),
            values.get("min_ms"),
            values.get("max_ms"),
            values.get("errors"),
            values.get("last_status_code") or values.get("last_error") or "ok",
        )
        if target not in self.latency_rows:
            item_id = self.latency_tree.insert("", tk.END, values=row)
            self.latency_rows[target] = item_id
            return
        self.latency_tree.item(self.latency_rows[target], values=row)

    def _handle_event(self, event: dict[str, Any]) -> None:
        event_type = str(event.get("event_type") or "unknown")

        if event_type == "phase":
            phase_code = event.get("phase_code")
            phase_name = event.get("phase_name") or PHASE_LABELS.get(
                str(phase_code), str(phase_code)
            )
            status = event.get("status") or "-"
            self.phase_var.set(f"{phase_name}")
            self.status_var.set(f"{status}")
            progress = event.get("progress_pct")
            if isinstance(progress, (int, float)):
                self.progress_var.set(max(0, min(100, int(progress))))

        elif event_type in {"progress", "row_result", "checkpoint"}:
            progress = event.get("progress_pct")
            if isinstance(progress, (int, float)):
                self.progress_var.set(max(0, min(100, int(progress))))

        elif event_type == "error":
            self.status_var.set("Error")

        self._append_log_line(self._format_event_line(event))

    def _format_event_line(self, event: dict[str, Any]) -> str:
        raw_ts = str(event.get("timestamp", ""))
        stamp = raw_ts
        try:
            stamp = datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).strftime("%H:%M:%S")
        except Exception:
            pass
        event_type = str(event.get("event_type") or "unknown")
        phase_code = event.get("phase_code")
        message = event.get("message")
        status = event.get("status")
        checkpoint = event.get("checkpoint")
        latency_ms = event.get("latency_ms")
        target = event.get("target")
        source = event.get("source")

        bits = [f"[{stamp}]", event_type]
        if phase_code:
            bits.append(str(phase_code))
        if source:
            bits.append(str(source))
        if checkpoint:
            bits.append(f"checkpoint={checkpoint}")
        if status:
            bits.append(f"status={status}")
        if target:
            bits.append(f"target={target}")
        if latency_ms is not None:
            bits.append(f"latency={latency_ms}ms")
        if message:
            bits.append(str(message))
        return " | ".join(bits)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mini Tkinter monitor for workflow automation.")
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Optional default Markdown workflow file.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = tk.Tk()
    MonitorApp(root, default_file=args.file)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn

from config.input_settings import master_workbook_path
from config.output_settings import project_root, resolve_worker_input_dir


ROOT_DIR = project_root()
PYTHON_PATH = Path(sys.executable).resolve()
WORKER_LAST_INPUT_FILE = ROOT_DIR / "runtime" / "last_gui_worker_input_path.txt"
WORKER_DEFAULT_INPUT = ROOT_DIR / "data" / "input" / "bulk_lookup_1000.csv"
PHASE15_TEMP_INPUT = ROOT_DIR / "runtime" / "web_phase15_input.txt"
WEB_UPLOAD_DIR = ROOT_DIR / "runtime" / "web_uploads"
GUI_BACKUP_NOTE_FILE = ROOT_DIR / "runtime" / "web_backup_batch_note.txt"
WORKER_INPUT_DIR = resolve_worker_input_dir()
PORTAL_RUNTIME_DIR = ROOT_DIR / "runtime" / "portal_bulk_lookup"
HEADROOM_RUNTIME_DIR = ROOT_DIR / "runtime" / "headroom"
MANUAL_BACKUP_DIR = ROOT_DIR / "backups" / "user_control_center_snapshots"

APP_HOST = "127.0.0.1"
APP_PORT = 8765

MSDN_PATTERN = re.compile(r"(?<!\d)(\d{10}(?:-\d{3})?)(?!\d)")


def now_text() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")


class TaskManager:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.counter = 0
        self.tasks: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []

    def create(self, title: str, commands: list[list[str]]) -> str:
        with self.lock:
            self.counter += 1
            task_id = f"TASK-{self.counter:03d}"
            self.tasks[task_id] = {
                "id": task_id,
                "title": title,
                "status": "running",
                "started_at": now_text(),
                "finished_at": "",
                "logs": [f"[{task_id}] Started: {title}"],
                "process": None,
            }
            self.order.append(task_id)
        thread = threading.Thread(target=self._worker, args=(task_id, commands), daemon=True)
        thread.start()
        return task_id

    def _worker(self, task_id: str, commands: list[list[str]]) -> None:
        exit_code = 0
        for command in commands:
            self._log(task_id, "$ " + " ".join(f'"{p}"' if " " in p else p for p in command))
            process = subprocess.Popen(
                command,
                cwd=ROOT_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]["process"] = process
            assert process.stdout is not None
            for line in process.stdout:
                self._log(task_id, line.rstrip("\n"))
            exit_code = process.wait()
            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]["process"] = None
            if exit_code != 0:
                break
        self.finish(task_id, exit_code)

    def _log(self, task_id: str, line: str) -> None:
        with self.lock:
            task = self.tasks.get(task_id)
            if task is None:
                return
            task["logs"].append(f"[{task_id}] {line}")
            task["logs"] = task["logs"][-500:]

    def finish(self, task_id: str, exit_code: int) -> None:
        with self.lock:
            task = self.tasks.get(task_id)
            if task is None:
                return
            task["status"] = "done" if exit_code == 0 else f"exit={exit_code}"
            task["finished_at"] = now_text()
            task["logs"].append(f"[{task_id}] Finished with exit={exit_code}")

    def stop(self, task_id: str) -> bool:
        with self.lock:
            task = self.tasks.get(task_id)
            if task is None:
                return False
            process = task.get("process")
            if process is None or process.poll() is not None:
                return False
            process.terminate()
            task["status"] = "stopping"
            task["logs"].append(f"[{task_id}] Stop requested by user")
            return True

    def snapshot(self) -> list[dict[str, Any]]:
        with self.lock:
            return [self._public_task(self.tasks[task_id]) for task_id in reversed(self.order[-30:])]

    def _public_task(self, task: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": task["id"],
            "title": task["title"],
            "status": task["status"],
            "started_at": task["started_at"],
            "finished_at": task["finished_at"],
            "logs": list(task["logs"][-120:]),
        }

    def running_count(self) -> int:
        with self.lock:
            return sum(1 for task in self.tasks.values() if task["status"] == "running")


task_manager = TaskManager()
app = FastAPI(title="Business Violation Control Center")


def short_path(value: str | Path | None) -> str:
    if not value:
        return "-"
    text = str(value)
    return text if len(text) <= 88 else "..." + text[-85:]


def latest_child(folder: Path, *, directories_only: bool = False) -> Path | None:
    if not folder.exists():
        return None
    try:
        items = [item for item in folder.iterdir() if (item.is_dir() if directories_only else True)]
    except Exception:
        return None
    if not items:
        return None
    return max(items, key=lambda item: item.stat().st_mtime)


def format_mtime(path: Path) -> str:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return "-"


def read_last_input_path() -> Path | None:
    try:
        if not WORKER_LAST_INPUT_FILE.exists():
            return None
        value = WORKER_LAST_INPUT_FILE.read_text(encoding="utf-8").strip()
        if not value:
            return None
        path = Path(value)
        return path if path.exists() else None
    except Exception:
        return None


def count_msdn_like(text: str) -> int:
    return len(dict.fromkeys(MSDN_PATTERN.findall(text or "")))


def count_csv_rows(path: Path) -> int:
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except Exception:
        return -1
    if len(lines) <= 1:
        return 0
    return sum(1 for line in lines[1:] if line.strip())


def write_upload_file(filename: str, content_b64: str) -> Path:
    WEB_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename or "input.txt").name
    target = WEB_UPLOAD_DIR / f"{int(time.time() * 1000)}_{safe_name}"
    data = base64.b64decode(content_b64.encode("utf-8")) if content_b64 else b""
    target.write_bytes(data)
    return target


def write_text_input(text: str, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def compose_backup_note(payload: dict[str, str]) -> Path:
    GUI_BACKUP_NOTE_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{key}={value}" for key, value in payload.items()]
    GUI_BACKUP_NOTE_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return GUI_BACKUP_NOTE_FILE


def status_payload() -> dict[str, Any]:
    workbook = master_workbook_path()
    latest_runtime = latest_child(PORTAL_RUNTIME_DIR, directories_only=True)
    latest_export = latest_child(ROOT_DIR / "export_files")
    latest_backup = latest_child(MANUAL_BACKUP_DIR, directories_only=True)
    latest_input = read_last_input_path()
    return {
        "running_count": task_manager.running_count(),
        "workbook": (
            f"Ready / San sang | {short_path(workbook)} | {format_mtime(workbook)}"
            if workbook.exists()
            else "Missing / Khong tim thay workbook"
        ),
        "runtime": (
            f"{latest_runtime.name} | {format_mtime(latest_runtime)}"
            if latest_runtime else "No runtime / Chua co runtime"
        ),
        "last_export": (
            f"{latest_export.name} | {format_mtime(latest_export)}"
            if latest_export else "No export / Chua co export"
        ),
        "last_manual_backup": (
            f"{latest_backup.name} | {format_mtime(latest_backup)}"
            if latest_backup else "No manual backup / Chua co backup tay"
        ),
        "last_input": (
            f"{latest_input.name} | {count_csv_rows(latest_input)} MSDN | {format_mtime(latest_input)}"
            if latest_input else "No recent input / Chua co input gan day"
        ),
        "headroom": (
            f"{latest_child(HEADROOM_RUNTIME_DIR).name} | {format_mtime(latest_child(HEADROOM_RUNTIME_DIR))}"
            if latest_child(HEADROOM_RUNTIME_DIR) else "No headroom pack / Chua co headroom"
        ),
        "tasks": task_manager.snapshot(),
    }


def prepare_input(mode: str, text_input: str, uploaded_file_name: str, uploaded_file_b64: str) -> tuple[list[str], str]:
    command = [str(PYTHON_PATH), "prepare_worker_msdn_input.py"]
    batch_label = "unknown"
    if mode == "direct":
        if not text_input.strip():
            raise HTTPException(status_code=400, detail="Direct input is empty / Chua nhap MSDN.")
        command.extend(["--text", text_input])
        batch_label = f"{count_msdn_like(text_input)} MSDN direct"
    elif mode == "clipboard":
        if not text_input.strip():
            raise HTTPException(status_code=400, detail="Clipboard text is empty / Clipboard dang rong.")
        command.extend(["--text", text_input])
        batch_label = f"{count_msdn_like(text_input)} MSDN clipboard"
    elif mode == "default":
        command.extend(["--source", str(WORKER_DEFAULT_INPUT)])
        batch_label = WORKER_DEFAULT_INPUT.name
    elif mode == "file":
        if not uploaded_file_name or not uploaded_file_b64:
            raise HTTPException(status_code=400, detail="File input missing / Chua chon file.")
        source = write_upload_file(uploaded_file_name, uploaded_file_b64)
        command.extend(["--source", str(source)])
        batch_label = source.name
    else:
        raise HTTPException(status_code=400, detail="Invalid mode / Mode khong hop le.")
    command.extend(["--path-file", str(WORKER_LAST_INPUT_FILE)])
    return command, batch_label


def run_prepare_sync(command: list[str]) -> Path:
    result = subprocess.run(
        command,
        cwd=ROOT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise HTTPException(status_code=500, detail=result.stdout.strip() or "prepare_worker_msdn_input.py failed")
    source = read_last_input_path()
    if source is None:
        raise HTTPException(status_code=500, detail="Cannot resolve prepared worker input / Khong doc duoc worker input.")
    return source


def phase_intake_source(mode: str, text_input: str, uploaded_file_name: str, uploaded_file_b64: str) -> Path:
    if mode == "default":
        return WORKER_DEFAULT_INPUT
    if mode == "file":
        if not uploaded_file_name or not uploaded_file_b64:
            raise HTTPException(status_code=400, detail="File input missing / Chua chon file.")
        return write_upload_file(uploaded_file_name, uploaded_file_b64)
    if not text_input.strip():
        raise HTTPException(status_code=400, detail="Batch text is empty / Chua nhap batch.")
    return write_text_input(text_input, PHASE15_TEMP_INPUT)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return HTML


@app.get("/api/status")
def api_status() -> JSONResponse:
    return JSONResponse(status_payload())


@app.post("/api/tasks/{task_id}/stop")
def api_stop_task(task_id: str) -> JSONResponse:
    ok = task_manager.stop(task_id)
    return JSONResponse({"ok": ok})


@app.post("/api/run/p1")
async def api_run_p1(request: Request) -> JSONResponse:
    payload = await request.json()
    mode = str(payload.get("mode") or "direct")
    text_input = str(payload.get("text_input") or "")
    max_items = str(payload.get("max_items") or "1000")
    max_retries = str(payload.get("max_retries") or "3")
    delay_seconds = str(payload.get("delay_seconds") or "0.8")
    parallel_tabs = str(payload.get("parallel_tabs") or "1")
    input_file_name = str(payload.get("input_file_name") or "")
    input_file_b64 = str(payload.get("input_file_b64") or "")
    prepare_command, batch_label = prepare_input(mode, text_input, input_file_name, input_file_b64)
    prepared_input = run_prepare_sync(prepare_command)
    commands = [
        [str(PYTHON_PATH), "import_msdn_to_master_workbook.py", "--source", str(prepared_input), "--duplicate-mode", "input"],
        [str(PYTHON_PATH), "backup_sqlite.py", "--purpose", "backup"],
        [
            str(PYTHON_PATH), "portal_bulk_lookup_worker.py",
            "--input", str(prepared_input),
            "--max-items", max_items or "1000",
            "--delay-seconds", delay_seconds or "0.8",
            "--max-retries", max_retries or "3",
            "--parallel-tabs", parallel_tabs or "1",
        ],
        [str(PYTHON_PATH), "sync_worker_results_to_master_workbook.py"],
        [str(PYTHON_PATH), "restore_master_workbook_control_plane.py"],
    ]
    task_id = task_manager.create(f"P1 scrape / Chay P1 ({batch_label})", commands)
    return JSONResponse({"ok": True, "task_id": task_id})


@app.post("/api/run/p1-prepare")
async def api_run_p1_prepare(request: Request) -> JSONResponse:
    payload = await request.json()
    mode = str(payload.get("mode") or "direct")
    text_input = str(payload.get("text_input") or "")
    max_items = str(payload.get("max_items") or "1000")
    max_retries = str(payload.get("max_retries") or "3")
    delay_seconds = str(payload.get("delay_seconds") or "0.8")
    parallel_tabs = str(payload.get("parallel_tabs") or "1")
    input_file_name = str(payload.get("input_file_name") or "")
    input_file_b64 = str(payload.get("input_file_b64") or "")
    prepare_command, batch_label = prepare_input(mode, text_input, input_file_name, input_file_b64)
    source = run_prepare_sync(prepare_command)
    commands = [
        [str(PYTHON_PATH), "import_msdn_to_master_workbook.py", "--source", str(source), "--duplicate-mode", "input"],
        [
            str(PYTHON_PATH), "phase_intake_flow.py",
            "--input", str(source),
            "--default-flow-if-blank", "auto",
            "--p1-sqlite-write-mode", "append",
            "--p1-max-items", max_items or "1000",
            "--p1-delay-seconds", delay_seconds or "0.8",
            "--p1-max-retries", max_retries or "3",
            "--p1-parallel-tabs", parallel_tabs or "1",
        ],
        [str(PYTHON_PATH), "sync_worker_results_to_master_workbook.py"],
        [str(PYTHON_PATH), "sync_phase_intake_draft_to_master_workbook.py"],
    ]
    task_id = task_manager.create(f"P1 prepare / Chay P1 va prepare ({batch_label})", commands)
    return JSONResponse({"ok": True, "task_id": task_id})


@app.post("/api/run/manual-backup")
async def api_run_manual_backup(request: Request) -> JSONResponse:
    payload = await request.json()
    content = str(payload.get("content") or "")
    batch_note = str(payload.get("batch_note") or "")
    if not content.strip():
        raise HTTPException(status_code=400, detail="Backup content is required / Can nhap content backup.")
    note_file = compose_backup_note(
        {
            "created_at": now_text(),
            "content": content.strip(),
            "batch_note": batch_note.strip(),
        }
    )
    commands = [[
        str(PYTHON_PATH), "manual_user_snapshot_backup.py",
        "--content", content.strip(),
        "--batch-note-file", str(note_file),
    ]]
    task_id = task_manager.create(f"Manual backup / Backup tay ({content.strip()})", commands)
    return JSONResponse({"ok": True, "task_id": task_id})


def quick_task(title: str, command: list[str]) -> JSONResponse:
    task_id = task_manager.create(title, [command])
    return JSONResponse({"ok": True, "task_id": task_id})


@app.post("/api/run/sqlite-review")
def api_sqlite_review() -> JSONResponse:
    return quick_task("SQLite review / Review SQLite", [str(PYTHON_PATH), "review_sqlite.py", "--limit", "30"])


@app.post("/api/run/export")
def api_export() -> JSONResponse:
    return quick_task("Export / Xuat file", [str(PYTHON_PATH), "export_office_bundle.py", "--formats", ".xlsx", "--export-mode", "append"])


@app.post("/api/run/validate-workbook")
def api_validate_workbook() -> JSONResponse:
    return quick_task("Validate workbook / Kiem tra workbook", [str(PYTHON_PATH), "validate_master_workbook_quality.py"])


@app.post("/api/run/open-workbook")
def api_open_workbook() -> JSONResponse:
    return quick_task("Open workbook / Mo workbook", ["cmd", "/c", "start", "", str(master_workbook_path())])


@app.post("/api/run/open-portal")
def api_open_portal() -> JSONResponse:
    return quick_task("Open portal / Mo portal", ["cmd", "/c", str(ROOT_DIR / "launchers" / "open_portal_browser.bat")])


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Business Violation Control Center</title>
  <style>
    :root {
      --bg:#eef3fb; --panel:#ffffff; --border:#d8e1ef; --text:#102033; --muted:#5b6472;
      --blue:#dbeafe; --green:#dcfce7; --yellow:#fef3c7; --violet:#ede9fe; --slate:#e2e8f0;
      --accent:#1d4ed8;
    }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Segoe UI, Arial, sans-serif; background:var(--bg); color:var(--text); }
    .shell { min-height:100vh; display:flex; align-items:flex-start; justify-content:center; padding:12px; overflow:auto; }
    .app {
      width:min(480px, calc(100vw - 24px));
      min-width:360px;
      max-width:640px;
      min-height:260px;
      max-height:calc(100vh - 24px);
      resize:both;
      overflow:auto;
      background:rgba(255,255,255,0.56);
      border:1px solid var(--border);
      border-radius:14px;
      padding:10px;
      backdrop-filter:blur(8px);
    }
    .title { padding:8px 10px 14px; }
    .title h1 { margin:0; font-size:18px; }
    .title p { margin:6px 0 0; color:var(--muted); font-size:12px; line-height:1.4; }
    .panel { background:var(--panel); border:2px solid var(--border); border-radius:12px; padding:10px; margin-bottom:10px; }
    .panel.flow { border-color:var(--blue); }
    .panel.observe { border-color:var(--green); }
    .panel.tools { border-color:var(--yellow); }
    .panel.log { border-color:var(--violet); }
    .panel h2 { margin:0; font-size:14px; }
    .sub { color:var(--muted); font-size:11px; line-height:1.4; margin:6px 0 10px; }
    .grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
    .stack { display:grid; gap:8px; }
    .info { background:#f8fafc; border:1px solid var(--border); border-radius:10px; padding:8px; }
    .info b { display:block; font-size:11px; margin-bottom:4px; }
    .info span { color:var(--muted); font-size:11px; line-height:1.35; white-space:pre-wrap; }
    .input-row { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px; }
    .input-row label { font-size:11px; color:var(--muted); }
    textarea, input[type=text], input[type=number], select {
      width:100%; border:1px solid var(--border); border-radius:8px; padding:8px; font:inherit; background:#fff;
    }
    textarea { min-height:110px; resize:vertical; }
    .small-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:8px; }
    .btn-grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
    button {
      border:1px solid #bfd1ec; background:#fff; color:var(--text); padding:8px 10px; border-radius:9px; cursor:pointer;
      font:600 12px Segoe UI, Arial, sans-serif;
    }
    button.primary { background:#e8f0ff; border-color:#b9d1ff; }
    button.warn { background:#fff7e2; border-color:#f6d48d; }
    .progress { display:grid; grid-template-columns:repeat(4,1fr); gap:6px; }
    .pill { border-radius:10px; padding:8px; font-size:11px; border:1px solid var(--border); background:var(--slate); }
    .pill.active { background:var(--blue); }
    .pill.ok { background:var(--green); }
    .task-list, .log-box {
      border:1px solid var(--border); border-radius:10px; background:#0f172a; color:#e5e7eb; font-family:Consolas, monospace;
      font-size:11px; padding:8px; height:180px; overflow:auto; white-space:pre-wrap;
    }
    .task-list { background:#fff; color:var(--text); font-family:Consolas, monospace; height:140px; }
    .task-item { border-bottom:1px solid var(--border); padding:6px 0; }
    .task-item:last-child { border-bottom:none; }
    .toolbar { display:flex; gap:8px; align-items:center; justify-content:space-between; margin-bottom:8px; }
    .muted { color:var(--muted); font-size:11px; }
    @media (max-width: 560px) {
      .grid-2, .btn-grid, .progress, .small-grid { grid-template-columns:1fr; }
      .app { width:calc(100vw - 18px); min-width:auto; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="app">
      <div class="title">
        <h1>Control Center / Trung tam dieu khien</h1>
        <p>Compact web GUI. Resize freely, scroll when needed, bilingual labels for shared use.</p>
      </div>

      <div class="panel flow">
        <h2>Flow / Luong xu ly</h2>
        <div class="sub">Run any lane at any time. Tasks run in parallel and do not block each other.</div>
        <div class="progress">
          <div id="p1-pill" class="pill">P1<br>Scrape current state</div>
          <div id="prepare-pill" class="pill">Prepare<br>Route for P2</div>
          <div id="workbook-pill" class="pill">Workbook<br>00_MASTER sync</div>
          <div id="export-pill" class="pill">Export<br>User snapshot</div>
        </div>
      </div>

      <div class="panel">
        <h2>Input / Nguon vao</h2>
        <div class="sub">Direct text, clipboard text, uploaded file, or default file.</div>
        <div class="input-row">
          <label><input type="radio" name="mode" value="direct" checked> Direct / Truc tiep</label>
          <label><input type="radio" name="mode" value="clipboard"> Clipboard</label>
          <label><input type="radio" name="mode" value="file"> File</label>
          <label><input type="radio" name="mode" value="default"> Default</label>
        </div>
        <textarea id="text_input" placeholder="Paste MSDN here / Dan batch MSDN tai day"></textarea>
        <div class="small-grid" style="margin-top:8px">
          <input id="file_input" type="file" />
          <button onclick="pasteClipboard()">Read clipboard / Doc clipboard</button>
        </div>
        <div class="small-grid" style="margin-top:8px">
          <input id="max_items" type="number" value="1000" placeholder="Max items">
          <input id="max_retries" type="number" value="3" placeholder="Max retries">
          <input id="delay_seconds" type="text" value="0.8" placeholder="Delay">
          <input id="parallel_tabs" type="number" value="1" placeholder="Parallel tabs">
        </div>
      </div>

      <div class="panel tools">
        <h2>Run / Dieu khien</h2>
        <div class="btn-grid">
          <button class="primary" onclick="runP1()">Run P1 / Chay P1</button>
          <button class="primary" onclick="runP1Prepare()">Run P1 + Prepare</button>
          <button onclick="openWorkbook()">Open workbook / Mo workbook</button>
          <button onclick="openPortal()">Open portal / Mo portal</button>
          <button onclick="runReview()">SQLite review / Review SQLite</button>
          <button onclick="runExport()">Export / Xuat file</button>
          <button onclick="runValidate()">Validate workbook</button>
          <button class="warn" onclick="refreshStatus()">Refresh / Lam moi</button>
        </div>
      </div>

      <div class="panel observe">
        <h2>Manual backup / Backup chu dong</h2>
        <div class="sub">Format: dd.mm.yy.content.hh.mm.AM/PM. Creates a dedicated snapshot folder with workbook, scrape input, latest scrape runtime, export, and manifest.</div>
        <div class="small-grid">
          <input id="backup_content" type="text" value="manual-snapshot" placeholder="Backup content" />
          <button class="warn" onclick="runManualBackup()">Backup now / Backup ngay</button>
        </div>
      </div>

      <div class="panel observe">
        <h2>Observe / Quan sat</h2>
        <div class="grid-2">
          <div class="stack">
            <div class="info"><b>Workbook</b><span id="workbook"></span></div>
            <div class="info"><b>Last input</b><span id="last_input"></span></div>
            <div class="info"><b>Last export</b><span id="last_export"></span></div>
          </div>
          <div class="stack">
            <div class="info"><b>Portal runtime</b><span id="runtime"></span></div>
            <div class="info"><b>Manual backup</b><span id="last_manual_backup"></span></div>
            <div class="info"><b>Running tasks</b><span id="running_count"></span></div>
          </div>
        </div>
      </div>

      <div class="panel tools">
        <div class="toolbar">
          <h2 style="margin:0">Tasks / Tien trinh song song</h2>
          <button onclick="stopSelected()">Stop selected / Dung task</button>
        </div>
        <div id="task_list" class="task-list"></div>
      </div>

      <div class="panel log">
        <div class="toolbar">
          <h2 style="margin:0">Log / Nhat ky</h2>
          <span class="muted">Click a task to inspect logs.</span>
        </div>
        <div id="log_box" class="log-box">No task selected / Chua chon task</div>
      </div>
    </div>
  </div>

  <script>
    let latestTasks = [];
    let selectedTaskId = null;

    function formData() {
      const fd = new FormData();
      const mode = document.querySelector('input[name="mode"]:checked').value;
      fd.append('mode', mode);
      fd.append('text_input', document.getElementById('text_input').value || '');
      fd.append('max_items', document.getElementById('max_items').value || '1000');
      fd.append('max_retries', document.getElementById('max_retries').value || '3');
      fd.append('delay_seconds', document.getElementById('delay_seconds').value || '0.8');
      fd.append('parallel_tabs', document.getElementById('parallel_tabs').value || '1');
      const file = document.getElementById('file_input').files[0];
      if (file) fd.append('input_file', file);
      return fd;
    }

    async function buildPayload() {
      const mode = document.querySelector('input[name="mode"]:checked').value;
      const payload = {
        mode,
        text_input: document.getElementById('text_input').value || '',
        max_items: document.getElementById('max_items').value || '1000',
        max_retries: document.getElementById('max_retries').value || '3',
        delay_seconds: document.getElementById('delay_seconds').value || '0.8',
        parallel_tabs: document.getElementById('parallel_tabs').value || '1',
        input_file_name: '',
        input_file_b64: ''
      };
      const file = document.getElementById('file_input').files[0];
      if (file) {
        payload.input_file_name = file.name;
        payload.input_file_b64 = await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => {
            const result = String(reader.result || '');
            const base64 = result.includes(',') ? result.split(',').pop() : result;
            resolve(base64 || '');
          };
          reader.onerror = reject;
          reader.readAsDataURL(file);
        });
      }
      return payload;
    }

    async function post(url, body) {
      const res = await fetch(url, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body || {}) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Request failed');
      return data;
    }

    async function runP1() {
      try { await post('/api/run/p1', await buildPayload()); await refreshStatus(); } catch (e) { alert(e.message); }
    }
    async function runP1Prepare() {
      try { await post('/api/run/p1-prepare', await buildPayload()); await refreshStatus(); } catch (e) { alert(e.message); }
    }
    async function runReview() { try { await post('/api/run/sqlite-review', {}); await refreshStatus(); } catch (e) { alert(e.message); } }
    async function runExport() { try { await post('/api/run/export', {}); await refreshStatus(); } catch (e) { alert(e.message); } }
    async function runValidate() { try { await post('/api/run/validate-workbook', {}); await refreshStatus(); } catch (e) { alert(e.message); } }
    async function openWorkbook() { try { await post('/api/run/open-workbook', {}); await refreshStatus(); } catch (e) { alert(e.message); } }
    async function openPortal() { try { await post('/api/run/open-portal', {}); await refreshStatus(); } catch (e) { alert(e.message); } }

    async function runManualBackup() {
      try {
        await post('/api/run/manual-backup', {
          content: document.getElementById('backup_content').value || 'manual-snapshot',
          batch_note: document.getElementById('text_input').value || ''
        });
        await refreshStatus();
      } catch (e) { alert(e.message); }
    }

    async function stopSelected() {
      if (!selectedTaskId) return;
      await fetch(`/api/tasks/${selectedTaskId}/stop`, { method:'POST' });
      await refreshStatus();
    }

    async function pasteClipboard() {
      try {
        const text = await navigator.clipboard.readText();
        document.getElementById('text_input').value = text;
        document.querySelector('input[value="clipboard"]').checked = true;
      } catch (e) {
        alert('Clipboard unavailable / Khong doc duoc clipboard');
      }
    }

    function setProgress(status) {
      document.getElementById('p1-pill').className = 'pill';
      document.getElementById('prepare-pill').className = 'pill';
      document.getElementById('workbook-pill').className = 'pill';
      document.getElementById('export-pill').className = 'pill';
      if (status.running_count > 0) document.getElementById('p1-pill').classList.add('active');
      if (!status.runtime.includes('No runtime') && !status.runtime.includes('Chua co runtime')) document.getElementById('p1-pill').classList.add('ok');
      if (latestTasks.some(t => t.title.toLowerCase().includes('prepare') && t.status === 'running')) document.getElementById('prepare-pill').classList.add('active');
      if (status.workbook.includes('Ready') || status.workbook.includes('San sang')) document.getElementById('workbook-pill').classList.add('ok');
      if (!status.last_export.includes('No export') && !status.last_export.includes('Chua co export')) document.getElementById('export-pill').classList.add('ok');
    }

    function renderTasks(tasks) {
      latestTasks = tasks;
      const container = document.getElementById('task_list');
      container.innerHTML = '';
      tasks.forEach(task => {
        const div = document.createElement('div');
        div.className = 'task-item';
        div.style.cursor = 'pointer';
        div.innerHTML = `<b>${task.id}</b> | ${task.status} | ${task.title}<br><span class="muted">${task.started_at}${task.finished_at ? ' -> ' + task.finished_at : ''}</span>`;
        div.onclick = () => {
          selectedTaskId = task.id;
          document.getElementById('log_box').textContent = task.logs.join('\n');
        };
        container.appendChild(div);
      });
      if (!selectedTaskId && tasks.length) {
        selectedTaskId = tasks[0].id;
        document.getElementById('log_box').textContent = tasks[0].logs.join('\n');
      }
    }

    async function refreshStatus() {
      const res = await fetch('/api/status');
      const data = await res.json();
      document.getElementById('workbook').textContent = data.workbook;
      document.getElementById('runtime').textContent = data.runtime;
      document.getElementById('last_export').textContent = data.last_export;
      document.getElementById('last_manual_backup').textContent = data.last_manual_backup;
      document.getElementById('last_input').textContent = data.last_input;
      document.getElementById('running_count').textContent = `${data.running_count} task(s) running`;
      renderTasks(data.tasks);
      setProgress(data);
    }

    refreshStatus();
    setInterval(refreshStatus, 2500);
  </script>
</body>
</html>
"""


def main() -> None:
    if os.name == "nt" and hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    uvicorn.run(app, host=APP_HOST, port=APP_PORT, log_level="warning")


if __name__ == "__main__":
    main()

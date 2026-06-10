from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from config.input_settings import master_workbook_path, resolve_input_user_root
from config.output_settings import project_root, resolve_worker_input_dir


ROOT_DIR = project_root()
PYTHON_PATH = Path(sys.executable).resolve()
WORKER_LAST_INPUT_FILE = ROOT_DIR / "runtime" / "last_gui_worker_input_path.txt"
WORKER_DEFAULT_INPUT = ROOT_DIR / "data" / "input" / "bulk_lookup_1000.csv"
PHASE15_TEMP_INPUT = ROOT_DIR / "runtime" / "gui_phase15_input.txt"
GUI_BACKUP_NOTE_FILE = ROOT_DIR / "runtime" / "gui_backup_batch_note.txt"
WORKER_INPUT_DIR = resolve_worker_input_dir()
PORTAL_RUNTIME_DIR = ROOT_DIR / "runtime" / "portal_bulk_lookup"
HEADROOM_RUNTIME_DIR = ROOT_DIR / "runtime" / "headroom"

COLOR_BG = "#f7f8fc"
COLOR_PANEL = "#ffffff"
COLOR_BORDER = "#d7dee8"
COLOR_TEXT = "#1f2937"
COLOR_MUTED = "#667085"
COLOR_PRIMARY = "#2563eb"
COLOR_SUCCESS = "#0f766e"
COLOR_WARNING = "#b45309"
COLOR_DANGER = "#b42318"
COLOR_FLOW = "#eef4ff"
COLOR_OBSERVE = "#eefbf3"
COLOR_TOOLS = "#fff8e8"
COLOR_LOG = "#f4f1ff"
COLOR_IDLE = "#eef2f6"
COLOR_ACTIVE = "#dbeafe"


class StatusCache:
    def __init__(self) -> None:
        self._values: dict[str, tuple[object, str]] = {}

    def get(self, key: str, signature: object, builder) -> str:
        cached = self._values.get(key)
        if cached is not None and cached[0] == signature:
            return cached[1]
        value = builder()
        self._values[key] = (signature, value)
        return value


class ProjectRunGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Business Violation System - Control Center")
        self.root.geometry("960x640")
        self.root.minsize(760, 520)
        self.root.configure(bg=COLOR_BG)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.observability_queue: queue.Queue[dict[str, str]] = queue.Queue()
        self.active_processes: dict[str, subprocess.Popen[str]] = {}
        self.task_threads: dict[str, threading.Thread] = {}
        self.task_records: dict[str, dict[str, str]] = {}
        self.task_order: list[str] = []
        self.task_counter = 0
        self.observability_refresh_inflight = False
        self.observability_refresh_pending = False
        self.status_cache = StatusCache()

        self.input_mode = tk.StringVar(value="direct")
        self.file_path = tk.StringVar(value="")
        self.max_items = tk.StringVar(value="1000")
        self.max_retries = tk.StringVar(value="3")
        self.delay_seconds = tk.StringVar(value="0.8")
        self.parallel_tabs = tk.StringVar(value="1")
        self.backup_content = tk.StringVar(value="manual-snapshot")
        self.status_text = tk.StringVar(value="San sang cho batch moi.")

        self.current_mode_text = tk.StringVar(value="Nhap truc tiep")
        self.current_input_preview = tk.StringVar(value="Chua co input duoc chon.")
        self.current_worker_input_path = tk.StringVar(value="-")
        self.current_workbook_status = tk.StringVar(value="-")
        self.current_runtime_status = tk.StringVar(value="-")
        self.current_last_run_status = tk.StringVar(value="-")
        self.current_last_export_status = tk.StringVar(value="-")
        self.current_headroom_status = tk.StringVar(value="-")
        self.current_ms_book_status = tk.StringVar(value="-")
        self.current_batch_now = tk.StringVar(value="Chua co batch dang xu ly.")
        self.current_batch_last = tk.StringVar(value="Chua co batch gan nhat.")
        self.current_last_manual_backup = tk.StringVar(value="Chua co backup tay gan day.")
        self.running_tasks_status = tk.StringVar(value="Khong co task dang chay.")
        self.action_feedback_text = tk.StringVar(value="Chua co thao tac moi.")
        self.action_feedback_detail = tk.StringVar(
            value="Bam mot nut run, GUI se bao da nhan lenh ngay tai day."
        )

        self.info_labels: dict[str, tk.Label] = {}
        self.info_frames: dict[str, tk.Frame] = {}
        self.progress_cards: dict[str, tuple[tk.Frame, tk.Label, tk.Label]] = {}
        self.action_feedback_widgets: tuple[tk.Frame, tk.Label, tk.Label] | None = None
        self._build_ui()
        self.root.after(120, self.refresh_observability)
        self.root.after(150, self._drain_logs)
        self.root.after(180, self._drain_observability)
        self.root.after(5000, self._heartbeat_refresh)

    def _build_ui(self) -> None:
        self._build_base_styles()

        canvas = tk.Canvas(self.root, bg=COLOR_BG, highlightthickness=0)
        y_scroll = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=y_scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")

        outer = tk.Frame(canvas, bg=COLOR_BG, padx=14, pady=14)
        window_id = canvas.create_window((0, 0), window=outer, anchor="nw")

        def _refresh_scroll_region(_event=None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _fit_inner_width(event) -> None:
            canvas.itemconfigure(window_id, width=event.width)

        def _on_mousewheel(event) -> None:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        outer.bind("<Configure>", _refresh_scroll_region)
        canvas.bind("<Configure>", _fit_inner_width)
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(2, weight=1)

        self._build_header(outer)
        self._build_summary_strip(outer)
        self._build_main_tabs(outer)

        footer = tk.Frame(outer, bg=COLOR_PANEL, highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        footer.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        footer.grid_columnconfigure(0, weight=1)
        tk.Label(
            footer,
            textvariable=self.status_text,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        tk.Label(
            footer,
            textvariable=self.running_tasks_status,
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(3, 0))
        ttk.Button(footer, text="Lam moi trang thai", command=self.refresh_observability).grid(row=0, column=1, sticky="e")

    def _build_base_styles(self) -> None:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 19, "bold"), foreground=COLOR_TEXT, background=COLOR_BG)
        style.configure("SubHeader.TLabel", font=("Segoe UI", 10), foreground=COLOR_MUTED, background=COLOR_BG)
        style.configure("SectionTitle.TLabel", font=("Segoe UI", 12, "bold"), foreground=COLOR_TEXT, background=COLOR_PANEL)
        style.configure("SectionText.TLabel", font=("Segoe UI", 10), foreground=COLOR_MUTED, background=COLOR_PANEL)

    def _build_header(self, parent: tk.Frame) -> None:
        header = tk.Frame(parent, bg=COLOR_BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)

        ttk.Label(header, text="Control Center", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text=(
                "Nhap MSDN, chay scrape, xem trang thai workbook va runtime, "
                "sau do quyet dinh dung lai hay tiep sang prepare cho P2."
            ),
            style="SubHeader.TLabel",
            wraplength=1200,
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

    def _build_summary_strip(self, parent: tk.Frame) -> None:
        strip = tk.Frame(parent, bg=COLOR_BG)
        strip.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        for col in range(4):
            strip.grid_columnconfigure(col, weight=1)

        items = [
            ("Batch hien tai", self.current_batch_now, "batch_now"),
            ("Workbook", self.current_workbook_status, "workbook"),
            ("Portal runtime", self.current_runtime_status, "runtime"),
            ("MS_BOOK hom nay", self.current_ms_book_status, "ms_book"),
        ]
        for idx, (title, variable, key) in enumerate(items):
            self._info_block(strip, title, variable, key, use_grid=True, row=0, column=idx, register_state=False)

    def _build_main_tabs(self, parent: tk.Frame) -> None:
        host = tk.Frame(parent, bg=COLOR_BG)
        host.grid(row=2, column=0, sticky="nsew")
        host.grid_columnconfigure(0, weight=1)
        host.grid_rowconfigure(0, weight=1)

        notebook = ttk.Notebook(host)
        notebook.grid(row=0, column=0, sticky="nsew")

        run_tab = tk.Frame(notebook, bg=COLOR_BG, padx=12, pady=12)
        observe_tab = tk.Frame(notebook, bg=COLOR_BG, padx=12, pady=12)
        task_tab = tk.Frame(notebook, bg=COLOR_BG, padx=12, pady=12)
        log_tab = tk.Frame(notebook, bg=COLOR_BG, padx=12, pady=12)

        for tab in (run_tab, observe_tab, task_tab, log_tab):
            tab.grid_columnconfigure(0, weight=1)

        notebook.add(run_tab, text="Run")
        notebook.add(observe_tab, text="Quan sat")
        notebook.add(task_tab, text="Task")
        notebook.add(log_tab, text="Log")

        self._build_flow_panel(run_tab)
        self._build_input_panel(run_tab)
        self._build_actions_panel(run_tab)

        self._build_observe_panel(observe_tab)
        self._build_tools_panel(observe_tab)

        self._build_tasks_panel(task_tab)
        self._build_log_panel(log_tab)

    def _panel(self, parent: tk.Frame, title: str, subtitle: str, accent: str) -> tk.Frame:
        wrapper = tk.Frame(parent, bg=accent, padx=2, pady=2)
        shell = tk.Frame(wrapper, bg=COLOR_PANEL, padx=12, pady=12)
        shell.pack(fill="both", expand=True)
        tk.Label(shell, text=title, bg=COLOR_PANEL, fg=COLOR_TEXT, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(shell, text=subtitle, bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9), wraplength=620, justify="left").pack(anchor="w", pady=(2, 8))
        content = tk.Frame(shell, bg=COLOR_PANEL)
        content.pack(fill="both", expand=True)
        wrapper.inner = content  # type: ignore[attr-defined]
        return wrapper

    def _build_flow_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Flow dieu phoi",
            "Luon scrape current state truoc. Sau do moi quyet dinh dung lai hay tiep tuc prepare cho P2.",
            COLOR_FLOW,
        )
        panel.grid(row=0, column=0, sticky="ew")
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=1)
        inner.grid_rowconfigure(1, weight=1)

        cards = [
            ("1. Nhap batch", "Dan MSDN, dung clipboard, hoac browse file."),
            ("2. Chon flow", "Chi scrape, di vao 00_MASTER, hoac tao MS_BOOK lane."),
            ("3. Theo doi", "Xem task, log, workbook, SQLite va export trong cac tab."),
        ]
        for idx, (title, desc) in enumerate(cards):
            card = tk.Frame(inner, bg=COLOR_BG, highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            tk.Label(card, text=title, bg=COLOR_BG, fg=COLOR_TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(card, text=desc, bg=COLOR_BG, fg=COLOR_MUTED, font=("Segoe UI", 9), wraplength=260, justify="left").pack(anchor="w", pady=(4, 0))

        progress_wrap = tk.Frame(inner, bg=COLOR_PANEL)
        progress_wrap.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        progress_wrap.grid_columnconfigure(0, weight=1)
        progress_wrap.grid_columnconfigure(1, weight=1)
        progress_wrap.grid_columnconfigure(2, weight=1)
        progress_wrap.grid_columnconfigure(3, weight=1)

        progress_defs = [
            ("p1", "P1", "Scrape current state"),
            ("prepare", "Prepare", "Route tiep cho P2"),
            ("workbook", "Workbook", "Cap nhat 00_MASTER"),
            ("export", "Export", "Snapshot cho user"),
        ]
        for idx, (key, short, desc) in enumerate(progress_defs):
            frame = tk.Frame(progress_wrap, bg=COLOR_IDLE, highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
            frame.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            title = tk.Label(frame, text=short, bg=COLOR_IDLE, fg=COLOR_TEXT, font=("Segoe UI", 10, "bold"))
            title.pack(anchor="w")
            detail = tk.Label(frame, text=desc, bg=COLOR_IDLE, fg=COLOR_MUTED, font=("Segoe UI", 9), wraplength=180, justify="left")
            detail.pack(anchor="w", pady=(3, 0))
            self.progress_cards[key] = (frame, title, detail)

    def _build_input_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Nguon MSDN",
            "User co the dan truc tiep, dung clipboard, browse file, hoac file mac dinh. GUI se quy ve mot input gon cho worker.",
            COLOR_OBSERVE,
        )
        panel.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)

        modes = tk.Frame(inner, bg=COLOR_PANEL)
        modes.pack(fill="x")
        choices = [
            ("Nhap truc tiep", "direct"),
            ("Clipboard", "clipboard"),
            ("Browse file", "file"),
            ("File mac dinh", "default"),
        ]
        for idx, (label, value) in enumerate(choices):
            ttk.Radiobutton(
                modes,
                text=label,
                value=value,
                variable=self.input_mode,
                command=self._toggle_input_mode,
            ).grid(row=0, column=idx, sticky="w", padx=(0, 12))

        tk.Label(
            inner,
            text="Dan MSDN theo dong, hoac ngan cach bang dau phay, cham phay, khoang trang. GUI se tu nhan dien chuoi 10 so hoac 10 so-3 so.",
            bg=COLOR_PANEL,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            wraplength=690,
            justify="left",
        ).pack(anchor="w", pady=(10, 4))

        self.direct_text = tk.Text(inner, height=6, wrap="word", font=("Consolas", 11), relief="solid", bd=1)
        self.direct_text.pack(fill="x")

        file_row = tk.Frame(inner, bg=COLOR_PANEL)
        file_row.pack(fill="x", pady=(12, 0))
        file_row.grid_columnconfigure(0, weight=1)
        self.file_entry = ttk.Entry(file_row, textvariable=self.file_path)
        self.file_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.file_browse_button = ttk.Button(file_row, text="Browse file", command=self._browse_file)
        self.file_browse_button.grid(row=0, column=1, sticky="e")

        helper_box = tk.Frame(inner, bg="#f8fafc", highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        helper_box.pack(fill="x", pady=(10, 0))
        helper_box.grid_columnconfigure(0, weight=1)
        helper_box.grid_columnconfigure(1, weight=1)
        tk.Label(
            helper_box,
            text=(
                "Khuyen nghi: neu danh sach dang nam trong Excel, copy cot MSDN roi chon Clipboard. "
                "Neu can trace ro hon, browse file .txt / .csv / .xlsx."
            ),
            bg="#f8fafc",
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            wraplength=680,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(
            helper_box,
            text="Che do hien tai",
            bg="#f8fafc",
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=1, column=0, sticky="w", pady=(8, 0))
        tk.Label(
            helper_box,
            textvariable=self.current_mode_text,
            bg="#f8fafc",
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        ).grid(row=2, column=0, sticky="ew")
        tk.Label(
            helper_box,
            text="Preview input",
            bg="#f8fafc",
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=1, column=1, sticky="w", padx=(12, 0), pady=(8, 0))
        tk.Label(
            helper_box,
            textvariable=self.current_input_preview,
            bg="#f8fafc",
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
            wraplength=300,
        ).grid(row=2, column=1, sticky="ew", padx=(12, 0))

        self._toggle_input_mode()

    def _build_actions_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Dieu khien run",
            "Nhom nay la trung tam dieu khien. User chon cau hinh scrape, sau do quyet dinh chi scrape hay scrape va di tiep sang prepare.",
            COLOR_TOOLS,
        )
        panel.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)

        settings = tk.Frame(inner, bg=COLOR_PANEL)
        settings.pack(fill="x")
        for col in range(4):
            settings.grid_columnconfigure(col, weight=1)

        fields = [
            ("Max items", self.max_items),
            ("Max retries", self.max_retries),
            ("Delay seconds", self.delay_seconds),
            ("Parallel tabs", self.parallel_tabs),
        ]
        for idx, (label, variable) in enumerate(fields):
            tk.Label(settings, text=label, bg=COLOR_PANEL, fg=COLOR_TEXT, font=("Segoe UI", 9, "bold")).grid(row=0, column=idx, sticky="w", padx=(0, 8))
            ttk.Entry(settings, textvariable=variable, width=10).grid(row=1, column=idx, sticky="ew", padx=(0, 8))

        feedback = tk.Frame(inner, bg="#eef4ff", highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        feedback.pack(fill="x", pady=(12, 0))
        tk.Label(
            feedback,
            textvariable=self.action_feedback_text,
            bg="#eef4ff",
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            justify="left",
        ).pack(fill="x")
        detail_label = tk.Label(
            feedback,
            textvariable=self.action_feedback_detail,
            bg="#eef4ff",
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
            wraplength=680,
        )
        detail_label.pack(fill="x", pady=(4, 0))
        self.action_feedback_widgets = (
            feedback,
            feedback.winfo_children()[0],  # type: ignore[index]
            detail_label,
        )

        action_box = tk.Frame(inner, bg=COLOR_PANEL)
        action_box.pack(fill="x", pady=(14, 0))
        action_box.grid_columnconfigure(0, weight=1)

        tk.Label(
            action_box,
            text="Run batch",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        self._primary_action_button(
            action_box,
            row=1,
            text="P1 - Chi scrape",
            note="Lay current state, ghi SQLite/runtime, roi dung tai P1.",
            command=self.run_worker,
            bg="#dbeafe",
        )
        self._primary_action_button(
            action_box,
            row=2,
            text="P1 - Scrape + 00_MASTER",
            note="Scrape current state, sync workbook control 00_MASTER, va tao tiep cac scaffold lien quan.",
            command=self.run_phase_intake,
            bg="#e9f7ef",
        )
        self._primary_action_button(
            action_box,
            row=3,
            text="P1 - Tao MS_BOOK lane",
            note="Scrape current state, route nghiep vu, roi sinh bo workbook lane theo ngay cho user thao tac.",
            command=self.run_phase_intake_ms_book,
            bg="#fff4db",
        )

        utility_box = tk.Frame(inner, bg=COLOR_PANEL)
        utility_box.pack(fill="x", pady=(14, 0))
        utility_box.grid_columnconfigure(0, weight=1)
        utility_box.grid_columnconfigure(1, weight=1)
        tk.Label(
            utility_box,
            text="Tien ich",
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Button(utility_box, text="Mo workbook chinh", command=self.open_master_workbook).grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(utility_box, text="Dung task dang chay", command=self.stop_active_process).grid(row=1, column=1, sticky="ew")

    def _primary_action_button(
        self,
        parent: tk.Frame,
        *,
        row: int,
        text: str,
        note: str,
        command,
        bg: str,
    ) -> None:
        card = tk.Frame(parent, bg=bg, highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        card.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        button = tk.Button(
            card,
            text=text,
            command=command,
            bg=bg,
            fg=COLOR_TEXT,
            activebackground=bg,
            activeforeground=COLOR_TEXT,
            relief="flat",
            bd=0,
            anchor="w",
            padx=4,
            pady=2,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        )
        button.grid(row=0, column=0, sticky="ew")
        tk.Label(
            card,
            text=note,
            bg=bg,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=680,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _build_observe_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Quan sat he thong",
            "Chi giu lai cac moc quan sat chinh de user doc nhanh tinh trang hien tai.",
            COLOR_OBSERVE,
        )
        panel.grid(row=0, column=0, sticky="ew")
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=1)

        left = tk.Frame(inner, bg=COLOR_PANEL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right = tk.Frame(inner, bg=COLOR_PANEL)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self._info_block(left, "Batch hien tai", self.current_batch_now, "batch_now")
        self._info_block(left, "Batch gan nhat", self.current_batch_last, "batch_last")
        self._info_block(left, "Workbook", self.current_workbook_status, "workbook")
        self._info_block(right, "Portal runtime", self.current_runtime_status, "runtime")
        self._info_block(right, "MS_BOOK hom nay", self.current_ms_book_status, "ms_book")
        self._info_block(right, "Last run", self.current_last_run_status, "last_run")
        self._info_block(right, "Last export", self.current_last_export_status, "export")
        self._info_block(right, "Last manual backup", self.current_last_manual_backup, "manual_backup")

    def _build_operator_tabs(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=COLOR_BG)
        frame.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)

        notebook = ttk.Notebook(frame)
        notebook.grid(row=0, column=0, sticky="nsew")

        tools_tab = tk.Frame(notebook, bg=COLOR_BG, padx=2, pady=2)
        tasks_tab = tk.Frame(notebook, bg=COLOR_BG, padx=2, pady=2)
        log_tab = tk.Frame(notebook, bg=COLOR_BG, padx=2, pady=2)

        for tab in (tools_tab, tasks_tab, log_tab):
            tab.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)

        notebook.add(tools_tab, text="Cong cu")
        notebook.add(tasks_tab, text="Task")
        notebook.add(log_tab, text="Log")

        self._build_tools_panel(tools_tab)
        self._build_tasks_panel(tasks_tab)
        self._build_log_panel(log_tab)

    def _build_tools_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Cong cu nhanh",
            "Mo workbook, xem SQLite, export va tao backup tay ngay trong GUI.",
            COLOR_FLOW,
        )
        panel.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=1)

        backup_box = tk.Frame(inner, bg="#f8fafc", highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        backup_box.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        backup_box.grid_columnconfigure(1, weight=1)
        tk.Label(
            backup_box,
            text="Backup hien tai",
            bg="#f8fafc",
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(backup_box, textvariable=self.backup_content).grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(backup_box, text="Backup ngay", command=self.run_manual_backup).grid(row=0, column=2, sticky="e")
        tk.Label(
            backup_box,
            text="Naming: dd.mm.yy.content.hh.mm.AM/PM. Backup se gom workbook, input scrape, runtime scrape va export gan nhat vao thu muc rieng.",
            bg="#f8fafc",
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
            wraplength=430,
            justify="left",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))

        actions = [
            ("Mo 00_MASTER workbook", self.open_master_workbook),
            ("Mo thu muc MS_BOOK hom nay", self.open_today_ms_book_folder),
            ("SQLite Review", self.run_sqlite_review),
            ("P3 Export", self.run_p3_export),
            ("Mo portal browser", self.open_portal_browser),
            ("Validate workbook", self.validate_workbook),
            ("Lam moi dashboard", self.refresh_observability),
        ]
        for idx, (label, callback) in enumerate(actions):
            row = 1 + (idx // 2)
            col = idx % 2
            ttk.Button(inner, text=label, command=callback).grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 8, 0), pady=(0, 8))

    def _build_tasks_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Task song song",
            "Moi luong tao mot task rieng. Co the bam them luong khac ma khong can doi.",
            COLOR_TOOLS,
        )
        panel.grid(row=0, column=0, sticky="nsew")
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(1, weight=1)

        top = tk.Frame(inner, bg=COLOR_PANEL)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="Danh sach task dang chay va task gan day.", bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w")
        ttk.Button(top, text="Dung task da chon", command=self.stop_selected_task).grid(row=0, column=1, sticky="e")

        list_wrap = tk.Frame(inner, bg=COLOR_PANEL)
        list_wrap.grid(row=1, column=0, sticky="nsew")
        list_wrap.grid_columnconfigure(0, weight=1)
        list_wrap.grid_rowconfigure(0, weight=1)

        self.task_listbox = tk.Listbox(list_wrap, font=("Consolas", 9), height=8, activestyle="none")
        self.task_listbox.grid(row=0, column=0, sticky="nsew")
        task_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.task_listbox.yview)
        task_scroll.grid(row=0, column=1, sticky="ns")
        self.task_listbox.configure(yscrollcommand=task_scroll.set)

    def _build_log_panel(self, parent: tk.Frame) -> None:
        panel = self._panel(
            parent,
            "Log live",
            "Theo doi command, ket qua va loi moi nhat trong phien GUI nay.",
            COLOR_LOG,
        )
        panel.grid(row=0, column=0, sticky="nsew")
        inner = panel.inner  # type: ignore[attr-defined]
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(1, weight=1)

        top = tk.Frame(inner, bg=COLOR_PANEL)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="Theo doi command dang chay va artefact moi nhat tai day.", bg=COLOR_PANEL, fg=COLOR_MUTED, font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w")
        ttk.Button(top, text="Xoa log", command=self.clear_log).grid(row=0, column=1, sticky="e")

        self.log_text = tk.Text(inner, wrap="word", font=("Consolas", 10), relief="solid", bd=1, bg="#fbfcfe", fg=COLOR_TEXT, insertbackground=COLOR_TEXT)
        self.log_text.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(inner, orient="vertical", command=self.log_text.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scrollbar.set, state="disabled")

    def _info_block(
        self,
        parent: tk.Frame,
        title: str,
        variable: tk.StringVar,
        key: str,
        *,
        use_grid: bool = False,
        row: int = 0,
        column: int = 0,
        register_state: bool = True,
    ) -> None:
        frame = tk.Frame(parent, bg="#f8fafc", highlightbackground=COLOR_BORDER, highlightthickness=1, padx=10, pady=8)
        if use_grid:
            frame.grid(row=row, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
        else:
            frame.pack(fill="x", pady=(0, 8))
        tk.Label(frame, text=title, bg="#f8fafc", fg=COLOR_TEXT, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        value_label = tk.Label(frame, textvariable=variable, bg="#f8fafc", fg=COLOR_MUTED, font=("Segoe UI", 9), justify="left", wraplength=300, anchor="w")
        value_label.pack(fill="x", pady=(4, 0))
        if register_state:
            self.info_labels[key] = value_label
            self.info_frames[key] = frame

    def _feedback_palette(self, tone: str) -> tuple[str, str]:
        palettes = {
            "info": ("#eef4ff", COLOR_PRIMARY),
            "success": ("#e8f7ee", COLOR_SUCCESS),
            "warning": ("#fff4db", COLOR_WARNING),
            "danger": ("#fdeaea", COLOR_DANGER),
        }
        return palettes.get(tone, ("#eef4ff", COLOR_PRIMARY))

    def _set_action_feedback(self, text: str, detail: str, tone: str = "info") -> None:
        self.action_feedback_text.set(text)
        self.action_feedback_detail.set(detail)
        widgets = self.action_feedback_widgets
        if widgets is None:
            return
        frame, title_label, detail_label = widgets
        bg, accent = self._feedback_palette(tone)
        frame.configure(bg=bg)
        title_label.configure(bg=bg, fg=accent)
        detail_label.configure(bg=bg, fg=COLOR_TEXT if tone in {"warning", "danger"} else COLOR_MUTED)

    def _toggle_input_mode(self) -> None:
        mode = self.input_mode.get()
        direct_enabled = mode == "direct"
        file_enabled = mode == "file"
        self.direct_text.configure(state="normal" if direct_enabled else "disabled")
        self.file_entry.configure(state="normal" if file_enabled else "disabled")
        self.file_browse_button.configure(state="normal" if file_enabled else "disabled")
        self.current_mode_text.set(
            {
                "direct": "Nhap truc tiep",
                "clipboard": "Clipboard",
                "file": "Browse file",
                "default": "File mac dinh",
            }.get(mode, mode)
        )
        self.refresh_observability()

    def _browse_file(self) -> None:
        selected = filedialog.askopenfilename(
            title="Chon file chua MSDN",
            filetypes=[
                ("Supported", "*.txt *.csv *.xlsx *.json *.md *.log"),
                ("All files", "*.*"),
            ],
            initialdir=str(ROOT_DIR / "data" / "INPUT_USER"),
        )
        if selected:
            self.file_path.set(selected)
            self.refresh_observability()

    def _append_log(self, text: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _drain_logs(self) -> None:
        while True:
            try:
                item = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self._append_log(item)
        self.root.after(150, self._drain_logs)

    def _enqueue(self, text: str) -> None:
        self.log_queue.put(text if text.endswith("\n") else text + "\n")

    def _require_python(self) -> bool:
        if PYTHON_PATH.exists():
            return True
        messagebox.showerror("Thieu local runtime", f"Khong tim thay Python local runtime:\n{PYTHON_PATH}")
        return False

    def _new_task_id(self, title: str) -> str:
        self.task_counter += 1
        prefix = "".join(ch for ch in title.upper() if ch.isalnum())[:6] or "TASK"
        return f"{prefix}-{self.task_counter:03d}"

    def _register_task(self, task_id: str, title: str) -> None:
        self.task_records[task_id] = {
            "title": title,
            "status": "running",
            "started": datetime.now().strftime("%H:%M:%S"),
        }
        self.task_order.append(task_id)
        self._refresh_task_listbox()

    def _finish_task(self, task_id: str, exit_code: int) -> None:
        record = self.task_records.get(task_id)
        if record is not None:
            record["status"] = "done" if exit_code == 0 else f"exit={exit_code}"
            record["finished"] = datetime.now().strftime("%H:%M:%S")
            title = record.get("title", task_id)
            if exit_code == 0:
                self._set_action_feedback(
                    f"Da chay xong: {title}",
                    "Task da ket thuc thanh cong. Ban co the xem workbook, MS_BOOK, export hoac log.",
                    "success",
                )
            else:
                self._set_action_feedback(
                    f"Task loi: {title}",
                    f"Task ket thuc voi exit={exit_code}. Mo tab Log de xem dong loi gan nhat.",
                    "danger",
                )
        self.active_processes.pop(task_id, None)
        self.task_threads.pop(task_id, None)
        self._refresh_task_listbox()
        self._update_running_tasks_status()

    def _refresh_task_listbox(self) -> None:
        if not hasattr(self, "task_listbox"):
            return
        self.task_listbox.delete(0, "end")
        for task_id in reversed(self.task_order[-30:]):
            record = self.task_records.get(task_id, {})
            title = record.get("title", "-")
            status = record.get("status", "-")
            started = record.get("started", "--:--:--")
            self.task_listbox.insert("end", f"{task_id} | {status:<8} | {started} | {title}")

    def _update_running_tasks_status(self) -> None:
        running = len(self.active_processes)
        if running == 0:
            self.running_tasks_status.set("Khong co task dang chay.")
            if self.status_text.get().startswith("Dang chay:"):
                self.status_text.set("San sang cho batch moi.")
            return
        self.running_tasks_status.set(f"Dang chay song song: {running} task")

    def _run_background(self, title: str, commands: list[list[str]]) -> None:
        if not self._require_python():
            return
        self._set_action_feedback(
            f"Da nhan lenh: {title}",
            "GUI dang tao task nen. Theo doi tien trinh trong tab Task hoac Log.",
            "info",
        )
        task_id = self._new_task_id(title)
        self._register_task(task_id, title)

        def worker() -> None:
            self.status_text.set(f"Dang chay: {title} ({task_id})")
            self._update_running_tasks_status()
            self._enqueue(f"\n=== [{task_id}] {title} ===")
            exit_code = 0
            for command in commands:
                self._enqueue(f"[{task_id}] $ " + " ".join(f'"{part}"' if " " in part else part for part in command))
                process = subprocess.Popen(
                    command,
                    cwd=ROOT_DIR,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                self.active_processes[task_id] = process
                assert process.stdout is not None
                for line in process.stdout:
                    self._enqueue(f"[{task_id}] {line.rstrip(chr(10))}")
                exit_code = process.wait()
                self.active_processes.pop(task_id, None)
                if exit_code != 0:
                    break
            self._enqueue(f"=== Ket thuc [{task_id}]: {title} | exit={exit_code} ===")
            self._finish_task(task_id, exit_code)
            self.refresh_observability()

        thread = threading.Thread(target=worker, daemon=True)
        self.task_threads[task_id] = thread
        thread.start()

    def _run_callable_background(self, title: str, callback) -> None:
        if not self._require_python():
            return
        self._set_action_feedback(
            f"Da nhan lenh: {title}",
            "GUI dang tao task nen. Neu command bat dau, log se hien ngay.",
            "info",
        )
        task_id = self._new_task_id(title)
        self._register_task(task_id, title)

        def worker() -> None:
            self.status_text.set(f"Dang chay: {title} ({task_id})")
            self._update_running_tasks_status()
            self._enqueue(f"\n=== [{task_id}] {title} ===")
            exit_code = 0
            try:
                callback(task_id)
            except subprocess.CalledProcessError as exc:
                exit_code = exc.returncode or 1
                self._enqueue(f"[{task_id}] [LOI] Command fail: exit={exit_code}")
            except Exception as exc:  # noqa: BLE001
                exit_code = 1
                self._enqueue(f"[{task_id}] [LOI] {exc}")
            self._enqueue(f"=== Ket thuc [{task_id}]: {title} | exit={exit_code} ===")
            self._finish_task(task_id, exit_code)
            self.refresh_observability()

        thread = threading.Thread(target=worker, daemon=True)
        self.task_threads[task_id] = thread
        thread.start()

    def _run_command(self, command: list[str], task_id: str) -> None:
        self._enqueue(f"[{task_id}] $ " + " ".join(f'"{part}"' if " " in part else part for part in command))
        process = subprocess.Popen(
            command,
            cwd=ROOT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.active_processes[task_id] = process
        self._update_running_tasks_status()
        assert process.stdout is not None
        for line in process.stdout:
            self._enqueue(f"[{task_id}] {line.rstrip(chr(10))}")
        exit_code = process.wait()
        self.active_processes.pop(task_id, None)
        self._update_running_tasks_status()
        if exit_code != 0:
            raise subprocess.CalledProcessError(exit_code, command)

    def _prepare_worker_input_command(self) -> list[str]:
        mode = self.input_mode.get()
        command = [str(PYTHON_PATH), "prepare_worker_msdn_input.py"]
        if mode == "direct":
            raw = self.direct_text.get("1.0", "end").strip()
            if not raw:
                raise ValueError("Ban chua nhap MSDN truc tiep.")
            command.extend(["--text", raw])
        elif mode == "clipboard":
            command.append("--clipboard")
        elif mode == "file":
            source = self.file_path.get().strip()
            if not source:
                raise ValueError("Ban chua chon file input.")
            command.extend(["--source", source])
        elif mode == "default":
            command.extend(["--source", str(WORKER_DEFAULT_INPUT)])
        else:
            raise ValueError("Che do input khong hop le.")
        command.extend(["--path-file", str(WORKER_LAST_INPUT_FILE)])
        return command

    def _build_phase15_input_path(self) -> Path:
        mode = self.input_mode.get()
        if mode == "file":
            source = self.file_path.get().strip()
            if not source:
                raise ValueError("Ban chua chon file input.")
            return Path(source)

        if mode == "default":
            return WORKER_DEFAULT_INPUT

        if mode == "clipboard":
            command = ["powershell", "-NoProfile", "-Command", "Get-Clipboard"]
            raw = subprocess.check_output(command, text=True, encoding="utf-8", errors="ignore")
        else:
            raw = self.direct_text.get("1.0", "end").strip()

        if not raw.strip():
            raise ValueError("Ban chua nhap du lieu cho batch nay.")
        PHASE15_TEMP_INPUT.parent.mkdir(parents=True, exist_ok=True)
        PHASE15_TEMP_INPUT.write_text(raw, encoding="utf-8")
        return PHASE15_TEMP_INPUT

    def run_worker(self) -> None:
        try:
            prepare_command = self._prepare_worker_input_command()
        except ValueError as exc:
            self._set_action_feedback("Chua chay duoc P1 - Chi scrape", str(exc), "warning")
            messagebox.showwarning("Thieu input", str(exc))
            return
        self._set_action_feedback(
            "Dang xep lenh: P1 - Chi scrape",
            "Neu lenh hop le, task moi se xuat hien trong tab Task va log se bat dau chay.",
            "info",
        )

        def callback(task_id: str) -> None:
            self._run_command(prepare_command, task_id)
            if not WORKER_LAST_INPUT_FILE.exists():
                raise RuntimeError("Khong tim thay last_gui_worker_input_path.txt sau khi chuan bi input.")
            worker_input_file = WORKER_LAST_INPUT_FILE.read_text(encoding="utf-8").strip()
            if not worker_input_file:
                raise RuntimeError("File marker input rong, chua doc duoc duong dan CSV cho worker.")
            commands = [
                [
                    str(PYTHON_PATH),
                    "import_msdn_to_master_workbook.py",
                    "--source",
                    worker_input_file,
                    "--duplicate-mode",
                    "input",
                ],
                [str(PYTHON_PATH), "backup_sqlite.py", "--purpose", "backup"],
                [
                    str(PYTHON_PATH),
                    "portal_bulk_lookup_worker.py",
                    "--input",
                    worker_input_file,
                    "--max-items",
                    self.max_items.get().strip() or "1000",
                    "--delay-seconds",
                    self.delay_seconds.get().strip() or "0.8",
                    "--max-retries",
                    self.max_retries.get().strip() or "3",
                    "--parallel-tabs",
                    self.parallel_tabs.get().strip() or "1",
                ],
                [str(PYTHON_PATH), "sync_worker_results_to_master_workbook.py"],
                [str(PYTHON_PATH), "restore_master_workbook_control_plane.py"],
            ]
            for command in commands:
                self._run_command(command, task_id)

        self._run_callable_background("P1 - scrape only", callback)

    def run_phase_intake(self) -> None:
        try:
            prepare_command = self._prepare_worker_input_command()
        except ValueError as exc:
            self._set_action_feedback("Chua chay duoc P1 - Scrape + 00_MASTER", str(exc), "warning")
            messagebox.showwarning("Thieu input", str(exc))
            return
        self._set_action_feedback(
            "Dang xep lenh: P1 - Scrape + 00_MASTER",
            "GUI dang chuan bi intake, scrape va sync workbook. Kiem tra tab Task neu muon theo doi song song.",
            "info",
        )

        def callback(task_id: str) -> None:
            self._run_command(prepare_command, task_id)
            if not WORKER_LAST_INPUT_FILE.exists():
                raise RuntimeError("Khong tim thay last_gui_worker_input_path.txt sau khi chuan bi input.")
            worker_input_file = WORKER_LAST_INPUT_FILE.read_text(encoding="utf-8").strip()
            if not worker_input_file:
                raise RuntimeError("File marker input rong, chua doc duoc duong dan CSV cho phase intake.")
            commands = [
                [
                    str(PYTHON_PATH),
                    "import_msdn_to_master_workbook.py",
                    "--source",
                    worker_input_file,
                    "--duplicate-mode",
                    "input",
                ],
                [
                    str(PYTHON_PATH),
                    "phase_intake_flow.py",
                    "--input",
                    worker_input_file,
                    "--default-flow-if-blank",
                    "auto",
                    "--p1-sqlite-write-mode",
                    "append",
                    "--p1-max-items",
                    self.max_items.get().strip() or "1000",
                    "--p1-delay-seconds",
                    self.delay_seconds.get().strip() or "0.8",
                    "--p1-max-retries",
                    self.max_retries.get().strip() or "3",
                    "--p1-parallel-tabs",
                    self.parallel_tabs.get().strip() or "1",
                ],
                [str(PYTHON_PATH), "sync_worker_results_to_master_workbook.py"],
                [str(PYTHON_PATH), "sync_phase_intake_draft_to_master_workbook.py"],
            ]
            for command in commands:
                self._run_command(command, task_id)

        self._run_callable_background("P1 - scrape va prepare cho P2", callback)

    def run_phase_intake_ms_book(self) -> None:
        try:
            prepare_command = self._prepare_worker_input_command()
        except ValueError as exc:
            self._set_action_feedback("Chua chay duoc P1 - Tao MS_BOOK lane", str(exc), "warning")
            messagebox.showwarning("Thieu input", str(exc))
            return
        self._set_action_feedback(
            "Dang xep lenh: P1 - Tao MS_BOOK lane",
            "Flow nay se scrape current state va sinh workbook lane. Neu dang mo file Excel, hay dong truoc khi build.",
            "info",
        )

        def callback(task_id: str) -> None:
            self._run_command(prepare_command, task_id)
            if not WORKER_LAST_INPUT_FILE.exists():
                raise RuntimeError("Khong tim thay last_gui_worker_input_path.txt sau khi chuan bi input.")
            worker_input_file = WORKER_LAST_INPUT_FILE.read_text(encoding="utf-8").strip()
            if not worker_input_file:
                raise RuntimeError("File marker input rong, chua doc duoc duong dan CSV cho flow MS_BOOK.")
            commands = [
                [
                    str(PYTHON_PATH),
                    "import_msdn_to_master_workbook.py",
                    "--source",
                    worker_input_file,
                    "--duplicate-mode",
                    "input",
                ],
                [
                    str(PYTHON_PATH),
                    "phase_intake_flow.py",
                    "--input",
                    worker_input_file,
                    "--default-flow-if-blank",
                    "auto",
                    "--p1-sqlite-write-mode",
                    "append",
                    "--p1-max-items",
                    self.max_items.get().strip() or "1000",
                    "--p1-delay-seconds",
                    self.delay_seconds.get().strip() or "0.8",
                    "--p1-max-retries",
                    self.max_retries.get().strip() or "3",
                    "--p1-parallel-tabs",
                    self.parallel_tabs.get().strip() or "1",
                ],
                [str(PYTHON_PATH), "sync_worker_results_to_master_workbook.py"],
                [str(PYTHON_PATH), "sync_phase_intake_draft_to_master_workbook.py"],
                [str(PYTHON_PATH), "build_ms_lane_workbooks.py"],
            ]
            for command in commands:
                self._run_command(command, task_id)

        self._run_callable_background("P1 - scrape va tao MS_BOOK lane", callback)

    def open_master_workbook(self) -> None:
        subprocess.Popen(["cmd", "/c", "start", "", str(master_workbook_path())], cwd=ROOT_DIR)

    def open_today_ms_book_folder(self) -> None:
        folder = resolve_input_user_root() / f"MS_BOOK__{datetime.now().strftime('%d.%m.%y')}"
        if not folder.exists():
            messagebox.showinfo("Chua co MS_BOOK", f"Chua co thu muc MS_BOOK hom nay:\n{folder}")
            return
        subprocess.Popen(["cmd", "/c", "start", "", str(folder)], cwd=ROOT_DIR)

    def open_portal_browser(self) -> None:
        self._run_background("Open portal browser", [["cmd", "/c", str(ROOT_DIR / "launchers" / "open_portal_browser.bat")]])

    def run_sqlite_review(self) -> None:
        self._run_background("SQLite review", [[str(PYTHON_PATH), "review_sqlite.py", "--limit", "30"]])

    def run_p3_export(self) -> None:
        self._run_background("P3 export", [[str(PYTHON_PATH), "export_office_bundle.py", "--formats", ".xlsx", "--export-mode", "append"]])

    def validate_workbook(self) -> None:
        self._run_background("Validate workbook", [[str(PYTHON_PATH), "validate_master_workbook_quality.py"]])

    def run_manual_backup(self) -> None:
        content = self.backup_content.get().strip()
        if not content:
            messagebox.showwarning("Thieu content", "Nhap content backup truoc khi tao snapshot.")
            return
        batch_note = self._compose_backup_note()
        GUI_BACKUP_NOTE_FILE.parent.mkdir(parents=True, exist_ok=True)
        GUI_BACKUP_NOTE_FILE.write_text(batch_note, encoding="utf-8")
        self._run_background(
            f"Manual backup - {content}",
            [[
                str(PYTHON_PATH),
                "manual_user_snapshot_backup.py",
                "--content",
                content,
                "--batch-note-file",
                str(GUI_BACKUP_NOTE_FILE),
            ]],
        )

    def stop_active_process(self) -> None:
        self.stop_selected_task()

    def stop_selected_task(self) -> None:
        if not hasattr(self, "task_listbox"):
            return
        selected = self.task_listbox.curselection()
        if not selected:
            self.status_text.set("Chon mot task trong danh sach truoc khi dung.")
            self._set_action_feedback(
                "Chua dung duoc task",
                "Ban can chon mot task trong tab Task truoc khi bam dung.",
                "warning",
            )
            return
        line = self.task_listbox.get(selected[0])
        task_id = line.split("|", 1)[0].strip()
        process = self.active_processes.get(task_id)
        if process is None or process.poll() is not None:
            self.status_text.set(f"Task {task_id} khong con dang chay.")
            self._set_action_feedback(
                f"Task {task_id} khong con dang chay",
                "Khong co process nao de dung. Co the task da ket thuc roi.",
                "warning",
            )
            return
        try:
            process.terminate()
            record = self.task_records.get(task_id)
            if record is not None:
                record["status"] = "stopping"
            self._enqueue(f"[{task_id}] [INFO] Da gui lenh dung task.")
            self.status_text.set(f"Dang dung task {task_id}...")
            self._set_action_feedback(
                f"Da gui lenh dung task {task_id}",
                "Cho process dong hoan tat. Log se cap nhat neu task da dung.",
                "warning",
            )
            self._refresh_task_listbox()
        except Exception as exc:  # noqa: BLE001
            self._enqueue(f"[{task_id}] [LOI] Khong dung duoc process: {exc}")
            self._set_action_feedback(
                f"Khong dung duoc task {task_id}",
                str(exc),
                "danger",
            )

    def refresh_observability(self) -> None:
        self.current_input_preview.set(self._input_preview())
        self.current_batch_now.set(self._current_batch_status())
        self._request_observability_snapshot()

    def _heartbeat_refresh(self) -> None:
        self.refresh_observability()
        self.root.after(5000, self._heartbeat_refresh)

    def _request_observability_snapshot(self) -> None:
        if self.observability_refresh_inflight:
            self.observability_refresh_pending = True
            return
        self.observability_refresh_inflight = True
        thread = threading.Thread(target=self._collect_observability_snapshot, daemon=True)
        thread.start()

    def _collect_observability_snapshot(self) -> None:
        try:
            marker_text = self._safe_read_path_marker(WORKER_LAST_INPUT_FILE)
            marker_path = Path(marker_text) if marker_text else None
            marker_signature = self._marker_signature(marker_path)
            snapshot = {
                "worker_input_path": self.status_cache.get(
                    "worker_input_path",
                    marker_signature,
                    lambda: self._short_path(marker_text) or "-",
                ),
                "workbook_status": self.status_cache.get(
                    "workbook_status",
                    self._path_signature(master_workbook_path()),
                    self._workbook_status,
                ),
                "runtime_status": self.status_cache.get(
                    "runtime_status",
                    self._folder_signature(PORTAL_RUNTIME_DIR),
                    self._runtime_status,
                ),
                "last_run_status": self.status_cache.get(
                    "last_run_status",
                    marker_signature,
                    lambda: self._last_run_status(marker_text, marker_path),
                ),
                "last_export_status": self.status_cache.get(
                    "last_export_status",
                    self._folder_signature(ROOT_DIR / "export_files"),
                    self._last_export_status,
                ),
                "ms_book_status": self.status_cache.get(
                    "ms_book_status",
                    self._folder_signature(resolve_input_user_root() / f"MS_BOOK__{datetime.now().strftime('%d.%m.%y')}"),
                    self._ms_book_status,
                ),
                "manual_backup_status": self.status_cache.get(
                    "manual_backup_status",
                    self._folder_signature(ROOT_DIR / "backups" / "user_control_center_snapshots"),
                    self._manual_backup_status,
                ),
                "headroom_status": self.status_cache.get(
                    "headroom_status",
                    self._folder_signature(HEADROOM_RUNTIME_DIR),
                    self._headroom_status,
                ),
                "batch_last_status": self.status_cache.get(
                    "batch_last_status",
                    marker_signature,
                    lambda: self._latest_batch_status(marker_text, marker_path),
                ),
            }
        except Exception as exc:  # noqa: BLE001
            snapshot = {
                "worker_input_path": "-",
                "workbook_status": f"Loi observability: {exc}",
                "runtime_status": "Khong doc duoc runtime status.",
                "last_run_status": "Khong doc duoc last run.",
                "last_export_status": "Khong doc duoc export status.",
                "ms_book_status": "Khong doc duoc MS_BOOK status.",
                "manual_backup_status": "Khong doc duoc manual backup status.",
                "headroom_status": "Khong doc duoc headroom status.",
                "batch_last_status": "Khong doc duoc batch gan day.",
            }
        self.observability_queue.put(snapshot)

    def _drain_observability(self) -> None:
        applied = False
        while True:
            try:
                snapshot = self.observability_queue.get_nowait()
            except queue.Empty:
                break
            self.current_worker_input_path.set(snapshot.get("worker_input_path", "-"))
            self.current_workbook_status.set(snapshot.get("workbook_status", "-"))
            self.current_runtime_status.set(snapshot.get("runtime_status", "-"))
            self.current_last_run_status.set(snapshot.get("last_run_status", "-"))
            self.current_last_export_status.set(snapshot.get("last_export_status", "-"))
            self.current_ms_book_status.set(snapshot.get("ms_book_status", "-"))
            self.current_last_manual_backup.set(snapshot.get("manual_backup_status", "-"))
            self.current_headroom_status.set(snapshot.get("headroom_status", "-"))
            self.current_batch_last.set(snapshot.get("batch_last_status", "-"))
            applied = True
        if applied:
            self._apply_info_colors()
            self._apply_progress_state()
            self.observability_refresh_inflight = False
            if self.observability_refresh_pending:
                self.observability_refresh_pending = False
                self._request_observability_snapshot()
        self.root.after(180, self._drain_observability)

    def _input_preview(self) -> str:
        mode = self.input_mode.get()
        if mode == "file":
            selected = self.file_path.get().strip()
            return self._short_path(selected) if selected else "Chua chon file."
        if mode == "default":
            return self._short_path(str(WORKER_DEFAULT_INPUT))
        if mode == "clipboard":
            return "Se doc noi dung tu clipboard khi chay."
        text = self.direct_text.get("1.0", "end").strip()
        if not text:
            return "Chua co MSDN duoc nhap."
        compact = " ".join(text.split())
        return compact[:120] + ("..." if len(compact) > 120 else "")

    def _workbook_status(self) -> str:
        workbook = master_workbook_path()
        if not workbook.exists():
            return "Khong tim thay 00_MASTER workbook."
        stamp = self._format_mtime(workbook)
        return f"San sang | {self._short_path(str(workbook))} | sua lan cuoi {stamp}"

    def _runtime_status(self) -> str:
        if not PORTAL_RUNTIME_DIR.exists():
            return "Chua co runtime portal."
        latest = self._latest_child(PORTAL_RUNTIME_DIR, directories_only=True)
        if latest is None:
            return "Thu muc runtime portal dang trong."
        return f"{latest.name} | {self._format_mtime(latest)}"

    def _last_run_status(self, last_input: str | None = None, path: Path | None = None) -> str:
        if last_input is None:
            last_input = self._safe_read_path_marker(WORKER_LAST_INPUT_FILE)
        if not last_input:
            return "Chua co marker input gan day."
        path = path or Path(last_input)
        if not path.exists():
            return f"Marker cu: {self._short_path(last_input)}"
        return f"{path.name} | {self._format_mtime(path)}"

    def _last_export_status(self) -> str:
        export_dir = ROOT_DIR / "export_files"
        latest = self._latest_child(export_dir, directories_only=False)
        if latest is None:
            return "Chua co export gan day."
        return f"{latest.name} | {self._format_mtime(latest)}"

    def _ms_book_status(self) -> str:
        folder = resolve_input_user_root() / f"MS_BOOK__{datetime.now().strftime('%d.%m.%y')}"
        if not folder.exists():
            return "Chua co thu muc MS_BOOK hom nay."
        file_count = sum(1 for item in folder.iterdir() if item.is_file() and item.suffix.lower() == ".xlsx")
        return f"{folder.name} | {file_count} file xlsx | {self._format_mtime(folder)}"

    def _headroom_status(self) -> str:
        if not HEADROOM_RUNTIME_DIR.exists():
            return "Headroom runtime chua co."
        latest = self._latest_child(HEADROOM_RUNTIME_DIR, directories_only=False)
        if latest is None:
            return "Headroom runtime dang trong."
        return f"{latest.name} | {self._format_mtime(latest)}"

    def _manual_backup_status(self) -> str:
        folder = ROOT_DIR / "backups" / "user_control_center_snapshots"
        latest = self._latest_child(folder, directories_only=True)
        if latest is None:
            return "Chua co backup tay gan day."
        return f"{latest.name} | {self._format_mtime(latest)}"

    def _apply_info_colors(self) -> None:
        runtime = self.current_runtime_status.get()
        workbook = self.current_workbook_status.get()
        export = self.current_last_export_status.get()
        ms_book = self.current_ms_book_status.get()
        batch_now = self.current_batch_now.get()
        batch_last = self.current_batch_last.get()
        self._set_info_state("runtime", "success" if "Chua co" not in runtime and "trong" not in runtime else "warning")
        self._set_info_state("workbook", "success" if "San sang" in workbook else "danger")
        self._set_info_state("export", "success" if "Chua co" not in export else "warning")
        self._set_info_state("ms_book", "success" if "xlsx" in ms_book else "warning")
        self._set_info_state("mode", "primary")
        self._set_info_state("preview", "muted")
        self._set_info_state("worker", "muted")
        self._set_info_state("last_run", "muted")
        self._set_info_state("manual_backup", "success" if "Chua co" not in self.current_last_manual_backup.get() else "warning")
        self._set_info_state("headroom", "muted")
        self._set_info_state("batch_now", "active" if "MSDN" in batch_now else "warning")
        self._set_info_state("batch_last", "success" if "MSDN" in batch_last else "warning")

    def _set_info_state(self, key: str, state: str) -> None:
        label = self.info_labels.get(key)
        frame = self.info_frames.get(key)
        bg, fg = self._state_palette(state)
        if frame is not None:
            frame.configure(bg=bg, highlightbackground=COLOR_BORDER)
            for child in frame.winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(bg=bg)
        if label is not None:
            label.configure(fg=fg)

    def _apply_progress_state(self) -> None:
        runtime = self.current_runtime_status.get()
        workbook = self.current_workbook_status.get()
        export = self.current_last_export_status.get()
        batch_now = self.current_batch_now.get()
        has_running = bool(self.active_processes)
        has_prepare_running = any("prepare" in (record.get("title", "").lower()) for task_id, record in self.task_records.items() if task_id in self.active_processes)
        phase_states = {
            "p1": "active" if has_running else ("success" if "MSDN" in batch_now else "idle"),
            "prepare": "active" if has_prepare_running else "idle",
            "workbook": "success" if "San sang" in workbook else "warning",
            "export": "success" if "Chua co" not in export else ("warning" if "Chua co" in export else "idle"),
        }
        if "Chua co" not in runtime and "trong" not in runtime:
            phase_states["p1"] = "success" if not has_running else phase_states["p1"]
        for key, state in phase_states.items():
            frame, title, detail = self.progress_cards[key]
            bg, fg = self._state_palette(state)
            frame.configure(bg=bg)
            title.configure(bg=bg, fg=COLOR_TEXT if state != "danger" else "#ffffff")
            detail.configure(bg=bg, fg=fg if state != "active" else COLOR_TEXT)

    def _state_palette(self, state: str) -> tuple[str, str]:
        palettes = {
            "success": ("#dcfce7", COLOR_SUCCESS),
            "warning": ("#fef3c7", COLOR_WARNING),
            "danger": ("#fee2e2", COLOR_DANGER),
            "primary": ("#dbeafe", COLOR_PRIMARY),
            "active": ("#bfdbfe", COLOR_PRIMARY),
            "muted": ("#f8fafc", COLOR_MUTED),
            "idle": ("#e2e8f0", COLOR_MUTED),
        }
        return palettes.get(state, ("#f8fafc", COLOR_MUTED))

    def _current_batch_status(self) -> str:
        mode = self.input_mode.get()
        if mode == "file":
            source = self.file_path.get().strip()
            if not source:
                return "Chua chon batch."
            return f"Batch dang chon: {Path(source).name}"
        if mode == "default":
            return f"Batch mac dinh: {WORKER_DEFAULT_INPUT.name}"
        if mode == "clipboard":
            return "Batch se lay tu clipboard khi bam run."
        raw = self.direct_text.get("1.0", "end").strip()
        count = self._count_msdn_like(raw)
        if count == 0:
            return "Chua co batch dang soan."
        return f"Batch dang soan: {count} MSDN"

    def _latest_batch_status(self, marker: str | None = None, path: Path | None = None) -> str:
        if marker is None:
            marker = self._safe_read_path_marker(WORKER_LAST_INPUT_FILE)
        if not marker:
            return "Chua co batch gan day."
        path = path or Path(marker)
        if not path.exists():
            return f"Batch marker cu: {Path(marker).name}"
        count = self._count_csv_rows(path)
        count_text = f"{count} MSDN" if count >= 0 else "khong dem duoc so dong"
        return f"{path.name} | {count_text} | {self._format_mtime(path)}"

    def _count_msdn_like(self, raw: str) -> int:
        import re

        pattern = re.compile(r"(?<!\d)(\d{10}(?:-\d{3})?)(?!\d)")
        return len(dict.fromkeys(pattern.findall(raw or "")))

    def _count_csv_rows(self, path: Path) -> int:
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
        except Exception:  # noqa: BLE001
            return -1
        if len(lines) <= 1:
            return 0
        return sum(1 for line in lines[1:] if line.strip())

    def _compose_backup_note(self) -> str:
        lines = [
            f"created_at={datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"backup_content={self.backup_content.get().strip()}",
            f"input_mode={self.input_mode.get()}",
            f"batch_now={self.current_batch_now.get()}",
            f"batch_last={self.current_batch_last.get()}",
            f"input_preview={self.current_input_preview.get()}",
            f"workbook={self.current_workbook_status.get()}",
            f"runtime={self.current_runtime_status.get()}",
            f"last_export={self.current_last_export_status.get()}",
        ]
        return "\n".join(lines) + "\n"

    def _safe_read_path_marker(self, path: Path) -> str | None:
        try:
            if path.exists():
                text = path.read_text(encoding="utf-8").strip()
                return text or None
        except Exception:  # noqa: BLE001
            return None
        return None

    def _latest_child(self, folder: Path, directories_only: bool) -> Path | None:
        if not folder.exists():
            return None
        try:
            items = [item for item in folder.iterdir() if (item.is_dir() if directories_only else True)]
        except Exception:  # noqa: BLE001
            return None
        if not items:
            return None
        return max(items, key=lambda item: item.stat().st_mtime)

    def _path_signature(self, path: Path) -> tuple[bool, int, int]:
        try:
            stat = path.stat()
            return (True, stat.st_mtime_ns, stat.st_size)
        except Exception:  # noqa: BLE001
            return (False, 0, 0)

    def _folder_signature(self, folder: Path) -> tuple[bool, int, int]:
        try:
            stat = folder.stat()
            return (True, stat.st_mtime_ns, stat.st_size)
        except Exception:  # noqa: BLE001
            return (False, 0, 0)

    def _marker_signature(self, marker_path: Path | None) -> tuple[bool, int, int, bool, int, int]:
        marker_stat = self._path_signature(WORKER_LAST_INPUT_FILE)
        target_stat = self._path_signature(marker_path) if marker_path else (False, 0, 0)
        return (
            marker_stat[0],
            marker_stat[1],
            marker_stat[2],
            target_stat[0],
            target_stat[1],
            target_stat[2],
        )

    def _short_path(self, value: str | None) -> str:
        if not value:
            return ""
        text = str(value)
        if len(text) <= 88:
            return text
        return "..." + text[-85:]

    def _format_mtime(self, path: Path) -> str:
        try:
            return datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        except Exception:  # noqa: BLE001
            return "-"


def main() -> None:
    candidates = [
        (Path.home() / "tcl" / "tcl8.6", Path.home() / "tcl" / "tk8.6"),
        (Path(sys.base_prefix) / "Lib" / "tcl8.6", Path(sys.base_prefix) / "Lib" / "tk8.6"),
        (Path(sys.prefix) / "Lib" / "tcl8.6", Path(sys.prefix) / "Lib" / "tk8.6"),
    ]
    for tcl_library, tk_library in candidates:
        if (tcl_library / "init.tcl").exists() and (tk_library / "tk.tcl").exists():
            os.environ["TCL_LIBRARY"] = str(tcl_library)
            os.environ["TK_LIBRARY"] = str(tk_library)
            break
    root = tk.Tk()
    ProjectRunGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

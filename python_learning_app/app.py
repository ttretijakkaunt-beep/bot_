"""Графический интерфейс настольного приложения для обучения Python."""

from __future__ import annotations

import builtins
import io
import json
import keyword
import os
import tokenize
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from .course import (
    LESSONS,
    LESSON_BY_ID,
    LESSON_GUIDES,
    Lesson,
    RunResult,
    check_solution,
    run_python,
)


COLORS = {
    "background": "#0B100D",
    "sidebar": "#101713",
    "panel": "#151E19",
    "panel_alt": "#1B2720",
    "editor": "#0D130F",
    "border": "#29382F",
    "accent": "#7BE0B1",
    "accent_hover": "#94EBC3",
    "accent_dark": "#183A2A",
    "text": "#EFF6F1",
    "muted": "#9AAEA2",
    "dim": "#708176",
    "warning": "#F2CB83",
    "error": "#FF9999",
    "blue": "#9DC7FF",
    "purple": "#D1B7FF",
}


class PythonLearningApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Кодовая мастерская — учимся Python")
        self.geometry("1360x880")
        self.minsize(1080, 720)
        self.configure(bg=COLORS["background"])

        self.progress_path = self._progress_file()
        saved_state = self._load_state()
        valid_ids = set(LESSON_BY_ID)
        raw_completed = saved_state.get("completed", [])
        self.completed: set[str] = {
            value for value in raw_completed if isinstance(value, str) and value in valid_ids
        } if isinstance(raw_completed, list) else set()
        raw_code = saved_state.get("code", {})
        raw_input = saved_state.get("input", {})
        self.code_by_lesson: dict[str, str] = {
            key: value
            for key, value in (raw_code.items() if isinstance(raw_code, dict) else ())
            if key in valid_ids and isinstance(value, str)
        }
        self.input_by_lesson: dict[str, str] = {
            key: value
            for key, value in (raw_input.items() if isinstance(raw_input, dict) else ())
            if key in valid_ids and isinstance(value, str)
        }
        saved_lesson = saved_state.get("current_lesson")
        self.current_lesson_id = (
            saved_lesson if isinstance(saved_lesson, str) and saved_lesson in valid_ids else LESSONS[0].id
        )
        self.current_lesson: Lesson = LESSON_BY_ID[self.current_lesson_id]

        self._loading_widgets = False
        self._save_after_id: str | None = None
        self._highlight_after_id: str | None = None
        self._hint_visible = False

        self._build_ui()
        self._show_lesson(self.current_lesson_id)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<F5>", lambda _event: self._run_current())
        self.bind("<Control-Return>", lambda _event: self._run_current())
        self.bind("<Control-Shift-Return>", lambda _event: self._check_current())

    @staticmethod
    def _progress_file() -> Path:
        if os.name == "nt":
            base = Path(os.environ.get("APPDATA", Path.home()))
            return base / "PythonStart" / "progress.json"
        return Path.home() / ".python_start" / "progress.json"

    def _load_state(self) -> dict:
        try:
            with self.progress_path.open("r", encoding="utf-8") as file:
                state = json.load(file)
            return state if isinstance(state, dict) else {}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _save_state(self) -> None:
        self._save_after_id = None
        if hasattr(self, "editor") and hasattr(self, "input_text"):
            self.code_by_lesson[self.current_lesson_id] = self.editor.get("1.0", "end-1c")
            self.input_by_lesson[self.current_lesson_id] = self.input_text.get("1.0", "end-1c")
        state = {
            "current_lesson": self.current_lesson_id,
            "completed": sorted(self.completed),
            "code": self.code_by_lesson,
            "input": self.input_by_lesson,
        }
        try:
            self.progress_path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = self.progress_path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(state, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(self.progress_path)
        except OSError:
            # Не мешаем учиться, если пользовательский профиль нельзя записать.
            pass

    def _schedule_save(self) -> None:
        if self._loading_widgets:
            return
        if self._save_after_id is not None:
            try:
                self.after_cancel(self._save_after_id)
            except tk.TclError:
                pass
        self._save_after_id = self.after(650, self._save_state)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, minsize=258, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

    def _build_sidebar(self) -> None:
        self.sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=258)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        brand.pack(fill="x", padx=18, pady=(22, 18))
        mark = tk.Label(
            brand,
            text="</>",
            bg=COLORS["accent_dark"],
            fg=COLORS["accent"],
            font=("Consolas", 13, "bold"),
            width=4,
            height=2,
        )
        mark.pack(side="left", padx=(0, 11))
        brand_text = tk.Frame(brand, bg=COLORS["sidebar"])
        brand_text.pack(side="left", fill="y")
        tk.Label(
            brand_text,
            text="Кодовая мастерская",
            bg=COLORS["sidebar"],
            fg=COLORS["text"],
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", pady=(2, 2))
        tk.Label(
            brand_text,
            text="ПЕРВЫЕ ШАГИ В ПРОГРАММИРОВАНИИ",
            bg=COLORS["sidebar"],
            fg=COLORS["dim"],
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w")

        progress_card = tk.Frame(
            self.sidebar,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        progress_card.pack(fill="x", padx=14, pady=(0, 18))
        progress_top = tk.Frame(progress_card, bg=COLORS["panel"])
        progress_top.pack(fill="x", padx=13, pady=(12, 5))
        tk.Label(
            progress_top,
            text="ТВОЙ ПРОГРЕСС",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")
        self.progress_count = tk.Label(
            progress_top,
            text=f"0 / {len(LESSONS)}",
            bg=COLORS["panel"],
            fg=COLORS["accent"],
            font=("Segoe UI", 9, "bold"),
        )
        self.progress_count.pack(side="right")
        self.progress_canvas = tk.Canvas(
            progress_card,
            height=7,
            bg=COLORS["panel"],
            highlightthickness=0,
            bd=0,
        )
        self.progress_canvas.pack(fill="x", padx=13, pady=(2, 12))
        self.progress_canvas.bind("<Configure>", lambda _event: self._update_progress())

        tk.Label(
            self.sidebar,
            text="КУРС PYTHON",
            bg=COLORS["sidebar"],
            fg=COLORS["dim"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 8))

        self.lesson_scroll_area = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        self.lesson_scroll_area.pack(fill="both", expand=True, padx=10)
        self.lesson_canvas = tk.Canvas(
            self.lesson_scroll_area,
            bg=COLORS["sidebar"],
            highlightthickness=0,
            bd=0,
        )
        self.lesson_scrollbar = tk.Scrollbar(
            self.lesson_scroll_area,
            orient="vertical",
            command=self.lesson_canvas.yview,
        )
        self.lesson_canvas.configure(yscrollcommand=self.lesson_scrollbar.set)
        self.lesson_scrollbar.pack(side="right", fill="y")
        self.lesson_canvas.pack(side="left", fill="both", expand=True)
        self.lesson_list = tk.Frame(self.lesson_canvas, bg=COLORS["sidebar"])
        self._lesson_list_window = self.lesson_canvas.create_window(
            (0, 0), window=self.lesson_list, anchor="nw"
        )
        self.lesson_list.bind(
            "<Configure>",
            lambda _event: self.lesson_canvas.configure(
                scrollregion=self.lesson_canvas.bbox("all")
            ),
        )
        self.lesson_canvas.bind(
            "<Configure>",
            lambda event: self.lesson_canvas.itemconfigure(
                self._lesson_list_window, width=event.width
            ),
        )
        self._bind_lesson_scroll(self.lesson_canvas)
        self._bind_lesson_scroll(self.lesson_list)
        self.lesson_buttons: dict[str, tk.Button] = {}
        self._refresh_lesson_list()

        java_card = tk.Frame(
            self.sidebar,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        java_card.pack(fill="x", padx=14, pady=(10, 10))
        java_header = tk.Frame(java_card, bg=COLORS["panel"])
        java_header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(
            java_header,
            text="JAVA",
            bg=COLORS["panel"],
            fg=COLORS["blue"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Label(
            java_header,
            text="ПОЗЖЕ",
            bg=COLORS["accent_dark"],
            fg=COLORS["accent"],
            font=("Segoe UI", 7, "bold"),
            padx=6,
            pady=2,
        ).pack(side="right")
        tk.Label(
            java_card,
            text="Сначала освоим Python —\nзатем добавим Java вместе.",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            justify="left",
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=12, pady=(0, 10))

        tk.Label(
            self.sidebar,
            text="Код запускается на твоём ПК.\nНе запускай незнакомый код.",
            bg=COLORS["sidebar"],
            fg=COLORS["warning"],
            justify="left",
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=20, pady=(0, 16))

    def _build_main_area(self) -> None:
        self.main_area = tk.Frame(self, bg=COLORS["background"])
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        page_header = tk.Frame(self.main_area, bg=COLORS["background"])
        page_header.grid(row=0, column=0, sticky="ew", padx=22, pady=(19, 14))
        page_header.grid_columnconfigure(0, weight=1)
        eyebrow_row = tk.Frame(page_header, bg=COLORS["background"])
        eyebrow_row.grid(row=0, column=0, sticky="ew")
        tk.Label(
            eyebrow_row,
            text="ТВОЙ ПУТЬ  /  PYTHON ДЛЯ НАЧИНАЮЩИХ",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")
        self.lesson_counter = tk.Label(
            eyebrow_row,
            text=f"УРОК 01 ИЗ {len(LESSONS):02d}",
            bg=COLORS["accent_dark"],
            fg=COLORS["accent"],
            font=("Segoe UI", 8, "bold"),
            padx=9,
            pady=5,
        )
        self.lesson_counter.pack(side="right")
        self.lesson_title_label = tk.Label(
            page_header,
            text="",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Segoe UI", 23, "bold"),
            anchor="w",
        )
        self.lesson_title_label.grid(row=1, column=0, sticky="w", pady=(9, 1))
        self.lesson_subtitle_label = tk.Label(
            page_header,
            text="",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.lesson_subtitle_label.grid(row=2, column=0, sticky="w")
        help_bar = tk.Frame(page_header, bg=COLORS["panel_alt"])
        help_bar.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        tk.Label(
            help_bar,
            text=(
                "Слева открой «Подробное объяснение»: там разобраны части кода и типичные ошибки. "
                "Пиши код справа. «Запустить» покажет результат, «Проверить» зачтёт урок. "
                "Для input() вводи значения в поле под редактором."
            ),
            bg=COLORS["panel_alt"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8),
            justify="left",
            anchor="w",
            wraplength=760,
            padx=11,
            pady=8,
        ).pack(fill="x")

        content = tk.Frame(self.main_area, bg=COLORS["background"])
        content.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 20))
        content.grid_columnconfigure(0, minsize=270, weight=0)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self.lesson_panel = tk.Frame(
            content,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.lesson_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 13))
        self.lesson_panel.grid_columnconfigure(0, weight=1)
        self.lesson_panel.grid_rowconfigure(6, weight=1)

        panel_pad = tk.Frame(self.lesson_panel, bg=COLORS["panel"])
        panel_pad.pack(fill="both", expand=True, padx=17, pady=17)
        tk.Label(
            panel_pad,
            text="ИДЕЯ УРОКА",
            bg=COLORS["panel"],
            fg=COLORS["accent"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")
        self.concept_label = tk.Label(
            panel_pad,
            text="",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            justify="left",
            anchor="nw",
            wraplength=236,
            font=("Segoe UI", 10),
        )
        self.concept_label.pack(fill="x", anchor="w", pady=(8, 10))
        self.guide_button = self._button(
            panel_pad,
            "Подробное объяснение  →",
            self._open_lesson_guide,
            kind="secondary",
            anchor="w",
            padx=9,
            pady=8,
        )
        self.guide_button.pack(fill="x", pady=(0, 11))
        self._divider(panel_pad)
        tk.Label(
            panel_pad,
            text="ТВОЯ ЗАДАЧА",
            bg=COLORS["panel"],
            fg=COLORS["warning"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(14, 6))
        self.task_label = tk.Label(
            panel_pad,
            text="",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            justify="left",
            anchor="nw",
            wraplength=236,
            font=("Segoe UI", 10),
        )
        self.task_label.pack(fill="x", anchor="w")
        self.hint_button = self._button(
            panel_pad,
            "Показать подсказку  →",
            self._toggle_hint,
            kind="link",
            anchor="w",
            padx=0,
            pady=10,
        )
        self.hint_label = tk.Label(
            panel_pad,
            text="",
            bg=COLORS["panel_alt"],
            fg=COLORS["blue"],
            justify="left",
            anchor="nw",
            wraplength=218,
            font=("Segoe UI", 9),
            padx=10,
            pady=9,
        )
        # Кнопка перехода прижата к низу панели; сама подсказка появляется над ней.
        bottom_actions = tk.Frame(panel_pad, bg=COLORS["panel"])
        bottom_actions.pack(side="bottom", fill="x", pady=(14, 0))
        self.next_button = self._button(
            bottom_actions,
            "Сначала выполни задание",
            self._go_to_next_lesson,
            kind="disabled",
            anchor="center",
            padx=10,
            pady=10,
        )
        self.next_button.pack(fill="x")
        tk.Label(
            bottom_actions,
            text="Не спеши — разбирайся шаг за шагом.",
            bg=COLORS["panel"],
            fg=COLORS["dim"],
            font=("Segoe UI", 8),
            wraplength=220,
            justify="center",
        ).pack(fill="x", pady=(8, 0))

        self._build_workspace(content)

    def _build_workspace(self, parent: tk.Frame) -> None:
        self.workspace = tk.Frame(
            parent,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.grid_columnconfigure(0, weight=1)
        self.workspace.grid_rowconfigure(1, weight=3, minsize=185)
        self.workspace.grid_rowconfigure(3, weight=2, minsize=116)

        toolbar = tk.Frame(self.workspace, bg=COLORS["panel"])
        toolbar.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))
        toolbar.grid_columnconfigure(0, weight=1)
        toolbar_left = tk.Frame(toolbar, bg=COLORS["panel"])
        toolbar_left.grid(row=0, column=0, sticky="w")
        tk.Label(
            toolbar_left,
            text="МОЙ КОД",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Label(
            toolbar_left,
            text="  ·  main.py",
            bg=COLORS["panel"],
            fg=COLORS["dim"],
            font=("Consolas", 9),
        ).pack(side="left")
        toolbar_buttons = tk.Frame(toolbar, bg=COLORS["panel"])
        toolbar_buttons.grid(row=0, column=1, sticky="e")
        self._button(
            toolbar_buttons,
            "Сбросить",
            self._reset_code,
            kind="link",
            padx=6,
            pady=7,
        ).pack(side="left", padx=(0, 3))
        self._button(
            toolbar_buttons,
            "▶ Запустить",
            self._run_current,
            kind="secondary",
            padx=10,
            pady=7,
        ).pack(side="left", padx=(0, 5))
        self._button(
            toolbar_buttons,
            "✓ Проверить",
            self._check_current,
            kind="primary",
            padx=10,
            pady=7,
        ).pack(side="left")

        editor_frame = tk.Frame(self.workspace, bg=COLORS["editor"])
        editor_frame.grid(row=1, column=0, sticky="nsew", padx=10)
        editor_frame.grid_columnconfigure(0, weight=1)
        editor_frame.grid_rowconfigure(0, weight=1)
        self.editor = tk.Text(
            editor_frame,
            bg=COLORS["editor"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            selectbackground="#315B46",
            selectforeground=COLORS["text"],
            font=("Consolas", 12),
            wrap="none",
            undo=True,
            autoseparators=True,
            maxundo=-1,
            padx=15,
            pady=13,
            borderwidth=0,
            highlightthickness=0,
            tabs=("4c",),
        )
        self.editor.grid(row=0, column=0, sticky="nsew")
        editor_scroll = tk.Scrollbar(
            editor_frame,
            orient="vertical",
            command=self.editor.yview,
            bg=COLORS["panel_alt"],
            troughcolor=COLORS["editor"],
            activebackground=COLORS["accent"],
            relief="flat",
            bd=0,
            width=11,
        )
        editor_scroll.grid(row=0, column=1, sticky="ns")
        self.editor.configure(yscrollcommand=editor_scroll.set)
        self.editor.bind("<<Modified>>", self._on_editor_modified)
        self.editor.bind("<Tab>", self._insert_indentation)
        self._configure_syntax_colors()

        input_section = tk.Frame(self.workspace, bg=COLORS["panel"])
        input_section.grid(row=2, column=0, sticky="ew", padx=12, pady=(9, 7))
        input_section.grid_columnconfigure(0, weight=1)
        input_header = tk.Frame(input_section, bg=COLORS["panel"])
        input_header.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        tk.Label(
            input_header,
            text="ВВОД ДЛЯ input()",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")
        tk.Label(
            input_header,
            text="одна строка — одно значение",
            bg=COLORS["panel"],
            fg=COLORS["dim"],
            font=("Segoe UI", 8),
        ).pack(side="right")
        input_frame = tk.Frame(input_section, bg=COLORS["editor"])
        input_frame.grid(row=1, column=0, sticky="ew")
        self.input_text = tk.Text(
            input_frame,
            height=2,
            bg=COLORS["editor"],
            fg=COLORS["blue"],
            insertbackground=COLORS["accent"],
            selectbackground="#315B46",
            font=("Consolas", 10),
            wrap="none",
            padx=10,
            pady=6,
            borderwidth=0,
            highlightthickness=0,
        )
        self.input_text.pack(fill="x", expand=True)
        self.input_text.bind("<<Modified>>", self._on_input_modified)

        console = tk.Frame(self.workspace, bg=COLORS["panel"])
        console.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 11))
        console.grid_columnconfigure(0, weight=1)
        console.grid_rowconfigure(1, weight=1)
        console_header = tk.Frame(console, bg=COLORS["panel"])
        console_header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        tk.Label(
            console_header,
            text="РЕЗУЛЬТАТ",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")
        self.status_label = tk.Label(
            console_header,
            text="Готов к запуску",
            bg=COLORS["panel"],
            fg=COLORS["dim"],
            font=("Segoe UI", 8),
            anchor="e",
        )
        self.status_label.pack(side="right")
        output_frame = tk.Frame(console, bg=COLORS["editor"])
        output_frame.grid(row=1, column=0, sticky="nsew")
        output_frame.grid_columnconfigure(0, weight=1)
        output_frame.grid_rowconfigure(0, weight=1)
        self.output = tk.Text(
            output_frame,
            height=5,
            bg=COLORS["editor"],
            fg=COLORS["accent"],
            font=("Consolas", 11),
            wrap="word",
            padx=11,
            pady=9,
            borderwidth=0,
            highlightthickness=0,
            state="disabled",
        )
        self.output.grid(row=0, column=0, sticky="nsew")
        output_scroll = tk.Scrollbar(
            output_frame,
            orient="vertical",
            command=self.output.yview,
            bg=COLORS["panel_alt"],
            troughcolor=COLORS["editor"],
            activebackground=COLORS["accent"],
            relief="flat",
            bd=0,
            width=11,
        )
        output_scroll.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=output_scroll.set)
        self._set_output("Нажми «Запустить», чтобы увидеть, что делает твой код.")

    @staticmethod
    def _divider(parent: tk.Widget) -> None:
        tk.Frame(parent, bg=COLORS["border"], height=1).pack(fill="x", pady=(0, 1))

    @staticmethod
    def _button(
        parent: tk.Widget,
        text: str,
        command,
        kind: str = "secondary",
        anchor: str = "center",
        padx: int = 10,
        pady: int = 8,
    ) -> tk.Button:
        styles = {
            "primary": (COLORS["accent"], "#102018", COLORS["accent_hover"], "#102018"),
            "secondary": (COLORS["panel_alt"], COLORS["text"], "#27382E", COLORS["text"]),
            "link": (COLORS["panel"], COLORS["muted"], COLORS["panel_alt"], COLORS["text"]),
            "disabled": (COLORS["panel_alt"], COLORS["dim"], COLORS["panel_alt"], COLORS["dim"]),
        }
        background, foreground, active_background, active_foreground = styles[kind]
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=active_background,
            activeforeground=active_foreground,
            disabledforeground=COLORS["dim"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            cursor="hand2" if kind != "disabled" else "arrow",
            anchor=anchor,
            padx=padx,
            pady=pady,
        )
        return button

    def _bind_lesson_scroll(self, widget: tk.Widget) -> None:
        widget.bind("<MouseWheel>", self._on_lesson_mousewheel)
        widget.bind("<Button-4>", self._on_lesson_mousewheel)
        widget.bind("<Button-5>", self._on_lesson_mousewheel)

    def _on_lesson_mousewheel(self, event: tk.Event) -> str:
        event_number = getattr(event, "num", 0)
        if event_number == 4:
            direction = -1
        elif event_number == 5:
            direction = 1
        else:
            direction = -1 if getattr(event, "delta", 0) > 0 else 1
        self.lesson_canvas.yview_scroll(direction, "units")
        return "break"

    def _ensure_current_lesson_visible(self) -> None:
        button = self.lesson_buttons.get(self.current_lesson_id)
        if button is None or not self.lesson_canvas.winfo_exists():
            return
        self.lesson_canvas.update_idletasks()
        canvas_height = self.lesson_canvas.winfo_height()
        content_height = max(self.lesson_list.winfo_height(), 1)
        item_top = button.winfo_y()
        item_bottom = item_top + button.winfo_height()
        view_top = self.lesson_canvas.canvasy(0)
        view_bottom = view_top + canvas_height
        if item_top < view_top:
            self.lesson_canvas.yview_moveto(item_top / content_height)
        elif item_bottom > view_bottom:
            self.lesson_canvas.yview_moveto(max(0, (item_bottom - canvas_height) / content_height))

    def _refresh_lesson_list(self) -> None:
        for child in self.lesson_list.winfo_children():
            child.destroy()
        self.lesson_buttons.clear()
        current_section = None
        for index, lesson in enumerate(LESSONS, start=1):
            if lesson.section != current_section:
                current_section = lesson.section
                section_label = tk.Label(
                    self.lesson_list,
                    text=current_section.upper(),
                    bg=COLORS["sidebar"],
                    fg=COLORS["dim"],
                    font=("Segoe UI", 7, "bold"),
                    anchor="w",
                    padx=10,
                    pady=2,
                )
                section_label.pack(fill="x", pady=(9, 3))
                self._bind_lesson_scroll(section_label)

            selected = lesson.id == self.current_lesson_id
            passed = lesson.id in self.completed
            marker = "✓" if passed else f"{index:02d}"
            foreground = COLORS["accent"] if selected or passed else COLORS["muted"]
            background = COLORS["accent_dark"] if selected else COLORS["sidebar"]
            active_background = COLORS["accent_dark"] if selected else COLORS["panel"]
            button = tk.Button(
                self.lesson_list,
                text=f"{marker}   {lesson.title}",
                command=lambda lesson_id=lesson.id: self._show_lesson(lesson_id),
                bg=background,
                fg=foreground,
                activebackground=active_background,
                activeforeground=COLORS["text"],
                font=("Segoe UI", 9, "bold" if selected else "normal"),
                anchor="w",
                relief="flat",
                borderwidth=0,
                highlightthickness=0,
                cursor="hand2",
                padx=10,
                pady=8,
            )
            button.pack(fill="x", pady=1)
            self._bind_lesson_scroll(button)
            self.lesson_buttons[lesson.id] = button
        self._update_progress()
        self.after_idle(self._ensure_current_lesson_visible)

    def _update_progress(self) -> None:
        if not hasattr(self, "progress_count"):
            return
        total = len(LESSONS)
        done = len(self.completed)
        self.progress_count.configure(text=f"{done} / {total}")
        if not self.progress_canvas.winfo_exists():
            return
        self.progress_canvas.delete("all")
        width = max(self.progress_canvas.winfo_width(), 1)
        height = max(self.progress_canvas.winfo_height(), 1)
        self.progress_canvas.create_rectangle(
            0,
            0,
            width,
            height,
            fill=COLORS["border"],
            outline=COLORS["border"],
        )
        filled = width * done / total
        if filled > 0:
            self.progress_canvas.create_rectangle(
                0,
                0,
                filled,
                height,
                fill=COLORS["accent"],
                outline=COLORS["accent"],
            )

    def _show_lesson(self, lesson_id: str) -> None:
        lesson = LESSON_BY_ID[lesson_id]
        self.current_lesson_id = lesson_id
        self.current_lesson = lesson
        self._loading_widgets = True

        self.lesson_counter.configure(
            text=(
                f"УРОК {LESSONS.index(lesson) + 1:02d} ИЗ {len(LESSONS):02d}"
                f"  ·  {lesson.duration.upper()}"
            )
        )
        self.lesson_title_label.configure(text=lesson.title)
        self.lesson_subtitle_label.configure(text=lesson.subtitle)
        self.concept_label.configure(text=lesson.concept)
        self.task_label.configure(text=lesson.task)
        self.hint_label.configure(text=lesson.hint)
        self._hint_visible = False
        self.hint_label.pack_forget()
        self.hint_button.configure(text="Показать подсказку  →")

        code = self.code_by_lesson.get(lesson_id, lesson.starter_code)
        input_data = self.input_by_lesson.get(lesson_id, lesson.sample_input)
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", code)
        self.editor.edit_modified(False)
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", input_data)
        self.input_text.edit_modified(False)
        self.code_by_lesson[lesson_id] = code
        self.input_by_lesson[lesson_id] = input_data
        self._loading_widgets = False

        self._set_output("Нажми «Запустить», чтобы увидеть, что делает твой код.")
        self._set_status("Готов к запуску", "neutral")
        self._refresh_lesson_list()
        self._update_next_button()
        self._schedule_highlight()
        self._schedule_save()

    def _update_next_button(self) -> None:
        is_complete = self.current_lesson_id in self.completed
        course_complete = len(self.completed) == len(LESSONS)
        if course_complete:
            text = "Курс пройден — поздравляем!"
            kind = "primary"
            enabled = False
        elif is_complete:
            text = "Продолжить курс  →"
            kind = "primary"
            enabled = True
        else:
            text = "Сначала выполни задание"
            kind = "disabled"
            enabled = False

        self.next_button.configure(
            text=text,
            state="normal" if enabled else "disabled",
            bg=COLORS["accent"] if kind == "primary" else COLORS["panel_alt"],
            fg="#102018" if kind == "primary" else COLORS["dim"],
            activebackground=COLORS["accent_hover"] if kind == "primary" else COLORS["panel_alt"],
            activeforeground="#102018" if kind == "primary" else COLORS["dim"],
            cursor="hand2" if enabled else "arrow",
        )

    def _go_to_next_lesson(self) -> None:
        if self.current_lesson_id not in self.completed:
            return
        if len(self.completed) == len(LESSONS):
            self._set_status("Курс пройден! Отличная работа.", "success")
            return

        current_index = LESSONS.index(self.current_lesson)
        lesson_order = (*LESSONS[current_index + 1 :], *LESSONS[: current_index + 1])
        next_lesson = next(
            (lesson for lesson in lesson_order if lesson.id not in self.completed),
            None,
        )
        if next_lesson is not None:
            self._show_lesson(next_lesson.id)

    def _open_lesson_guide(self) -> None:
        current_window = getattr(self, "_guide_window", None)
        if current_window is not None and current_window.winfo_exists():
            current_window.lift()
            current_window.focus_force()
            return

        lesson = self.current_lesson
        guide = LESSON_GUIDES[lesson.id]
        window = tk.Toplevel(self)
        self._guide_window = window
        window.title(f"Подробный разбор: {lesson.title}")
        window.configure(bg=COLORS["background"])
        window.geometry("760x680")
        window.minsize(620, 500)
        window.transient(self)
        window.grid_columnconfigure(0, weight=1)
        window.grid_rowconfigure(1, weight=1)

        header = tk.Frame(window, bg=COLORS["background"])
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 12))
        tk.Label(
            header,
            text="РАЗБИРАЕМСЯ ШАГ ЗА ШАГОМ",
            bg=COLORS["background"],
            fg=COLORS["accent"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")
        tk.Label(
            header,
            text=lesson.title,
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Segoe UI", 20, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))

        document_frame = tk.Frame(
            window,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        document_frame.grid(row=1, column=0, sticky="nsew", padx=22)
        document_frame.grid_columnconfigure(0, weight=1)
        document_frame.grid_rowconfigure(0, weight=1)
        document = tk.Text(
            document_frame,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Segoe UI", 10),
            wrap="word",
            padx=18,
            pady=15,
            borderwidth=0,
            highlightthickness=0,
            state="normal",
        )
        document.grid(row=0, column=0, sticky="nsew")
        document_scroll = tk.Scrollbar(
            document_frame,
            orient="vertical",
            command=document.yview,
            bg=COLORS["panel_alt"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["accent"],
            relief="flat",
            bd=0,
            width=12,
        )
        document_scroll.grid(row=0, column=1, sticky="ns")
        document.configure(yscrollcommand=document_scroll.set)
        document.tag_configure(
            "section",
            foreground=COLORS["accent"],
            font=("Segoe UI", 9, "bold"),
            spacing1=9,
            spacing3=4,
        )
        document.tag_configure(
            "body",
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
            spacing3=9,
        )
        document.tag_configure(
            "code",
            foreground=COLORS["accent"],
            background=COLORS["editor"],
            font=("Consolas", 11),
            lmargin1=10,
            lmargin2=10,
            rmargin=10,
            spacing1=7,
            spacing3=8,
        )
        document.tag_configure(
            "input",
            foreground=COLORS["blue"],
            background=COLORS["editor"],
            font=("Consolas", 10),
            lmargin1=10,
            lmargin2=10,
            rmargin=10,
            spacing1=5,
            spacing3=7,
        )
        document.tag_configure(
            "output",
            foreground=COLORS["warning"],
            background=COLORS["editor"],
            font=("Consolas", 10),
            lmargin1=10,
            lmargin2=10,
            rmargin=10,
            spacing1=5,
            spacing3=8,
        )
        document.tag_configure(
            "note",
            foreground=COLORS["muted"],
            font=("Segoe UI", 9, "italic"),
            spacing1=4,
            spacing3=9,
        )

        document.insert("end", "ПОЧЕМУ ЭТО ВАЖНО\n", "section")
        document.insert("end", guide.explanation + "\n\n", "body")
        document.insert("end", "ПРИМЕР КОДА\n", "section")
        document.insert("end", guide.example_code.rstrip() + "\n", "code")
        document.insert("end", "ВВОД ДЛЯ ПРИМЕРА\n", "section")
        document.insert(
            "end",
            (guide.example_input.rstrip("\n") if guide.example_input else "Не требуется — в этом примере нет input().") + "\n",
            "input" if guide.example_input else "note",
        )
        document.insert("end", "ЧТО ПОЯВИТСЯ В РЕЗУЛЬТАТЕ\n", "section")
        document.insert("end", guide.example_output + "\n", "output")

        if guide.comparison_code:
            document.insert("end", "СРАВНЕНИЕ: ЧТО БУДЕТ БЕЗ ВАЖНОЙ ЧАСТИ\n", "section")
            document.insert("end", guide.comparison_code + "\n", "code")
            document.insert("end", guide.comparison_output + "\n", "output")
            document.insert("end", guide.comparison_explanation + "\n", "body")

        document.insert("end", "РАЗБОР КАЖДОЙ ЧАСТИ КОДА\n", "section")
        for part, explanation in guide.parts:
            document.insert("end", part + "\n", "code")
            document.insert("end", explanation + "\n", "body")

        document.insert("end", "ЧТО ДЕЛАТЬ ПО ШАГАМ\n", "section")
        for step_number, step in enumerate(guide.steps, start=1):
            document.insert("end", f"{step_number}. {step}\n", "body")

        document.insert("end", "ЧАСТАЯ ОШИБКА\n", "section")
        document.insert("end", guide.common_mistake + "\n", "body")
        document.insert("end", "ТВОЯ ЗАДАЧА\n", "section")
        document.insert("end", lesson.task + "\n", "body")
        document.insert("end", "ПОДСКАЗКА\n", "section")
        document.insert("end", lesson.hint, "note")
        document.configure(state="disabled")
        document.see("1.0")

        footer = tk.Frame(window, bg=COLORS["background"])
        footer.grid(row=2, column=0, sticky="ew", padx=22, pady=14)
        self._button(
            footer,
            "Понятно, вернуться к коду",
            lambda: self._close_lesson_guide(window),
            kind="primary",
            padx=14,
            pady=10,
        ).pack(side="right")
        window.protocol("WM_DELETE_WINDOW", lambda: self._close_lesson_guide(window))
        window.bind("<Escape>", lambda _event: self._close_lesson_guide(window))
        window.grab_set()
        window.focus_force()

    def _close_lesson_guide(self, window: tk.Toplevel) -> None:
        try:
            window.grab_release()
        except tk.TclError:
            pass
        self._guide_window = None
        window.destroy()

    def _toggle_hint(self) -> None:
        self._hint_visible = not self._hint_visible
        if self._hint_visible:
            self.hint_label.pack(fill="x", pady=(0, 9), after=self.hint_button)
            self.hint_button.configure(text="Скрыть подсказку  ↑")
        else:
            self.hint_label.pack_forget()
            self.hint_button.configure(text="Показать подсказку  →")

    def _on_editor_modified(self, _event=None) -> None:
        if self._loading_widgets or not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self.code_by_lesson[self.current_lesson_id] = self.editor.get("1.0", "end-1c")
        self._schedule_save()
        self._schedule_highlight()

    def _on_input_modified(self, _event=None) -> None:
        if self._loading_widgets or not self.input_text.edit_modified():
            return
        self.input_text.edit_modified(False)
        self.input_by_lesson[self.current_lesson_id] = self.input_text.get("1.0", "end-1c")
        self._schedule_save()

    def _schedule_highlight(self) -> None:
        if self._highlight_after_id is not None:
            try:
                self.after_cancel(self._highlight_after_id)
            except tk.TclError:
                pass
        self._highlight_after_id = self.after(90, self._highlight_code)

    def _configure_syntax_colors(self) -> None:
        self.editor.tag_configure("keyword", foreground=COLORS["purple"])
        self.editor.tag_configure("string", foreground=COLORS["warning"])
        self.editor.tag_configure("comment", foreground=COLORS["dim"])
        self.editor.tag_configure("number", foreground=COLORS["blue"])
        self.editor.tag_configure("builtin", foreground=COLORS["accent"])

    def _highlight_code(self) -> None:
        self._highlight_after_id = None
        if not self.winfo_exists():
            return
        tags = ("keyword", "string", "comment", "number", "builtin")
        for tag in tags:
            self.editor.tag_remove(tag, "1.0", "end")
        source = self.editor.get("1.0", "end-1c")
        builtins_set = set(dir(builtins))
        try:
            tokens = tokenize.generate_tokens(io.StringIO(source).readline)
            for item in tokens:
                tag = None
                if item.type == tokenize.NAME:
                    if keyword.iskeyword(item.string):
                        tag = "keyword"
                    elif item.string in builtins_set:
                        tag = "builtin"
                elif item.type == tokenize.STRING:
                    tag = "string"
                elif item.type == tokenize.COMMENT:
                    tag = "comment"
                elif item.type == tokenize.NUMBER:
                    tag = "number"
                if tag:
                    start = f"{item.start[0]}.{item.start[1]}"
                    end = f"{item.end[0]}.{item.end[1]}"
                    self.editor.tag_add(tag, start, end)
        except (IndentationError, tokenize.TokenError, SyntaxError):
            # Подсветка остаётся доступной и во время набора незаконченной строки.
            pass

    def _insert_indentation(self, _event=None):
        self.editor.insert("insert", "    ")
        return "break"

    def _current_code(self) -> str:
        return self.editor.get("1.0", "end-1c")

    def _current_input(self) -> str:
        return self.input_text.get("1.0", "end-1c")

    def _run_current(self) -> None:
        source = self._current_code()
        stdin = self._current_input()
        self._set_status("Запускаю код…", "neutral")
        self.update_idletasks()
        result = run_python(source, stdin)
        self._display_run_result(result)

    def _check_current(self) -> None:
        source = self._current_code()
        stdin = self._current_input()
        self._set_status("Проверяю задание…", "neutral")
        self.update_idletasks()
        result = check_solution(self.current_lesson, source, stdin)

        if result.run_result is None:
            self._set_output(result.message)
            self._set_status(result.message, "warning")
            return

        self._display_run_result(result.run_result, keep_status=True)
        if result.passed:
            self.completed.add(self.current_lesson_id)
            self._refresh_lesson_list()
            self._update_next_button()
            self._set_status(result.message, "success")
            self._schedule_save()
        else:
            self._set_status(result.message, "warning")

    def _display_run_result(self, result: RunResult, keep_status: bool = False) -> None:
        output = result.output
        if result.timed_out:
            output = (output + "\n" if output else "") + "Время выполнения истекло (4 секунды)."
            self._set_status("Остановка по таймауту. Проверь цикл.", "error")
        elif result.output_limited:
            self._set_status("Вывод остановлен по лимиту. Проверь, не зациклился ли код.", "error")
        elif result.returncode != 0:
            self._set_status("Программа завершилась с ошибкой — смотри подробности ниже.", "error")
        elif not keep_status:
            self._set_status("Готово. Программа завершилась без ошибок.", "success")

        if not output:
            output = "Программа завершилась без вывода."
        self._set_output(output)

    def _set_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")
        self.output.see("1.0")

    def _set_status(self, text: str, kind: str = "neutral") -> None:
        colors = {
            "neutral": COLORS["dim"],
            "success": COLORS["accent"],
            "warning": COLORS["warning"],
            "error": COLORS["error"],
        }
        self.status_label.configure(text=text, fg=colors.get(kind, COLORS["muted"]))

    def _reset_code(self) -> None:
        if not messagebox.askyesno(
            "Сбросить код?",
            "Заменить текущий код и ввод на исходный пример урока?",
            parent=self,
        ):
            return
        self._loading_widgets = True
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", self.current_lesson.starter_code)
        self.editor.edit_modified(False)
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", self.current_lesson.sample_input)
        self.input_text.edit_modified(False)
        self._loading_widgets = False
        self.code_by_lesson[self.current_lesson_id] = self.current_lesson.starter_code
        self.input_by_lesson[self.current_lesson_id] = self.current_lesson.sample_input
        self._set_output("Код восстановлен. Попробуй решить задание самостоятельно.")
        self._set_status("Исходный пример восстановлен", "neutral")
        self._schedule_highlight()
        self._schedule_save()

    def _on_close(self) -> None:
        if self._save_after_id is not None:
            try:
                self.after_cancel(self._save_after_id)
            except tk.TclError:
                pass
        self._save_state()
        self.destroy()


def main() -> None:
    app = PythonLearningApp()
    app.mainloop()


if __name__ == "__main__":
    main()

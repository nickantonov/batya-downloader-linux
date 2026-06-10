# Батя Downloader — ui.py  (Redesign 2026 · Dual Theme)
# Copyright © Borodachamba Studio by Nick Antonov. All rights reserved.

import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageTk
import threading
import queue
import os
import json
import sys
import io
import re
import ctypes
import urllib.request

from downloader import download_video, is_valid_youtube_url, get_video_info
from widgets import GradientButton, GradientProgressBar, BG_DARK, BG_LIGHT

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(_BASE_DIR, "config.json")

# ── Цвета: кортежи (светлая, тёмная) для CTk-виджетов ────────────────────────
BG      = ("#F0F6FF", "#0D0F1A")
CARD    = ("#FFFFFF", "#141824")
CARD2   = ("#EEF2F8", "#1A2030")
BORDER  = ("#CBD5E1", "#1E3A4A")
TEXT    = ("#0F172A", "#F1F5F9")
SUBTEXT = ("#94A3B8", "#64748B")

# Акцентные — единые для обеих тем (хорошо видны на светлом и тёмном)
ACCENT   = "#0891B2"
ACCENT2  = "#3B82F6"
ACCENT_H = "#0E7490"
SUCCESS  = "#22C55E"
ERROR    = "#EF4444"
WARN     = "#F59E0B"

# ── Скалярные резолверы (для tk-виджетов и Canvas) ────────────────────────────

def _res_bg() -> str:
    return BG_LIGHT if ctk.get_appearance_mode() == "Light" else BG_DARK

def _res_card2() -> str:
    return "#EEF2F8" if ctk.get_appearance_mode() == "Light" else "#1A2030"

def _res_border() -> str:
    return "#CBD5E1" if ctk.get_appearance_mode() == "Light" else "#1E3A4A"

def _res_text() -> str:
    return "#0F172A" if ctk.get_appearance_mode() == "Light" else "#F1F5F9"

def _res_subtext() -> str:
    return "#94A3B8" if ctk.get_appearance_mode() == "Light" else "#64748B"

# ── Качество ──────────────────────────────────────────────────────────────────
QUALITY_OPTIONS = ["4K", "1080p", "720p", "480p", "MP3"]
QUALITY_KEYS    = ["4k", "1080p", "720p", "480p", "mp3"]


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_config(data: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def open_folder(path: str):
    folder = path if os.path.isdir(path) else os.path.dirname(path)
    if sys.platform == "win32":
        os.startfile(folder)
    elif sys.platform == "darwin":
        import subprocess
        subprocess.Popen(["open", folder])
    else:
        import subprocess
        subprocess.Popen(["xdg-open", folder])


def _apply_dark_titlebar(hwnd: int):
    try:
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(val), ctypes.sizeof(val)
        )
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
class BatyaApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Загружаем конфиг и применяем тему ДО построения UI
        self._config = load_config()
        _saved_theme = self._config.get("theme", "Dark")
        ctk.set_appearance_mode(_saved_theme)
        ctk.set_default_color_theme("blue")

        self.title("Батя Downloader v4.0")
        self.resizable(False, False)
        self.geometry("880x520")
        self.configure(fg_color=BG)

        self._queue: queue.Queue = queue.Queue()
        self._downloading = False
        self._info_timer = None
        self._thumb_ctk_img = None
        self._pulse_timer = None
        self._pulse_state = False
        self._cancel_requested = False

        # Качество
        saved_key = self._config.get("quality", "1080p")
        idx = QUALITY_KEYS.index(saved_key) if saved_key in QUALITY_KEYS else 1
        self._quality_var = ctk.StringVar(value=QUALITY_OPTIONS[idx])

        # Логотип
        self._logo_img = None
        _logo_path = os.path.join(_BASE_DIR, "img", "yarlik_progi.png")
        if getattr(sys, "frozen", False):
            _logo_path = os.path.join(sys._MEIPASS, "img", "yarlik_progi.png")
        if os.path.exists(_logo_path):
            try:
                _pil = Image.open(_logo_path).convert("RGBA")
                _lh  = 52
                _lw  = int(_pil.width * _lh / _pil.height)
                _pil_r = _pil.resize((_lw, _lh), Image.LANCZOS)
                self._logo_img = ctk.CTkImage(
                    light_image=_pil_r, dark_image=_pil_r, size=(_lw, _lh))
                _ico = _pil.resize((64, 64), Image.LANCZOS)
                _ph  = ImageTk.PhotoImage(_ico)
                self._iconphoto_ref = _ph
                self.iconphoto(True, _ph)
            except Exception:
                pass
        else:
            _icon_path = os.path.join(_BASE_DIR, "img", "icon.ico")
            if getattr(sys, "frozen", False):
                _icon_path = os.path.join(sys._MEIPASS, "img", "icon.ico")
            if os.path.exists(_icon_path):
                self.iconbitmap(_icon_path)

        self._build_ui()

        # Синхронизируем Canvas-виджеты с текущей темой
        self._download_btn.set_bg(_res_bg())
        self._progressbar.set_bg(_res_bg())

        self._auto_paste_url()
        self._poll_queue()

        # Тёмный titlebar Windows (только на Windows)
        if sys.platform == "win32":
            self.update()
            _apply_dark_titlebar(self.winfo_id())

    # ─────────────────────────────────────────────────────────────────────────
    #  BUILD UI
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── ХЕДЕР ─────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=68)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(1, weight=1)

        logo_row = ctk.CTkFrame(hdr, fg_color="transparent")
        logo_row.grid(row=0, column=0, padx=(20, 0), pady=8, sticky="w")

        if self._logo_img:
            ctk.CTkLabel(logo_row, image=self._logo_img, text="").pack(
                side="left", padx=(0, 12))

        title_col = ctk.CTkFrame(logo_row, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(
            title_col, text="БАТЯ DOWNLOADER",
            font=ctk.CTkFont("Segoe UI", 18, "bold"),
            text_color=TEXT
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col, text="От сына — бате  ❤  ·  v4.0",
            font=ctk.CTkFont("Segoe UI", 10, slant="italic"),
            text_color=ACCENT
        ).pack(anchor="w")

        # Переключатель темы
        _saved  = self._config.get("theme", "Dark")
        _seg_val = {"Light": "☀", "Dark": "🌙", "System": "Авто"}.get(_saved, "🌙")
        self._theme_seg = ctk.CTkSegmentedButton(
            hdr, values=["☀", "Авто", "🌙"],
            command=self._on_theme_change,
            width=110, height=30,
            font=ctk.CTkFont("Segoe UI", 13),
            fg_color=CARD2,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_H,
            unselected_color=CARD2,
            unselected_hover_color=BORDER,
            text_color=TEXT,
        )
        self._theme_seg.set(_seg_val)
        self._theme_seg.grid(row=0, column=2, padx=(0, 20), pady=8)

        # ── ОСНОВНАЯ ОБЛАСТЬ ──────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color=BG)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, minsize=320)
        body.grid_rowconfigure(0, weight=1)

        left  = self._build_left(body)
        right = self._build_right(body)

        left.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=16)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=16)

        # ── ФУТЕР ─────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="© Borodachamba Studio by Nick Antonov. All rights reserved.",
            font=ctk.CTkFont("Segoe UI", 9),
            text_color=SUBTEXT,
            fg_color=CARD,
        ).grid(row=2, column=0, sticky="ew", ipady=5)

    # ── ЛЕВАЯ КОЛОНКА ────────────────────────────────────────────────────────
    def _build_left(self, parent) -> ctk.CTkFrame:
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid_columnconfigure(0, weight=1)

        # URL
        url_card = ctk.CTkFrame(f, fg_color=CARD, corner_radius=16,
                                border_width=1, border_color=BORDER)
        url_card.grid(row=0, column=0, sticky="ew")
        url_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            url_card, text="ССЫЛКА НА ВИДЕО",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=SUBTEXT,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 4))

        self._url_var = ctk.StringVar()
        self._url_var.trace_add("write", self._on_url_change)

        self._url_entry = ctk.CTkEntry(
            url_card, textvariable=self._url_var,
            placeholder_text="https://youtube.com/watch?v=...",
            font=ctk.CTkFont("Segoe UI", 12),
            fg_color=CARD2, border_color=BORDER,
            text_color=TEXT,
            placeholder_text_color=SUBTEXT,
            corner_radius=10, height=40, border_width=1,
        )
        self._url_entry.grid(row=1, column=0, sticky="ew",
                             padx=(14, 6), pady=(0, 14))
        self._url_entry.bind("<Button-3>", self._show_url_context_menu)

        ctk.CTkButton(
            url_card, text="📋", width=40, height=40,
            corner_radius=10, font=ctk.CTkFont("Segoe UI", 14),
            fg_color=CARD2, hover_color=BORDER,
            text_color=TEXT, border_width=1, border_color=BORDER,
            command=self._paste_url,
        ).grid(row=1, column=1, padx=(0, 6), pady=(0, 14))

        ctk.CTkButton(
            url_card, text="✕", width=40, height=40,
            corner_radius=10, font=ctk.CTkFont("Segoe UI", 13),
            fg_color=CARD2, hover_color=BORDER,
            text_color=SUBTEXT, border_width=1, border_color=BORDER,
            command=lambda: self._url_var.set(""),
        ).grid(row=1, column=2, padx=(0, 14), pady=(0, 14))

        # Качество
        q_card = ctk.CTkFrame(f, fg_color=CARD, corner_radius=16,
                              border_width=1, border_color=BORDER)
        q_card.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        q_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            q_card, text="КАЧЕСТВО",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=SUBTEXT,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        self._quality_seg = ctk.CTkSegmentedButton(
            q_card, values=QUALITY_OPTIONS,
            variable=self._quality_var,
            command=self._on_quality_change,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            height=36, corner_radius=10,
            fg_color=CARD2,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_H,
            unselected_color=CARD2,
            unselected_hover_color=BORDER,
            text_color=TEXT,
        )
        self._quality_seg.grid(row=1, column=0, sticky="ew",
                               padx=14, pady=(0, 14))

        # Прогресс
        prog_card = ctk.CTkFrame(f, fg_color=CARD, corner_radius=16,
                                 border_width=1, border_color=BORDER)
        prog_card.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        prog_card.grid_columnconfigure(0, weight=1)

        prog_row = ctk.CTkFrame(prog_card, fg_color="transparent")
        prog_row.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        prog_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            prog_row, text="ПРОГРЕСС",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=SUBTEXT,
        ).grid(row=0, column=0, sticky="w")

        self._percent_label = ctk.CTkLabel(
            prog_row, text="—",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=ACCENT,
        )
        self._percent_label.grid(row=0, column=1, sticky="e")

        self._progressbar = GradientProgressBar(prog_card, height=12)
        self._progressbar.set(0)
        self._progressbar.grid(row=1, column=0, sticky="ew",
                               padx=14, pady=(0, 14))

        # Кнопки: скачать + отмена
        btn_row = ctk.CTkFrame(f, fg_color="transparent")
        btn_row.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        btn_row.grid_columnconfigure(0, weight=1)

        self._download_btn = GradientButton(
            btn_row, text="⬇   СКАЧАТЬ ВИДЕО",
            command=self._start_download, height=54,
        )
        self._download_btn.grid(row=0, column=0, sticky="ew")

        self._cancel_btn = ctk.CTkButton(
            btn_row, text="✕ Отмена",
            font=ctk.CTkFont("Segoe UI", 12),
            height=36, corner_radius=12,
            fg_color=CARD2, hover_color=("#FFD5D5", "#3D1A1A"),
            text_color=ERROR, border_width=1, border_color=("#FFB3B3", "#4D2020"),
            command=self._cancel_download,
        )
        self._cancel_btn.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self._cancel_btn.grid_remove()

        return f

    # ── ПРАВАЯ КОЛОНКА ───────────────────────────────────────────────────────
    def _build_right(self, parent) -> ctk.CTkFrame:
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(0, weight=1)

        # Превью карточка
        self._preview_card = ctk.CTkFrame(
            f, fg_color=CARD, corner_radius=16,
            border_width=1, border_color=BORDER,
        )
        self._preview_card.grid(row=0, column=0, sticky="nsew")
        self._preview_card.grid_columnconfigure(0, weight=1)
        self._preview_card.grid_rowconfigure(0, weight=1)

        # Placeholder
        self._placeholder_frame = ctk.CTkFrame(
            self._preview_card, fg_color="transparent")
        self._placeholder_frame.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            self._placeholder_frame,
            text="🎬", font=ctk.CTkFont(size=42),
        ).pack(expand=True, pady=(20, 4))
        ctk.CTkLabel(
            self._placeholder_frame,
            text="Вставьте ссылку на YouTube",
            font=ctk.CTkFont("Segoe UI", 12),
            text_color=SUBTEXT,
        ).pack(pady=(0, 20))

        # Спиннер
        self._spinner_frame = ctk.CTkFrame(
            self._preview_card, fg_color="transparent")
        ctk.CTkLabel(
            self._spinner_frame,
            text="Загружаем информацию...",
            font=ctk.CTkFont("Segoe UI", 11),
            text_color=SUBTEXT,
        ).pack(expand=True, pady=(20, 8))
        self._spinner_bar = ctk.CTkProgressBar(
            self._spinner_frame, mode="indeterminate",
            corner_radius=4, height=4,
            fg_color=CARD2, progress_color=ACCENT2,
        )
        self._spinner_bar.pack(fill="x", padx=20, pady=(0, 20))

        # Инфо о видео
        self._info_frame = ctk.CTkFrame(
            self._preview_card, fg_color="transparent")
        self._info_frame.grid_columnconfigure(0, weight=1)

        self._thumb_label = ctk.CTkLabel(
            self._info_frame, text="", width=280, height=157,
            corner_radius=12, fg_color=CARD2,
        )
        self._thumb_label.grid(row=0, column=0, padx=14, pady=(14, 8), sticky="ew")

        self._video_title_lbl = ctk.CTkLabel(
            self._info_frame, text="",
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            text_color=TEXT, wraplength=280,
            anchor="w", justify="left",
        )
        self._video_title_lbl.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 2))

        self._video_meta_lbl = ctk.CTkLabel(
            self._info_frame, text="",
            font=ctk.CTkFont("Segoe UI", 10),
            text_color=SUBTEXT, anchor="w",
        )
        self._video_meta_lbl.grid(row=2, column=0, sticky="ew",
                                  padx=14, pady=(0, 14))

        # Папка сохранения
        folder_card = ctk.CTkFrame(
            f, fg_color=CARD, corner_radius=16,
            border_width=1, border_color=BORDER,
        )
        folder_card.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        folder_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            folder_card, text="ПАПКА СОХРАНЕНИЯ",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=SUBTEXT,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(10, 4))

        default_folder = self._config.get("last_folder", os.path.expanduser("~/Videos"))
        self._folder_var = ctk.StringVar(value=default_folder)

        ctk.CTkEntry(
            folder_card, textvariable=self._folder_var,
            font=ctk.CTkFont("Segoe UI", 10),
            state="readonly",
            fg_color=CARD2, border_color=BORDER,
            text_color=TEXT,
            corner_radius=10, height=34, border_width=1,
        ).grid(row=1, column=0, sticky="ew", padx=(14, 6), pady=(0, 12))

        ctk.CTkButton(
            folder_card, text="📁", width=34, height=34,
            corner_radius=10, font=ctk.CTkFont("Segoe UI", 14),
            fg_color=CARD2, hover_color=BORDER,
            text_color=TEXT, border_width=1, border_color=BORDER,
            command=self._choose_folder,
        ).grid(row=1, column=1, padx=(0, 14), pady=(0, 12))

        # Светодиоды + статус
        status_card = ctk.CTkFrame(
            f, fg_color=CARD, corner_radius=16,
            border_width=1, border_color=BORDER,
        )
        status_card.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        status_card.grid_columnconfigure(0, weight=1)

        led_row = ctk.CTkFrame(status_card, fg_color="transparent")
        led_row.grid(row=0, column=0, pady=(12, 6))

        def _make_led(parent, label: str):
            frm = ctk.CTkFrame(parent, fg_color="transparent")
            frm.pack(side="left", padx=14)
            dot = ctk.CTkFrame(frm, width=16, height=16,
                               corner_radius=8, fg_color=BORDER)
            dot.pack()
            dot.pack_propagate(False)
            ctk.CTkLabel(frm, text=label,
                         font=ctk.CTkFont("Segoe UI", 9),
                         text_color=SUBTEXT).pack(pady=(4, 0))
            return dot

        self._led_yellow = _make_led(led_row, "Жду")
        self._led_red    = _make_led(led_row, "Качаю")
        self._led_green  = _make_led(led_row, "Готово")

        # Статус
        self._status_var = ctk.StringVar(value="Готов к работе")
        self._status_label = ctk.CTkLabel(
            status_card, textvariable=self._status_var,
            font=ctk.CTkFont("Segoe UI", 11),
            text_color=SUBTEXT,
        )
        self._status_label.grid(row=1, column=0, pady=(0, 12))

        self._show_placeholder()
        return f

    # ─────────────────────────────────────────────────────────────────────────
    #  ТЕМА
    # ─────────────────────────────────────────────────────────────────────────

    def _on_theme_change(self, value):
        theme_map = {"☀": "Light", "Авто": "System", "🌙": "Dark"}
        mode = theme_map.get(value, "Dark")
        ctk.set_appearance_mode(mode)
        self._config["theme"] = mode
        save_config(self._config)
        # Синхронизируем Canvas-виджеты (CTk не управляет ими автоматически)
        new_bg = _res_bg()
        self._download_btn.set_bg(new_bg)
        self._progressbar.set_bg(new_bg)

    # ─────────────────────────────────────────────────────────────────────────
    #  КАЧЕСТВО
    # ─────────────────────────────────────────────────────────────────────────

    def _on_quality_change(self, value):
        idx = QUALITY_OPTIONS.index(value)
        self._config["quality"] = QUALITY_KEYS[idx]
        save_config(self._config)

    # ─────────────────────────────────────────────────────────────────────────
    #  VIDEO PREVIEW
    # ─────────────────────────────────────────────────────────────────────────

    def _show_placeholder(self):
        self._info_frame.grid_remove()
        self._spinner_frame.grid_remove()
        self._placeholder_frame.grid(row=0, column=0, sticky="nsew")

    def _show_spinner(self):
        self._placeholder_frame.grid_remove()
        self._info_frame.grid_remove()
        self._spinner_frame.grid(row=0, column=0, sticky="nsew")
        self._spinner_bar.start()

    def _show_info(self, info: dict, thumb_ctk):
        self._spinner_bar.stop()
        self._spinner_frame.grid_remove()
        self._placeholder_frame.grid_remove()
        self._info_frame.grid(row=0, column=0, sticky="nsew")

        if thumb_ctk:
            self._thumb_label.configure(image=thumb_ctk, text="")
            self._thumb_ctk_img = thumb_ctk
        else:
            self._thumb_label.configure(image=None, text="🎬",
                                        font=ctk.CTkFont(size=40))

        title = info.get("title", "Неизвестное видео")
        secs  = info.get("duration", 0) or 0
        dur   = f"⏱ {secs // 60}:{secs % 60:02d}  ·  YouTube" if secs else "YouTube"
        self._video_title_lbl.configure(text=title)
        self._video_meta_lbl.configure(text=dur)

    def _on_url_change(self, *_):
        if self._info_timer:
            self.after_cancel(self._info_timer)
        url = self._url_var.get().strip()
        if is_valid_youtube_url(url):
            self._info_timer = self.after(700, lambda: self._begin_fetch(url))
        else:
            self._show_placeholder()
            self._set_leds("idle")

    def _begin_fetch(self, url: str):
        self._info_timer = None
        self._set_leds("working")
        self._show_spinner()
        threading.Thread(target=self._fetch_thread, args=(url,), daemon=True).start()

    def _fetch_thread(self, url: str):
        try:
            info = get_video_info(url)
            thumb_ctk = None
            video_id  = self._extract_video_id(url)
            if video_id:
                for q in ("maxresdefault", "hqdefault", "mqdefault"):
                    thumb_url = f"https://img.youtube.com/vi/{video_id}/{q}.jpg"
                    try:
                        req = urllib.request.Request(
                            thumb_url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=6) as resp:
                            raw = resp.read()
                        if len(raw) > 1000:
                            pil = Image.open(io.BytesIO(raw)).convert("RGB")
                            w, h = pil.size
                            th = int(w * 9 / 16)
                            if th <= h:
                                top = (h - th) // 2
                                pil = pil.crop((0, top, w, top + th))
                            pil = pil.resize((280, 157), Image.LANCZOS)
                            thumb_ctk = ctk.CTkImage(
                                light_image=pil, dark_image=pil, size=(280, 157))
                            break
                    except Exception:
                        continue
            self._queue.put(("info", (info, thumb_ctk)))
        except Exception:
            self._queue.put(("info_error", None))

    @staticmethod
    def _extract_video_id(url: str) -> str:
        for pattern in (
            r'youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})',
            r'youtu\.be/([a-zA-Z0-9_-]{11})',
            r'youtube\.com/shorts/([a-zA-Z0-9_-]{11})',
        ):
            m = re.search(pattern, url)
            if m:
                return m.group(1)
        return ""

    # ─────────────────────────────────────────────────────────────────────────
    #  ПАПКА
    # ─────────────────────────────────────────────────────────────────────────

    def _choose_folder(self):
        folder = filedialog.askdirectory(
            title="Выберите папку для сохранения",
            initialdir=self._folder_var.get(),
        )
        if folder:
            self._folder_var.set(folder)
            self._config["last_folder"] = folder
            save_config(self._config)

    # ─────────────────────────────────────────────────────────────────────────
    #  ВСТАВКА URL
    # ─────────────────────────────────────────────────────────────────────────

    def _paste_url(self):
        try:
            clip = self.clipboard_get().strip()
            if clip:
                self._url_var.set(clip)
                self._url_entry.focus_set()
        except Exception:
            pass

    def _show_url_context_menu(self, event):
        import tkinter as tk
        card2 = _res_card2()
        text  = _res_text()
        menu  = tk.Menu(self, tearoff=0,
                        bg=card2, fg=text,
                        activebackground=ACCENT, activeforeground="#F1F5F9",
                        bd=0, relief="flat")
        menu.add_command(label="Вставить", command=self._paste_url)
        menu.add_command(label="Копировать",
                         command=lambda: (self.clipboard_clear(),
                                         self.clipboard_append(self._url_var.get())))
        menu.add_separator()
        menu.add_command(label="Очистить", command=lambda: self._url_var.set(""))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ─────────────────────────────────────────────────────────────────────────
    #  АВТО-ВСТАВКА URL
    # ─────────────────────────────────────────────────────────────────────────

    def _auto_paste_url(self):
        try:
            clip = self.clipboard_get()
            if is_valid_youtube_url(clip):
                self._url_var.set(clip.strip())
        except Exception:
            pass

    # ─────────────────────────────────────────────────────────────────────────
    #  СКАЧИВАНИЕ
    # ─────────────────────────────────────────────────────────────────────────

    def _start_download(self):
        if self._downloading:
            return

        url        = self._url_var.get().strip()
        folder     = self._folder_var.get().strip()
        qual_label = self._quality_var.get()
        quality    = QUALITY_KEYS[QUALITY_OPTIONS.index(qual_label)]

        if not url:
            self._set_status("Вставьте ссылку на видео.", error=True)
            return
        if not is_valid_youtube_url(url):
            self._set_status("Неверная ссылка. Скопируйте адрес YouTube.", error=True)
            return
        if not folder or not os.path.isdir(folder):
            self._set_status("Выберите папку для сохранения.", error=True)
            return

        self._downloading      = True
        self._cancel_requested = False
        self._download_btn.configure(state="disabled", text="⏳  Скачивание...")
        self._cancel_btn.grid()
        self._set_status("Подготовка...")
        self._progressbar.set(0)
        self._percent_label.configure(text="0%")
        self._set_leds("downloading")

        threading.Thread(
            target=download_video,
            args=(url, folder),
            kwargs={
                "quality":           quality,
                "progress_callback": lambda p: self._queue.put(("progress", p)),
                "done_callback":     lambda fp: self._queue.put(("done", fp)),
                "error_callback":    lambda msg: self._queue.put(("error", msg)),
                "cancel_check":      lambda: self._cancel_requested,
            },
            daemon=True,
        ).start()

    def _poll_queue(self):
        try:
            while True:
                event, value = self._queue.get_nowait()
                if event == "progress":
                    self._progressbar.set(value / 100)
                    self._percent_label.configure(text=f"{value:.0f}%")
                elif event == "done":
                    self._progressbar.set(1.0)
                    self._percent_label.configure(text="100%")
                    self._set_status("Готово! Видео сохранено.", ok=True)
                    self._reset_button()
                    self._set_leds("done")
                    open_folder(value)
                elif event == "error":
                    self._set_status(value, error=True)
                    self._reset_button()
                    self._set_leds("idle")
                elif event == "info":
                    info, thumb_ctk = value
                    self._show_info(info, thumb_ctk)
                elif event == "info_error":
                    self._show_placeholder()
                    self._set_leds("idle")
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _set_status(self, text: str, error=False, ok=False):
        self._status_var.set(text)
        if error:
            self._status_label.configure(text_color=ERROR)
        elif ok:
            self._status_label.configure(text_color=SUCCESS)
        else:
            self._status_label.configure(text_color=SUBTEXT)

    def _cancel_download(self):
        if self._downloading:
            self._cancel_requested = True
            self._set_status("Отмена...", error=True)
            self._cancel_btn.configure(state="disabled")

    def _reset_button(self):
        self._downloading      = False
        self._cancel_requested = False
        self._download_btn.configure(state="normal", text="⬇   СКАЧАТЬ ВИДЕО")
        self._cancel_btn.grid_remove()

    # ─────────────────────────────────────────────────────────────────────────
    #  СВЕТОДИОДЫ
    # ─────────────────────────────────────────────────────────────────────────

    def _set_leds(self, state: str):
        if self._pulse_timer:
            self.after_cancel(self._pulse_timer)
            self._pulse_timer = None

        cfg = {
            "idle":        (BORDER, BORDER, BORDER),
            "working":     (WARN,   BORDER, BORDER),
            "downloading": (BORDER, ERROR,  BORDER),
            "done":        (BORDER, BORDER, SUCCESS),
        }
        y, r, g = cfg.get(state, (BORDER, BORDER, BORDER))
        self._led_yellow.configure(fg_color=y)
        self._led_red.configure(fg_color=r)
        self._led_green.configure(fg_color=g)

        if state == "downloading":
            self._start_pulse(self._led_red, ERROR, "#992222")
        elif state == "working":
            self._start_pulse(self._led_yellow, WARN, "#B45309")

    def _start_pulse(self, led, color_a, color_b):
        self._pulse_state = not self._pulse_state
        led.configure(fg_color=color_a if self._pulse_state else color_b)
        self._pulse_timer = self.after(
            500, lambda: self._start_pulse(led, color_a, color_b))

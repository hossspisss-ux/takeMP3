"""takeMP3 — desktop GUI (CustomTkinter, monochrome / minimal)."""
from __future__ import annotations

import queue
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

import core

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ---------------------------------------------------------------------------
# monochrome palette
# ---------------------------------------------------------------------------
BG = "#0A0A0A"
PANEL = "#0D0D0D"
FIELD = "#111111"
LINE = "#2B2B2B"
TEXT = "#F2F2ED"
MUTED = "#7A7A75"
BLACK = "#000000"
HOVER = "#191919"

FONT = "Inter"
FONT_LIGHT = "Inter Light"
FONT_MED = "Inter Medium"
FONT_SEMI = "Inter SemiBold"

QUALITY_LABELS = {
    "320": "320",
    "256": "256",
    "192": "192",
    "128": "128",
    "best": "BEST",
}

# ---------------------------------------------------------------------------
# translations
# ---------------------------------------------------------------------------
STRINGS = {
    "en": {
        "ready": "Paste a link to begin",
        "placeholder": "Paste a link…",
        "download": "DOWNLOAD",
        "settings": "SETTINGS",
        "folder": "DOWNLOAD FOLDER",
        "change": "CHANGE",
        "quality": "MP3 QUALITY",
        "language": "LANGUAGE",
        "separate": "SPLIT INTO YOUTUBE / SOUNDCLOUD FOLDERS",
        "done": "DONE",
        "reading": "Reading link…",
        "working": "[{i}/{n}] {title}",
        "finished": "Done: {ok} of {total}",
        "error": "Error: {msg}",
        "nothing": "Nothing found",
        "no_link": "Paste a YouTube or SoundCloud link.",
        "link_error": "Couldn't read the link",
        "tools_error": "Couldn't download tools",
        "tools_need": "To work, takeMP3 needs to download: {tools}.\n\nAbout 230 MB, once. Download now?",
        "tools_denied": "Tools are not installed, downloading won't work",
        "setup": "SETUP",
        "track_error": "Skipped: {title}",
    },
    "ru": {
        "ready": "Вставь ссылку, чтобы начать",
        "placeholder": "Вставь ссылку…",
        "download": "СКАЧАТЬ",
        "settings": "НАСТРОЙКИ",
        "folder": "ПАПКА ДЛЯ ЗАГРУЗОК",
        "change": "ИЗМЕНИТЬ",
        "quality": "КАЧЕСТВО MP3",
        "language": "ЯЗЫК",
        "separate": "РАСКЛАДЫВАТЬ ПО ПАПКАМ YOUTUBE / SOUNDCLOUD",
        "done": "ГОТОВО",
        "reading": "Читаю ссылку…",
        "working": "[{i}/{n}] {title}",
        "finished": "Готово: {ok} из {total}",
        "error": "Ошибка: {msg}",
        "nothing": "Ничего не найдено",
        "no_link": "Вставь ссылку на YouTube или SoundCloud.",
        "link_error": "Не удалось разобрать ссылку",
        "tools_error": "Не удалось скачать инструменты",
        "tools_need": "Для работы нужно скачать: {tools}.\n\nЭто около 230 МБ, один раз. Скачать сейчас?",
        "tools_denied": "Без инструментов скачивание не работает",
        "setup": "ПОДГОТОВКА",
        "track_error": "Пропущено: {title}",
    },
}


def f(size: int, family: str = FONT) -> ctk.CTkFont:
    return ctk.CTkFont(family=family, size=size)


def register_fonts() -> None:
    """Make the bundled Inter font available to Tk (Windows)."""
    try:
        import ctypes

        for name in ("Inter.ttf",):
            path = core.resource_dir() / "assets" / "fonts" / name
            if path.is_file():
                ctypes.windll.gdi32.AddFontResourceExW(str(path), 0x10, 0)
    except Exception:
        pass


def dark_titlebar(window) -> None:
    """Windows 10/11: dark title bar and rounded window corners."""
    try:
        import ctypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            ) == 0:
                break
        # DWMWA_WINDOW_CORNER_PREFERENCE = DWMWCP_ROUND
        rounded = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 33, ctypes.byref(rounded), ctypes.sizeof(rounded)
        )
    except Exception:
        pass


def flat_button(master, text: str, command, *, primary=False, width=120, height=44,
                size=11, radius=16, border=True, family=FONT_SEMI):
    return ctk.CTkButton(
        master, text=text, command=command, width=width, height=height,
        corner_radius=radius, font=f(size, family),
        fg_color=TEXT if primary else "transparent",
        hover_color=("#DADAD5" if primary else HOVER),
        text_color=BLACK if primary else TEXT,
        border_width=0,
        border_color=LINE,
    )


class ToolsDialog(ctk.CTkToplevel):
    def __init__(self, master, missing: list[str]):
        super().__init__(master, fg_color=BG)
        self.title("takeMP3")
        self.geometry("460x180")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        dark_titlebar(self)

        names = {"yt_dlp": "yt-dlp", "ffmpeg": "FFmpeg", "deno": "Deno"}
        ctk.CTkLabel(self, text=master.tr("setup"), font=f(10, FONT_SEMI),
                     text_color=MUTED).pack(padx=24, pady=(24, 4), anchor="w")
        ctk.CTkLabel(self, text=", ".join(names[m] for m in missing),
                     font=f(15, FONT_MED)).pack(padx=24, anchor="w")

        self.bar = ctk.CTkProgressBar(self, width=412, height=3, corner_radius=2,
                                      fg_color=LINE, progress_color=TEXT)
        self.bar.pack(padx=24, pady=14)
        self.bar.set(0)
        self.detail = ctk.CTkLabel(self, text="", text_color=MUTED, font=f(10))
        self.detail.pack(padx=24, anchor="w")

    def update_progress(self, done: int, total: int, tool: str):
        if total:
            self.bar.set(min(1.0, done / total))
            self.detail.configure(text=f"{tool}   {done / 1048576:.1f} / {total / 1048576:.1f} MB")
        else:
            self.detail.configure(text=f"{tool}   {done / 1048576:.1f} MB")


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master: "App"):
        super().__init__(master, fg_color=BG)
        self.app = master
        self.title("takeMP3")
        self.geometry("580x550")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        dark_titlebar(self)
        self.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(self, text="", font=f(24, FONT_SEMI))
        self.title_label.grid(row=0, column=0, sticky="w", padx=30, pady=(28, 2))
        ctk.CTkFrame(self, height=1, fg_color=LINE).grid(
            row=1, column=0, sticky="ew", padx=30, pady=(12, 20))

        self.folder_label = ctk.CTkLabel(self, text="", font=f(9, FONT_SEMI),
                                         text_color=MUTED)
        self.folder_label.grid(row=2, column=0, sticky="w", padx=30)
        path_row = ctk.CTkFrame(self, fg_color="transparent")
        path_row.grid(row=3, column=0, sticky="ew", padx=30, pady=(7, 0))
        path_row.grid_columnconfigure(0, weight=1)
        self.path_entry = ctk.CTkEntry(
            path_row, height=40, corner_radius=12, border_width=0, border_color=LINE,
            fg_color=FIELD, font=f(11),
        )
        self.path_entry.insert(0, master.settings["base_folder"])
        self.path_entry.grid(row=0, column=0, sticky="ew")
        self.change_btn = flat_button(path_row, "", self._choose, width=112,
                                      height=40, size=9, radius=12)
        self.change_btn.grid(row=0, column=1, padx=(8, 0))

        self.quality_label = ctk.CTkLabel(self, text="", font=f(9, FONT_SEMI),
                                          text_color=MUTED)
        self.quality_label.grid(row=4, column=0, sticky="w", padx=30, pady=(22, 7))
        q_row = ctk.CTkFrame(self, fg_color="transparent")
        q_row.grid(row=5, column=0, sticky="w", padx=30)
        self.quality_buttons: dict[str, ctk.CTkButton] = {}
        current = master.settings.get("quality", "320")
        for value, label in QUALITY_LABELS.items():
            btn = flat_button(q_row, label, lambda v=value: self._quality_changed(v),
                              width=74, height=36, size=10, radius=12)
            btn.pack(side="left", padx=(0, 7))
            self.quality_buttons[value] = btn
        self._style_quality(current)

        self.language_label = ctk.CTkLabel(self, text="", font=f(9, FONT_SEMI),
                                           text_color=MUTED)
        self.language_label.grid(row=6, column=0, sticky="w", padx=30, pady=(22, 7))
        lang_row = ctk.CTkFrame(self, fg_color="transparent")
        lang_row.grid(row=7, column=0, sticky="w", padx=30)
        self.lang_buttons: dict[str, ctk.CTkButton] = {}
        for code, label in (("en", "ENGLISH"), ("ru", "РУССКИЙ")):
            btn = flat_button(lang_row, label, lambda c=code: self._language_changed(c),
                              width=110, height=36, size=9, radius=12)
            btn.pack(side="left", padx=(0, 7))
            self.lang_buttons[code] = btn
        self._style_lang(master.settings.get("language", "en"))

        self.separate = ctk.CTkSwitch(
            self, text="", font=f(9, FONT_SEMI), text_color=MUTED,
            fg_color=LINE, progress_color=TEXT, button_color=TEXT,
            button_hover_color="#DADAD5",
            command=self._separate_changed,
        )
        self.separate.grid(row=8, column=0, sticky="w", padx=30, pady=(24, 0))
        if master.settings.get("separate_folders", True):
            self.separate.select()

        ctk.CTkFrame(self, height=1, fg_color=LINE).grid(
            row=9, column=0, sticky="ew", padx=30, pady=(24, 0))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=10, column=0, sticky="ew", padx=30, pady=16)
        footer.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(footer, text=f"takeMP3 v{core.APP_VERSION} — by virtual hospice", text_color=MUTED,
                     font=f(9)).grid(row=0, column=0, sticky="w")
        self.done_btn = flat_button(footer, "", self._save_close, primary=True,
                                    width=122, height=40, size=9, radius=12)
        self.done_btn.grid(row=0, column=1, sticky="e")

        self.apply_language()

    # ------------------------------------------------------------------ langs
    def apply_language(self):
        tr = self.app.tr
        self.title_label.configure(text=tr("settings"))
        self.folder_label.configure(text=tr("folder"))
        self.change_btn.configure(text=tr("change"))
        self.quality_label.configure(text=tr("quality"))
        self.language_label.configure(text=tr("language"))
        self.separate.configure(text=tr("separate"))
        self.done_btn.configure(text=tr("done"))
        self._style_lang(self.app.settings.get("language", "en"))

    def _style_lang(self, active: str):
        for code, btn in self.lang_buttons.items():
            if code == active:
                btn.configure(fg_color=TEXT, text_color=BLACK, border_width=0,
                              hover_color="#DADAD5")
            else:
                btn.configure(fg_color="transparent", text_color=MUTED, border_width=0,
                              border_color=LINE, hover_color=HOVER)

    def _language_changed(self, code: str):
        self.app.set_language(code)

    # ------------------------------------------------------------------ other
    def _style_quality(self, active: str):
        for value, btn in self.quality_buttons.items():
            if value == active:
                btn.configure(fg_color=TEXT, text_color=BLACK, border_width=0,
                              hover_color="#DADAD5")
            else:
                btn.configure(fg_color="transparent", text_color=MUTED, border_width=0,
                              border_color=LINE, hover_color=HOVER)

    def _quality_changed(self, value: str):
        self.app.settings["quality"] = value
        self._style_quality(value)

    def _choose(self):
        chosen = filedialog.askdirectory(
            initialdir=self.path_entry.get() or self.app.settings["base_folder"])
        if chosen:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, chosen)

    def _separate_changed(self):
        self.app.settings["separate_folders"] = bool(self.separate.get())

    def _save_close(self):
        path = self.path_entry.get().strip()
        if path:
            self.app.settings["base_folder"] = path
            try:
                Path(path).mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
        core.save_settings(self.app.settings)
        self.app._settings_dialog = None
        self.destroy()


class App(ctk.CTk):
    def __init__(self):
        register_fonts()
        super().__init__(fg_color=BG)
        self.settings = core.load_settings()
        self.title(core.APP_TITLE)
        self.minsize(600, 600)
        self._center_window()
        self._set_icon()

        self.events: "queue.Queue[tuple]" = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.busy = False
        self._tools_dialog = None
        self._settings_dialog: SettingsDialog | None = None

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(80, self._poll_events)
        self.after(300, self._startup_tools_check)

    # ------------------------------------------------------------------ i18n
    def tr(self, key: str, **kwargs) -> str:
        lang = self.settings.get("language", "en")
        table = STRINGS.get(lang, STRINGS["en"])
        text = table.get(key) or STRINGS["en"].get(key, key)
        return text.format(**kwargs) if kwargs else text

    def set_language(self, code: str):
        self.settings["language"] = code if code in STRINGS else "en"
        core.save_settings(self.settings)
        self._apply_language()

    def _apply_language(self):
        self.download_btn.configure(text=self.tr("download"))
        self.link_entry.configure(placeholder_text=self.tr("placeholder"))
        if not self.busy:
            self.status.configure(text=self.tr("ready"))
        if self._settings_dialog and self._settings_dialog.winfo_exists():
            self._settings_dialog.apply_language()

    # ------------------------------------------------------------------ ui
    def _center_window(self):
        w, h = 760, 700
        x = (self.winfo_screenwidth() - w) // 2
        y = max(0, (self.winfo_screenheight() - h) // 2 - 20)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _set_icon(self):
        icon = core.resource_dir() / "assets" / "icon.ico"
        if icon.is_file():
            try:
                self.iconbitmap(str(icon))
            except Exception:
                pass
        dark_titlebar(self)

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        center = ctk.CTkFrame(self, fg_color="transparent")
        center.grid(row=1, column=0, sticky="ew", padx=80)
        center.grid_columnconfigure(0, weight=1)

        # ---------------- brand ----------------
        brand = ctk.CTkFrame(center, fg_color="transparent")
        brand.grid(row=0, column=0, pady=(0, 30))
        logo = ctk.CTkFrame(brand, fg_color="transparent")
        logo.pack()
        ctk.CTkLabel(logo, text="take", font=f(46, FONT_LIGHT),
                     text_color=TEXT).pack(side="left")
        ctk.CTkLabel(logo, text="MP3", font=f(46, FONT_SEMI),
                     text_color=TEXT).pack(side="left")
        ctk.CTkLabel(brand, text="by virtual hospice", font=f(10, FONT_MED),
                     text_color=MUTED).pack(pady=(4, 0))

        # ---------------- card ----------------
        card = ctk.CTkFrame(center, corner_radius=28, fg_color=PANEL)
        card.grid(row=1, column=0, sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        source_row = ctk.CTkFrame(card, fg_color="transparent")
        source_row.grid(row=0, column=0, pady=(30, 22))
        self.source_buttons: dict[str, ctk.CTkButton] = {}
        for name in ("SoundCloud", "YouTube"):
            btn = flat_button(source_row, name.upper(),
                              lambda n=name: self._choose_source(n),
                              width=142, height=38, size=9, radius=19)
            btn.pack(side="left", padx=4)
            self.source_buttons[name] = btn
        self._choose_source(self.settings.get("source_mode", "YouTube"), save=False)

        self.link_entry = ctk.CTkEntry(
            card, height=58, corner_radius=18, border_width=0, border_color=LINE,
            fg_color=FIELD, font=f(12, FONT_MED), justify="center",
            placeholder_text=self.tr("placeholder"),
            placeholder_text_color=MUTED,
        )
        self.link_entry.grid(row=1, column=0, sticky="ew", padx=30)
        self.link_entry.bind("<Return>", lambda _e: self._start())
        self.link_entry.bind("<Control-v>", lambda _e: self.after(80, self._autodetect_source))

        self.download_btn = flat_button(card, self.tr("download"), self._start,
                                        primary=True, width=210, height=50,
                                        size=10, radius=16)
        self.download_btn.grid(row=2, column=0, pady=(20, 26))

        self.progress = ctk.CTkProgressBar(
            card, height=3, corner_radius=2, fg_color=LINE, progress_color=TEXT)
        self.progress.grid(row=3, column=0, sticky="ew", padx=30)
        self.progress.set(0)
        self.progress.grid_remove()

        self.status = ctk.CTkLabel(card, text=self.tr("ready"), text_color=MUTED,
                                   font=f(10), anchor="center", justify="center",
                                   wraplength=520)
        self.status.grid(row=4, column=0, sticky="ew", padx=30, pady=(10, 24))

        # ---------------- settings gear ----------------
        self.gear_btn = ctk.CTkButton(
            self, text="⚙", width=40, height=40, corner_radius=20,
            font=f(17), fg_color="transparent", hover_color=HOVER,
            text_color=MUTED, border_width=0,
            command=self._open_settings,
        )
        self.gear_btn.place(relx=1.0, rely=1.0, anchor="se", x=-22, y=-18)

    # ------------------------------------------------------------- helpers
    def _choose_source(self, name: str, save: bool = True):
        self.settings["source_mode"] = name
        for key, btn in self.source_buttons.items():
            if key == name:
                btn.configure(fg_color=TEXT, text_color=BLACK, border_width=0,
                              hover_color="#DADAD5")
            else:
                btn.configure(fg_color="transparent", text_color=MUTED,
                              border_width=0, border_color=LINE, hover_color=HOVER)
        if save:
            core.save_settings(self.settings)

    def _autodetect_source(self):
        text = self.link_entry.get().strip()
        if not text:
            return
        source = core.detect_source(text)
        if source == core.SOURCE_SOUNDCLOUD:
            self._choose_source("SoundCloud")
        elif source == core.SOURCE_YOUTUBE:
            self._choose_source("YouTube")

    def _open_settings(self):
        if self._settings_dialog and self._settings_dialog.winfo_exists():
            self._settings_dialog.focus()
            return
        self._settings_dialog = SettingsDialog(self)

    def _set_status(self, text: str):
        self.status.configure(text=text)

    def _links(self) -> list[str]:
        raw = self.link_entry.get().strip()
        out = []
        for token in raw.replace("\n", " ").replace(",", " ").split():
            if token.startswith("http://") or token.startswith("https://"):
                out.append(token)
        return out

    def _on_close(self):
        self.cancel_event.set()
        self.destroy()

    # ------------------------------------------------------------- tools
    def _startup_tools_check(self):
        missing = core.missing_tools()
        if not missing:
            return
        names = {"yt_dlp": "yt-dlp", "ffmpeg": "FFmpeg", "deno": "Deno"}
        readable = ", ".join(names[m] for m in missing)
        if not messagebox.askyesno(
            "takeMP3", self.tr("tools_need").format(tools=readable), parent=self
        ):
            self._set_status(self.tr("tools_denied"))
            return
        self._install_tools(missing)

    def _install_tools(self, missing: list[str]):
        dialog = ToolsDialog(self, missing)
        self._tools_dialog = dialog

        def work():
            try:
                for key in missing:
                    display = {"yt_dlp": "yt-dlp", "ffmpeg": "FFmpeg", "deno": "Deno"}[key]

                    def cb(done, total, _d=display):
                        self.events.put(("tool_progress", done, total, _d))

                    core.install_tool(key, cb)
                self.events.put(("tools_done",))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("tools_error", str(exc)))
            finally:
                self.events.put(("close_tools", dialog))

        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------- workers
    def _start(self):
        if self.busy:
            return
        links = self._links()
        if not links:
            messagebox.showinfo("takeMP3", self.tr("no_link"), parent=self)
            return
        missing = core.missing_tools()
        if missing:
            self._startup_tools_check()
            return

        self.busy = True
        self.cancel_event.clear()
        self.download_btn.configure(state="disabled")
        self._set_status(self.tr("reading"))
        self.progress.set(0)
        self.progress.grid()

        options = {
            "quality": self.settings.get("quality", "320"),
            "base": Path(self.settings["base_folder"]),
            "separate": self.settings.get("separate_folders", True),
        }
        thread = threading.Thread(target=self._work, args=(links, options), daemon=True)
        self.worker = thread
        thread.start()

    def _work(self, links: list[str], options: dict):
        base = options["base"]
        separate = options["separate"]
        quality = options["quality"]

        try:
            tracks: list[core.Track] = []
            for link in links:
                if self.cancel_event.is_set():
                    break
                self.events.put(("status", self.tr("reading")))
                try:
                    tracks.extend(core.probe(link, allow_playlist=True))
                except core.DownloadError as exc:
                    self.events.put(("link_error", link, str(exc)))

            if not tracks:
                self.events.put(("finished", self.tr("nothing")))
                return

            total = len(tracks)
            ok_count = 0
            for i, track in enumerate(tracks, 1):
                if self.cancel_event.is_set():
                    break
                self.events.put((
                    "status",
                    self.tr("working", i=i, n=total, title=track.title),
                ))
                out_dir = core.guess_output_dir(track, base, separate)

                def progress(percent, text, _i=i):
                    self.events.put(("progress", percent))

                try:
                    core.download(
                        track, out_dir, quality,
                        progress=progress,
                        cancel=self.cancel_event.is_set,
                    )
                    ok_count += 1
                except core.Cancelled:
                    break
                except Exception as exc:  # noqa: BLE001
                    self.events.put(("track_error", track.title, str(exc)))

            self.events.put((
                "finished",
                self.tr("finished", ok=ok_count, total=total),
            ))
        except Exception as exc:  # noqa: BLE001
            self.events.put(("finished", self.tr("error", msg=exc)))

    # ------------------------------------------------------------- events
    def _poll_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                self._handle(event)
        except queue.Empty:
            pass
        self.after(90, self._poll_events)

    def _handle(self, event: tuple):
        kind = event[0]
        if kind == "status":
            self._set_status(event[1])
        elif kind == "progress":
            self.progress.set(max(0.0, min(1.0, event[1] / 100.0)))
        elif kind == "finished":
            self.busy = False
            self.download_btn.configure(state="normal")
            self._set_status(event[1])
            self.progress.grid_remove()
        elif kind == "track_error":
            self._set_status(self.tr("track_error", title=event[1]))
        elif kind == "link_error":
            _, link, msg = event
            self._set_status(self.tr("error", msg=msg))
            messagebox.showerror(self.tr("link_error"), f"{link}\n\n{msg}", parent=self)
        elif kind == "tool_progress":
            _, done, total, tool = event
            dialog = self._tools_dialog
            if dialog and dialog.winfo_exists():
                dialog.update_progress(done, total, tool)
        elif kind == "tools_done":
            self._set_status(self.tr("ready"))
        elif kind == "tools_error":
            self._set_status(self.tr("tools_error"))
            messagebox.showerror(self.tr("tools_error"),
                                 event[1], parent=self)
        elif kind == "close_tools":
            try:
                event[1].destroy()
            except Exception:
                pass

    def run(self):
        self.mainloop()


def main():
    register_fonts()
    app = App()
    app.run()


if __name__ == "__main__":
    main()

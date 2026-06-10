# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

**Run from source (Linux, requires Python 3.10+):**
```bash
pip install -r requirements.txt
python main.py
```

**Build AppImage (run on Linux x64):**
```bash
chmod +x build.sh
./build.sh
# Result: dist/BatyaDownloader_v4.0_x86_64.AppImage
```

`build.sh` автоматически скачивает FFmpeg и appimagetool если их нет.

**Run the AppImage:**
```bash
chmod +x dist/BatyaDownloader_v4.0_x86_64.AppImage
./dist/BatyaDownloader_v4.0_x86_64.AppImage
```

There are no automated tests.

## Architecture

Четыре исходных файла, структура идентична v3 (Windows):

- **`main.py`** — entry point, запускает `BatyaApp().mainloop()`.
- **`downloader.py`** — вся логика yt-dlp. `_ffmpeg_path()` возвращает путь к бандлированному `ffmpeg` (без `.exe`) когда запущено из AppImage (`sys.frozen == True`); при запуске из исходников ищет FFmpeg в PATH.
- **`ui.py`** — `BatyaApp(ctk.CTk)` строит всё окно. Загрузка видео и получение инфо работают в daemon-потоках; результаты передаются через `queue.Queue`, читаются каждые 100 мс через `self.after()`. Настройки (папка, качество, тема) сохраняются в `config.json` рядом с исполняемым файлом. Вызов `_apply_dark_titlebar()` обёрнут в `sys.platform == "win32"` guard.
- **`widgets.py`** — два кастомных `tk.Canvas`: `GradientButton` и `GradientProgressBar`. Требуют явного вызова `set_bg(color)` при смене темы (CTk не управляет Canvas автоматически).

## Build pipeline

`build.sh` → PyInstaller onedir (`dist/BatyaDownloader/`) → AppDir → `appimagetool` → `.AppImage`

Onedir используется намеренно: AppImage уже является "одним файлом"; onedir внутри даёт быстрый старт без распаковки во временную директорию.

## Key differences from v3 (Windows)

| | v3 (Windows) | v4 (Linux) |
|---|---|---|
| FFmpeg | `bin/ffmpeg.exe` | `bin/ffmpeg` (static, скачивается `build.sh`) |
| `_ffmpeg_path()` | `'ffmpeg.exe'` | `'ffmpeg'` (platform branch) |
| Installer | Inno Setup (.exe) | AppImage (.AppImage) |
| Build script | `build.bat` | `build.sh` |
| PyInstaller spec | `batya_downloader.spec` | `batya_downloader_linux.spec` (onedir) |
| DWM titlebar | активен | `sys.platform == "win32"` guard, no-op |

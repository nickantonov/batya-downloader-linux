<p align="center">
  <img src="docs/batya.png" width="180" alt="Батя"/>
</p>

<h1 align="center">Батя Downloader</h1>

<p align="center">
  <b>Скачивай YouTube-видео одним кликом. От сына — бате ❤</b><br/>
  Linux x64 · AppImage · No root required
</p>

<p align="center">
  <a href="https://github.com/nickantonov/batya-downloader-linux/releases"><img alt="Release" src="https://img.shields.io/github/v/release/nickantonov/batya-downloader-linux?style=flat-square&color=0891B2"/></a>
  <img alt="Platform" src="https://img.shields.io/badge/platform-Linux%20x64-3B82F6?style=flat-square"/>
  <img alt="License" src="https://img.shields.io/badge/license-GPL%20v3-22C55E?style=flat-square"/>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-F59E0B?style=flat-square"/>
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="Скриншот" width="700"/>
</p>

---

## Возможности

- Скачивание видео с **YouTube** — вставил ссылку, выбрал качество, нажал кнопку
- Качество на выбор: **4K · 1080p · 720p · 480p · MP3**
- Превью — **название и обложка** подгружаются автоматически
- Кнопка 📋 и правый клик — быстрая вставка URL из буфера
- Индикаторы состояния: 🟡 Жду · 🔴 Качаю · 🟢 Готово
- Автооткрытие папки после загрузки
- Отмена скачивания в любой момент
- Светлая / тёмная / авто тема

---

## Установка

### AppImage (рекомендуется)

Скачай последний релиз со страницы [Releases](https://github.com/nickantonov/batya-downloader-linux/releases):

```bash
chmod +x BatyaDownloader_v4.0_x86_64.AppImage
./BatyaDownloader_v4.0_x86_64.AppImage
```

> **Требование:** FUSE 2 (`libfuse.so.2`)
>
> **Ubuntu / Debian:**
> ```bash
> sudo apt install libfuse2
> ```
> **Fedora:**
> ```bash
> sudo dnf install fuse
> ```
> **Arch:**
> ```bash
> sudo pacman -S fuse2
> ```
>
> Если FUSE нет — запустить с флагом:
> ```bash
> ./BatyaDownloader_v4.0_x86_64.AppImage --appimage-extract-and-run
> ```

---

### Из исходников

**Требования:** Python 3.10+, python3-tk

```bash
# Ubuntu / Debian
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch
sudo pacman -S tk
```

```bash
git clone https://github.com/nickantonov/batya-downloader-linux.git
cd batya-downloader-linux
pip install -r requirements.txt
python main.py
```

> При запуске из исходников FFmpeg должен быть установлен в системе
> (`sudo apt install ffmpeg` / `sudo dnf install ffmpeg`).

---

## Сборка AppImage

```bash
git clone https://github.com/nickantonov/batya-downloader-linux.git
cd batya-downloader-linux
chmod +x build.sh
./build.sh
```

Скрипт автоматически:
1. Установит зависимости Python
2. Скачает статический FFmpeg (~80 МБ)
3. Соберёт приложение через PyInstaller
4. Упакует в `dist/BatyaDownloader_v4.0_x86_64.AppImage`

**Рекомендуется собирать на Ubuntu 20.04+** для максимальной совместимости glibc.

---

## Зависимости

| Пакет | Назначение |
|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Скачивание с YouTube |
| [customtkinter](https://github.com/TomSchimansky/CustomTkinter) | Современный UI на Tkinter |
| [Pillow](https://python-pillow.org/) | Превью обложек |
| [FFmpeg](https://ffmpeg.org/) | Конвертация аудио/видео (встроен в AppImage) |

---

## Структура проекта

```
├── main.py                       # Точка входа
├── ui.py                         # Интерфейс (BatyaApp)
├── downloader.py                 # Логика загрузки (yt-dlp)
├── widgets.py                    # Кастомные виджеты (Canvas)
├── batya_downloader_linux.spec   # PyInstaller конфиг
├── build.sh                      # Скрипт сборки AppImage
├── AppDir_template/
│   ├── AppRun                    # AppImage entry point
│   └── batya-downloader.desktop
└── requirements.txt
```

---

## Лицензия

GPL v3 © 2026 [Nick Antonov](https://github.com/nickantonov)

Основан на [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) и [customtkinter](https://github.com/TomSchimansky/CustomTkinter) (MIT).

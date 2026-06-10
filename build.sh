#!/bin/bash
# Батя Downloader v4.0 — Linux x64 build script
# Результат: dist/BatyaDownloader_v4.0_x86_64.AppImage
# Copyright © Borodachamba Studio by Nick Antonov. All rights reserved.

set -e

echo "============================================"
echo "  БАТЯ DOWNLOADER v4.0 — LINUX BUILD"
echo "  Borodachamba Studio by Nick Antonov"
echo "============================================"
echo

# ── [1/5] Зависимости Python ──────────────────────────────────────────────────
echo "[1/5] Устанавливаем зависимости Python..."

# tkinter — системный пакет, нужен ДО установки Pillow
_NEED_PILLOW_REINSTALL=0
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo "  tkinter не найден. Устанавливаем..."
    if command -v apt-get &>/dev/null; then
        sudo apt-get install -y python3-tk
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3-tkinter
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm tk
    else
        echo "  ОШИБКА: установи python3-tk вручную и запусти снова."
        exit 1
    fi
    _NEED_PILLOW_REINSTALL=1
fi

pip install -r requirements.txt -q
pip install pyinstaller -q

# PIL._imagingtk (.so) компилируется только если tkinter уже установлен.
# Если Pillow был установлен раньше tkinter — пересобираем.
if [ "${_NEED_PILLOW_REINSTALL}" = "1" ] || ! python3 -c "from PIL import ImageTk" 2>/dev/null; then
    echo "  Переустанавливаем Pillow (нужен _imagingtk для tkinter)..."
    pip install --force-reinstall Pillow -q
fi

# Финальная проверка
if ! python3 -c "from PIL import ImageTk" 2>/dev/null; then
    echo "  ОШИБКА: PIL.ImageTk недоступен даже после переустановки."
    echo "  Убедись что python3-tk установлен: sudo apt install python3-tk"
    exit 1
fi

# ── [2/5] FFmpeg статический бинарник ────────────────────────────────────────
echo
echo "[2/5] Проверяем FFmpeg..."
if [ ! -f "bin/ffmpeg" ] || [ ! -f "bin/ffprobe" ]; then
    echo "  Скачиваем статический FFmpeg для Linux x64..."
    mkdir -p bin
    FFMPEG_URL="https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz"
    TMPDIR_FF=$(mktemp -d)
    wget -q --show-progress -O "${TMPDIR_FF}/ffmpeg.tar.xz" "${FFMPEG_URL}"
    echo "  Распаковываем..."
    tar -xJf "${TMPDIR_FF}/ffmpeg.tar.xz" -C "${TMPDIR_FF}/" --strip-components=1
    cp "${TMPDIR_FF}/bin/ffmpeg"  bin/ffmpeg
    cp "${TMPDIR_FF}/bin/ffprobe" bin/ffprobe
    chmod +x bin/ffmpeg bin/ffprobe
    rm -rf "${TMPDIR_FF}"
    echo "  FFmpeg готов: $(bin/ffmpeg -version 2>&1 | head -1)"
else
    echo "  FFmpeg уже есть, пропускаем."
fi

# ── [3/5] PyInstaller сборка ──────────────────────────────────────────────────
echo
echo "[3/5] Собираем приложение (PyInstaller onedir)..."
pyinstaller batya_downloader_linux.spec --clean --noconfirm
echo "  Готово: dist/BatyaDownloader/"

# ── [4/5] Сборка AppDir ───────────────────────────────────────────────────────
echo
echo "[4/5] Собираем AppDir..."
rm -rf AppDir
mkdir -p AppDir/usr/bin

# Копируем PyInstaller-директорию
cp -r dist/BatyaDownloader AppDir/usr/bin/BatyaDownloader

# Иконка (AppImage требует PNG в корне AppDir)
cp img/yarlik_progi.png AppDir/batya-downloader.png

# AppRun и .desktop из шаблона
cp AppDir_template/AppRun AppDir/AppRun
chmod +x AppDir/AppRun
cp AppDir_template/batya-downloader.desktop AppDir/batya-downloader.desktop

echo "  AppDir собран."

# ── [5/5] Упаковка AppImage (без FUSE: mksquashfs + runtime) ─────────────────
echo
echo "[5/5] Упаковываем AppImage..."

# mksquashfs входит в squashfs-tools — ставим если нет
if ! command -v mksquashfs &>/dev/null; then
    echo "  Устанавливаем squashfs-tools..."
    if command -v apt-get &>/dev/null; then
        sudo apt-get install -y squashfs-tools
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y squashfs-tools
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm squashfs-tools
    else
        echo "  ОШИБКА: установи squashfs-tools вручную."; exit 1
    fi
fi

# AppImage runtime (~170 KB ELF, не AppImage — FUSE не нужен)
RUNTIME="dist/runtime-x86_64"
if [ ! -f "${RUNTIME}" ]; then
    echo "  Скачиваем AppImage runtime..."
    wget -q --show-progress -O "${RUNTIME}" \
        "https://github.com/AppImage/AppImageKit/releases/download/continuous/runtime-x86_64"
fi

mkdir -p dist
SQFS="dist/AppDir.sqfs"
echo "  Создаём squashfs..."
mksquashfs AppDir "${SQFS}" -root-owned -noappend -comp gzip -quiet

echo "  Собираем AppImage..."
cat "${RUNTIME}" "${SQFS}" > dist/BatyaDownloader_v4.0_x86_64.AppImage
chmod +x dist/BatyaDownloader_v4.0_x86_64.AppImage
rm -f "${SQFS}"

echo
echo "============================================"
echo "  ГОТОВО!"
echo "  dist/BatyaDownloader_v4.0_x86_64.AppImage"
SIZE=$(du -sh dist/BatyaDownloader_v4.0_x86_64.AppImage | cut -f1)
echo "  Размер: ${SIZE}"
echo "============================================"
echo
echo "Запуск:"
echo "  chmod +x dist/BatyaDownloader_v4.0_x86_64.AppImage"
echo "  ./dist/BatyaDownloader_v4.0_x86_64.AppImage"

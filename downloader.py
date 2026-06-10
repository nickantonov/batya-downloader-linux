# Батя Downloader — downloader.py
# Copyright © Borodachamba Studio by Nick Antonov. All rights reserved.

import yt_dlp
import os
import sys


def _ffmpeg_path():
    """Возвращает путь к ffmpeg при запуске из EXE/AppImage, иначе None (ищет в PATH)."""
    if getattr(sys, 'frozen', False):
        name = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
        return os.path.join(sys._MEIPASS, name)
    return None

QUALITY_FORMATS = {
    "4k":    "bestvideo[height<=2160][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=2160]+bestaudio/best",
    "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=1080]+bestaudio/best",
    "720p":  "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720]+bestaudio/best",
    "480p":  "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=480]+bestaudio/best",
    "mp3":   "bestaudio/best",
}


def is_valid_youtube_url(url: str) -> bool:
    url = url.strip()
    return "youtube.com/watch" in url or "youtu.be/" in url or "youtube.com/shorts" in url


def get_video_info(url: str) -> dict:
    """Возвращает title, thumbnail, duration без скачивания."""
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    ffmpeg = _ffmpeg_path()
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            "title":     info.get("title", ""),
            "thumbnail": info.get("thumbnail", ""),
            "duration":  info.get("duration", 0),
        }


def download_video(url: str, output_dir: str, quality: str = "1080p",
                   progress_callback=None, done_callback=None,
                   error_callback=None, cancel_check=None):
    """
    Скачивает видео с YouTube.
    progress_callback(percent: float) — вызывается при обновлении прогресса
    done_callback(filepath: str)      — вызывается по завершении
    error_callback(message: str)      — вызывается при ошибке
    """

    def yt_hook(d):
        if cancel_check and cancel_check():
            raise yt_dlp.utils.DownloadError("Отменено пользователем")
        if d["status"] == "downloading" and progress_callback:
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                percent = downloaded / total * 100
                progress_callback(percent)

    _done_fired = [False]

    def postprocessor_hook(d):
        if d["status"] == "finished" and done_callback and not _done_fired[0]:
            _done_fired[0] = True
            filepath = d.get("info_dict", {}).get("filepath") or output_dir
            done_callback(filepath)

    fmt = QUALITY_FORMATS.get(quality, QUALITY_FORMATS["1080p"])

    ydl_opts = {
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "format": fmt,
        "merge_output_format": "mp4",
        "progress_hooks": [yt_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "quiet": True,
        "no_warnings": True,
    }

    if quality == "mp3":
        ydl_opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
        del ydl_opts["merge_output_format"]

    ffmpeg = _ffmpeg_path()
    if ffmpeg:
        ydl_opts["ffmpeg_location"] = ffmpeg

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except yt_dlp.utils.DownloadError as e:
        msg = str(e)
        if "отменено пользователем" in msg.lower():
            human_msg = "Скачивание отменено."
        elif "network" in msg.lower() or "connection" in msg.lower() or "unable to connect" in msg.lower():
            human_msg = "Нет подключения к интернету. Проверьте сеть."
        elif "not a valid url" in msg.lower() or "unsupported url" in msg.lower():
            human_msg = "Неверная ссылка. Скопируйте адрес со страницы YouTube."
        elif "no space" in msg.lower():
            human_msg = "Недостаточно места на диске."
        elif "ffmpeg" in msg.lower() or "postprocessor" in msg.lower():
            human_msg = "FFmpeg не найден. Переустановите программу."
        else:
            human_msg = "Ошибка при скачивании. Проверьте ссылку и попробуйте снова."
        if error_callback:
            error_callback(human_msg)
    except Exception:
        if error_callback:
            error_callback("Что-то пошло не так. Попробуйте ещё раз.")

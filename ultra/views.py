import os
import threading
from django.shortcuts import render
from django.http import JsonResponse
from yt_dlp import YoutubeDL
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

OPTS = {
    "format": "bestvideo+bestaudio/best",
    "merge_output_format": "mp4",
    "outtmpl": "downloads/%(playlist_title,NA)s/%(title)s.%(ext)s",
    "continuedl": True,
    "retries": 10,
    "fragment_retries": 10,
    "ignoreerrors": True,
    "concurrent_fragment_downloads": 3,
    "writesubtitles": True,
    "writeautomaticsub": True,
    "subtitleslangs": ["es","en"],
    "download_archive": "descargados.txt",
    "max_filesize": None,
}


download_status_lock = threading.Lock()
download_status = {
    "url": "",
    "status": "idle",  # idle, downloading, complete, error
    "progress": 0.0,
    "log": "",
}

def update_progress(data):
    global download_status
    with download_status_lock:
        if data["status"] == "downloading":
            total_bytes = data.get("total_bytes") or data.get("total_bytes_estimate")
            downloaded_bytes = data.get("downloaded_bytes", 0)
            if total_bytes and total_bytes > 0:
                percent = downloaded_bytes / total_bytes * 100
                download_status["progress"] = round(percent, 2)
            else:
                download_status["progress"] = 0.0

            speed = data.get("speed", 0) or 0
            eta = data.get("eta", 0) or 0

            download_status["log"] = f"{download_status['progress']:.2f}% - {speed / 1024 / 1024:.2f} MiB/s - ETA {eta}s"

        elif data["status"] == "finished":
            download_status["log"] = "Archivo descargado y procesado."

def bajar(urls):
    def progress_hook(d):
        update_progress(d)
    with YoutubeDL(OPTS) as ydl:
        ydl.add_progress_hook(progress_hook)
        ydl.download(urls)

def download_thread(url):
    global download_status
    with download_status_lock:
        download_status["url"] = url
        download_status["status"] = "downloading"
        download_status["progress"] = 0.0
        download_status["log"] = ""
    try:
        bajar([url])
        with download_status_lock:
            download_status["status"] = "complete"
            download_status["progress"] = 100.0
            download_status["log"] += "\n ---> Descarga completada <---"
    except Exception as e:
        with download_status_lock:
            download_status["status"] = "error"
            download_status["log"] += f"\n xx Error en la descarga: {e} xx"

def index(request):
    return render(request, "ultra/index.html")

@csrf_exempt
@require_http_methods(["POST"])
def start_download(request):
    url = request.POST.get("url")
    if not url:
        return JsonResponse({"error": "URL no válida"}, status=400)
    with download_status_lock:
        if download_status["status"] == "downloading":
            return JsonResponse({"error": "Ya hay una descarga en progreso"}, status=409)
    threading.Thread(target=download_thread, args=(url,), daemon=True).start()
    return JsonResponse({"status": "started"})

def status(request):
    with download_status_lock:
        return JsonResponse(download_status.copy())

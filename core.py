"""MP3 Grabber — core download logic (yt-dlp + ffmpeg)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable


APP_NAME = "takeMP3"
APP_TITLE = "takeMP3 — by virtual hospice"
APP_VERSION = "1.0.1"

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# ---------------------------------------------------------------------------
# paths
# ---------------------------------------------------------------------------

def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Directory of the exe (frozen) or of this source file (dev)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_dir() -> Path:
    """Where bundled resources (assets) live, also in a onefile build."""
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled)
    return Path(__file__).resolve().parent


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    legacy = Path(base) / "MP3Grabber" / "settings.json"
    current = path / "settings.json"
    if legacy.is_file() and not current.exists():
        try:
            shutil.copy2(legacy, current)
        except Exception:
            pass
    return path


def bin_dir() -> Path:
    # portable mode: tools folder next to the exe wins
    portable = app_dir() / "bin"
    if portable.is_dir():
        return portable
    path = data_dir() / "bin"
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return data_dir() / "settings.json"


def default_downloads() -> Path:
    downloads = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------

DEFAULT_SETTINGS: dict = {
    "base_folder": str(default_downloads()),
    "quality": "320",
    "playlists": True,
    "separate_folders": True,
    "theme": "dark",
    "language": "en",
}


def load_settings() -> dict:
    data = dict(DEFAULT_SETTINGS)
    try:
        if settings_path().is_file():
            data.update(json.loads(settings_path().read_text("utf-8")))
    except Exception:
        pass
    return data


def save_settings(settings: dict) -> None:
    try:
        settings_path().write_text(json.dumps(settings, ensure_ascii=False, indent=2), "utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# tool discovery
# ---------------------------------------------------------------------------

TOOL_NAMES = {
    "yt_dlp": ["yt-dlp.exe", "yt-dlp"],
    "ffmpeg": ["ffmpeg.exe", "ffmpeg"],
    "deno": ["deno.exe", "deno"],
}


def find_tool(key: str) -> Path | None:
    """Look in our bin folder first, then PATH."""
    names = TOOL_NAMES[key]
    for name in names:
        candidate = bin_dir() / name
        if candidate.is_file():
            return candidate
    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def missing_tools() -> list[str]:
    return [k for k in ("yt_dlp", "ffmpeg", "deno") if find_tool(k) is None]


def subprocess_env() -> dict:
    env = os.environ.copy()
    extra = str(bin_dir())
    env["PATH"] = extra + os.pathsep + env.get("PATH", "")
    return env


# ---------------------------------------------------------------------------
# tool download
# ---------------------------------------------------------------------------

TOOL_DOWNLOADS = {
    "yt_dlp": "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe",
    "ffmpeg": "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
    "deno": "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip",
}


def _download(url: str, dest: Path, progress: Callable[[int, int], None] | None = None) -> None:
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "MP3Grabber"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
        tmp.replace(dest)


def _extract_members(zip_path: Path, wanted: Iterable[str], out_dir: Path) -> None:
    import zipfile

    wanted = {w.lower() for w in wanted}
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename).name.lower()
            if name in wanted:
                target = out_dir / Path(info.filename).name
                with zf.open(info) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)


def install_tool(key: str, progress: Callable[[int, int], None] | None = None) -> Path:
    """Download a single tool into bin_dir(). Returns path to the executable."""
    target_dir = bin_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    url = TOOL_DOWNLOADS[key]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if key == "yt_dlp":
            dest = target_dir / "yt-dlp.exe"
            _download(url, dest, progress)
            return dest
        archive = tmp_path / "download.zip"
        _download(url, archive, progress)
        if key == "ffmpeg":
            _extract_members(archive, {"ffmpeg.exe", "ffprobe.exe", "ffplay.exe"}, target_dir)
            # some builds ship shared DLLs next to the binaries
            import zipfile
            with zipfile.ZipFile(archive) as zf:
                for info in zf.infolist():
                    if info.filename.lower().endswith(".dll"):
                        target = target_dir / Path(info.filename).name
                        with zf.open(info) as src, open(target, "wb") as dst:
                            shutil.copyfileobj(src, dst)
            return target_dir / "ffmpeg.exe"
        if key == "deno":
            _extract_members(archive, {"deno.exe"}, target_dir)
            return target_dir / "deno.exe"
    raise ValueError(f"unknown tool {key}")


# ---------------------------------------------------------------------------
# tasks
# ---------------------------------------------------------------------------

SOURCE_YOUTUBE = "YouTube"
SOURCE_SOUNDCLOUD = "SoundCloud"
SOURCE_OTHER = "Other"


def detect_source(url: str) -> str:
    low = url.lower()
    if "youtube.com" in low or "youtu.be" in low or "music.youtube.com" in low:
        return SOURCE_YOUTUBE
    if "soundcloud.com" in low or "snd.sc" in low:
        return SOURCE_SOUNDCLOUD
    return SOURCE_OTHER


@dataclass
class Track:
    url: str
    title: str
    source: str
    duration: float | None = None
    uploader: str | None = None
    thumbnail: str | None = None
    track_id: str | None = None
    extra: dict = field(default_factory=dict)


class Cancelled(Exception):
    pass


class DownloadError(Exception):
    pass


def _base_cmd() -> list[str]:
    yt = find_tool("yt_dlp")
    if not yt:
        raise DownloadError("yt-dlp не найден")
    return [str(yt)]


def _common_args() -> list[str]:
    args = [
        "--no-warnings",
        "--no-check-certificates",
        "--socket-timeout", "20",
        "--retries", "5",
        "--user-agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        # ranged requests avoid YouTube's per-connection throttling
        "--http-chunk-size", "10M",
    ]
    ffmpeg = find_tool("ffmpeg")
    if ffmpeg:
        args += ["--ffmpeg-location", str(ffmpeg.parent)]
    deno = find_tool("deno")
    if deno:
        args += ["--js-runtimes", "deno"]
    return args


def _run_json(args: list[str], url: str) -> dict:
    cmd = _base_cmd() + _common_args() + args + [url]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=CREATE_NO_WINDOW, env=subprocess_env(),
    )
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout or "").strip()
        message = message.splitlines()[-1] if message else "не удалось получить информацию"
        raise DownloadError(_humanize_error(message))
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise DownloadError("не удалось разобрать ответ yt-dlp")


def _entry_url(entry: dict, fallback: str) -> str:
    entry_url = entry.get("webpage_url") or entry.get("url") or entry.get("id") or ""
    if entry_url and "://" not in entry_url:
        if entry.get("ie_key") == "Youtube" or entry.get("extractor_key") == "Youtube":
            return f"https://www.youtube.com/watch?v={entry_url}"
        if detect_source(fallback) == SOURCE_SOUNDCLOUD:
            return f"https://soundcloud.com/{entry_url}" if "/" not in entry_url else entry_url
    return entry_url


def _parse_tracks(info: dict, url: str) -> list[Track]:
    entries = info.get("entries") or [info]
    source_default = detect_source(url)
    album = info.get("album")
    album_artist = info.get("album_artist")
    genre = info.get("genre")
    year = info.get("release_year") or (str(info.get("upload_date", ""))[:4] or None)

    tracks: list[Track] = []
    for entry in entries:
        if not entry:
            continue
        entry_url = _entry_url(entry, url)
        if not entry_url or not entry_url.startswith("http"):
            continue
        source = detect_source(entry_url)
        if source == SOURCE_OTHER:
            source = source_default
        title = (entry.get("track") or entry.get("title") or entry.get("fulltitle") or "").strip()
        if not title:
            title = "Без названия"
        tracks.append(
            Track(
                url=entry_url,
                title=title,
                source=source,
                duration=entry.get("duration"),
                uploader=entry.get("uploader") or entry.get("artist") or entry.get("channel")
                or entry.get("creator") or entry.get("album_artist") or album_artist,
                thumbnail=entry.get("thumbnail"),
                track_id=entry.get("id"),
                extra={
                    "album": entry.get("album") or album,
                    "genre": entry.get("genre") or genre,
                    "release_year": entry.get("release_year") or year,
                },
            )
        )
    return tracks


def probe(url: str, allow_playlist: bool = True) -> list[Track]:
    """Enumerate a link into a list of tracks (playlist entries included)."""
    info = _run_json(
        ["-J", "--flat-playlist", "--skip-download",
         "--no-playlist" if not allow_playlist else "--yes-playlist"],
        url,
    )
    tracks = _parse_tracks(info, url)

    # SoundCloud sets expose no titles in flat mode; fetch full metadata if needed.
    entries = info.get("entries") or []
    missing = sum(1 for t in tracks if t.title == "Без названия")
    if entries and missing > len(tracks) / 2 and len(entries) <= 200 and allow_playlist:
        info = _run_json(["-J", "--yes-playlist", "--skip-download"], url)
        tracks = _parse_tracks(info, url)

    if not tracks:
        raise DownloadError("ничего не найдено по ссылке")
    return tracks


def _humanize_error(text: str) -> str:
    low = text.lower()
    if "private video" in low or "this video is private" in low:
        return "видео приватное"
    if "sign in" in low or "login" in low or "cookies" in low:
        return "требуется вход/куки"
    if "not available" in low or "unavailable" in low:
        return "недоступно в вашем регионе или удалено"
    if "unsupported url" in low:
        return "неподдерживаемая ссылка"
    if "http error 403" in low:
        return "доступ запрещён (403)"
    if "http error 404" in low:
        return "не найдено (404)"
    return text


def guess_output_dir(track: Track, base_folder: Path, separate_folders: bool) -> Path:
    if separate_folders and track.source in (SOURCE_YOUTUBE, SOURCE_SOUNDCLOUD):
        folder = base_folder / track.source
    else:
        folder = base_folder
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _filename_template(source: str) -> str:
    if source == SOURCE_SOUNDCLOUD:
        return "%(uploader,creator,channel|Unknown)s - %(track,title)s.%(ext)s"
    return "%(title)s.%(ext)s"


def download(
    track: Track,
    out_dir: Path,
    quality: str,
    progress: Callable[[float, str], None] | None = None,
    cancel: "Callable[[], bool] | None" = None,
) -> Path:
    """Download one track as mp3. Returns the resulting file path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        path_file = Path(tmp) / "result.txt"
        cmd = _base_cmd() + _common_args() + [
            "--no-playlist",
            "-f", "bestaudio/best",
            "-x",
            "--audio-format", "mp3",
            "--audio-quality", f"{quality}K" if quality != "best" else "0",
            "--embed-metadata",
            "--add-metadata",
            "--windows-filenames",
            "--no-mtime",
            "--newline",
            "--progress-template",
            "download:@@P@@%(progress.downloaded_bytes)s|%(progress.total_bytes)s|"
            "%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s",
            "--print-to-file", "after_move:%(filepath)s", str(path_file),
            "-o", str(out_dir / _filename_template(track.source)),
            track.url,
        ]
        # YouTube thumbnails live on i.ytimg.com, which is unreachable on some
        # networks. Fetch the cover ourselves from img.youtube.com instead.
        if track.source != SOURCE_YOUTUBE:
            cmd[cmd.index("--embed-metadata"):cmd.index("--embed-metadata")] = [
                "--embed-thumbnail", "--convert-thumbnails", "jpg",
            ]
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=CREATE_NO_WINDOW, env=subprocess_env(),
        )
        tail: list[str] = []
        assert proc.stdout is not None
        try:
            for line in proc.stdout:
                line = line.rstrip("\r\n")
                if not line:
                    continue
                if line.startswith("@@P@@"):
                    if progress:
                        progress(*_parse_progress(line[len("@@P@@"):]))
                    continue
                tail.append(line)
                if len(tail) > 40:
                    tail.pop(0)
                if cancel and cancel():
                    proc.terminate()
                    raise Cancelled()
            proc.wait()
        finally:
            if proc.poll() is None:
                proc.kill()

        if proc.returncode != 0:
            message = "\n".join(tail[-3:]) or "ошибка загрузки"
            raise DownloadError(_humanize_error(message))

        result_path = None
        if path_file.is_file():
            text = path_file.read_text("utf-8", errors="replace").strip()
            if text:
                result_path = Path(text.splitlines()[-1].strip())
        if not result_path or not result_path.is_file():
            candidates = sorted(out_dir.glob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
            result_path = candidates[0] if candidates else None
        if not result_path:
            raise DownloadError("файл не появился")

    _fix_tags(result_path, track)
    if track.source == SOURCE_YOUTUBE:
        _embed_cover(result_path, track)
    return result_path


def _parse_progress(payload: str) -> tuple[float, str]:
    parts = payload.split("|")
    def num(i: int) -> float:
        try:
            return float(parts[i])
        except (IndexError, ValueError, TypeError):
            return 0.0
    downloaded = num(0)
    total = num(1) or num(2)
    speed = num(3)
    eta = num(4)
    percent = (downloaded / total * 100.0) if total else 0.0
    bits = [f"{percent:.0f}%"]
    if speed:
        bits.append(f"{speed / 1024 / 1024:.1f} МБ/с")
    if eta:
        bits.append(f"осталось {_fmt_eta(int(eta))}")
    return min(percent, 100.0), " · ".join(bits)


def _fmt_eta(seconds: int) -> str:
    if seconds >= 60:
        return f"{seconds // 60}:{seconds % 60:02d}"
    return f"{seconds} с"


def _fix_tags(file_path: Path, track: Track) -> None:
    """Write final ID3 tags (SoundCloud: artist/album/year/genre, YouTube: title only)."""
    try:
        from mutagen.id3 import ID3, TIT2, TPE1, TPE2, TALB, TDRC, TCON
    except Exception:
        return
    try:
        tags = ID3(str(file_path))
    except Exception:
        return
    try:
        title = (track.title or file_path.stem).strip()
        if track.source == SOURCE_SOUNDCLOUD:
            tags.setall("TIT2", [TIT2(encoding=3, text=title)])
            if track.uploader:
                tags.setall("TPE1", [TPE1(encoding=3, text=track.uploader)])
                tags.setall("TPE2", [TPE2(encoding=3, text=track.uploader)])
            album = track.extra.get("album")
            if album:
                tags.setall("TALB", [TALB(encoding=3, text=album)])
            year = track.extra.get("release_year")
            if year:
                tags.setall("TDRC", [TDRC(encoding=3, text=str(year))])
            genre = track.extra.get("genre")
            if genre:
                tags.setall("TCON", [TCON(encoding=3, text=genre)])
        else:
            # YouTube: keep the title and artwork only.
            for frame in ("TPE1", "TPE2", "TALB", "TCON", "TDRC", "TCOM"):
                tags.delall(frame)
            tags.setall("TIT2", [TIT2(encoding=3, text=title)])
        tags.save(str(file_path))
    except Exception:
        pass


def _youtube_cover_urls(track: Track) -> list[str]:
    """Cover URLs on hosts that are usually reachable (img.youtube.com)."""
    urls: list[str] = []
    video_id = track.track_id
    if video_id:
        urls += [
            f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg",
            f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg",
        ]
    if track.thumbnail and "ytimg.com" in track.thumbnail:
        urls.append(track.thumbnail.replace("i.ytimg.com", "img.youtube.com"))
    return urls


def _fetch_bytes(url: str, timeout: float = 6.0) -> bytes:
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _embed_cover(file_path: Path, track: Track) -> None:
    """Best-effort cover embedding for YouTube (no network stall)."""
    data = None
    for url in _youtube_cover_urls(track):
        try:
            data = _fetch_bytes(url)
            if data:
                break
        except Exception:
            continue
    if not data:
        return

    mime = "image/jpeg"
    try:
        import io

        from PIL import Image

        img = Image.open(io.BytesIO(data)).convert("RGB")
        img.thumbnail((640, 640))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        data = buf.getvalue()
    except Exception:
        pass

    try:
        from mutagen.id3 import APIC, ID3

        tags = ID3(str(file_path))
        tags.delall("APIC")
        tags.add(APIC(encoding=3, mime=mime, type=3, desc="Cover", data=data))
        tags.save(str(file_path))
    except Exception:
        pass

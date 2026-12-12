# takeMP3

**by virtual hospice**

A small Windows desktop app that downloads audio from **YouTube** and **SoundCloud** as **MP3** with cover art and ID3 tags.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D4)
![License](https://img.shields.io/badge/license-MIT-green)

<p align="center">
  <img src="assets/icon.png" width="128" alt="takeMP3 icon">
</p>

## Features

- Single track, several links or a whole playlist / set — detected automatically.
- MP3 quality: 320 / 256 / 192 / 128 kbps or best available.
- Cover art and ID3 tags embedded:
  - SoundCloud: title, artist, album, year, genre, artwork.
  - YouTube: title and artwork.
- Separate output folders for YouTube and SoundCloud inside Downloads.
- Minimal monochrome UI with a centred link field, progress line and settings panel.
- English / Russian interface (English by default).
- Tools (yt-dlp, FFmpeg, Deno) are downloaded automatically on first launch.

## Download

Grab the latest `takeMP3.exe` from the [Releases](../../releases) page and run it.
On the first launch the app downloads yt-dlp, FFmpeg and Deno (~230 MB) into
`%LOCALAPPDATA%\takeMP3\bin`. No installation required.

> Windows SmartScreen may warn about an unsigned binary. Click **More info → Run anyway**.

Portable mode: put `yt-dlp.exe`, `ffmpeg.exe` and `deno.exe` into a `bin` folder
next to `takeMP3.exe` and the app will use them without downloading anything.

## Usage

1. Paste a link (or several, one per line) into the central field.
2. SoundCloud / YouTube is detected automatically; you can also switch it manually.
3. Press **DOWNLOAD**.
4. Quality, download folder, language and folder layout live in the ⚙ panel at the bottom right.

Files are saved to `Downloads\YouTube\` and `Downloads\SoundCloud\` by default.

## Build from source

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name takeMP3 `
  --icon assets/icon.ico --add-data "assets;assets" `
  --collect-all customtkinter app.py
```

The result is `dist\takeMP3.exe`.

On Windows you can also just run `build.bat`.

### Tests

```powershell
pip install pytest
python -m pytest -q
```

## How it works

The GUI is built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
and the bundled [Inter](https://rsms.me/inter/) font.
Downloading and conversion is delegated to [yt-dlp](https://github.com/yt-dlp/yt-dlp)
and [FFmpeg](https://ffmpeg.org/). Tags are polished with
[mutagen](https://mutagen.readthedocs.io/). Deno is used by yt-dlp as the
JavaScript runtime for YouTube.

## Legal

Download only content you own or are allowed to download. The authors are not
responsible for how this tool is used.

## License

MIT — see [LICENSE](LICENSE).

---

# takeMP3 (по-русски)

**by virtual hospice**

Небольшое приложение для Windows: скачивает аудио с **YouTube** и **SoundCloud**
в **MP3** с обложкой и ID3-тегами.

## Возможности

- Один трек, несколько ссылок или плейлист / сет целиком — определяется автоматически.
- Качество MP3: 320 / 256 / 192 / 128 kbps или лучшее.
- Обложка и теги:
  - SoundCloud: название, исполнитель, альбом, год, жанр, обложка.
  - YouTube: название и обложка.
- Отдельные папки для YouTube и SoundCloud в Downloads.
- Минималистичный монохромный интерфейс: поле ссылки по центру, прогресс и настройки.
- Русский / английский язык (по умолчанию английский).
- Инструменты (yt-dlp, FFmpeg, Deno) скачиваются сами при первом запуске.

## Установка

Скачай `takeMP3.exe` со страницы [Releases](../../releases) и запусти.
При первом запуске приложение скачает yt-dlp, FFmpeg и Deno (~230 МБ) в
`%LOCALAPPDATA%\takeMP3\bin`. Установка не нужна.

> SmartScreen может предупредить, что файл не подписан: **Подробнее → Выполнить в любом случае**.

Portable-режим: положи `yt-dlp.exe`, `ffmpeg.exe` и `deno.exe` в папку `bin`
рядом с `takeMP3.exe` — приложение возьмёт их и ничего не будет скачивать.

## Как пользоваться

1. Вставь ссылку (или несколько, по одной в строке) в центральное поле.
2. SoundCloud / YouTube определяется сам, можно переключить вручную.
3. Нажми **СКАЧАТЬ**.
4. Качество, папка загрузки, язык и раскладка по папкам — в панели ⚙ справа снизу.

Файлы по умолчанию сохраняются в `Downloads\YouTube\` и `Downloads\SoundCloud\`.

## Сборка из исходников

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name takeMP3 `
  --icon assets/icon.ico --add-data "assets;assets" `
  --collect-all customtkinter app.py
```

Результат: `dist\takeMP3.exe`. На Windows также можно запустить `build.bat`.

## Тесты

```powershell
pip install pytest
python -m pytest -q
```

## Лицензия

MIT — см. [LICENSE](LICENSE).

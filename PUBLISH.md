# Как выложить на GitHub

Репозиторий уже инициализирован (`git init`) и файлы добавлены в индекс.
Осталось указать автора, сделать коммит и запушить.

## 1. Настрой git (один раз)

```powershell
git config --global user.name "Твой Ник"
git config --global user.email "you@example.com"
```

## 2. Сделай коммит

```powershell
cd C:\Users\hosss\Projects\mp3-grabber
git commit -m "Initial release: takeMP3"
```

## 3. Создай репозиторий и запушь

Вариант А — через сайт:

1. Открой https://github.com/new
2. Имя: `mp3-grabber`, Public, **без** README/.gitignore/license.
3. Затем в терминале:

```powershell
git branch -M main
git remote add origin https://github.com/ТВОЙ_НИК/mp3-grabber.git
git push -u origin main
```

Вариант Б — через GitHub CLI:

```powershell
scoop install gh
gh auth login
gh repo create mp3-grabber --public --source . --push
```

## 4. Первый релиз с готовым .exe

Вариант А — автоматически через GitHub Actions:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

Workflow `.github/workflows/build.yml` сам соберёт `takeMP3.exe`
и прикрепит его к релизу.

Вариант Б — вручную:

1. Собери: `build.bat`
2. Открой https://github.com/ТВОЙ_НИК/mp3-grabber/releases/new
3. Тег `v1.0.0`, прикрепи `dist\takeMP3.exe`, опубликуй.

## Если exe в 20 МБ, а инструменты качаются при первом запуске

Так и задумано: сам exe лёгкий, а yt-dlp/FFmpeg/Deno докачиваются в
`%LOCALAPPDATA%\takeMP3\bin` при первом старте (~230 МБ).
Хочешь полностью офлайн-сборку — положи `yt-dlp.exe`, `ffmpeg.exe`,
`deno.exe` в папку `bin\` рядом с exe (portable-режим).

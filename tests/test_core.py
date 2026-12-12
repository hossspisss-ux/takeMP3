"""Offline unit tests for takeMP3 core helpers.

Run with:  python -m pytest -q
"""
from pathlib import Path

import core


def test_detect_source_youtube():
    assert core.detect_source("https://www.youtube.com/watch?v=abc") == core.SOURCE_YOUTUBE
    assert core.detect_source("https://youtu.be/abc") == core.SOURCE_YOUTUBE
    assert core.detect_source("https://music.youtube.com/watch?v=abc") == core.SOURCE_YOUTUBE


def test_detect_source_soundcloud():
    assert core.detect_source("https://soundcloud.com/artist/track") == core.SOURCE_SOUNDCLOUD


def test_detect_source_other():
    assert core.detect_source("https://example.com/file") == core.SOURCE_OTHER


def test_guess_output_dir_separate(tmp_path: Path):
    track = core.Track(url="https://youtu.be/abc", title="T", source=core.SOURCE_YOUTUBE)
    out = core.guess_output_dir(track, tmp_path, separate_folders=True)
    assert out == tmp_path / "YouTube"
    assert out.is_dir()


def test_guess_output_dir_flat(tmp_path: Path):
    track = core.Track(url="https://soundcloud.com/a/b", title="T", source=core.SOURCE_SOUNDCLOUD)
    out = core.guess_output_dir(track, tmp_path, separate_folders=False)
    assert out == tmp_path


def test_filename_templates():
    assert "%(title)s" in core._filename_template(core.SOURCE_YOUTUBE)
    assert "%(uploader" in core._filename_template(core.SOURCE_SOUNDCLOUD)


def test_humanize_error():
    assert "приват" in core._humanize_error("ERROR: Private video")
    assert "недоступно" in core._humanize_error("Video unavailable")

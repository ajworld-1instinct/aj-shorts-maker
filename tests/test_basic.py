"""Basic tests for AJ Shorts Maker (no GPU, no network needed).
Run: python tests.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from captions import format_timestamp  # noqa: E402
from pipeline import lyrics_to_srt  # noqa: E402
from render import load_style, DEFAULT_STYLE  # noqa: E402


def test_format_timestamp():
    assert format_timestamp(0) == "00:00:00,000"
    assert format_timestamp(1.5) == "00:00:01,500"
    assert format_timestamp(61.25) == "00:01:01,250"
    assert format_timestamp(3661.001) == "01:01:01,001"
    print("format_timestamp OK")


def test_lyrics_to_srt():
    with tempfile.TemporaryDirectory() as d:
        lyrics = Path(d) / "l.txt"
        lyrics.write_text("line one\nline two\nline three\n", encoding="utf-8")
        out = Path(d) / "l.srt"
        lyrics_to_srt(lyrics, 30.0, out)
        srt = out.read_text(encoding="utf-8")
        assert "line one" in srt and "line three" in srt
        assert srt.count("-->") == 3
        assert "00:00:01,000 --> " in srt  # lead_in starts at 1s
    print("lyrics_to_srt OK")


def test_load_style_defaults_and_override():
    style = load_style(None)
    assert style == DEFAULT_STYLE
    with tempfile.TemporaryDirectory() as d:
        cfg = Path(d) / "s.json"
        cfg.write_text('{"font_size": 20, "_help": "ignored"}', encoding="utf-8")
        style = load_style(cfg)
        assert style["font_size"] == 20
        assert style["font"] == DEFAULT_STYLE["font"]
        assert "_help" not in style
    print("load_style OK")


if __name__ == "__main__":
    test_format_timestamp()
    test_lyrics_to_srt()
    test_load_style_defaults_and_override()
    print("All tests passed")

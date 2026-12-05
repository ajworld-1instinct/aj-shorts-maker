"""render.py - FFmpeg vertical (1080x1920) Shorts render with burned-in captions.

AJ Shorts Maker v0.1. Free and CPU-only: drives the local FFmpeg binary.
No API keys, no paid services.
Caption style is configurable via a JSON file (see caption_style.json).
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

W, H = 1080, 1920

DEFAULT_STYLE = {
    "font": "Noto Sans Telugu",
    "font_size": 14,
    "font_color": "&H00FFFFFF",
    "outline_color": "&H80000000",
    "outline": 2,
    "shadow": 0,
    "alignment": 2,
    "margin_v": 120,
}


def load_style(config_path=None) -> dict:
    """Load caption style from a JSON config file; missing keys fall back
    to DEFAULT_STYLE. See caption_style.json for the format."""
    style = dict(DEFAULT_STYLE)
    if config_path:
        config_path = Path(config_path)
        if not config_path.is_file():
            sys.exit(f"Style config not found: {config_path}")
        try:
            user = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            sys.exit(f"Style config is not valid JSON: {e}")
        style.update({k: v for k, v in user.items() if not k.startswith("_")})
    return style


def _srt_filter_path(srt_path: Path) -> str:
    """Escape an SRT path for FFmpeg's subtitles filter (Windows-safe)."""
    p = str(srt_path.resolve()).replace("\\", "/")
    p = p.replace(":", "\\:")  # drive letters and filter arg separator
    return p


def render(audio_path, srt_path=None, out_path="short.mp4", background=None,
           style: dict = None, bg_color: str = "black"):
    """Render a vertical Short: background + audio + burned-in SRT captions.

    background: optional image file; otherwise a solid color is used.
    style: caption style dict from load_style().
    Returns the output path. Fails loudly on any FFmpeg error.
    """
    if shutil.which("ffmpeg") is None:
        sys.exit("FFmpeg is not installed or not on PATH. See docs/setup.md")
    style = style or dict(DEFAULT_STYLE)

    audio_path = Path(audio_path)
    if not audio_path.is_file():
        sys.exit(f"Audio file not found: {audio_path}")
    out_path = Path(out_path)

    cmd = ["ffmpeg", "-y"]

    if background:
        bg = Path(background)
        if not bg.is_file():
            sys.exit(f"Background image not found: {bg}")
        cmd += ["-loop", "1", "-i", str(bg)]
    else:
        cmd += ["-f", "lavfi", "-i", f"color=c={bg_color}:s={W}x{H}"]

    cmd += ["-i", str(audio_path)]

    filters = [f"scale={W}:{H}:force_original_aspect_ratio=increase",
               f"crop={W}:{H}"]
    if srt_path:
        srt_path = Path(srt_path)
        if not srt_path.is_file():
            sys.exit(f"Captions file not found: {srt_path}")
        force_style = (f"FontName={style['font']},FontSize={style['font_size']},"
                       f"PrimaryColour={style['font_color']},"
                       f"OutlineColour={style['outline_color']},"
                       f"BorderStyle=1,Outline={style['outline']},"
                       f"Shadow={style['shadow']},"
                       f"Alignment={style['alignment']},MarginV={style['margin_v']}")
        filters.append(f"subtitles='{_srt_filter_path(srt_path)}':force_style='{force_style}'")

    cmd += ["-filter_complex", ",".join(filters),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", str(out_path)]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out_path.is_file():
        tail = "\n".join((proc.stderr or "").splitlines()[-15:])
        sys.exit(f"FFmpeg render FAILED:\n{tail}")
    return out_path


def main():
    p = argparse.ArgumentParser(
        description="Render a 1080x1920 Short with burned-in captions (free, CPU-only)."
    )
    p.add_argument("--audio", required=True, help="Audio file (wav/mp3/m4a/...)")
    p.add_argument("--srt", help="Captions file (.srt); omitted = no captions")
    p.add_argument("--out", default="short.mp4", help="Output mp4 (default: short.mp4)")
    p.add_argument("--background", help="Background image (default: solid color)")
    p.add_argument("--bg-color", default="black", help="Background color if no image (default: black)")
    p.add_argument("--style-config",
                   help="JSON caption style file (default: built-in style, see caption_style.json)")
    args = p.parse_args()

    out = render(args.audio, srt_path=args.srt, out_path=args.out,
                 background=args.background, style=load_style(args.style_config),
                 bg_color=args.bg_color)
    print(f"Short rendered: {out}")


if __name__ == "__main__":
    main()

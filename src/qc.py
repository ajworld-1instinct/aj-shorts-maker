"""qc.py - quality rails that FAIL the run instead of shipping a broken video.

Ported from aj-video-factory:
- audio QC: minimum length and loudness floor (rejects silent/near-silent audio)
- font QC: the caption font must cover every glyph (no tofu boxes)
- pixel QC: a rendered frame must contain real ink (no blank frames)
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

MIN_SECONDS = 0.3       # audio shorter than this is rejected
MIN_MAX_VOL_DB = -50.0  # peak below this is (near-)silent
MIN_INK_RATIO = 0.002   # frame must have at least 0.2% non-background pixels


class QCError(Exception):
    """A quality check failed. Never ship past this."""


def check_audio(audio_path, min_seconds: float = MIN_SECONDS,
                min_max_vol_db: float = MIN_MAX_VOL_DB) -> None:
    """Fail if the audio is missing, too short, or (near-)silent."""
    audio_path = Path(audio_path)
    if not audio_path.is_file():
        raise QCError(f"Audio QC: file not found: {audio_path}")
    if shutil.which("ffprobe") is None:
        raise QCError("Audio QC: ffprobe not installed (comes with FFmpeg)")

    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True)
    try:
        duration = float(proc.stdout.strip())
    except ValueError:
        raise QCError(f"Audio QC: cannot read duration of {audio_path}")
    if duration < min_seconds:
        raise QCError(f"Audio QC: {duration:.2f}s is shorter than {min_seconds}s")

    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-f", "lavfi",
         "-i", f"amovie={audio_path},volumedetect",
         "-show_entries", "frame_tags=lavfi.volumedetect.max_volume",
         "-of", "default=noprint_wrappers=1:nokey=1", "-read_intervals", "%+60",
         str(audio_path)],
        capture_output=True, text=True)
    # volumedetect prints to stderr in filter mode; parse max_volume from stderr
    text = (proc.stdout or "") + (proc.stderr or "")
    max_vol = None
    for line in text.splitlines():
        if "max_volume:" in line:
            try:
                max_vol = float(line.split("max_volume:")[1].strip().split()[0])
            except (ValueError, IndexError):
                pass
    if max_vol is None:
        raise QCError("Audio QC: cannot measure loudness (volumedetect failed)")
    if max_vol < min_max_vol_db:
        raise QCError(f"Audio QC: peak {max_vol} dB is below {min_max_vol_db} dB - silent audio?")


def check_font(font_path, text: str) -> None:
    """Fail if the font does not cover every character of the text (tofu check)."""
    font_path = Path(font_path)
    if not font_path.is_file():
        raise QCError(f"Font QC: font not found: {font_path}")
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        raise QCError("Font QC: fonttools not installed (pip install fonttools)")
    cmap = TTFont(str(font_path)).getBestCmap()
    missing = sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cmap})
    if missing:
        sample = "".join(missing[:20])
        raise QCError(f"Font QC: {font_path.name} cannot render these characters "
                      f"(tofu boxes): {sample}")


def check_frame(image_path, min_ink_ratio: float = MIN_INK_RATIO) -> None:
    """Fail if a rendered frame is blank (no real ink)."""
    image_path = Path(image_path)
    if not image_path.is_file():
        raise QCError(f"Pixel QC: frame not found: {image_path}")
    try:
        from PIL import Image
    except ImportError:
        raise QCError("Pixel QC: Pillow not installed (pip install Pillow)")
    img = Image.open(str(image_path)).convert("L")
    pixels = list(img.getdata())
    bg = max(set(pixels), key=pixels.count)  # most common pixel = background
    ink = sum(1 for px in pixels if abs(px - bg) > 16)
    ratio = ink / len(pixels)
    if ratio < min_ink_ratio:
        raise QCError(f"Pixel QC: frame is blank (ink ratio {ratio:.4f} < {min_ink_ratio})")


def main():
    p = argparse.ArgumentParser(
        description="QC rails: fail loudly instead of shipping a broken video."
    )
    p.add_argument("--audio", help="Audio file to check (length + loudness)")
    p.add_argument("--font", help="Font file to check against --text")
    p.add_argument("--text", help="Text the font must cover")
    p.add_argument("--frame", help="Image frame to check for blankness")
    args = p.parse_args()

    if not (args.audio or (args.font and args.text) or args.frame):
        sys.exit("Give --audio, or --font with --text, or --frame")
    try:
        if args.audio:
            check_audio(args.audio)
            print("Audio QC: OK")
        if args.font and args.text:
            check_font(args.font, args.text)
            print("Font QC: OK")
        if args.frame:
            check_frame(args.frame)
            print("Pixel QC: OK")
    except QCError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()

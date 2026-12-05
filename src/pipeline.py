"""pipeline.py - one command: audio + lyrics -> captioned Short.

AJ Shorts Maker v0.1. Wires captions.py and render.py together.
Free and CPU-only. No API keys, no paid services.
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from captions import transcribe, format_timestamp  # noqa: E402
from render import render  # noqa: E402


def audio_duration_seconds(audio_path: Path) -> float:
    """Duration of an audio file via ffprobe (comes with FFmpeg)."""
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True)
    try:
        return float(proc.stdout.strip())
    except ValueError:
        sys.exit("Could not read audio duration - is FFmpeg/ffprobe installed?")


def lyrics_to_srt(lyrics_path: Path, duration: float, out_path: Path,
                  lead_in: float = 1.0) -> Path:
    """Spread lyric lines evenly across the audio duration as an SRT file.

    v0.1 simplicity: each line gets an equal slice. Word-level timing
    comes from Whisper when no lyrics file is given.
    """
    lines = [l.strip() for l in lyrics_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not lines:
        sys.exit(f"No lyrics found in {lyrics_path}")
    usable = max(duration - lead_in, 1.0)
    step = usable / len(lines)
    srt = []
    for i, line in enumerate(lines, 1):
        start = lead_in + (i - 1) * step
        end = min(start + step * 0.95, duration)
        srt += [str(i), f"{format_timestamp(start)} --> {format_timestamp(end)}", line, ""]
    out_path.write_text("\n".join(srt), encoding="utf-8")
    return out_path


def main():
    p = argparse.ArgumentParser(
        description="One command: audio + lyrics -> captioned 1080x1920 Short (free, CPU-only)."
    )
    p.add_argument("--audio", required=True, help="Audio file (wav/mp3/m4a/...)")
    p.add_argument("--lyrics", help="Lyrics/text file. If omitted, Whisper transcribes the audio.")
    p.add_argument("--language", default="te", help="Whisper language when transcribing (default: te)")
    p.add_argument("--model", default="base", help="Whisper model when transcribing (default: base)")
    p.add_argument("--out", default="short.mp4", help="Output mp4 (default: short.mp4)")
    p.add_argument("--background", help="Background image (default: solid color)")
    p.add_argument("--bg-color", default="black", help="Background color if no image")
    args = p.parse_args()

    audio = Path(args.audio)
    if not audio.is_file():
        sys.exit(f"Audio file not found: {audio}")
    srt = audio.with_suffix(".srt")

    if args.lyrics:
        lyrics_to_srt(Path(args.lyrics), audio_duration_seconds(audio), srt)
        print(f"Captions from lyrics: {srt}")
    else:
        transcribe(audio, language=args.language, model_name=args.model, out_path=srt)
        print(f"Captions from Whisper: {srt}")

    out = render(audio, srt_path=srt, out_path=args.out,
                 background=args.background, bg_color=args.bg_color)
    print(f"Done: {out}")


if __name__ == "__main__":
    main()

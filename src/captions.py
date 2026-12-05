"""captions.py - Whisper transcription -> SRT captions.

AJ Shorts Maker v0.1. Free and CPU-only: uses openai-whisper locally.
No API keys, no paid services.
"""
import argparse
import sys
from pathlib import Path


def format_timestamp(seconds: float) -> str:
    """Seconds -> SRT timestamp (HH:MM:SS,mmm)."""
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def transcribe(audio_path, language: str = "te", model_name: str = "base", out_path=None):
    """Transcribe an audio file with local Whisper and write an SRT file.

    Returns the SRT path. Exits with a clear message on any failure
    (never writes an empty captions file).
    """
    try:
        import whisper
    except ImportError:
        sys.exit("openai-whisper is not installed. Run: pip install -r requirements.txt")

    audio_path = Path(audio_path)
    if not audio_path.is_file():
        sys.exit(f"Audio file not found: {audio_path}")

    out_path = Path(out_path) if out_path else audio_path.with_suffix(".srt")

    model = whisper.load_model(model_name)
    result = model.transcribe(str(audio_path), language=language)
    segments = result.get("segments", [])
    if not segments:
        sys.exit("Whisper found no speech in this audio. Captions NOT written.")

    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(f"{format_timestamp(seg['start'])} --> {format_timestamp(seg['end'])}")
        lines.append(seg["text"].strip())
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def main():
    p = argparse.ArgumentParser(
        description="Transcribe audio to SRT captions with local Whisper (free, CPU-only)."
    )
    p.add_argument("audio", help="Path to the audio file (wav/mp3/m4a/...)")
    p.add_argument("--language", default="te", help="Whisper language code (default: te = Telugu)")
    p.add_argument("--model", default="base", help="Whisper model: tiny / base / small (default: base)")
    p.add_argument("--out", help="Output SRT path (default: same name as the audio file)")
    args = p.parse_args()

    srt = transcribe(args.audio, language=args.language, model_name=args.model, out_path=args.out)
    print(f"Captions written: {srt}")


if __name__ == "__main__":
    main()

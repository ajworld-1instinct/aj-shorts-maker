"""voice.py - free text-to-speech voices (ported from aj-video-factory).

AJ Shorts Maker v0.2-prep. Free voices only:
- Telugu: edge-tts neural voices (te-IN-MohanNeural / te-IN-ShrutiNeural),
  free, no API key, needs internet. Offline fallback: espeak-ng.
- English: Piper (local, open source) when installed, else espeak-ng.
Fails loudly if every engine fails - never a silent track.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Naturalness tuning: a slightly slower rate and small pitch lift read
# much less robotic for narration. Override per call if needed.
EDGE_VOICES = {
    "te": ("te-IN-ShrutiNeural", "-5%", "+2Hz"),   # female narrator
    "te-female": ("te-IN-ShrutiNeural", "-5%", "+2Hz"),
    "te-male": ("te-IN-MohanNeural", "-5%", "+0Hz"),
    "en": ("en-IN-PrabhatNeural", "-3%", "+0Hz"),  # Indian English male
    "en-male": ("en-IN-PrabhatNeural", "-3%", "+0Hz"),
    "en-female": ("en-IN-NeerjaExpressiveNeural", "+0%", "+0Hz"),
}
ESPEAK_LANGS = {"te": "te", "te-female": "te", "te-male": "te", "en": "en"}
PIPER_MODEL_URL = ("https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/"
                   "en/en_US/lessac/medium/en_US-lessac-medium.onnx")


def _synth_edge(text: str, language: str, out_path: Path) -> bool:
    """edge-tts neural voice (needs internet). Returns True on success."""
    if shutil.which("edge-tts") is None:
        return False
    voice_cfg = EDGE_VOICES.get(language)
    if voice_cfg is None:
        return False
    voice, rate, pitch = voice_cfg
    proc = subprocess.run(
        ["edge-tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}",
         "--text", text, "--write-media", str(out_path)],
        capture_output=True, text=True)
    return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 0


def _synth_espeak(text: str, language: str, out_path: Path) -> bool:
    """espeak-ng offline fallback (robotic but always works)."""
    if shutil.which("espeak-ng") is None:
        return False
    proc = subprocess.run(
        ["espeak-ng", "-v", ESPEAK_LANGS.get(language, "en"), "-w", str(out_path), text],
        capture_output=True, text=True)
    return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 0


def _synth_piper(text: str, model_path: Path, out_path: Path) -> bool:
    """Piper local English voice (needs the model file downloaded once)."""
    if shutil.which("piper") is None or not model_path.is_file():
        return False
    proc = subprocess.run(
        ["piper", "--model", str(model_path), "--output_file", str(out_path)],
        input=text, capture_output=True, text=True)
    return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 0


def synthesize(text: str, language: str = "te", out_path=None,
               piper_model: str = "voices/en_US-lessac-medium.onnx") -> Path:
    """Synthesize text to speech. Telugu: edge-tts -> espeak-ng fallback.
    English: edge-tts -> Piper -> espeak-ng fallback. Fails loudly if all fail.
    edge-tts writes mp3; espeak-ng and Piper write wav.
    """
    out_path = Path(out_path) if out_path else Path("voice.wav")
    engines = []
    if language.startswith("te"):
        engines = [("edge-tts", lambda: _synth_edge(text, language, out_path)),
                   ("espeak-ng", lambda: _synth_espeak(text, language, out_path))]
    else:
        engines = [("edge-tts", lambda: _synth_edge(text, language, out_path)),
                   ("piper", lambda: _synth_piper(text, Path(piper_model), out_path)),
                   ("espeak-ng", lambda: _synth_espeak(text, "en", out_path))]
    for name, run in engines:
        if run():
            print(f"Voice synthesized with {name}: {out_path}")
            return out_path
        print(f"Engine {name} unavailable or failed, trying next...", file=sys.stderr)
    sys.exit("ALL voice engines failed - no audio produced. "
             "Install edge-tts (pip install edge-tts) or espeak-ng.")


def main():
    p = argparse.ArgumentParser(
        description="Free TTS: Telugu edge-tts (+ espeak-ng fallback), English Piper (+ espeak-ng)."
    )
    p.add_argument("--text", help="Text to speak (or use --text-file)")
    p.add_argument("--text-file", help="UTF-8 text file to speak")
    p.add_argument("--language", default="te",
                   help="te / te-male / te-female / en / en-male / en-female (default: te)")
    p.add_argument("--out", help="Output audio path (mp3 for edge-tts, wav otherwise)")
    args = p.parse_args()

    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8").strip()
    elif args.text:
        text = args.text.strip()
    else:
        sys.exit("Give --text or --text-file")
    if not text:
        sys.exit("Empty text - nothing to synthesize")

    synthesize(text, language=args.language, out_path=args.out)


if __name__ == "__main__":
    main()

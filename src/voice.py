"""voice.py - free text-to-speech voices (ported from aj-video-factory).

AJ Shorts Maker v0.3. Free voices only:
- edge-tts neural voices, free, no API key, needs internet.
  Offline fallback: espeak-ng. English also has a Piper local option.
Fails loudly if every engine fails - never a silent track.

Voice direction (AJ, 2026-12-05): deep, serious male narration for
explainers is the DEFAULT in every language. Female variants stay
available in the same tuned style via the -female keys.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Naturalness tuning: a slightly slower rate reads less robotic; male
# narration also gets a small pitch drop for a deeper, serious tone,
# female variants a small pitch lift. Override per call if needed.
MALE_TUNING = ("-2%", "-1Hz")      # round-2 approved: near-natural rate
FEMALE_TUNING = ("-2%", "+2Hz")

# Per-series delivery styles on the SAME voice: (rate, pitch, volume) deltas
# added to the voice tuning. One signature voice per language, mood varies.
STYLES = {
    "default":        (0, 0, 0),
    "news-serious":   (0, -1, 0),
    "devotional-soft": (-8, -3, -10),
    "kids-fun":       (+8, +5, +5),
    "dramatic":       (-6, -4, +10),
}

EDGE_VOICES = {
    # Defaults: deep male narration
    "te": ("te-IN-MohanNeural",) + MALE_TUNING,
    "en": ("en-IN-PrabhatNeural",) + MALE_TUNING,
    "hi": ("hi-IN-MadhurNeural",) + MALE_TUNING,
    "ta": ("ta-IN-ValluvarNeural",) + MALE_TUNING,
    "kn": ("kn-IN-GaganNeural",) + MALE_TUNING,
    "ml": ("ml-IN-MidhunNeural",) + MALE_TUNING,
    # Explicit male keys (same voices as the defaults)
    "te-male": ("te-IN-MohanNeural",) + MALE_TUNING,
    "en-male": ("en-IN-PrabhatNeural",) + MALE_TUNING,
    "hi-male": ("hi-IN-MadhurNeural",) + MALE_TUNING,
    "ta-male": ("ta-IN-ValluvarNeural",) + MALE_TUNING,
    "kn-male": ("kn-IN-GaganNeural",) + MALE_TUNING,
    "ml-male": ("ml-IN-MidhunNeural",) + MALE_TUNING,
    # Female options, same tuned style
    "te-female": ("te-IN-ShrutiNeural",) + FEMALE_TUNING,
    "en-female": ("en-IN-NeerjaExpressiveNeural",) + FEMALE_TUNING,
    "hi-female": ("hi-IN-SwaraNeural",) + FEMALE_TUNING,
    "ta-female": ("ta-IN-PallaviNeural",) + FEMALE_TUNING,
    "kn-female": ("kn-IN-SapnaNeural",) + FEMALE_TUNING,
    "ml-female": ("ml-IN-SobhanaNeural",) + FEMALE_TUNING,
}
ESPEAK_LANGS = {
    "te": "te", "en": "en", "hi": "hi", "ta": "ta", "kn": "kn", "ml": "ml",
}
PIPER_MODEL_URL = ("https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/"
                   "en/en_US/lessac/medium/en_US-lessac-medium.onnx")


def _base_lang(language: str) -> str:
    """'te-male' -> 'te'."""
    return language.split("-", 1)[0]


def _pct(v: str) -> int:
    return int(v.replace("%", "").replace("Hz", "").replace("+", ""))


def _styled(rate: str, pitch: str, style: str):
    """Apply a style preset to a voice's base rate/pitch. Returns (rate, pitch, volume)."""
    dr, dp, dv = STYLES.get(style, STYLES["default"])
    return f"{_pct(rate) + dr:+d}%", f"{_pct(pitch) + dp:+d}Hz", f"{dv:+d}%"


def _synth_edge(text: str, language: str, out_path: Path, style: str = "default") -> bool:
    """edge-tts neural voice (needs internet). Returns True on success."""
    if shutil.which("edge-tts") is None:
        return False
    voice_cfg = EDGE_VOICES.get(language) or EDGE_VOICES.get(_base_lang(language))
    if voice_cfg is None:
        return False
    voice, rate, pitch = voice_cfg
    rate, pitch, volume = _styled(rate, pitch, style)
    proc = subprocess.run(
        ["edge-tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}",
         f"--volume={volume}",
         "--text", text, "--write-media", str(out_path)],
        capture_output=True, text=True)
    return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 0


def _synth_espeak(text: str, language: str, out_path: Path) -> bool:
    """espeak-ng offline fallback (robotic but always works)."""
    if shutil.which("espeak-ng") is None:
        return False
    voice = ESPEAK_LANGS.get(_base_lang(language), "en")
    proc = subprocess.run(
        ["espeak-ng", "-v", voice, "-w", str(out_path), text],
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


def synthesize(text: str, language: str = "te", out_path=None, style: str = "default",
               piper_model: str = "voices/en_US-lessac-medium.onnx") -> Path:
    """Synthesize text to speech. edge-tts first (deep male narration default),
    then espeak-ng fallback; English also tries Piper before espeak-ng.
    Fails loudly if all fail. edge-tts writes mp3; espeak-ng and Piper write wav.
    """
    out_path = Path(out_path) if out_path else Path("voice.wav")
    engines = [("edge-tts", lambda: _synth_edge(text, language, out_path, style))]
    if _base_lang(language) == "en":
        engines.append(("piper", lambda: _synth_piper(text, Path(piper_model), out_path)))
    engines.append(("espeak-ng", lambda: _synth_espeak(text, language, out_path)))
    for name, run in engines:
        if run():
            print(f"Voice synthesized with {name}: {out_path}")
            return out_path
        print(f"Engine {name} unavailable or failed, trying next...", file=sys.stderr)
    sys.exit("ALL voice engines failed - no audio produced. "
             "Install edge-tts (pip install edge-tts) or espeak-ng.")


def main():
    p = argparse.ArgumentParser(
        description="Free TTS: edge-tts deep male narration (default) + female options, "
                    "espeak-ng fallback. Languages: te en hi ta kn ml."
    )
    p.add_argument("--text", help="Text to speak (or use --text-file)")
    p.add_argument("--text-file", help="UTF-8 text file to speak")
    p.add_argument("--language", default="te",
                   help="te en hi ta kn ml (deep male default), or <lang>-male / "
                        "<lang>-female (default: te)")
    p.add_argument("--style", default="default", choices=sorted(STYLES),
                   help="delivery mood on the same voice (default: default)")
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

    synthesize(text, language=args.language, out_path=args.out, style=args.style)


if __name__ == "__main__":
    main()

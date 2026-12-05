# AJ Shorts Maker

Telugu lyrics/text nundi YouTube Shorts (1080x1920) tayaru chese free, open-source pipeline.
A free, open-source pipeline that turns Telugu lyrics or text into ready-to-upload YouTube Shorts.

- Music/lyrics file ivvandi -> automatic Telugu captions -> branded Shorts video render.
- 100% free tools: Python + Whisper (captions) + FFmpeg (render). No paid API.
- Laptop meeda CPU tho ne nadustundi. GPU avasaram ledu (video generation v0.3 lo, free Colab GPU tho).

## Enduku idi? / Why

AJ World Talks channel kosam rojuvaree Shorts production ni easy cheyadaniki.
Built for the AJ World Talks YouTube channel, and reusable by anyone making Telugu Shorts.

## Features (roadmap)

- v0.1 - Existing audio + lyrics -> synchronized captions -> rendered Short (FFmpeg). **(current milestone)**
- v0.2 - Music generation with ACE-Step (Apache 2.0) built in.
- v0.3 - Image/background generation + simple web UI.

## Quick start (v0.1)

Requirements: Python 3.10+, FFmpeg installed, free.

```bash
pip install -r requirements.txt   # openai-whisper, etc.
python src/pipeline.py --audio examples/song.wav --lyrics examples/lyrics.txt --out short.mp4
```

Output: `short.mp4` (1080x1920), Telugu captions burned in, intro/endcard optional.

## Project structure

```
aj-shorts-maker/
  README.md
  LICENSE              # MIT
  requirements.txt
  src/
    pipeline.py        # main entry: audio + lyrics -> short.mp4
    captions.py        # Whisper transcription -> timed captions (SRT)
    render.py          # FFmpeg render: 1080x1920, captions, brand overlay
  examples/
    lyrics.txt
  docs/
    setup.md           # Telugu + English setup guide
  CONTRIBUTING.md
  .github/
    ISSUE_TEMPLATE/
```

## Reused from our aj-video-factory repo

Ee ideas manam already aj-video-factory lo build chesam, ikkada reuse chestam:
- Telugu voice: edge-tts neural voices (te-IN-MohanNeural, te-IN-ShrutiNeural, free, no key) with espeak-ng offline fallback; Piper for English.
- QC rails that FAIL the run instead of shipping a broken video: audio QC (min length + loudness), font QC (no tofu boxes for Telugu glyphs), pixel QC (no blank frames).
- Incremental rendering: script-hash manifest so unchanged jobs skip re-render.
- GitHub Actions as the free render farm (6h per-job cap, chunk long videos, schedules pause after 60 days idle - free while GitHub's policy holds).
- Music: local MIDI synth, DRAFT-ONLY until a human approves it per video.
- Telugu font: NotoSansTelugu.

## Contribute

"good first issue" label unna issues tho start cheyandi. Pull requests welcome.
See CONTRIBUTING.md. Questions: open an issue.

## Related repos

- aj-video-factory - our narrated comic video pipeline (private).
- aj-world-ideas - channel ideas, scripts and free resources.

## License

MIT. Uses openai-whisper (MIT) and FFmpeg (LGPL/GPL - see ffmpeg.org).

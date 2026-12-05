"""images.py - free background/thumbnail images for Shorts.

AJ Shorts Maker v0.3. Two engines, both free:
- "gradient": instant branded gradient background with Pillow (always works, CPU).
- "ai": local Stable Diffusion via diffusers (optional, heavy: needs
  pip install diffusers torch; slow but working on CPU).
"""
import argparse
import sys
from pathlib import Path

W, H = 1080, 1920


def _font_covers(font_path: Path, text: str) -> bool:
    """True if the font can render every character of the text (no tofu)."""
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(str(font_path)).getBestCmap()
        return all(ch.isspace() or ord(ch) in cmap for ch in text)
    except Exception:
        return False


# Telugu-capable fonts to try, in order
TELUGU_FONT_CANDIDATES = [
    "fonts/NotoSansTelugu-Variable.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
    "/usr/share/fonts/noto/NotoSansTelugu-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansTelugu-Regular.ttf",
]


def gradient_background(out_path, text: str = "", size=(W, H),
                        top=(20, 20, 60), bottom=(90, 30, 120),
                        font_path: str = None, font_size: int = 90) -> Path:
    """Vertical gradient background with optional centered text. Always works."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.exit("Pillow not installed (pip install Pillow)")

    w, h = size
    img = Image.new("RGB", size)
    for y in range(h):
        t = y / max(h - 1, 1)
        img.paste(tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3)),
                  (0, y, w, y + 1))

    font = None
    if text:
        draw = ImageDraw.Draw(img)
        candidates = ([font_path] if font_path else []) + TELUGU_FONT_CANDIDATES
        for cand in candidates:
            if cand and Path(cand).is_file() and _font_covers(Path(cand), text):
                font = ImageFont.truetype(cand, font_size)
                break
        if font is None:
            # Pillow's default font covers Latin only; use it only if it fits
            try:
                default = ImageFont.load_default()
                default.getbbox(text)
                font = default
            except Exception:
                print("Background text skipped - no font covers it", file=sys.stderr)
                text = ""

    if text and font:
        # simple word wrap
        words, lines, line = text.split(), [], ""
        for word in words:
            trial = (line + " " + word).strip()
            if draw.textlength(trial, font=font) > w * 0.85 and line:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        total_h = len(lines) * (font_size + 16)
        y = (h - total_h) // 2
        for ln in lines:
            tw = draw.textlength(ln, font=font)
            draw.text(((w - tw) / 2, y), ln, font=font, fill="white",
                      stroke_width=3, stroke_fill="black")
            y += font_size + 16

    out_path = Path(out_path)
    img.save(str(out_path))
    return out_path


def ai_image(prompt: str, out_path, size=(W, H), model: str = "stabilityai/sd-turbo",
             steps: int = 4) -> Path:
    """Local AI image with Stable Diffusion Turbo (CPU-slow but free)."""
    try:
        import torch  # noqa: F401
        from diffusers import AutoPipelineForText2Image
    except ImportError:
        sys.exit("AI images need: pip install diffusers torch transformers accelerate\n"
                 "(CPU works but is slow. Or use --engine gradient for an instant background.)")
    pipe = AutoPipelineForText2Image.from_pretrained(
        model, torch_dtype=torch.float32, safety_checker=None)
    img = pipe(prompt, num_inference_steps=steps, guidance_scale=0.0,
               width=size[0], height=size[1]).images[0]
    out_path = Path(out_path)
    img.save(str(out_path))
    return out_path


def main():
    p = argparse.ArgumentParser(
        description="Free background/thumbnail images for Shorts (gradient always works, AI optional)."
    )
    p.add_argument("--engine", choices=["gradient", "ai"], default="gradient")
    p.add_argument("--prompt", help="AI image prompt (engine=ai)")
    p.add_argument("--text", help="Text drawn on the gradient background")
    p.add_argument("--out", default="background.png")
    p.add_argument("--font", help="Font file for the background text (Telugu: NotoSansTelugu)")
    p.add_argument("--steps", type=int, default=4, help="AI diffusion steps (default: 4)")
    args = p.parse_args()

    if args.engine == "ai":
        if not args.prompt:
            sys.exit("Give --prompt for the AI image")
        out = ai_image(args.prompt, args.out, steps=args.steps)
    else:
        out = gradient_background(args.out, text=args.text or "", font_path=args.font)
    print(f"Image written: {out}")


if __name__ == "__main__":
    main()

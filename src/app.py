"""app.py - simple web UI for AJ Shorts Maker.

Free and CPU-only: Flask wraps pipeline.py. Run: python src/app.py
then open http://127.0.0.1:5000
"""
import sys
import threading
import traceback
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from flask import Flask, request, render_template_string, send_file, jsonify
except ImportError:
    sys.exit("Flask not installed. Run: pip install -r requirements.txt")

from pipeline import audio_duration_seconds, lyrics_to_srt  # noqa: E402
from captions import transcribe  # noqa: E402
from render import render, load_style  # noqa: E402
from voice import synthesize  # noqa: E402
from qc import check_audio, QCError  # noqa: E402
from images import gradient_background  # noqa: E402

app = Flask(__name__)
WORK = Path("work")
WORK.mkdir(exist_ok=True)
JOBS = {}  # job_id -> {"status": ..., "out": ..., "error": ...}

PAGE = """<!doctype html>
<title>AJ Shorts Maker</title>
<meta name=viewport content="width=device-width, initial-scale=1">
<style>
 body{font-family:sans-serif;max-width:640px;margin:2em auto;padding:0 1em;background:#141428;color:#eee}
 input,select,textarea,button{width:100%;padding:.6em;margin:.3em 0;font-size:1em;box-sizing:border-box}
 button{background:#7b2ff7;color:#fff;border:0;border-radius:6px;cursor:pointer}
 #status{white-space:pre-wrap;margin-top:1em}
 a{color:#9cf}
</style>
<h2>AJ Shorts Maker</h2>
<p>Telugu text -> narrated, captioned 1080x1920 Short. Free, no API keys.</p>
<form id=f>
 <textarea name=lyrics rows=6 placeholder="Lyrics / text (Telugu or English)" required></textarea>
 <select name=language>
  <option value=te>Telugu (female voice)</option>
  <option value=te-male>Telugu (male voice)</option>
  <option value=en>English</option>
 </select>
 <input name=out placeholder="Output name (short.mp4)" value="short.mp4">
 <label style="display:block;font-size:.95em"><input type=checkbox name=bg checked style="width:auto"> Gradient background with first line</label>
 <button>Render Short</button>
</form>
<div id=status></div>
<script>
const f=document.getElementById('f'),s=document.getElementById('status');
f.onsubmit=async e=>{
 e.preventDefault();s.textContent='Starting...';
 const r=await fetch('/render',{method:'POST',body:new FormData(f)});
 const j=await r.json();
 if(!j.job){s.textContent='Error: '+(j.error||'?');return}
 const t=setInterval(async()=>{
  const q=await(await fetch('/status/'+j.job)).json();
  if(q.status==='done'){clearInterval(t);
   s.innerHTML='Done! <a href="/download/'+j.job+'">Download '+q.out+'</a>'}
  else if(q.status==='error'){clearInterval(t);s.textContent='Failed: '+q.error}
  else s.textContent='Working... (voice + captions + render, a few minutes on CPU)';
 },2000);
};
</script>
"""


def run_job(job_id: str, lyrics: str, language: str, out_name: str, use_bg: bool):
    job = JOBS[job_id]
    try:
        job_dir = WORK / job_id
        job_dir.mkdir(exist_ok=True)
        lyrics_path = job_dir / "lyrics.txt"
        lyrics_path.write_text(lyrics, encoding="utf-8")

        audio = synthesize(lyrics, language=language,
                           out_path=str(job_dir / "voice.mp3"))
        check_audio(audio)
        srt = job_dir / "captions.srt"
        lyrics_to_srt(lyrics_path, audio_duration_seconds(Path(audio)), srt)

        out = job_dir / (out_name or "short.mp4")
        if use_bg:
            first_line = next((l.strip() for l in lyrics.splitlines() if l.strip()), "")
            bg = gradient_background(str(job_dir / "bg.png"), text=first_line)
            render(audio, srt_path=srt, out_path=str(out), background=str(bg),
                   style=load_style(None))
        else:
            render(audio, srt_path=srt, out_path=str(out), style=load_style(None))
        job["status"] = "done"
        job["out"] = out.name
    except (QCError, SystemExit) as e:
        job["status"] = "error"
        job["error"] = str(e)
    except Exception:
        job["status"] = "error"
        job["error"] = traceback.format_exc(limit=3)


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/render", methods=["POST"])
def start_render():
    lyrics = (request.form.get("lyrics") or "").strip()
    if not lyrics:
        return jsonify({"error": "Give some lyrics or text"}), 400
    job_id = uuid.uuid4().hex[:8]
    JOBS[job_id] = {"status": "running", "out": None, "error": None}
    threading.Thread(
        target=run_job,
        args=(job_id, lyrics, request.form.get("language", "te"),
              request.form.get("out", "short.mp4"),
              request.form.get("bg") == "on"),
        daemon=True).start()
    return jsonify({"job": job_id})


@app.route("/status/<job_id>")
def status(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"status": "error", "error": "unknown job"}), 404
    return jsonify(job)


@app.route("/download/<job_id>")
def download(job_id):
    job = JOBS.get(job_id)
    if not job or job["status"] != "done":
        return "not ready", 404
    return send_file((WORK / job_id / job["out"]).resolve(), as_attachment=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)

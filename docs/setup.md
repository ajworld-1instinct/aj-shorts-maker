# Setup guide / సెటప్ గైడ్

## English
1. Install Python 3.10 or newer (python.org).
2. Install FFmpeg:
   - Windows: download from gyan.dev or `winget install ffmpeg`
   - Ubuntu/Debian: `sudo apt install ffmpeg`
   - macOS: `brew install ffmpeg`
3. Clone this repo and install Python packages:
   ```
   pip install -r requirements.txt
   ```
4. First run (downloads the Whisper model once, then works offline):
   ```
   python src/captions.py examples/song.wav --language te
   ```

CPU is enough. The "base" model is a good start; "tiny" is faster but less accurate, "small" is better but slower.

## తెలుగు
1. Python 3.10+ install cheskondi.
2. FFmpeg install cheskondi (Windows: winget install ffmpeg).
3. `pip install -r requirements.txt`
4. `python src/captions.py examples/song.wav --language te`
Laptop CPU chalu. GPU avasaram ledu.

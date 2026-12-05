import json, os, subprocess, tempfile
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()
transcriptions = {}


BASE_DIR = Path(__file__).resolve().parent

for video in Path("videos_referencia").rglob("*.mp4"):
    creator = video.parent.name
    print(f"{creator}/{video.name}")
    audio = tempfile.mktemp(suffix=".mp3")
    try:
        subprocess.run(
            ["ffmpeg", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k", audio, "-y"],
            check=True, capture_output=True,
        )
        with open(audio, "rb") as f:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3", file=f, response_format="text"
            )
        transcriptions.setdefault(creator, []).append({"video": video.name, "transcription": text})
    finally:
        if os.path.exists(audio):
            os.remove(audio)

with open(BASE_DIR / "transcriptions.json", "w", encoding="utf-8") as f:
    json.dump(transcriptions, f, ensure_ascii=False, indent=2)

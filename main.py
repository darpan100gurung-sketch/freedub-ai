from pathlib import Path
from uuid import uuid4
import sqlite3, subprocess, json
from datetime import datetime, timezone

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
UPLOADS = DATA / "uploads"
DB = DATA / "freedub.sqlite3"
FRONTEND = BASE / "frontend"
MAX_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB starter limit
MAX_SECONDS = 60 * 60
ALLOWED = {".mp4", ".mov", ".mkv", ".webm"}

DATA.mkdir(exist_ok=True)
UPLOADS.mkdir(exist_ok=True)

app = FastAPI(title="FreeDub AI", version="0.1.0")
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            stored_path TEXT NOT NULL,
            target_language TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            message TEXT NOT NULL
        )""")
init_db()


def get_duration(path: Path):
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, timeout=30, check=True
        )
        return float(result.stdout.strip())
    except FileNotFoundError:
        raise HTTPException(500, "FFmpeg/ffprobe is not installed on the server.")
    except Exception:
        raise HTTPException(400, "Could not read video metadata. Check the video file.")


@app.get("/", response_class=HTMLResponse)
def home():
    return (FRONTEND / "index.html").read_text(encoding="utf-8")


@app.get("/api/languages")
def languages():
    # UI list only. Real support depends on the selected ASR/translation/TTS models.
    return {"languages": [
        {"code":"en","name":"English"},{"code":"ne","name":"Nepali"},
        {"code":"hi","name":"Hindi"},{"code":"ja","name":"Japanese"},
        {"code":"ko","name":"Korean"},{"code":"zh","name":"Chinese"},
        {"code":"es","name":"Spanish"},{"code":"fr","name":"French"},
        {"code":"de","name":"German"},{"code":"pt","name":"Portuguese"},
        {"code":"ar","name":"Arabic"},{"code":"it","name":"Italian"},
        {"code":"ru","name":"Russian"},{"code":"tr","name":"Turkish"},
        {"code":"id","name":"Indonesian"},{"code":"th","name":"Thai"},
        {"code":"vi","name":"Vietnamese"},{"code":"bn","name":"Bengali"},
        {"code":"ur","name":"Urdu"},{"code":"ta","name":"Tamil"}
    ], "note":"These are selectable examples, not a guarantee that every model supports them."}


@app.post("/api/jobs")
async def create_job(file: UploadFile = File(...), target_language: str = "en"):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, "Upload MP4, MOV, MKV or WEBM video.")
    job_id = uuid4().hex
    dest = UPLOADS / f"{job_id}{suffix}"
    size = 0
    try:
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "File exceeds the 2 GB starter upload limit.")
                out.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)
        raise

    duration = get_duration(dest)
    if duration > MAX_SECONDS:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "Video is longer than the 1-hour limit.")
    now = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        conn.execute(
            "INSERT INTO jobs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (job_id, file.filename, str(dest), target_language, "queued",
             now, "Upload complete. Dubbing engine is not connected yet.")
        )
    return {"job_id": job_id, "status": "queued",
            "duration_seconds": round(duration, 2),
            "message": "Video uploaded. Connect an ASR + translation + TTS worker to process it."}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    with db() as conn:
        row = conn.execute("SELECT id, filename, target_language, status, created_at, message "
                           "FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Job not found.")
    return dict(row)


@app.get("/api/health")
def health():
    return {"ok": True, "app": "FreeDub AI", "payments": "disabled"}

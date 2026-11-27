# FreeDub AI — starter project

A free-user-plan starter for an AI video dubbing website.

## Important reality check
This is a runnable upload/job-management starter, not a finished multilingual dubbing engine.
One-hour video dubbing, 50+ language translation/TTS, voice cloning and 1080p export require substantial CPU/GPU resources and model/provider integrations. "Free for users" does not make hosting or inference free. Do not promise unlimited one-hour processing until capacity and model licences are tested.

## Requirements
- Python 3.10+
- FFmpeg installed and available on PATH
- pip install -r backend/requirements.txt

## Run
From the project folder:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```
Open http://127.0.0.1:8000

## Included
- Responsive upload dashboard
- SQLite user/job records
- Upload validation and 1-hour duration check (requires ffprobe)
- Job status API
- Payment/subscription code intentionally omitted

## Production work still required
1. Add secure authentication (hashed passwords, sessions/JWT, rate limits).
2. Add a worker queue (Redis + Celery/RQ) so long jobs survive web restarts.
3. Integrate licensed ASR, translation, TTS and optional consent-based voice cloning models.
4. Add object storage, malware scanning, quotas, deletion controls and monitoring.
5. Deploy on a GPU-capable host; local free tiers generally cannot handle hour-long jobs reliably.

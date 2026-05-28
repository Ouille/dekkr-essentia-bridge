import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import queue_manager
import analyzer as _analyzer
from queue_manager import AnalysisEntry

VERSION = "1.0.0"
MAX_FILE_BYTES = 500 * 1024 * 1024  # 500 MB

_on_analyze_start = None
_on_analyze_end = None


def set_callbacks(on_start=None, on_end=None) -> None:
    global _on_analyze_start, _on_analyze_end
    _on_analyze_start = on_start
    _on_analyze_end = on_end


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="DekkR Essentia Bridge (Lite)", version=VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "version": VERSION, "engine": "librosa"}


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    content = await file.read()

    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (max 500 MB)")

    filename = file.filename or "track.mp3"

    await queue_manager.acquire()
    if _on_analyze_start:
        _on_analyze_start()

    t0 = time.monotonic()
    try:
        result = await asyncio.get_event_loop().run_in_executor(
            None, _analyzer.analyze, content, filename
        )
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        queue_manager.log_analysis(AnalysisEntry(
            filename=filename,
            duration_ms=elapsed_ms,
            bpm=result.get("bpm", 0.0),
            key=result.get("key", "?"),
        ))
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur d'analyse : {exc}") from exc
    finally:
        queue_manager.release()
        if _on_analyze_end:
            _on_analyze_end()

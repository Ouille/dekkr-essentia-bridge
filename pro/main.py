"""
DekkR Essentia Bridge — variante Pro (Essentia via Docker)
Licence : AGPL-3.0
"""

import os
import numpy as np
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import tempfile

from analyzer import analyze_audio

MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB
VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        import essentia.standard as es
        dummy = np.random.randn(22050).astype(np.float32) * 0.01
        es.KeyExtractor(sampleRate=22050)(dummy)
        es.RhythmExtractor2013(method="multifeature", sampleRate=22050)(dummy)
        print("[startup] Essentia warmup OK")
    except Exception as e:
        print(f"[startup] Essentia warmup skip: {e}")
    yield


app = FastAPI(
    title="DekkR Essentia Bridge (Pro)",
    version=VERSION,
    license_info={"name": "AGPL-3.0"},
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION, "engine": "essentia"}


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (max 500 MB)")

    suffix = "." + (file.filename or "audio.mp3").rsplit(".", 1)[-1]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = analyze_audio(tmp_path)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur d'analyse : {str(e)}")
    finally:
        os.unlink(tmp_path)

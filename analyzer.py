import os
import tempfile
import time
import numpy as np
from camelot import to_camelot

VERSION = 2
SAMPLE_RATE = 44100


def analyze(audio_bytes: bytes, filename: str) -> dict:
    """
    Analyse un fichier audio et retourne un dict compatible RemoteAnalysis.
    Import Essentia ici pour éviter le chargement lent au démarrage.
    """
    from essentia.standard import (
        MonoLoader,
        RhythmExtractor2013,
        KeyExtractor,
        Danceability,
    )

    suffix = os.path.splitext(filename)[1].lower() or ".mp3"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name

    try:
        audio = MonoLoader(filename=tmp_path, sampleRate=SAMPLE_RATE)()

        # BPM + beats
        bpm, beats, bpm_confidence, _, _ = RhythmExtractor2013()(audio)

        # Tonalité
        key, scale, key_confidence = KeyExtractor()(audio)
        camelot = to_camelot(key, scale)

        # Loudness RMS en dB
        rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
        loudness_rms_db = float(20.0 * np.log10(max(rms, 1e-9)))

        # Danceability (0–3)
        danceability, _ = Danceability()(audio)

        duration = len(audio) / SAMPLE_RATE

        cue_points = _detect_cue_points(audio, beats)

        return {
            "key": camelot,
            "key_raw": key,
            "key_scale": scale,
            "key_confidence": round(float(key_confidence), 4),
            "bpm": round(float(bpm), 2),
            "bpm_confidence": round(float(bpm_confidence), 4),
            "beats": [round(float(b), 4) for b in beats],
            "loudness_rms_db": round(loudness_rms_db, 2),
            "danceability": round(float(danceability), 4),
            "cue_points": cue_points,
            "duration": round(float(duration), 3),
            "analysis_version": VERSION,
            "engine": "essentia",
        }
    finally:
        os.unlink(tmp_path)


def _detect_cue_points(audio: np.ndarray, beats: np.ndarray) -> list[dict]:
    """
    Détection heuristique des cue points via analyse d'énergie RMS par frame.
    Détecte intro, drops (hausse énergie), breaks (baisse énergie), outro.
    """
    if len(beats) < 8:
        return []

    hop = 512
    frame_size = 2048
    duration = len(audio) / SAMPLE_RATE

    # Énergie RMS par frame
    n_frames = (len(audio) - frame_size) // hop
    energies = np.array([
        float(np.sqrt(np.mean(audio[i * hop: i * hop + frame_size].astype(np.float64) ** 2)))
        for i in range(n_frames)
    ])
    max_e = energies.max()
    if max_e < 1e-9:
        return []
    energies_norm = energies / max_e

    beat_interval = float(np.mean(np.diff(beats)))

    def energy_at(t: float) -> float:
        idx = int(t * SAMPLE_RATE / hop)
        window = energies_norm[max(0, idx - 20): min(len(energies_norm), idx + 20)]
        return float(np.mean(window)) if len(window) > 0 else 0.0

    def snap(t: float) -> tuple[float, float, bool]:
        diffs = np.abs(beats - t)
        best_idx = int(np.argmin(diffs))
        snapped = float(beats[best_idx])
        close = abs(snapped - t) < beat_interval * 0.25
        return (snapped if close else t, t, close)

    cues: list[dict] = []

    # Intro
    pos, pos_raw, snapped = snap(float(beats[0]))
    cues.append(_cue(pos, pos_raw, snapped, "intro", 0.75, duration, 0.0, energy_at(pos + 4.0)))

    # Changements d'énergie structurels (chunks de 8 barres)
    bars = beat_interval * 4
    chunk = bars * 8
    prev_e = energy_at(float(beats[0]) + 2.0)
    t = float(beats[0]) + chunk

    while t < duration - chunk:
        curr_e = energy_at(t)
        delta = curr_e - prev_e
        if abs(delta) > 0.22:
            cue_type = "drop" if delta > 0 else "break"
            conf = min(0.95, 0.50 + abs(delta))
            pos, pos_raw, snapped = snap(t)
            cues.append(_cue(pos, pos_raw, snapped, cue_type, conf, duration,
                             energy_at(t - 2.0), energy_at(t + 2.0)))
            prev_e = curr_e
            t += chunk * 0.75
        else:
            prev_e = curr_e
            t += chunk * 0.5

    # Outro : derniers 16 beats si l'énergie décroît
    if len(beats) >= 16:
        t_outro = float(beats[-16])
        e_before = energy_at(t_outro - 4.0)
        e_after = energy_at(t_outro + 4.0)
        if e_after < e_before * 0.80:
            pos, pos_raw, snapped = snap(t_outro)
            cues.append(_cue(pos, pos_raw, snapped, "outro", 0.70, duration, e_before, e_after))

    cues.sort(key=lambda c: c["position"])
    return cues


def _cue(
    position: float, position_raw: float, snapped: bool,
    cue_type: str, confidence: float, total_duration: float,
    energy_before: float, energy_after: float,
) -> dict:
    return {
        "position": round(position, 3),
        "position_raw": round(position_raw, 3),
        "snapped": snapped,
        "type": cue_type,
        "confidence": round(confidence, 3),
        "duration": round(total_duration - position, 3),
        "energyBefore": round(energy_before, 3),
        "energyAfter": round(energy_after, 3),
    }

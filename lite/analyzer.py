import os
import tempfile
import numpy as np
import librosa
from scipy.ndimage import gaussian_filter1d
from camelot import to_camelot

VERSION = 2
SAMPLE_RATE = 22050

# Krumhansl-Schmuckler key profiles
_MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_KEYS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

MIN_DIST_SEC = 16
NOVELTY_THRESHOLD = 0.25
DROP_RATIO = 1.35
BREAK_RATIO = 0.65
BUILDUP_WINDOW_SEC = 12
ENERGY_WINDOW_SEC = 4
BEAT_SNAP_SEC = 0.25


def analyze(audio_bytes: bytes, filename: str) -> dict:
    suffix = os.path.splitext(filename)[1].lower() or ".mp3"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name

    try:
        audio, sr = librosa.load(tmp_path, sr=SAMPLE_RATE, mono=True)
        duration = len(audio) / sr

        # BPM + beats — approche 2 étapes optimisée musique électronique 95-190 BPM
        hop_length = 512
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr, hop_length=hop_length)

        # Étape 1 : estimation tempo global via médiane (robuste aux transitions et breaks)
        bpm = float(librosa.feature.tempo(
            onset_envelope=onset_env, sr=sr,
            hop_length=hop_length,
            aggregate=np.median,
        )[0])

        # Normaliser dans la plage 95-190 BPM (électro)
        while bpm < 95 and bpm > 0:
            bpm *= 2
        while bpm > 190:
            bpm /= 2

        # Étape 2 : positions des beats avec ce BPM comme prior
        # tightness=80 (défaut 100) : tolère mieux les légères variations de tempo
        _, beat_frames = librosa.beat.beat_track(
            onset_envelope=onset_env, sr=sr,
            hop_length=hop_length,
            start_bpm=bpm,
            tightness=80,
        )
        beats = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop_length)

        if len(beats) > 1:
            intervals = np.diff(beats)
            bpm_confidence = float(1.0 - float(np.minimum(np.std(intervals) / (np.mean(intervals) + 1e-9), 1.0)))
        else:
            bpm_confidence = 0.5

        # Tonalité — Krumhansl-Schmuckler sur chroma CQT
        chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)
        chroma_mean = np.mean(chroma, axis=1)

        best_corr = -2.0
        best_key = 'C'
        best_scale = 'major'

        for i, key_name in enumerate(_KEYS):
            for scale, profile in [('major', _MAJOR_PROFILE), ('minor', _MINOR_PROFILE)]:
                shifted = np.roll(profile, i)
                corr = float(np.corrcoef(chroma_mean, shifted)[0, 1])
                if corr > best_corr:
                    best_corr = corr
                    best_key = key_name
                    best_scale = scale

        key_confidence = max(0.0, min(1.0, (best_corr + 1.0) / 2.0))
        camelot = to_camelot(best_key, best_scale)

        # Loudness RMS
        rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
        loudness_rms_db = float(20.0 * np.log10(max(rms, 1e-9)))

        # Danceability : régularité des onsets (approximation)
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        onset_mean = float(np.mean(onset_env))
        danceability = float(np.clip(onset_mean / 10.0, 0.0, 3.0))

        cue_points = _detect_cue_points(audio, sr, beats)

        return {
            "key":              camelot,
            "key_raw":          best_key,
            "key_scale":        best_scale,
            "key_confidence":   round(key_confidence, 4),
            "bpm":              round(bpm, 2),
            "bpm_confidence":   round(bpm_confidence, 4),
            "beats":            [round(float(b), 4) for b in beats],
            "loudness_rms_db":  round(loudness_rms_db, 2),
            "danceability":     round(danceability, 4),
            "cue_points":       cue_points,
            "duration":         round(float(duration), 3),
            "analysis_version": VERSION,
            "engine":           "librosa",
        }
    finally:
        os.unlink(tmp_path)


def _detect_cue_points(audio: np.ndarray, sr: int, beats: np.ndarray) -> list[dict]:
    duration = len(audio) / sr
    if duration < 20 or len(beats) < 8:
        return []

    hop_length = 512
    frames_per_sec = max(1, sr // hop_length)
    n_secs = int(duration)

    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13, hop_length=hop_length)
    norms = np.linalg.norm(mfcc, axis=0, keepdims=True)
    norms[norms == 0] = 1
    mfcc_norm = mfcc / norms

    rms_frames = librosa.feature.rms(y=audio, hop_length=hop_length)[0]

    n_frames = mfcc_norm.shape[1]
    mfcc_secs = []
    rms_secs = []

    for sec in range(n_secs):
        start = sec * frames_per_sec
        end = min(start + frames_per_sec, n_frames)
        if start < end:
            mfcc_secs.append(np.mean(mfcc_norm[:, start:end], axis=1))
            rms_secs.append(float(np.mean(rms_frames[start:end])))

    n = len(mfcc_secs)
    if n < 8:
        return []

    mfcc_matrix = np.array(mfcc_secs)
    rms_array = np.array(rms_secs)

    w = 3
    novelty = np.zeros(n)
    for t in range(w, n - w):
        before = np.mean(mfcc_matrix[t - w:t], axis=0)
        after = np.mean(mfcc_matrix[t:t + w], axis=0)
        novelty[t] = float(np.linalg.norm(after - before))

    novelty_smooth = gaussian_filter1d(novelty, sigma=3)
    max_n = novelty_smooth.max()
    if max_n > 0:
        novelty_smooth /= max_n

    candidates = []
    last = -MIN_DIST_SEC
    for t in range(1, n - 1):
        if (novelty_smooth[t] > novelty_smooth[t - 1] and
                novelty_smooth[t] > novelty_smooth[t + 1] and
                novelty_smooth[t] > NOVELTY_THRESHOLD and
                t - last >= MIN_DIST_SEC):
            candidates.append(t)
            last = t

    if not candidates:
        return []

    mean_rms = float(rms_array.mean())
    ew = ENERGY_WINDOW_SEC
    bw = BUILDUP_WINDOW_SEC

    def mean_range(arr, a, b):
        a, b = max(0, int(a)), min(len(arr), int(b))
        return float(arr[a:b].mean()) if a < b else 0.0

    def snap_to_beat(pos_sec: float) -> float:
        if len(beats) == 0:
            return pos_sec
        idx = int(np.argmin(np.abs(beats - pos_sec)))
        if abs(beats[idx] - pos_sec) <= BEAT_SNAP_SEC:
            return round(float(beats[idx]), 3)
        return pos_sec

    cue_points = []
    for ci, t in enumerate(candidates):
        pos_sec = float(t)
        pos_snap = snap_to_beat(pos_sec)
        rel = pos_sec / n

        e_before = mean_range(rms_array, t - ew, t)
        e_after = mean_range(rms_array, t, t + ew)
        conf = round(float(novelty_smooth[t]), 3)

        if rel < 0.15 and e_before < mean_rms * 0.6:
            ctype = "intro"
        elif rel > 0.82 and e_after < e_before * 0.75:
            ctype = "outro"
        elif e_after > e_before * DROP_RATIO:
            ctype = "drop"
        elif e_after < e_before * BREAK_RATIO:
            ctype = "break"
        else:
            e_earlier = mean_range(rms_array, t - bw, t - ew)
            ctype = "buildup" if e_earlier < e_before * 0.75 and e_after >= e_before * 0.9 else "drop"

        next_pos = float(candidates[ci + 1]) if ci < len(candidates) - 1 else float(n)

        cue_points.append({
            "position":     pos_snap,
            "position_raw": round(pos_sec, 2),
            "snapped":      pos_snap != pos_sec,
            "type":         ctype,
            "confidence":   conf,
            "duration":     round(next_pos - pos_sec, 2),
            "energyBefore": round(e_before, 6),
            "energyAfter":  round(e_after, 6),
        })

    return cue_points

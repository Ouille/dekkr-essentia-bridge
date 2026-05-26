# Table Camelot wheel — indice 0=C, 1=C#/Db, ..., 11=B
# Correspond exactement à la table dans keyAnalyzer.ts de DekkR
_TABLE = [
    {"major": "8B",  "minor": "5A" },  # C  / Am
    {"major": "3B",  "minor": "12A"},  # C# / A#m
    {"major": "10B", "minor": "7A" },  # D  / Bm
    {"major": "5B",  "minor": "2A" },  # Eb / Cm
    {"major": "12B", "minor": "9A" },  # E  / C#m
    {"major": "7B",  "minor": "4A" },  # F  / Dm
    {"major": "2B",  "minor": "11A"},  # F# / Ebm
    {"major": "9B",  "minor": "6A" },  # G  / Em
    {"major": "4B",  "minor": "1A" },  # Ab / Fm
    {"major": "11B", "minor": "8A" },  # A  / F#m
    {"major": "6B",  "minor": "3A" },  # Bb / Gm
    {"major": "1B",  "minor": "10A"},  # B  / G#m
]

_KEY_TO_INDEX: dict[str, int] = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
    "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}


def to_camelot(key: str, scale: str) -> str:
    """Convertit (key, scale) Essentia en notation Camelot. Ex: ('C', 'major') → '8B'."""
    idx = _KEY_TO_INDEX.get(key)
    if idx is None:
        return "?"
    mode = "major" if scale == "major" else "minor"
    return _TABLE[idx][mode]

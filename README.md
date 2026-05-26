# DekkR Essentia Bridge

App desktop légère qui fait tourner [Essentia](https://essentia.upf.edu/) en local
et fournit des analyses audio à [DekkR](https://github.com/your-org/dekkr) — sans cold start, sans internet, sans limite de taille.

## Installation

1. Téléchargez `dekkr-essentia-bridge.exe` depuis [GitHub Releases](../../releases)
2. Double-cliquez pour lancer
3. Une icône verte apparaît dans la barre système (en bas à droite)
4. DekkR détecte automatiquement l'app et affiche `LOCAL` dans sa toolbar

L'app démarre automatiquement avec Windows.

## Fonctionnement

- Expose une API REST sur `http://localhost:7430`
- Analyse : BPM, tonalité (Camelot), beatgrid, loudness, danceability, cue points
- DekkR teste localhost en priorité — si absent, bascule sur le backend cloud

## API

```
GET  /health   → {"status": "ok", "version": "1.0.0"}
POST /analyze  → multipart/form-data (file=<audio>)
```

## Build

> **Prérequis :** Python **3.10** (Essentia ne supporte pas Python 3.11+ sur Windows)

```bash
pip install -r requirements.txt pyinstaller
pyinstaller build.spec
# → dist/dekkr-essentia-bridge.exe
```

## Licence

[AGPL-3.0](LICENSE) — obligation légale liée à Essentia.
DekkR (l'app web) reste propriétaire — la communication HTTP entre les deux processus
n'entraîne aucune contamination de licence.

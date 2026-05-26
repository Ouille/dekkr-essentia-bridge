"""Test rapide du serveur — sans Essentia."""
import sys
import threading
import time
import urllib.request
import json

import uvicorn
import queue_manager
import server as _server

PORT = 7431  # port différent pour éviter conflits


def run_server():
    queue_manager.init_semaphore(2)
    config = uvicorn.Config(
        app=_server.app,
        host="127.0.0.1",
        port=PORT,
        log_level="warning",
    )
    srv = uvicorn.Server(config)
    srv.run()


t = threading.Thread(target=run_server, daemon=True)
t.start()

# Attendre que le serveur démarre
for _ in range(30):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1)
        break
    except Exception:
        time.sleep(0.2)

# Test /health
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
        data = json.loads(r.read())
        assert data["status"] == "ok", f"Attendu 'ok', reçu: {data}"
        assert "version" in data
        print(f"[OK] GET /health -> {data}")
except Exception as e:
    print(f"[FAIL] /health: {e}")
    sys.exit(1)

# Test /analyze sans fichier → 422
import urllib.error
req = urllib.request.Request(
    f"http://127.0.0.1:{PORT}/analyze",
    data=b"",
    method="POST",
)
try:
    urllib.request.urlopen(req, timeout=5)
    print("[FAIL] /analyze sans fichier aurait du renvoyer 422")
    sys.exit(1)
except urllib.error.HTTPError as e:
    assert e.code == 422, f"Attendu 422, recu {e.code}"
    print(f"[OK] POST /analyze sans fichier -> HTTP 422 (validation OK)")

print("\nTous les tests passent.")

"""
DekkR Essentia Bridge — point d'entrée.

Architecture :
- Thread daemon : uvicorn (FastAPI) sur localhost:{port}
- Thread principal : pystray (icône tray Windows) — bloquant
"""

import os
import sys
import threading
import time

import uvicorn

from config import load_config, set_autostart
import queue_manager
import server as _server
from tray import TrayIcon
from window import open_status_window


def _start_server(cfg) -> threading.Thread:
    queue_manager.init_semaphore(cfg.max_workers)

    uv_config = uvicorn.Config(
        app=_server.app,
        host="127.0.0.1",
        port=cfg.port,
        log_level="warning",
        log_config=None,   # évite AttributeError isatty() quand stdout=None (PyInstaller)
        loop="asyncio",
    )
    uv_server = uvicorn.Server(uv_config)

    t = threading.Thread(target=uv_server.run, daemon=True, name="uvicorn")
    t.start()

    # Attendre que le serveur soit prêt (max 10s)
    for _ in range(100):
        if uv_server.started:
            break
        time.sleep(0.1)

    return t, uv_server


def main() -> None:
    cfg = load_config()

    if cfg.autostart:
        set_autostart(True)

    tray: TrayIcon | None = None

    def on_analyze_start():
        if tray:
            tray.set_state("analyzing")

    def on_analyze_end():
        if tray:
            active = queue_manager.get_active_count()
            tray.set_state("idle" if active == 0 else "analyzing")

    _server.set_callbacks(on_start=on_analyze_start, on_end=on_analyze_end)

    try:
        _, uv_server = _start_server(cfg)
        server_ok = True
    except OSError:
        server_ok = False

    def on_restart():
        nonlocal uv_server, server_ok
        try:
            uv_server.should_exit = True
            time.sleep(1.0)
            _, uv_server = _start_server(cfg)
            if tray:
                tray.set_state("idle")
            server_ok = True
        except OSError:
            if tray:
                tray.set_state("error")
            server_ok = False

    def on_quit():
        try:
            uv_server.should_exit = True
        except Exception:
            pass
        os._exit(0)

    tray = TrayIcon(
        config=cfg,
        on_open_window=lambda: open_status_window(cfg),
        on_restart=on_restart,
        on_quit=on_quit,
    )

    if not server_ok:
        tray.set_state("error")

    tray.run()  # Bloque le thread principal


if __name__ == "__main__":
    main()

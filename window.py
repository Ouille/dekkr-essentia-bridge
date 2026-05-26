import threading
import tkinter as tk
from tkinter import ttk, messagebox
import queue_manager

APP_NAME = "DekkR Essentia Bridge"
VERSION = "1.0.0"

_window_lock = threading.Lock()
_active_window: tk.Tk | None = None


def open_status_window(config) -> None:
    """Ouvre la fenêtre de statut dans un thread dédié (safe depuis le tray)."""
    def _run():
        global _active_window
        with _window_lock:
            if _active_window and _active_window.winfo_exists():
                _active_window.lift()
                return

            root = tk.Tk()
            _active_window = root
            _build_window(root, config)
            root.mainloop()
            _active_window = None

    t = threading.Thread(target=_run, daemon=True)
    t.start()


def _build_window(root: tk.Tk, config) -> None:
    root.title(f"{APP_NAME} — Statut")
    root.geometry("420x340")
    root.resizable(False, False)
    root.configure(bg="#1a1a2e")

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background="#1a1a2e", foreground="#e2e8f0", font=("Segoe UI", 9))
    style.configure("Header.TLabel", font=("Segoe UI", 11, "bold"), foreground="#22c55e")
    style.configure("Sub.TLabel", font=("Segoe UI", 8), foreground="#94a3b8")

    # En-tête
    ttk.Label(root, text=f"⬤  {APP_NAME}", style="Header.TLabel").pack(anchor="w", padx=16, pady=(14, 0))
    active = queue_manager.get_active_count()
    status_text = f"En cours d'analyse : {active}" if active > 0 else f"Actif — port {config.port}"
    ttk.Label(root, text=status_text, style="Sub.TLabel").pack(anchor="w", padx=16, pady=(2, 0))

    ttk.Separator(root, orient="horizontal").pack(fill="x", padx=16, pady=8)

    # Infos version
    info_frame = tk.Frame(root, bg="#1a1a2e")
    info_frame.pack(fill="x", padx=16)
    _info_row(info_frame, "Version", VERSION)
    _info_row(info_frame, "Port", str(config.port))
    _info_row(info_frame, "Workers", str(config.max_workers))

    ttk.Separator(root, orient="horizontal").pack(fill="x", padx=16, pady=8)

    # Log des analyses
    ttk.Label(root, text="Dernières analyses", style="Sub.TLabel").pack(anchor="w", padx=16)

    log_frame = tk.Frame(root, bg="#0f0f23")
    log_frame.pack(fill="both", expand=True, padx=16, pady=(4, 8))

    text = tk.Text(
        log_frame, bg="#0f0f23", fg="#94a3b8", font=("Consolas", 8),
        relief="flat", state="disabled", wrap="none", height=8,
    )
    text.pack(fill="both", expand=True, padx=4, pady=4)

    entries = queue_manager.get_log()
    text.configure(state="normal")
    if entries:
        for e in reversed(entries):
            line = f"{e.timestamp}  {e.bpm:6.1f} BPM  {e.key:>4}  {e.duration_ms:>5}ms  {e.filename}\n"
            text.insert("end", line)
    else:
        text.insert("end", "Aucune analyse effectuée cette session.\n")
    text.configure(state="disabled")

    # Bouton copier logs
    def copy_logs():
        lines = text.get("1.0", "end")
        root.clipboard_clear()
        root.clipboard_append(lines)
        messagebox.showinfo("Copié", "Logs copiés dans le presse-papiers.", parent=root)

    btn_frame = tk.Frame(root, bg="#1a1a2e")
    btn_frame.pack(fill="x", padx=16, pady=(0, 12))
    tk.Button(
        btn_frame, text="Copier les logs", command=copy_logs,
        bg="#1e293b", fg="#94a3b8", relief="flat", font=("Segoe UI", 8),
        padx=8, pady=3, cursor="hand2",
    ).pack(side="right")


def _info_row(parent: tk.Frame, label: str, value: str) -> None:
    row = tk.Frame(parent, bg="#1a1a2e")
    row.pack(fill="x", pady=1)
    tk.Label(row, text=label, bg="#1a1a2e", fg="#64748b", font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
    tk.Label(row, text=value, bg="#1a1a2e", fg="#e2e8f0", font=("Segoe UI", 8), anchor="w").pack(side="left")

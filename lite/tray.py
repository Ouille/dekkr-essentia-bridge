import threading
import pystray
from PIL import Image, ImageDraw

APP_NAME = "DekkR Essentia Bridge"

_COLORS = {
    "idle":      (34, 197, 94),    # vert
    "analyzing": (250, 204, 21),   # jaune/or
    "error":     (239, 68, 68),    # rouge
    "stopped":   (107, 114, 128),  # gris
}


def _make_icon_image(color: tuple) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([8, 8, 56, 56], fill=(*color, 255))
    return img


class TrayIcon:
    def __init__(self, config, on_open_window, on_restart, on_quit):
        self._config = config
        self._on_open_window = on_open_window
        self._on_restart = on_restart
        self._on_quit = on_quit
        self._state = "idle"
        self._port = config.port
        self._icon: pystray.Icon | None = None

    def _build_menu(self) -> pystray.Menu:
        from config import is_autostart_enabled, set_autostart, save_config

        autostart_on = is_autostart_enabled()

        def toggle_autostart(icon, item):
            new_val = not is_autostart_enabled()
            set_autostart(new_val)
            self._config.autostart = new_val
            save_config(self._config)
            self._refresh_menu()

        return pystray.Menu(
            pystray.MenuItem(
                f"{'Actif' if self._state not in ('error','stopped') else 'Erreur'} — port {self._port}",
                None, enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Ouvrir la fenêtre de statut", lambda i, it: self._on_open_window()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Démarrer au démarrage Windows",
                toggle_autostart,
                checked=lambda item: is_autostart_enabled(),
            ),
            pystray.MenuItem("Redémarrer le serveur", lambda i, it: self._on_restart()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quitter", lambda i, it: self._do_quit()),
        )

    def _refresh_menu(self) -> None:
        if self._icon:
            self._icon.menu = self._build_menu()
            self._icon.update_menu()

    def set_state(self, state: str) -> None:
        """state: 'idle' | 'analyzing' | 'error' | 'stopped'"""
        self._state = state
        if self._icon:
            color = _COLORS.get(state, _COLORS["idle"])
            self._icon.icon = _make_icon_image(color)
            self._refresh_menu()

    def _do_quit(self) -> None:
        self.set_state("stopped")
        if self._icon:
            self._icon.stop()
        self._on_quit()

    def run(self) -> None:
        color = _COLORS["idle"]
        self._icon = pystray.Icon(
            APP_NAME,
            icon=_make_icon_image(color),
            title=APP_NAME,
            menu=self._build_menu(),
        )
        self._icon.run()

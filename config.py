import json
import os
import sys
import winreg
from dataclasses import dataclass, asdict

APP_NAME = "dekkr-essentia-bridge"
REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEFAULT_PORT = 7430
DEFAULT_MAX_WORKERS = 2


def _config_path() -> str:
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    folder = os.path.join(appdata, APP_NAME)
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "config.json")


def _exe_path() -> str:
    return sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0])


@dataclass
class Config:
    port: int = DEFAULT_PORT
    max_workers: int = DEFAULT_MAX_WORKERS
    autostart: bool = True


def load_config() -> Config:
    path = _config_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Config(
            port=int(data.get("port", DEFAULT_PORT)),
            max_workers=int(data.get("max_workers", DEFAULT_MAX_WORKERS)),
            autostart=bool(data.get("autostart", True)),
        )
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return Config()


def save_config(cfg: Config) -> None:
    path = _config_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2)


def set_autostart(enabled: bool) -> None:
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_SET_VALUE)
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{_exe_path()}"')
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except OSError:
        pass


def is_autostart_enabled() -> bool:
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return True
    except (FileNotFoundError, OSError):
        return False

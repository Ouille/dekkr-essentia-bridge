import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

MAX_LOG = 20


@dataclass
class AnalysisEntry:
    filename: str
    duration_ms: int
    bpm: float
    key: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


_semaphore: asyncio.Semaphore | None = None
_log: deque[AnalysisEntry] = deque(maxlen=MAX_LOG)
_active_count: int = 0
_on_state_change: list = []


def init_semaphore(max_workers: int) -> None:
    global _semaphore
    _semaphore = asyncio.Semaphore(max_workers)


def register_state_callback(cb) -> None:
    _on_state_change.append(cb)


def _notify() -> None:
    for cb in _on_state_change:
        try:
            cb(_active_count)
        except Exception:
            pass


async def acquire() -> None:
    global _active_count
    if _semaphore is None:
        raise RuntimeError("Semaphore not initialized — call init_semaphore() first")
    await _semaphore.acquire()
    _active_count += 1
    _notify()


def release() -> None:
    global _active_count
    if _semaphore is None:
        return
    _semaphore.release()
    _active_count = max(0, _active_count - 1)
    _notify()


def log_analysis(entry: AnalysisEntry) -> None:
    _log.append(entry)


def get_log() -> list[AnalysisEntry]:
    return list(_log)


def get_active_count() -> int:
    return _active_count

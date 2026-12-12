import asyncio
import ctypes
import queue
import threading
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

# Win32 Virtual-Key codes for Lenovo LOQ 15APH8 Numpad + End + F-keys
VK_MAP: dict[str, int] = {
    "Numpad0": 0x60,
    "Numpad1": 0x61,
    "Numpad2": 0x62,
    "Numpad3": 0x63,
    "Numpad4": 0x64,
    "Numpad5": 0x65,
    "Numpad6": 0x66,
    "Numpad7": 0x67,
    "Numpad8": 0x68,
    "Numpad9": 0x69,
    "End": 0x23,
    "F1": 0x70,
    "F2": 0x71,
    "F3": 0x72,
    "F4": 0x73,
    "F5": 0x74,
    "F6": 0x75,
    "F7": 0x76,
    "F8": 0x77,
    "F9": 0x78,
    "F10": 0x79,
    "F11": 0x7A,
    "F12": 0x7B,
}


class LocalSfxPlayer:
    """Plays MP3 SFX directly to Windows default audio on a single dedicated MCI thread."""

    def __init__(self) -> None:
        self._q: queue.Queue[tuple[str, str]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._running = False
        self._counter = 0

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._worker, name="LiveStageMciSfx", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        try:
            self._q.put_nowait(("quit", ""))
        except Exception:
            pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def play(self, path: Path) -> None:
        if not self._running:
            self.start()
        self._q.put_nowait(("play", str(path)))

    def stop_all(self) -> None:
        if self._running:
            self._q.put_nowait(("stop_all", ""))

    def _worker(self) -> None:
        winmm = ctypes.windll.winmm
        active_aliases: list[str] = []

        def mci(cmd: str) -> int:
            return int(winmm.mciSendStringW(cmd, None, 0, 0))

        while self._running:
            try:
                action, payload = self._q.get(timeout=0.5)
            except queue.Empty:
                continue

            if action == "quit":
                break
            if action == "stop_all":
                for al in active_aliases:
                    mci(f"stop {al}")
                    mci(f"close {al}")
                active_aliases.clear()
                continue
            if action == "play" and payload:
                # Keep at most 4 overlapping clips; close oldest cleanly
                while len(active_aliases) >= 4:
                    old = active_aliases.pop(0)
                    mci(f"stop {old}")
                    mci(f"close {old}")
                self._counter += 1
                alias = f"ls_sfx_{self._counter}"
                rc = mci(f'open "{payload}" type mpegvideo alias {alias}')
                if rc == 0:
                    mci(f"play {alias}")
                    active_aliases.append(alias)

        for al in active_aliases:
            mci(f"stop {al}")
            mci(f"close {al}")


class GlobalHotkeyService:
    """Listens globally for Numpad1-9 / Numpad0 / End (even inside fullscreen games)."""

    def __init__(
        self,
        get_hotkeys: Callable[[], dict[str, str]],
        on_trigger: Callable[[str], Awaitable[None]],
    ) -> None:
        self.get_hotkeys = get_hotkeys
        self.on_trigger = on_trigger
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._running = False

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        if self._running:
            return
        self._loop = loop
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, name="LiveStageHotkeys", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def _poll_loop(self) -> None:
        user32 = ctypes.windll.user32
        was_down: dict[int, bool] = {}

        while self._running:
            try:
                hotkeys = self.get_hotkeys() or {}
                # Check mapped keys (only active bindings)
                for key_name, sfx_name in list(hotkeys.items()):
                    vk = VK_MAP.get(key_name)
                    if not vk or not sfx_name:
                        continue
                    down = bool(user32.GetAsyncKeyState(vk) & 0x8000)
                    prev = was_down.get(vk, False)
                    was_down[vk] = down
                    if down and not prev and self._loop is not None:
                        asyncio.run_coroutine_threadsafe(self.on_trigger(sfx_name), self._loop)
            except Exception:
                pass
            time.sleep(0.025)

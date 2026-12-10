import asyncio
import threading
import time
from typing import Any, Awaitable, Callable


class MicMeterService:
    """Reads live Windows capture peak level (Bonkyo S338 / default mic) on a dedicated COM thread."""

    def __init__(self, get_state: Callable[[], dict[str, Any]], broadcaster: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        self.get_state = get_state
        self.broadcast = broadcaster
        self._task: asyncio.Task | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self.last_level: float = 0.0
        self.talking: bool = False
        self._hold_until: float = 0.0
        self._react_override: str | None = None
        self._react_until: float = 0.0

    def trigger_reaction(self, mode: str, duration_sec: float = 2.4) -> None:
        self._react_override = mode
        self._react_until = time.monotonic() + duration_sec

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._com_worker, name="LiveStageMicMeter", daemon=True)
        self._thread.start()
        self._task = asyncio.create_task(self._broadcast_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)

    def _com_worker(self) -> None:
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import IAudioMeterInformation, IMMDeviceEnumerator

        comtypes.CoInitialize()
        enum = None
        dev = None
        meter = None
        try:
            enum = comtypes.CoCreateInstance(
                comtypes.GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"),
                IMMDeviceEnumerator,
                CLSCTX_ALL,
            )
            while self._running:
                if meter is None:
                    try:
                        col = enum.EnumAudioEndpoints(1, 1)
                        dev = None
                        for i in range(col.GetCount()):
                            cand = col.Item(i)
                            if "f3999e8f" in cand.GetId().lower():
                                dev = cand
                                break
                        if dev is None:
                            dev = enum.GetDefaultAudioEndpoint(1, 0)
                        meter = comtypes.cast(
                            dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None),
                            comtypes.POINTER(IAudioMeterInformation),
                        )
                    except Exception:
                        meter = None
                        time.sleep(1.0)
                        continue
                try:
                    self.last_level = float(meter.GetPeakValue())
                except Exception:
                    meter = None
                    self.last_level = 0.0
                time.sleep(0.035)
        finally:
            meter = None
            dev = None
            enum = None
            comtypes.CoUninitialize()

    async def _broadcast_loop(self) -> None:
        last_sent_talk = None
        last_sent_mode = None
        last_ui_tick = 0.0

        try:
            while self._running:
                now = time.monotonic()
                peak = self.last_level
                st = self.get_state()
                chibi = st.get("chibi", {})
                thresh = float(chibi.get("threshold", 0.045))

                if peak >= thresh:
                    self._hold_until = now + 0.16
                is_talk = now < self._hold_until
                self.talking = is_talk

                eff_mode = str(chibi.get("mode", "auto"))
                if self._react_override and now < self._react_until:
                    eff_mode = self._react_override
                else:
                    self._react_override = None

                if is_talk != last_sent_talk or eff_mode != last_sent_mode or (now - last_ui_tick) > 0.25:
                    last_sent_talk = is_talk
                    last_sent_mode = eff_mode
                    last_ui_tick = now
                    await self.broadcast({
                        "type": "chibi_state",
                        "talking": is_talk,
                        "level": round(peak, 4),
                        "mode": eff_mode,
                        "scale": float(chibi.get("scale", 1.0)),
                    })

                await asyncio.sleep(0.04)
        except asyncio.CancelledError:
            pass

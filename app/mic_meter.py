import asyncio
import threading
import time
from typing import Any, Awaitable, Callable


class MicMeterService:
    """Reads live Windows Core Audio levels for Gijen (Kwon Daegun) & Partner (Suzie) on one COM thread."""

    def __init__(
        self,
        get_state: Callable[[], dict[str, Any]],
        broadcaster: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        self.get_state = get_state
        self.broadcast = broadcaster
        self._task: asyncio.Task | None = None
        self._thread: threading.Thread | None = None
        self._running = False

        # Channel 1: Daegun (host mic Bonkyo S338)
        self.last_level: float = 0.0
        self.talking: bool = False
        self._hold_until: float = 0.0
        self._react_override: str | None = None
        self._react_until: float = 0.0

        # Channel 2: Suzie (partner voice via Discord / WhatsApp / 2nd mic / remote)
        self.suzie_level: float = 0.0
        self.suzie_talking: bool = False
        self._suzie_hold_until: float = 0.0
        self._suzie_react_override: str | None = None
        self._suzie_react_until: float = 0.0
        self._remote_suzie_level: float = 0.0
        self._remote_suzie_until: float = 0.0

        # Cached discovered endpoints & sessions (safe snapshot for API)
        self.discovered_devices: list[dict[str, str]] = []
        self.discovered_apps: list[str] = []

    def trigger_reaction(self, mode: str, duration_sec: float = 2.4, char: str = "daegun") -> None:
        if char == "suzie":
            self._suzie_react_override = mode
            self._suzie_react_until = time.monotonic() + duration_sec
        else:
            self._react_override = mode
            self._react_until = time.monotonic() + duration_sec

    def push_remote_level(self, level: float, ttl_sec: float = 0.35) -> None:
        self._remote_suzie_level = max(0.0, min(1.0, float(level)))
        self._remote_suzie_until = time.monotonic() + ttl_sec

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
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation, IMMDeviceEnumerator

        comtypes.CoInitialize()
        enum = None
        host_meter = None
        partner_cap_meter = None
        partner_cap_key = None
        partner_sessions: list[Any] = []
        last_scan = 0.0

        try:
            enum = comtypes.CoCreateInstance(
                comtypes.GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"),
                IMMDeviceEnumerator,
                CLSCTX_ALL,
            )
            while self._running:
                now = time.monotonic()
                st = self.get_state()
                suzie_cfg = st.get("chibi_suzie", {})
                suzie_src = str(suzie_cfg.get("source", "discord"))

                # 1. Host Mic (Bonkyo S338 -> fallback default capture)
                if host_meter is None:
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
                        host_meter = comtypes.cast(
                            dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None),
                            comtypes.POINTER(IAudioMeterInformation),
                        )
                    except Exception:
                        host_meter = None

                if host_meter is not None:
                    try:
                        self.last_level = float(host_meter.GetPeakValue())
                    except Exception:
                        host_meter = None
                        self.last_level = 0.0
                else:
                    self.last_level = 0.0

                # 2. Periodic scan of capture devices & active audio sessions (every 1.6s)
                if now - last_scan > 1.6 or (suzie_src.startswith("device:") and suzie_src != partner_cap_key):
                    last_scan = now
                    try:
                        dev_list: list[dict[str, str]] = []
                        col = enum.EnumAudioEndpoints(1, 1)
                        # Also query friendly names via AudioUtilities if needed; keep fast & resilient
                        all_devs = {d.id.lower(): d.FriendlyName for d in AudioUtilities.GetAllDevices() if getattr(d, "id", None)}
                        for i in range(col.GetCount()):
                            cand = col.Item(i)
                            did = cand.GetId()
                            fname = all_devs.get(did.lower(), did)
                            dev_list.append({"id": did, "name": str(fname)})
                        self.discovered_devices = dev_list
                    except Exception:
                        pass

                    # Secondary capture device meter (when suzie_src == "device:<id>")
                    if suzie_src.startswith("device:"):
                        target_id = suzie_src[len("device:"):].lower()
                        if suzie_src != partner_cap_key or partner_cap_meter is None:
                            partner_cap_meter = None
                            partner_cap_key = suzie_src
                            try:
                                col = enum.EnumAudioEndpoints(1, 1)
                                for i in range(col.GetCount()):
                                    cand = col.Item(i)
                                    if target_id and target_id in cand.GetId().lower():
                                        partner_cap_meter = comtypes.cast(
                                            cand.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None),
                                            comtypes.POINTER(IAudioMeterInformation),
                                        )
                                        break
                            except Exception:
                                partner_cap_meter = None
                    else:
                        partner_cap_meter = None
                        partner_cap_key = None

                    # Active WASAPI render sessions (Discord / WhatsApp / Browser)
                    try:
                        sessions = AudioUtilities.GetAllSessions()
                        apps: set[str] = set()
                        matched_meters: list[Any] = []
                        targets = ()
                        if suzie_src == "discord":
                            targets = ("discord.exe", "discordptb.exe", "discordcanary.exe")
                        elif suzie_src == "whatsapp":
                            targets = ("whatsapp.exe", "whatsapp.root.exe")
                        elif suzie_src.startswith("app:"):
                            targets = (suzie_src[4:].lower(),)

                        for s in sessions:
                            pname = (s.Process.name() if s.Process else "") or ""
                            if not pname:
                                continue
                            apps.add(pname)
                            if targets and pname.lower() in targets:
                                try:
                                    m = s._ctl.QueryInterface(IAudioMeterInformation)
                                    matched_meters.append(m)
                                except Exception:
                                    pass
                        self.discovered_apps = sorted(apps, key=str.lower)
                        partner_sessions = matched_meters
                    except Exception:
                        partner_sessions = []

                # 3. Read Suzie partner level
                if now < self._remote_suzie_until:
                    self.suzie_level = self._remote_suzie_level
                elif suzie_src.startswith("device:") and partner_cap_meter is not None:
                    try:
                        self.suzie_level = float(partner_cap_meter.GetPeakValue())
                    except Exception:
                        partner_cap_meter = None
                        self.suzie_level = 0.0
                elif suzie_src in ("discord", "whatsapp") or suzie_src.startswith("app:"):
                    peak_s = 0.0
                    for m in partner_sessions:
                        try:
                            val = float(m.GetPeakValue())
                            if val > peak_s:
                                peak_s = val
                        except Exception:
                            pass
                    self.suzie_level = peak_s
                else:
                    self.suzie_level = 0.0

                time.sleep(0.035)
        finally:
            partner_sessions = []
            partner_cap_meter = None
            host_meter = None
            enum = None
            comtypes.CoUninitialize()

    async def _broadcast_loop(self) -> None:
        last_daegun = (None, None, 0.0)
        last_suzie = (None, None, 0.0)

        try:
            while self._running:
                now = time.monotonic()
                st = self.get_state()

                # --- Daegun ---
                d_cfg = st.get("chibi", {})
                d_thresh = float(d_cfg.get("threshold", 0.045))
                if self.last_level >= d_thresh:
                    self._hold_until = now + 0.16
                d_talk = now < self._hold_until
                self.talking = d_talk
                d_mode = str(d_cfg.get("mode", "auto"))
                if self._react_override and now < self._react_until:
                    d_mode = self._react_override
                else:
                    self._react_override = None

                if d_mode == "talk":
                    d_talk = True
                if d_talk != last_daegun[0] or d_mode != last_daegun[1] or (now - last_daegun[2]) > 0.25:
                    last_daegun = (d_talk, d_mode, now)
                    await self.broadcast({
                        "type": "chibi_state",
                        "char": "daegun",
                        "level": round(self.last_level, 4),
                        "talking": d_talk,
                        "mode": d_mode,
                        "scale": float(d_cfg.get("scale", 1.0)),
                    })

                # --- Suzie ---
                s_cfg = st.get("chibi_suzie", {})
                s_thresh = float(s_cfg.get("threshold", 0.035))
                if self.suzie_level >= s_thresh:
                    self._suzie_hold_until = now + 0.18
                s_talk = now < self._suzie_hold_until
                self.suzie_talking = s_talk
                s_mode = str(s_cfg.get("mode", "auto"))
                if self._suzie_react_override and now < self._suzie_react_until:
                    s_mode = self._suzie_react_override
                else:
                    self._suzie_react_override = None

                if s_mode == "talk":
                    s_talk = True
                if s_talk != last_suzie[0] or s_mode != last_suzie[1] or (now - last_suzie[2]) > 0.25:
                    last_suzie = (s_talk, s_mode, now)
                    await self.broadcast({
                        "type": "chibi_state",
                        "char": "suzie",
                        "level": round(self.suzie_level, 4),
                        "talking": s_talk,
                        "mode": s_mode,
                        "scale": float(s_cfg.get("scale", 1.0)),
                    })

                await asyncio.sleep(0.04)
        except asyncio.CancelledError:
            pass

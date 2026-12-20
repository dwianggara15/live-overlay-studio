import asyncio
import json
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import app  # noqa: F401
from app.config import (
    BUILTIN_STICKERS,
    GIFT_THEMES,
    RUNNING_TEXT_FONTS,
    RUNNING_TEXT_TEMPLATES,
    SABOTAGE_FX_LIST,
    SCREEN_FX_LIST,
    SFX_DIR,
    STATIC_DIR,
    STICKERS_DIR,
    SUBTITLE_LAYOUTS,
    SUBTITLE_STYLES,
    TTS_CACHE_DIR,
    default_studio_state,
)
from app.hotkeys import GlobalHotkeyService, LocalSfxPlayer
from app.mic_meter import MicMeterService
from app.tiktok_bridge import StudioEngine
from app.tts import VOICES
from app.youtube_bridge import YouTubeLiveBridge


class WSManager:
    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        raw = json.dumps(payload, ensure_ascii=False)
        for ws in list(self.clients):
            try:
                await ws.send_text(raw)
            except Exception:
                dead.append(ws)
        for d in dead:
            self.clients.discard(d)


ws_manager = WSManager()
engine = StudioEngine(broadcaster=ws_manager.broadcast)
mic_meter = MicMeterService(get_state=lambda: engine.state, broadcaster=ws_manager.broadcast)
engine.on_reaction = mic_meter.trigger_reaction
youtube_bridge = YouTubeLiveBridge(engine=engine, broadcaster=ws_manager.broadcast)
sfx_player = LocalSfxPlayer()


async def _trigger_sfx_by_name(sfx_name: str) -> bool:
    clean = Path(sfx_name).stem
    target = SFX_DIR / f"{clean}.mp3"
    if not target.exists():
        return False
    local_monitor = bool(engine.state.get("sfx_local_monitor", True))
    if local_monitor:
        sfx_player.play(target)
    await ws_manager.broadcast({
        "type": "sfx",
        "name": clean,
        "url": f"/api/sfx/file/{clean}.mp3",
        "local_played": local_monitor,
    })
    return True


hotkey_service = GlobalHotkeyService(
    get_hotkeys=lambda: engine.state.get("hotkey_sfx", {}),
    on_trigger=_trigger_sfx_by_name,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    loop = asyncio.get_running_loop()
    sfx_player.start()
    hotkey_service.start(loop)
    await mic_meter.start()
    await engine.start_auto_connect()
    await youtube_bridge.start_auto_connect()
    try:
        yield
    finally:
        hotkey_service.stop()
        sfx_player.stop()
        await youtube_bridge.stop_auto_connect()
        await youtube_bridge.disconnect(silent=True)
        await engine.stop_auto_connect()
        await mic_meter.stop()
        await engine.disconnect_tiktok(silent=True)


fast_app = FastAPI(
    title="LiveStage Studio — All-in-One TikTok Live Overlays",
    version="2.0.0",
    lifespan=lifespan,
)


class SubathonActionReq(BaseModel):
    action: str  # "start" | "pause" | "reset" | "add_time" | "add_rp"
    seconds: int = 0
    rp: int = 0


class ConnectReq(BaseModel):
    username: str


class YouTubeConnectReq(BaseModel):
    target: str


class SimGiftReq(BaseModel):
    user: str = "SultanRaka"
    gift_name: str = "Rose"
    count: int = 1
    coins_each: int = 1
    note: str = ""


class SimCommentReq(BaseModel):
    user: str = "angga_viewer"
    text: str = "Keren banget kak livenya! Semangat clutch!"
    platform: str = "tiktok"


class SubtitleReq(BaseModel):
    text: str
    translated: str = ""
    is_final: bool = True


class FxTriggerReq(BaseModel):
    fx_id: str
    duration_ms: int | None = None


class WebhookEventReq(BaseModel):
    event: str
    user: str = "Penonton"
    text: str = ""
    gift_name: str = "Rose"
    count: int = 1
    coins: int = 1


@fast_app.get("/api/health")
async def health() -> dict[str, Any]:
    yt = engine.state.get("youtube", {})
    return {
        "ok": True,
        "app": "LiveStage Studio",
        "version": "2.1.0",
        "ws_clients": len(ws_manager.clients),
        "tiktok_connected": engine.state.get("connected", False),
        "username": engine.state.get("username", "@gijeenn"),
        "youtube_connected": bool(yt.get("connected", False)),
        "youtube_target": yt.get("target", "@gijeenn"),
    }


@fast_app.get("/", response_class=HTMLResponse)
async def cockpit_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@fast_app.get("/live", response_class=HTMLResponse)
@fast_app.get("/overlay", response_class=HTMLResponse)
async def overlay_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "live.html")


@fast_app.get("/chibi", response_class=HTMLResponse)
@fast_app.get("/chibi/suzie", response_class=HTMLResponse)
async def chibi_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "chibi.html")


@fast_app.get("/subathon", response_class=HTMLResponse)
async def subathon_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "subathon.html")


@fast_app.get("/roblox-hud", response_class=HTMLResponse)
async def roblox_hud_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "roblox_hud.html")


@fast_app.post("/api/subathon/action")
async def subathon_action(req: SubathonActionReq) -> dict[str, Any]:
    sub = engine.state.setdefault("subathon", default_studio_state()["subathon"])
    now_ts = time.time()
    if sub.get("running") and float(sub.get("last_tick_ts", 0)) > 0:
        elapsed = max(0.0, now_ts - float(sub["last_tick_ts"]))
        sub["remaining_sec"] = max(0, int(round(float(sub.get("remaining_sec", 0)) - elapsed)))
    sub["last_tick_ts"] = now_ts

    added_sec = 0
    added_rp = 0
    max_sec = int(sub.get("max_hours", 12) or 12) * 3600

    if req.action == "start":
        sub["running"] = True
    elif req.action == "pause":
        sub["running"] = False
    elif req.action == "reset":
        sub["running"] = False
        sub["remaining_sec"] = int(sub.get("initial_sec", 10800))
    elif req.action == "add_time":
        added_sec = int(req.seconds)
        sub["remaining_sec"] = max(0, min(max_sec, int(sub.get("remaining_sec", 0)) + added_sec))
    elif req.action == "add_rp":
        added_rp = int(req.rp)
        sub["current_rp"] = max(0, int(sub.get("current_rp", 0)) + added_rp)
    else:
        raise HTTPException(status_code=400, detail="Unknown subathon action")

    engine.save_state()
    await ws_manager.broadcast({
        "type": "subathon_update",
        "subathon": sub,
        "added_sec": added_sec,
        "added_rp": added_rp,
    })
    return {"ok": True, "subathon": sub}


@fast_app.get("/api/mic/level")
async def get_mic_level() -> dict[str, Any]:
    return {
        "level": mic_meter.last_level,
        "talking": mic_meter.talking,
        "suzie_level": mic_meter.suzie_level,
        "suzie_talking": mic_meter.suzie_talking,
    }


@fast_app.get("/api/chibi/sources")
async def get_chibi_sources() -> dict[str, Any]:
    return {
        "devices": mic_meter.discovered_devices,
        "apps": mic_meter.discovered_apps,
    }


@fast_app.post("/api/chibi/react/{reaction}")
async def react_chibi(reaction: str, duration: float = 2.5, char: str = "daegun") -> dict[str, Any]:
    if reaction not in ("auto", "idle", "talk", "angry", "shock", "afk", "deafen"):
        raise HTTPException(status_code=400, detail="Unknown Chibi reaction")
    if char == "both":
        mic_meter.trigger_reaction(reaction, duration, char="daegun")
        mic_meter.trigger_reaction(reaction, duration, char="suzie")
    else:
        mic_meter.trigger_reaction(reaction, duration, char=char)
    return {"ok": True}


@fast_app.get("/api/catalog")
async def get_catalog() -> dict[str, Any]:
    sfx_files = sorted([p.stem for p in SFX_DIR.glob("*.mp3")])
    custom_stickers = [
        {"id": f"custom_{p.name}", "name": p.stem, "url": f"/api/stickers/file/{p.name}"}
        for p in sorted(STICKERS_DIR.iterdir())
        if p.suffix.lower() in (".png", ".gif", ".webp", ".jpg", ".jpeg")
    ]
    return {
        "running_text_templates": RUNNING_TEXT_TEMPLATES,
        "running_text_fonts": RUNNING_TEXT_FONTS,
        "gift_themes": GIFT_THEMES,
        "subtitle_layouts": SUBTITLE_LAYOUTS,
        "subtitle_styles": SUBTITLE_STYLES,
        "screen_fx": SCREEN_FX_LIST,
        "sabotage_fx": SABOTAGE_FX_LIST,
        "builtin_stickers": BUILTIN_STICKERS,
        "custom_stickers": custom_stickers,
        "sfx_list": sfx_files,
        "tts_voices": VOICES,
    }


@fast_app.get("/api/state")
async def get_state() -> dict[str, Any]:
    return engine.state


@fast_app.post("/api/state")
async def patch_state(patch: dict[str, Any]) -> dict[str, Any]:
    return await engine.update_state(patch)


@fast_app.post("/api/state/reset_games")
async def reset_games() -> dict[str, Any]:
    defaults = default_studio_state()["games"]
    engine.state["games"] = defaults
    engine.state["top_gifters"] = []
    engine.state["tap_likes"] = 0
    engine.save_state()
    await ws_manager.broadcast({"type": "state_sync", "state": engine.state})
    return {"ok": True, "games": defaults}


@fast_app.post("/api/tiktok/connect")
async def tiktok_connect(req: ConnectReq) -> dict[str, Any]:
    try:
        return await engine.connect_tiktok(req.username)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@fast_app.post("/api/tiktok/disconnect")
async def tiktok_disconnect() -> dict[str, Any]:
    await engine.disconnect_tiktok()
    return {"ok": True, "connected": False}


@fast_app.post("/api/youtube/connect")
async def youtube_connect(req: YouTubeConnectReq) -> dict[str, Any]:
    try:
        return await youtube_bridge.connect(req.target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@fast_app.post("/api/youtube/disconnect")
async def youtube_disconnect() -> dict[str, Any]:
    await youtube_bridge.disconnect()
    return {"ok": True, "connected": False}


@fast_app.post("/api/simulate/superchat")
async def sim_superchat(user: str = "SultanYT", amount: str = "Rp 20.000", note: str = "Gacor mainnya Bang!") -> dict[str, Any]:
    from app.youtube_bridge import _parse_money_to_coins
    coins = _parse_money_to_coins(amount)
    await engine.handle_gift(
        user=user,
        user_id=user.lower().replace(" ", "_"),
        gift_name=f"Super Chat {amount}",
        count=1,
        coins_each=coins,
        note=note,
    )
    return {"ok": True, "coins": coins}


@fast_app.post("/api/simulate/gift")
async def sim_gift(req: SimGiftReq) -> dict[str, Any]:
    await engine.handle_gift(
        user=req.user,
        user_id=req.user.lower().replace(" ", "_"),
        gift_name=req.gift_name,
        count=req.count,
        coins_each=req.coins_each,
        note=req.note,
    )
    return {"ok": True}


@fast_app.post("/api/simulate/comment")
async def sim_comment(req: SimCommentReq) -> dict[str, Any]:
    await engine.handle_comment(
        user=req.user,
        user_id=req.user.lower().replace(" ", "_"),
        text=req.text,
        platform=req.platform,
        force_tts=True,
    )
    return {"ok": True}


@fast_app.post("/api/simulate/follow")
async def sim_follow(user: str = "NewFollower99") -> dict[str, Any]:
    await engine.handle_follow(user=user)
    return {"ok": True}


@fast_app.post("/api/simulate/share")
async def sim_share(user: str = "TemanBaik") -> dict[str, Any]:
    await engine.handle_share(user=user)
    return {"ok": True}


@fast_app.post("/api/simulate/like")
async def sim_like(user: str = "TapMaster", count: int = 50) -> dict[str, Any]:
    await engine.handle_like(user=user, count=count)
    return {"ok": True, "tap_likes": engine.state["tap_likes"]}


@fast_app.post("/api/event")
async def webhook_event(req: WebhookEventReq) -> dict[str, Any]:
    """IndoFinity / external bridge endpoint."""
    ev = req.event.lower()
    if ev == "comment":
        await engine.handle_comment(req.user, req.user.lower(), req.text)
    elif ev == "gift":
        await engine.handle_gift(req.user, req.user.lower(), req.gift_name, req.count, req.coins, note=req.text)
    elif ev == "follow":
        await engine.handle_follow(req.user)
    elif ev == "share":
        await engine.handle_share(req.user)
    elif ev == "like":
        await engine.handle_like(req.user, req.count)
    else:
        raise HTTPException(status_code=400, detail="Unknown event type")
    return {"ok": True}


@fast_app.post("/api/subtitle")
async def push_subtitle(req: SubtitleReq) -> dict[str, Any]:
    await ws_manager.broadcast({
        "type": "subtitle",
        "text": req.text,
        "translated": req.translated,
        "is_final": req.is_final,
        "ts": int(time.time() * 1000),
    })
    return {"ok": True}


@fast_app.post("/api/fx/trigger")
async def trigger_fx(req: FxTriggerReq) -> dict[str, Any]:
    fx = next((f for f in SCREEN_FX_LIST if f["id"] == req.fx_id), None)
    sab = next((s for s in SABOTAGE_FX_LIST if s["id"] == req.fx_id), None)
    if fx:
        dur = req.duration_ms or fx["duration_ms"]
        await ws_manager.broadcast({"type": "screen_fx", "fx_id": req.fx_id, "duration_ms": dur})
        return {"ok": True}
    if sab:
        engine.state["games"]["sabotage"]["active_fx"] = {**sab, "by": "Host Test", "expires_at": int(time.time()) + 10}
        await ws_manager.broadcast({"type": "sabotage", **engine.state["games"]["sabotage"]["active_fx"]})
        return {"ok": True}
    if req.fx_id == "repair":
        engine.state["games"]["sabotage"]["active_fx"] = None
        await ws_manager.broadcast({"type": "sabotage_clear"})
        return {"ok": True}
    raise HTTPException(status_code=404, detail="Unknown FX id")


@fast_app.post("/api/sfx/play/{sfx_name}")
async def play_sfx(sfx_name: str) -> dict[str, Any]:
    ok = await _trigger_sfx_by_name(sfx_name)
    if not ok:
        raise HTTPException(status_code=404, detail="SFX not found")
    clean = Path(sfx_name).stem
    return {"ok": True, "url": f"/api/sfx/file/{clean}.mp3"}


@fast_app.post("/api/sfx/stop")
async def stop_sfx() -> dict[str, Any]:
    sfx_player.stop_all()
    return {"ok": True}


@fast_app.get("/api/sfx/file/{filename}")
async def serve_sfx(filename: str) -> FileResponse:
    target = (SFX_DIR / Path(filename).name).resolve()
    if not target.exists() or target.parent != SFX_DIR.resolve():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(target, media_type="audio/mpeg")


@fast_app.get("/api/tts/{filename}")
async def serve_tts(filename: str) -> FileResponse:
    target = (TTS_CACHE_DIR / Path(filename).name).resolve()
    if not target.exists() or target.parent != TTS_CACHE_DIR.resolve():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(target, media_type="audio/mpeg")


@fast_app.post("/api/stickers/upload")
async def upload_sticker(file: UploadFile = File(...)) -> dict[str, Any]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".png", ".gif", ".webp", ".jpg", ".jpeg"):
        raise HTTPException(status_code=400, detail="Format harus PNG/GIF/WebP/JPG")
    safe_name = f"stk_{int(time.time())}_{Path(file.filename or 'sticker').name.replace(' ', '_')}"
    dest = STICKERS_DIR / safe_name
    data = await file.read()
    if len(data) > 6 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ukuran stiker maksimal 6 MB")
    dest.write_bytes(data)
    item = {"id": f"custom_{safe_name}", "name": Path(safe_name).stem, "url": f"/api/stickers/file/{safe_name}"}
    await ws_manager.broadcast({"type": "stickers_updated"})
    return {"ok": True, "sticker": item}


@fast_app.get("/api/stickers/file/{filename}")
async def serve_sticker(filename: str) -> FileResponse:
    target = (STICKERS_DIR / Path(filename).name).resolve()
    if not target.exists() or target.parent != STICKERS_DIR.resolve():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(target)


@fast_app.delete("/api/stickers/file/{filename}")
async def delete_sticker(filename: str) -> dict[str, Any]:
    target = (STICKERS_DIR / Path(filename).name).resolve()
    if target.exists() and target.parent == STICKERS_DIR.resolve():
        target.unlink()
        await ws_manager.broadcast({"type": "stickers_updated"})
        return {"ok": True}
    raise HTTPException(status_code=404, detail="Not found")


@fast_app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws_manager.connect(ws)
    try:
        await ws.send_text(json.dumps({"type": "state_sync", "state": engine.state}, ensure_ascii=False))
        while True:
            msg = await ws.receive_text()
            try:
                data = json.loads(msg)
                if data.get("type") == "ping":
                    await ws.send_text(json.dumps({"type": "pong"}))
                elif data.get("type") == "partner_mic":
                    mic_meter.push_remote_level(float(data.get("level", 0.0)))
            except Exception:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)


fast_app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

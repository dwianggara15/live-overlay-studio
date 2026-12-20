import asyncio
import json
import random
import time
from typing import Any, Awaitable, Callable

from TikTokLive import TikTokLiveClient
from TikTokLive.events import (
    CommentEvent,
    ConnectEvent,
    DisconnectEvent,
    FollowEvent,
    GiftEvent,
    LikeEvent,
    RoomUserSeqEvent,
    ShareEvent,
)

from app.config import SABOTAGE_FX_LIST, STATE_FILE, default_studio_state
from app.tts import synthesize_tts

GACHA_POOL = [
    {"rarity": "COMMON", "color": "#94a3b8", "prize": "Ucapan Spesial Host!", "icon": "🎁"},
    {"rarity": "COMMON", "color": "#94a3b8", "prize": "+15 Detik Mode Fokus!", "icon": "⏱️"},
    {"rarity": "RARE", "color": "#38bdf8", "prize": "SFX Vine Boom Gratis!", "icon": "💥"},
    {"rarity": "RARE", "color": "#38bdf8", "prize": "Shoutout Nama 10 Detik!", "icon": "📣"},
    {"rarity": "EPIC", "color": "#c084fc", "prize": "Pilih Lagu / Request Mabar!", "icon": "🎮"},
    {"rarity": "EPIC", "color": "#c084fc", "prize": "Auto Jedag-Jedug Layar!", "icon": "⚡"},
    {"rarity": "MYTHIC", "color": "#f59e0b", "prize": "SULTAN BLESSING • VIP PIN!", "icon": "👑"},
]


def _safe_user(u: Any) -> dict[str, str]:
    if u is None:
        return {"id": "penonton", "name": "Penonton", "avatar": ""}
    uid = str(getattr(u, "unique_id", None) or getattr(u, "display_id", None) or "penonton")
    name = str(getattr(u, "nickname", None) or uid)
    avatar = ""
    thumb = getattr(u, "avatar_thumb", None)
    if thumb:
        urls = getattr(thumb, "urls", None) or getattr(thumb, "url_list", None) or []
        if urls:
            avatar = str(urls[0])
    return {"id": uid, "name": name, "avatar": avatar}


class StudioEngine:
    def __init__(self, broadcaster: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        self.broadcast = broadcaster
        self.state: dict[str, Any] = self._load_state()
        self.client: TikTokLiveClient | None = None
        self._client_task: asyncio.Task | None = None
        self._auto_task: asyncio.Task | None = None
        self._auto_running: bool = False
        self.on_reaction: Callable[[str, float], None] | None = None
        self.last_error: str | None = None
        self.tts_queue_lock = asyncio.Lock()

    def _load_state(self) -> dict[str, Any]:
        base = default_studio_state()
        if STATE_FILE.exists():
            try:
                saved = json.loads(STATE_FILE.read_text(encoding="utf-8"))
                for k, v in saved.items():
                    if k in ("connected", "viewer_count"):
                        continue
                    if k == "hotkey_sfx" and isinstance(v, dict) and "Numpad1" not in v:
                        # Auto-migrate legacy F1-F9 bindings to Lenovo LOQ Numpad + End defaults
                        continue
                    if isinstance(v, dict) and isinstance(base.get(k), dict):
                        base[k].update(v)
                    else:
                        base[k] = v
                if isinstance(base.get("youtube"), dict):
                    base["youtube"]["connected"] = False
                    base["youtube"]["video_id"] = ""
                    base["youtube"]["error"] = ""
                if isinstance(base.get("subathon"), dict) and base["subathon"].get("running"):
                    base["subathon"]["last_tick_ts"] = time.time()
            except Exception:
                pass
        return base

    def save_state(self) -> None:
        try:
            STATE_FILE.write_text(
                json.dumps(self.state, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    async def start_auto_connect(self) -> None:
        if self._auto_task and not self._auto_task.done():
            return
        self._auto_running = True
        self._auto_task = asyncio.create_task(self._auto_connect_loop())

    async def stop_auto_connect(self) -> None:
        self._auto_running = False
        if self._auto_task and not self._auto_task.done():
            self._auto_task.cancel()
            try:
                await self._auto_task
            except asyncio.CancelledError:
                pass

    async def _auto_connect_loop(self) -> None:
        await asyncio.sleep(3.0)
        while self._auto_running:
            try:
                if (
                    self.state.get("auto_connect", True)
                    and not self.state.get("connected")
                    and (self._client_task is None or self._client_task.done())
                ):
                    uname = str(self.state.get("username") or "").strip().lstrip("@")
                    if uname:
                        probe = TikTokLiveClient(unique_id=f"@{uname}")
                        if await probe.is_live():
                            await self.connect_tiktok(f"@{uname}")
            except asyncio.CancelledError:
                break
            except Exception:
                pass
            await asyncio.sleep(18.0)

    async def update_state(self, patch: dict[str, Any]) -> dict[str, Any]:
        for k, v in patch.items():
            if k in ("toggles", "tts", "running_text", "subtitle", "games", "hotkey_sfx", "chibi", "chibi_suzie", "youtube", "subathon"):
                if isinstance(v, dict) and isinstance(self.state.get(k), dict):
                    if k == "games":
                        for gk, gv in v.items():
                            if isinstance(gv, dict) and isinstance(self.state["games"].get(gk), dict):
                                self.state["games"][gk].update(gv)
                    else:
                        self.state[k].update(v)
            elif k in ("widget_transforms", "widget_transforms_land") and isinstance(v, dict):
                target_map = self.state.setdefault(k, {})
                for wk, wv in v.items():
                    if isinstance(wv, dict):
                        cur = target_map.get(wk, {})
                        cur.update(wv)
                        target_map[wk] = cur
            else:
                self.state[k] = v
        self.save_state()
        await self.broadcast({"type": "state_sync", "state": self.state})
        return self.state

    async def connect_tiktok(self, username: str) -> dict[str, Any]:
        clean = "@" + username.strip().lstrip("@")
        if len(clean) < 2:
            raise ValueError("Username TikTok tidak valid")

        await self.disconnect_tiktok(silent=True)
        self.last_error = None
        self.state["username"] = clean
        self.save_state()

        client = TikTokLiveClient(unique_id=clean)
        self.client = client

        @client.on(ConnectEvent)
        async def _on_connect(event: ConnectEvent) -> None:
            self.state["connected"] = True
            self.last_error = None
            await self.broadcast({
                "type": "tiktok_status",
                "connected": True,
                "username": clean,
                "room_id": str(getattr(event, "room_id", "")),
                "error": None,
            })

        @client.on(DisconnectEvent)
        async def _on_disconnect(_: DisconnectEvent) -> None:
            self.state["connected"] = False
            await self.broadcast({
                "type": "tiktok_status",
                "connected": False,
                "username": clean,
                "error": self.last_error,
            })

        @client.on(RoomUserSeqEvent)
        async def _on_viewers(event: RoomUserSeqEvent) -> None:
            vc = int(getattr(event, "m_total", None) or getattr(event, "total", 0) or 0)
            self.state["viewer_count"] = vc
            await self.broadcast({"type": "viewer_count", "viewer_count": vc})

        @client.on(CommentEvent)
        async def _on_comment(event: CommentEvent) -> None:
            u = _safe_user(getattr(event, "user", None))
            text = str(getattr(event, "comment", "") or "")
            await self.handle_comment(u["name"], u["id"], text, u["avatar"], platform="tiktok")

        @client.on(GiftEvent)
        async def _on_gift(event: GiftEvent) -> None:
            # Skip intermediate streak ticks if streakable hasn't settled yet? Keep live feel on final or unstreakable:
            g = getattr(event, "gift", None)
            streakable = bool(getattr(g, "streakable", False))
            streaking = bool(getattr(event, "streaking", False))
            if streakable and streaking:
                return
            u = _safe_user(getattr(event, "user", None))
            g_name = str(getattr(g, "name", "Gift") or "Gift")
            coins_each = int(getattr(g, "diamond_count", 1) or 1)
            count = int(getattr(event, "repeat_count", 1) or 1)
            g_img = ""
            icon = getattr(g, "icon", None) or getattr(g, "image", None)
            if icon:
                urls = getattr(icon, "urls", None) or getattr(icon, "url_list", None) or []
                if urls:
                    g_img = str(urls[0])
            await self.handle_gift(
                user=u["name"],
                user_id=u["id"],
                avatar=u["avatar"],
                gift_name=g_name,
                gift_img=g_img,
                count=count,
                coins_each=coins_each,
            )

        @client.on(FollowEvent)
        async def _on_follow(event: FollowEvent) -> None:
            u = _safe_user(getattr(event, "user", None))
            await self.handle_follow(u["name"], u["avatar"])

        @client.on(LikeEvent)
        async def _on_like(event: LikeEvent) -> None:
            u = _safe_user(getattr(event, "user", None))
            cnt = int(getattr(event, "count", 1) or 1)
            await self.handle_like(u["name"], cnt)

        @client.on(ShareEvent)
        async def _on_share(event: ShareEvent) -> None:
            u = _safe_user(getattr(event, "user", None))
            await self.handle_share(u["name"], u["avatar"])

        async def _runner() -> None:
            try:
                await client.connect()
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                self.last_error = str(exc)
                self.state["connected"] = False
                await self.broadcast({
                    "type": "tiktok_status",
                    "connected": False,
                    "username": clean,
                    "error": self.last_error,
                })

        self._client_task = asyncio.create_task(_runner())
        return {"status": "connecting", "username": clean}

    async def disconnect_tiktok(self, silent: bool = False) -> None:
        if self.client:
            try:
                await self.client.disconnect()
            except Exception:
                pass
            self.client = None
        if self._client_task and not self._client_task.done():
            self._client_task.cancel()
            self._client_task = None
        self.state["connected"] = False
        if not silent:
            await self.broadcast({
                "type": "tiktok_status",
                "connected": False,
                "username": self.state["username"],
                "error": None,
            })

    async def handle_comment(
        self,
        user: str,
        user_id: str,
        text: str,
        avatar: str = "",
        platform: str = "tiktok",
        force_tts: bool = False,
        custom_label: str = "",
    ) -> None:
        text = text.strip()
        if not text:
            return

        # Keyword team vote for Tarik Tambang if "kubu a"/"survivor" or "kubu b"/"killer"
        lower = text.lower()
        tug = self.state["games"]["tug"]
        if tug["enabled"]:
            if any(k in lower for k in ("kubu a", "tim a", "survivor", "#a")):
                await self._advance_tug(-3)
            elif any(k in lower for k in ("kubu b", "tim b", "killer", "#b")):
                await self._advance_tug(+3)

        tts_url = None
        if self.state["toggles"]["tts_comment"] and (
            force_tts or self.state["tts"]["read_all_comments"] or len(text) >= int(self.state["tts"].get("min_len", 3))
        ):
            spoken = f"{user} bilang: {text}"
            async with self.tts_queue_lock:
                fname = await synthesize_tts(spoken, voice=self.state["tts"].get("voice", "id-ID-GadisNeural"))
                if fname:
                    tts_url = f"/api/tts/{fname}"

        await self.broadcast({
            "type": "comment",
            "user": user,
            "user_id": user_id,
            "avatar": avatar,
            "text": text,
            "platform": platform,
            "tts_url": tts_url,
            "label": custom_label,
            "ts": int(time.time()),
        })

    async def handle_gift(
        self,
        user: str,
        user_id: str,
        gift_name: str,
        count: int,
        coins_each: int,
        avatar: str = "",
        gift_img: str = "",
        note: str = "",
    ) -> None:
        total_coins = max(1, coins_each * max(1, count))
        # Update Top Gifters leaderboard
        top: list[dict[str, Any]] = self.state.setdefault("top_gifters", [])
        found = next((g for g in top if g["user"] == user), None)
        if found:
            found["coins"] += total_coins
            if avatar:
                found["avatar"] = avatar
        else:
            top.append({"user": user, "coins": total_coins, "avatar": avatar})
        top.sort(key=lambda x: x["coins"], reverse=True)
        self.state["top_gifters"] = top[:5]

        # 1. Rebutan Tahta (King of the Screen)
        king = self.state["games"]["king"]
        king_changed = False
        if king["enabled"] and total_coins >= int(king["min_coup_coins"]):
            if total_coins >= int(king["coins"]) or king["holder"] == "Belum Ada Raja" or total_coins >= int(king["min_coup_coins"]):
                king["holder"] = user
                king["holder_avatar"] = avatar
                king["coins"] = total_coins
                king["since_ts"] = int(time.time())
                king_changed = True

        # 2. Tarik Tambang (Tug of War — even coins or odd/gift)
        tug = self.state["games"]["tug"]
        if tug["enabled"]:
            delta = max(2, min(20, total_coins // 2))
            if "killer" in note.lower() or "kubu b" in note.lower() or gift_name.lower() in ("gg", "doughnut", "perfume"):
                await self._advance_tug(+delta)
            else:
                await self._advance_tug(-delta)

        # 3. Mystery Box Gacha
        gacha = self.state["games"]["gacha"]
        gacha_drop = None
        if gacha["enabled"] and total_coins >= int(gacha["min_coins"]):
            weights = [35, 30, 15, 10, 5, 4, 1] if total_coins < 50 else [10, 15, 22, 20, 16, 10, 7]
            drop = dict(random.choices(GACHA_POOL, weights=weights, k=1)[0])
            drop["user"] = user
            drop["gift"] = f"{gift_name} x{count}"
            gacha["last_drop"] = drop
            gacha_drop = drop

        # 4. Sabotase Layar or Repair
        sab = self.state["games"]["sabotage"]
        sab_event = None
        if sab["enabled"]:
            if "perbaiki" in note.lower() or total_coins >= int(sab["repair_coins"]):
                sab["active_fx"] = None
                sab_event = {"action": "repair", "by": user}
            elif total_coins >= int(sab["min_coins"]):
                fx = random.choice(SABOTAGE_FX_LIST)
                sab["active_fx"] = {**fx, "by": user, "expires_at": int(time.time()) + 12}
                sab_event = {"action": "sabotage", **sab["active_fx"]}

        # 5. Billboard Sultan
        bb = self.state["games"]["billboard"]
        if bb["enabled"] and total_coins >= int(bb["min_coins"]):
            bb["author"] = user
            bb["message"] = note.strip() or f"Makasih {user} atas {gift_name} x{count} ({total_coins} koin)!"
            bb["expires_at"] = int(time.time()) + int(bb.get("duration_sec", 35))

        # 6. Subathon 3h + Paylater Grinding auto-boost
        sub_added_sec = 0
        sub_added_rp = 0
        sub = self.state.get("subathon")
        if isinstance(sub, dict) and sub.get("enabled"):
            now_ts = time.time()
            if sub.get("running") and sub.get("last_tick_ts", 0) > 0:
                elapsed = max(0.0, now_ts - float(sub["last_tick_ts"]))
                sub["remaining_sec"] = max(0, int(round(float(sub.get("remaining_sec", 0)) - elapsed)))
                sub["last_tick_ts"] = now_ts
            sec_per_coin = int(sub.get("sec_per_coin", 5) or 0)
            if sec_per_coin > 0 and sub.get("running"):
                max_sec = int(sub.get("max_hours", 12) or 12) * 3600
                sub_added_sec = total_coins * sec_per_coin
                sub["remaining_sec"] = min(max_sec, int(sub.get("remaining_sec", 0)) + sub_added_sec)
            if sub.get("auto_rp_from_gift"):
                sub_added_rp = total_coins * int(sub.get("rp_per_coin", 150) or 0)
                sub["current_rp"] = int(sub.get("current_rp", 0)) + sub_added_rp

        # TTS Gift thank-you
        tts_url = None
        if self.state["toggles"]["tts_comment"] and total_coins >= 5:
            spoken = f"Terima kasih Sultan {user} untuk {count} {gift_name}!"
            async with self.tts_queue_lock:
                fname = await synthesize_tts(spoken, voice=self.state["tts"].get("voice", "id-ID-GadisNeural"))
                if fname:
                    tts_url = f"/api/tts/{fname}"

        self.save_state()
        if self.on_reaction:
            if sab_event and sab_event.get("action") == "sabotage":
                self.on_reaction("angry", 3.0)
            else:
                self.on_reaction("shock", 2.2)
        await self.broadcast({
            "type": "gift",
            "user": user,
            "user_id": user_id,
            "avatar": avatar,
            "gift_name": gift_name,
            "gift_img": gift_img,
            "count": count,
            "coins": total_coins,
            "tts_url": tts_url,
            "king_changed": king_changed,
            "gacha_drop": gacha_drop,
            "sabotage_event": sab_event,
            "state_games": self.state["games"],
            "top_gifters": self.state["top_gifters"],
            "sfx": "vine-boom" if (self.state["toggles"]["sound_on_gift"] and total_coins >= 10) else ("cihuy" if self.state["toggles"]["sound_on_gift"] else None),
            "shake": bool(self.state["toggles"]["camera_shake_on_big_gift"] and total_coins >= 25),
            "subathon": self.state.get("subathon"),
            "subathon_added_sec": sub_added_sec,
            "subathon_added_rp": sub_added_rp,
        })

    async def _advance_tug(self, delta_to_b: int) -> None:
        tug = self.state["games"]["tug"]
        a = max(5, min(95, int(tug["score_a"]) - delta_to_b))
        tug["score_a"] = a
        tug["score_b"] = 100 - a

    async def handle_follow(self, user: str, avatar: str = "") -> None:
        if not self.state["toggles"]["follow_alert"]:
            return
        await self.broadcast({"type": "follow", "user": user, "avatar": avatar})

    async def handle_share(self, user: str, avatar: str = "") -> None:
        if not self.state["toggles"]["share_alert"]:
            return
        await self.broadcast({"type": "share", "user": user, "avatar": avatar})

    async def handle_like(self, user: str, count: int = 1) -> None:
        self.state["tap_likes"] = int(self.state.get("tap_likes", 0)) + max(1, count)
        await self.broadcast({
            "type": "like",
            "user": user,
            "count": count,
            "tap_likes": self.state["tap_likes"],
        })

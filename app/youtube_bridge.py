import asyncio
import json
import re
from collections import deque
from typing import Any, Awaitable, Callable

import httpx


def _parse_money_to_coins(amount_text: str) -> int:
    """Converts YouTube Super Chat amount string (e.g. 'Rp 20.000', '$5.00') to approximate coins."""
    raw = (amount_text or "").strip()
    if not raw:
        return 10
    digits = re.findall(r"[\d.,]+", raw)
    if not digits:
        return 10
    num_str = digits[0]
    low = raw.lower()

    if "rp" in low or "idr" in low:
        clean = num_str.replace(".", "").replace(",", "")
        try:
            idr = float(clean)
            return max(5, int(round(idr / 200.0)))
        except ValueError:
            return 10

    # USD / general decimal currency
    clean = num_str.replace(",", "")
    try:
        val = float(clean)
        return max(5, int(round(val / 0.015)))
    except ValueError:
        return 10


def _runs_to_text(runs: list[dict[str, Any]] | None) -> str:
    if not runs:
        return ""
    parts: list[str] = []
    for r in runs:
        if "text" in r:
            parts.append(str(r["text"]))
        elif "emoji" in r:
            sc = (r["emoji"].get("shortcuts") or [])
            parts.append(str(sc[0]) if sc else str(r["emoji"].get("emojiId", "")))
    return "".join(parts).strip()


def _normalize_target_url(target: str) -> str:
    t = (target or "").strip()
    if not t:
        return ""
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", t):
        return f"https://www.youtube.com/watch?v={t}"
    if t.startswith("@"):
        return f"https://www.youtube.com/{t}/live"
    if not t.startswith("http"):
        if "youtube.com" in t or "youtu.be" in t:
            return "https://" + t.lstrip("/")
        return f"https://www.youtube.com/@{t.lstrip('@')}/live"
    # If channel URL without /live, append /live
    m_chan = re.match(r"^https?://(?:www\.)?youtube\.com/(@[^/?#]+)/?$", t)
    if m_chan:
        return f"https://www.youtube.com/{m_chan.group(1)}/live"
    return t


def _extract_yt_json(html: str, marker: str) -> dict[str, Any] | None:
    idx = html.find(marker)
    if idx == -1:
        return None
    start = html.find("{", idx)
    if start == -1:
        return None
    dec = json.JSONDecoder()
    try:
        obj, _ = dec.raw_decode(html, start)
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _find_continuation(obj: Any) -> str | None:
    if isinstance(obj, dict):
        if "liveChatRenderer" in obj:
            conts = obj["liveChatRenderer"].get("continuations") or []
            for c in conts:
                for k in ("invalidationContinuationData", "timedContinuationData", "reloadContinuationData"):
                    if k in c and c[k].get("continuation"):
                        return str(c[k]["continuation"])
        for v in obj.values():
            res = _find_continuation(v)
            if res:
                return res
    elif isinstance(obj, list):
        for v in obj:
            res = _find_continuation(v)
            if res:
                return res
    return None


class YouTubeLiveBridge:
    """Connects LiveStage Studio to YouTube Live Chat, Super Chats & Memberships without requiring API keys."""

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    def __init__(self, engine: Any, broadcaster: Callable[[dict[str, Any]], Awaitable[None]]) -> None:
        self.engine = engine
        self.broadcast = broadcaster
        self._poll_task: asyncio.Task | None = None
        self._auto_task: asyncio.Task | None = None
        self._auto_running = False
        self._seen_ids: deque[str] = deque(maxlen=500)

    async def start_auto_connect(self) -> None:
        if self._auto_task and not self._auto_task.done():
            return
        self._auto_running = True
        self._auto_task = asyncio.create_task(self._auto_loop())

    async def stop_auto_connect(self) -> None:
        self._auto_running = False
        if self._auto_task and not self._auto_task.done():
            self._auto_task.cancel()
            try:
                await self._auto_task
            except asyncio.CancelledError:
                pass

    async def _auto_loop(self) -> None:
        await asyncio.sleep(5.0)
        while self._auto_running:
            try:
                yt = self.engine.state.get("youtube", {})
                if (
                    yt.get("auto_connect")
                    and not yt.get("connected")
                    and yt.get("target")
                    and (self._poll_task is None or self._poll_task.done())
                ):
                    await self.connect(str(yt["target"]), silent_if_offline=True)
            except asyncio.CancelledError:
                break
            except Exception:
                pass
            await asyncio.sleep(20.0)

    async def connect(self, target: str, silent_if_offline: bool = False) -> dict[str, Any]:
        url = _normalize_target_url(target)
        if not url:
            raise ValueError("Masukkan @handle YouTube atau link LIVE YouTube")

        await self.disconnect(silent=True)
        yt_state = self.engine.state.setdefault("youtube", {})
        yt_state["target"] = target.strip()
        yt_state["error"] = ""

        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=15.0) as client:
            resp = await client.get(url)
            html = resp.text

        m_key = re.search(r'"INNERTUBE_API_KEY"\s*:\s*"([^"]+)"', html)
        m_ver = re.search(r'"INNERTUBE_CLIENT_VERSION"\s*:\s*"([^"]+)"', html)
        m_vid = re.search(r'"videoId"\s*:\s*"([A-Za-z0-9_-]{11})"', html)
        is_live = bool(re.search(r'"isLive"\s*:\s*true', html))

        init_data = _extract_yt_json(html, "var ytInitialData =") or _extract_yt_json(html, "ytInitialData =")
        continuation = _find_continuation(init_data) if init_data else None

        if not is_live or not continuation or not m_key or not m_vid:
            msg = "Channel/video sedang tidak LIVE atau live chat belum tersedia"
            if not silent_if_offline:
                yt_state["connected"] = False
                yt_state["error"] = msg
                self.engine.save_state()
                await self.broadcast({"type": "youtube_status", "connected": False, "error": msg})
                raise ValueError(msg)
            return {"status": "offline", "error": msg}

        api_key = m_key.group(1)
        client_ver = m_ver.group(1) if m_ver else "2.20251201.00.00"
        video_id = m_vid.group(1)
        title_m = re.search(r"<title>(.*?)</title>", html, re.S)
        title = (title_m.group(1).replace(" - YouTube", "").strip() if title_m else "")[:90]

        yt_state.update({
            "connected": True,
            "video_id": video_id,
            "title": title,
            "error": "",
        })
        self.engine.save_state()
        await self.broadcast({
            "type": "youtube_status",
            "connected": True,
            "video_id": video_id,
            "title": title,
            "error": "",
        })

        self._seen_ids.clear()
        self._poll_task = asyncio.create_task(self._poll_loop(api_key, client_ver, continuation, video_id))
        return {"ok": True, "connected": True, "video_id": video_id, "title": title}

    async def disconnect(self, silent: bool = False) -> None:
        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        self._poll_task = None
        yt_state = self.engine.state.setdefault("youtube", {})
        yt_state["connected"] = False
        yt_state["video_id"] = ""
        self.engine.save_state()
        if not silent:
            await self.broadcast({"type": "youtube_status", "connected": False, "video_id": "", "error": ""})

    async def _poll_loop(self, api_key: str, client_ver: str, continuation: str, video_id: str) -> None:
        endpoint = f"https://www.youtube.com/youtubei/v1/live_chat/get_live_chat?key={api_key}"
        first_batch = True
        async with httpx.AsyncClient(headers=self.HEADERS, timeout=15.0) as client:
            while continuation:
                try:
                    payload = {
                        "context": {
                            "client": {
                                "clientName": "WEB",
                                "clientVersion": client_ver,
                            }
                        },
                        "continuation": continuation,
                    }
                    r = await client.post(endpoint, json=payload)
                    if r.status_code != 200:
                        await asyncio.sleep(4.0)
                        continue
                    data = r.json()
                    lc = data.get("continuationContents", {}).get("liveChatContinuation", {})

                    # Extract next continuation + timeoutMs
                    next_cont = None
                    wait_ms = 2200
                    for c in lc.get("continuations") or []:
                        for k in ("invalidationContinuationData", "timedContinuationData", "reloadContinuationData"):
                            if k in c:
                                next_cont = c[k].get("continuation")
                                wait_ms = int(c[k].get("timeoutMs") or 2200)
                                break
                        if next_cont:
                            break
                    continuation = next_cont or ""

                    actions = lc.get("actions") or []
                    if first_batch:
                        # Record existing history IDs so old messages aren't read aloud
                        for act in actions:
                            item = act.get("addChatItemAction", {}).get("item") or {}
                            for renderer in item.values():
                                if isinstance(renderer, dict) and renderer.get("id"):
                                    self._seen_ids.append(str(renderer["id"]))
                        first_batch = False
                    else:
                        for act in actions:
                            item = act.get("addChatItemAction", {}).get("item") or {}
                            await self._process_item(item)

                    await asyncio.sleep(max(1.2, min(5.0, wait_ms / 1000.0)))
                except asyncio.CancelledError:
                    break
                except Exception as exc:
                    self.engine.state.setdefault("youtube", {})["error"] = str(exc)
                    await asyncio.sleep(3.5)

        yt_state = self.engine.state.setdefault("youtube", {})
        yt_state["connected"] = False
        self.engine.save_state()
        await self.broadcast({"type": "youtube_status", "connected": False, "video_id": video_id, "error": "YouTube LIVE ended"})

    async def _process_item(self, item: dict[str, Any]) -> None:
        if "liveChatTextMessageRenderer" in item:
            rd = item["liveChatTextMessageRenderer"]
            mid = str(rd.get("id") or "")
            if mid and mid in self._seen_ids:
                return
            if mid:
                self._seen_ids.append(mid)
            author = _runs_to_text([rd.get("authorName", {})]) or str(rd.get("authorName", {}).get("simpleText", "Penonton YT"))
            chan_id = str(rd.get("authorExternalChannelId") or author)
            thumbs = rd.get("authorPhoto", {}).get("thumbnails") or []
            avatar = str(thumbs[-1]["url"]) if thumbs else ""
            text = _runs_to_text(rd.get("message", {}).get("runs"))
            await self.engine.handle_comment(author, chan_id, text, avatar, platform="youtube")

        elif "liveChatPaidMessageRenderer" in item or "liveChatPaidStickerRenderer" in item:
            rd = item.get("liveChatPaidMessageRenderer") or item.get("liveChatPaidStickerRenderer") or {}
            mid = str(rd.get("id") or "")
            if mid and mid in self._seen_ids:
                return
            if mid:
                self._seen_ids.append(mid)
            author = str(rd.get("authorName", {}).get("simpleText") or "Sultan YT")
            chan_id = str(rd.get("authorExternalChannelId") or author)
            thumbs = rd.get("authorPhoto", {}).get("thumbnails") or []
            avatar = str(thumbs[-1]["url"]) if thumbs else ""
            paid = str(rd.get("purchaseAmountText", {}).get("simpleText") or "Super Chat")
            note = _runs_to_text(rd.get("message", {}).get("runs"))
            coins = _parse_money_to_coins(paid)
            await self.engine.handle_gift(
                user=author,
                user_id=chan_id,
                gift_name=f"Super Chat {paid}",
                count=1,
                coins_each=coins,
                avatar=avatar,
                note=note,
            )

        elif "liveChatMembershipItemRenderer" in item:
            rd = item["liveChatMembershipItemRenderer"]
            mid = str(rd.get("id") or "")
            if mid and mid in self._seen_ids:
                return
            if mid:
                self._seen_ids.append(mid)
            author = str(rd.get("authorName", {}).get("simpleText") or "Member Baru")
            chan_id = str(rd.get("authorExternalChannelId") or author)
            thumbs = rd.get("authorPhoto", {}).get("thumbnails") or []
            avatar = str(thumbs[-1]["url"]) if thumbs else ""
            await self.engine.handle_gift(
                user=author,
                user_id=chan_id,
                gift_name="YT Membership",
                count=1,
                coins_each=50,
                avatar=avatar,
                note="Selamat bergabung jadi Member!",
            )

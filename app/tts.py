import hashlib
import time
from pathlib import Path

import edge_tts

from app.config import TTS_CACHE_DIR

VOICES = {
    "id-ID-GadisNeural": "Gadis (Indo Natural Cewek)",
    "id-ID-ArdiNeural": "Ardi (Indo Natural Cowok)",
    "en-US-AriaNeural": "Aria (English Natural)",
    "ja-JP-NanamiNeural": "Nanami (Anime/JP Style)",
}


def _prune_old_cache(max_files: int = 80) -> None:
    try:
        files = sorted(TTS_CACHE_DIR.glob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[max_files:]:
            old.unlink(missing_ok=True)
    except Exception:
        pass


async def synthesize_tts(text: str, voice: str = "id-ID-GadisNeural") -> str | None:
    clean = " ".join((text or "").strip().split())
    if not clean:
        return None
    if len(clean) > 220:
        clean = clean[:220]
    if voice not in VOICES:
        voice = "id-ID-GadisNeural"

    key = hashlib.sha1(f"{voice}:{clean}".encode("utf-8")).hexdigest()[:16]
    out_file = TTS_CACHE_DIR / f"tts_{key}.mp3"
    if out_file.exists() and out_file.stat().st_size > 200:
        out_file.touch(exist_ok=True)
        return out_file.name

    try:
        comm = edge_tts.Communicate(clean, voice=voice, rate="+6%")
        tmp = TTS_CACHE_DIR / f"tmp_{key}_{int(time.time()*1000)}.mp3"
        await comm.save(str(tmp))
        if tmp.exists() and tmp.stat().st_size > 200:
            tmp.replace(out_file)
            _prune_old_cache()
            return out_file.name
        tmp.unlink(missing_ok=True)
    except Exception:
        return None
    return None

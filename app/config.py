from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = ROOT_DIR / "app"
STATIC_DIR = ROOT_DIR / "static"
DATA_DIR = ROOT_DIR / "data"
SFX_DIR = DATA_DIR / "sfx"
STICKERS_DIR = DATA_DIR / "stickers"
TTS_CACHE_DIR = DATA_DIR / "tts_cache"
STATE_FILE = DATA_DIR / "studio_state.json"

for _d in (DATA_DIR, SFX_DIR, STICKERS_DIR, TTS_CACHE_DIR):
    _d.mkdir(parents=True, exist_ok=True)

DEFAULT_PORT = 3500

RUNNING_TEXT_TEMPLATES = [
    {"id": "neon_glow", "name": "Neon Glow", "desc": "Glow cyan/magenta tajam"},
    {"id": "pure_text", "name": "Pure Clean", "desc": "Teks murni tanpa kotak"},
    {"id": "hollow_outline", "name": "Hollow Outline", "desc": "Teks transparan bergaris tepi"},
    {"id": "tilted_ribbon", "name": "Tilted Ribbon -3.5°", "desc": "Pita miring elegan"},
    {"id": "dynamic_island", "name": "Dynamic Island", "desc": "Kapsul kaca gelap ala iOS"},
    {"id": "ad_shimmer", "name": "Shimmer Iklan", "desc": "Kilauan cahaya lewat"},
    {"id": "capsule_train", "name": "Kereta Kapsul", "desc": "Pil bergerak beruntun"},
    {"id": "hud_45", "name": "HUD 45° Sci-Fi", "desc": "Sudut futuristik taktis"},
    {"id": "vertical_90", "name": "Vertikal 90°", "desc": "Teks jalan menyamping"},
    {"id": "ticker_breaking", "name": "Breaking Live", "desc": "Bar merah siaran berita"},
    {"id": "gold_sultan", "name": "Gold Sultan", "desc": "Gradien emas mewah"},
    {"id": "crimson_danger", "name": "Crimson Horror", "desc": "Nuansa merah horor"},
    {"id": "arcade_pixel", "name": "Arcade Retro", "desc": "Kotak tebal ala game"},
    {"id": "vaporwave", "name": "Vaporwave", "desc": "Gradasi ungu ke cyan"},
    {"id": "glass_frost", "name": "Frosted Glass", "desc": "Kaca buram lembut"},
    {"id": "cyber_scan", "name": "Cyber Scanline", "desc": "Garis scan terminal"},
    {"id": "tape_street", "name": "Street Tape", "desc": "Lakban kuning industrial"},
    {"id": "minimal_dot", "name": "Minimal Dot", "desc": "Bar tipis + titik LIVE"},
    {"id": "comic_pop", "name": "Comic Pop", "desc": "Bayangan blok tebal"},
    {"id": "chrome_steel", "name": "Chrome Metallic", "desc": "Kilap metalik perak"},
]

RUNNING_TEXT_FONTS = [
    "Plus Jakarta Sans",
    "Inter",
    "Space Grotesk",
    "Bebas Neue",
    "Anton",
    "Bangers",
    "Montserrat",
    "Orbitron",
    "JetBrains Mono",
    "Rubik",
    "Oswald",
    "Syne",
    "Poppins",
]

GIFT_THEMES = [
    {"id": "cyber_neon", "name": "Cyber Neon"},
    {"id": "glass_luxury", "name": "Glass Luxury"},
    {"id": "comic_lucu", "name": "Comic Lucu"},
    {"id": "obsidian_clean", "name": "Obsidian Clean"},
    {"id": "tiktok_pulse", "name": "TikTok Pulse"},
    {"id": "crimson_inferno", "name": "Crimson Inferno"},
    {"id": "emerald_mint", "name": "Emerald Mint"},
    {"id": "gold_sultan", "name": "Gold Sultan"},
    {"id": "vaporwave", "name": "Vaporwave"},
    {"id": "anime_pop", "name": "Anime Pop"},
    {"id": "retro_arcade", "name": "Retro Arcade"},
    {"id": "frost_ice", "name": "Frost Ice"},
    {"id": "minimal_mono", "name": "Minimal Mono"},
    {"id": "midnight_rgb", "name": "Midnight RGB"},
]

SUBTITLE_LAYOUTS = [
    {"id": "inline", "name": "Sejajar (Inline)"},
    {"id": "vertical_word", "name": "1 Kata/Baris Vertikal"},
    {"id": "stairs_down", "name": "Tangga Turun"},
    {"id": "stairs_up", "name": "Tangga Naik"},
    {"id": "zigzag", "name": "Zig-Zag Kiri-Kanan"},
    {"id": "artistic", "name": "Acak Artistik"},
    {"id": "pyramid", "name": "Spotlight Piramida"},
    {"id": "wave", "name": "Gelombang"},
]

SUBTITLE_STYLES = [
    "cyber_kinetic", "hormozi_pop", "netflix_cinema", "youtube_cc",
    "neon_glow", "extrude_3d", "keycap_3d", "comic_pop",
    "glass_bar", "stabilo_mark", "glitch_rgb", "clean_minimal",
]

SCREEN_FX_LIST = [
    {"id": "ngamuk_merah", "name": "Ngamuk Getar Merah", "duration_ms": 2200},
    {"id": "gempa_bass", "name": "Gempa Bass", "duration_ms": 1800},
    {"id": "cyber_glitch", "name": "Cyber Glitch RGB", "duration_ms": 2000},
    {"id": "beku_es", "name": "Beku Es", "duration_ms": 3500},
    {"id": "noir_sinematik", "name": "Noir Sinematik", "duration_ms": 4000},
    {"id": "vhs_90s", "name": "Camcorder VHS 90s", "duration_ms": 4500},
    {"id": "jedag_jedug", "name": "Jedag-Jedug Kamera OBS", "duration_ms": 2600},
]

SABOTAGE_FX_LIST = [
    {"id": "blur_total", "name": "Blur Total", "icon": "🫥"},
    {"id": "upside_down", "name": "Layar Terbalik 180°", "icon": "🙃"},
    {"id": "emoji_rain", "name": "Hujan Emoji", "icon": "🌧️"},
    {"id": "glitch_chaos", "name": "Glitch Gila", "icon": "👾"},
    {"id": "flashlight", "name": "Layar Gelap Senter", "icon": "🔦"},
    {"id": "earthquake", "name": "Goyang Gempa", "icon": "🌋"},
    {"id": "sticker_bomb", "name": "Sticker Bom", "icon": "💥"},
    {"id": "ice_freeze", "name": "Beku Es", "icon": "❄️"},
]

# 54 Built-in Stickers & Badges (24 Streetwear/Print/Editorial + 30 Cinematic Glass/Glow)
BUILTIN_STICKERS: list[dict[str, Any]] = [
    # 24 Streetwear / Print / Editorial
    {"id": "st_receipt", "name": "Struk Kasir Thermal", "cat": "editorial", "badge": "RECEIPT #001 • PAID", "sub": "THANK YOU FOR GIFTING"},
    {"id": "st_tape", "name": "Lakban Kertas Sobek", "cat": "editorial", "badge": "DO NOT CROSS // LIVE", "sub": "TAPE EDITION"},
    {"id": "st_postmark", "name": "Cap Pos Express", "cat": "editorial", "badge": "AIRMAIL • TIKTOK LIVE", "sub": "JAKARTA ID"},
    {"id": "st_swiss", "name": "Swiss Grid 01", "cat": "editorial", "badge": "01 // LIVESTAGE", "sub": "MODERN GRID"},
    {"id": "st_boxlogo", "name": "Streetwear Box Logo", "cat": "editorial", "badge": "GASP // SULTAN", "sub": "LIMITED DROP"},
    {"id": "st_seal", "name": "Circular Stamp Seal", "cat": "editorial", "badge": "CERTIFIED • NO CAP", "sub": "LIVE 100%"},
    {"id": "st_tvbug", "name": "Broadcast TV Bug", "cat": "editorial", "badge": "CH-03 HD", "sub": "SIMULCAST"},
    {"id": "st_clap", "name": "Director Clapperboard", "cat": "editorial", "badge": "SCENE 09 // TAKE 1", "sub": "ACTION!"},
    {"id": "st_barcode", "name": "Barcode Tag", "cat": "editorial", "badge": "|| ||| | |||| ||", "sub": "SKU-999-LIVE"},
    {"id": "st_warning", "name": "Hazard Caution", "cat": "editorial", "badge": "WARNING: LOUD", "sub": "HIGH VOLTAGE"},
    {"id": "st_magazine", "name": "Editorial Cover", "cat": "editorial", "badge": "STREAMER OF THE DAY", "sub": "VOL. 11"},
    {"id": "st_polaroid", "name": "Polaroid FrameTag", "cat": "editorial", "badge": "CAPTURED LIVE", "sub": "2026"},
    {"id": "st_fragile", "name": "Fragile Handle", "cat": "editorial", "badge": "FRAGILE: MENTAL", "sub": "HANDLE W/ ROSE"},
    {"id": "st_vip_pass", "name": "Backstage VIP Pass", "cat": "editorial", "badge": "ALL ACCESS PASS", "sub": "CREATOR"},
    {"id": "st_retro_pc", "name": "Win95 Dialog", "cat": "editorial", "badge": "GIFT.EXE", "sub": "CLICK OK"},
    {"id": "st_news_flash", "name": "Koran Headline", "cat": "editorial", "badge": "BREAKING NEWS", "sub": "LIVE HARI INI"},
    {"id": "st_ticket", "name": "Cinema Ticket", "cat": "editorial", "badge": "ADMIT ONE", "sub": "ROW A • SEAT 1"},
    {"id": "st_vinyl", "name": "Vinyl Label", "cat": "editorial", "badge": "SIDE A • 45 RPM", "sub": "SOUND ON"},
    {"id": "st_parking", "name": "No Camping Sign", "cat": "editorial", "badge": "NO AFK ALLOWED", "sub": "ACTIVE CHAT"},
    {"id": "st_price", "name": "Discount Price Tag", "cat": "editorial", "badge": "1 TAP = 100% HYPE", "sub": "FREE"},
    {"id": "st_stamp_ok", "name": "Approved Red Ink", "cat": "editorial", "badge": "APPROVED!", "sub": "SULTAN PICK"},
    {"id": "st_dossier", "name": "Top Secret File", "cat": "editorial", "badge": "CLASSIFIED", "sub": "KILLER POV"},
    {"id": "st_metro", "name": "Metro Transit", "cat": "editorial", "badge": "LINE 3 • EXPRESS", "sub": "NEXT: FYP"},
    {"id": "st_manual", "name": "Minimal Specs", "cat": "editorial", "badge": "1080P // 60FPS", "sub": "NO DELAY"},
    # 30 Cinematic Glass / Glow
    {"id": "gl_onair", "name": "LED ON AIR", "cat": "glass", "badge": "● ON AIR", "sub": "LIVE STREAM"},
    {"id": "gl_rec4k", "name": "REC 4K Dot", "cat": "glass", "badge": "● REC 4K", "sub": "60 FPS"},
    {"id": "gl_eq", "name": "Audio EQ Bars", "cat": "glass", "badge": "ılıılı VOICE ACTIVE", "sub": "AI CLARITY"},
    {"id": "gl_liquid", "name": "Liquid Glass Pill", "cat": "glass", "badge": "✦ SULTAN ZONE", "sub": "VIP ROOM"},
    {"id": "gl_hype", "name": "Hype Fire", "cat": "glass", "badge": "🔥 HYPE MODE", "sub": "KEEP TAPPING"},
    {"id": "gl_sultan", "name": "Crown Sultan", "cat": "glass", "badge": "👑 SULTAN CLUB", "sub": "TOP SUPPORTER"},
    {"id": "gl_ggwp", "name": "GGWP Neon", "cat": "glass", "badge": "⚡ GGWP!", "sub": "CLUTCH PLAY"},
    {"id": "gl_lucu", "name": "Ngakak Bubble", "cat": "glass", "badge": "🤣 LUCU ABIS", "sub": "HAHAHA"},
    {"id": "gl_dagger", "name": "Dagger Parry", "cat": "glass", "badge": "🗡️ DAGGER READY", "sub": "PARRY TIMING"},
    {"id": "gl_taptap", "name": "Tap-Tap Boost", "cat": "glass", "badge": "❤️ TAP-TAP LAYAR", "sub": "BIAR NAIK FYP"},
    {"id": "gl_follow", "name": "Follow Pill", "cat": "glass", "badge": "➕ FOLLOW GRATIS", "sub": "JOIN KELUARGA"},
    {"id": "gl_share", "name": "Share Squad", "cat": "glass", "badge": "↗ SHARE KE TEMAN", "sub": "RAMEIN LIVE"},
    {"id": "gl_rose", "name": "Rose Target", "cat": "glass", "badge": "🌹 ROSE x1", "sub": "AUTO BACA AI"},
    {"id": "gl_mabar", "name": "Open Mabar", "cat": "glass", "badge": "🎮 MABAR OPEN", "sub": "DROP USERNAME"},
    {"id": "gl_mic", "name": "Mic Live", "cat": "glass", "badge": "🎙️ AI READER ON", "sub": "KOMEN DIBACA"},
    {"id": "gl_shield", "name": "Anti Toxic", "cat": "glass", "badge": "🛡️ CHILL VIBES", "sub": "GOOD ENERGY"},
    {"id": "gl_rocket", "name": "FYP Boost", "cat": "glass", "badge": "🚀 ROAD TO FYP", "sub": "GAS TERUS"},
    {"id": "gl_battery", "name": "Energy 100%", "cat": "glass", "badge": "🔋 HYPE 100%", "sub": "FULL POWER"},
    {"id": "gl_timer", "name": "Night Owl", "cat": "glass", "badge": "🌙 LATE NIGHT LIVE", "sub": "INSOMNIA"},
    {"id": "gl_coffee", "name": "Ngopi Dulu", "cat": "glass", "badge": "☕ SANTAI NGOPI", "sub": "CHILL STREAM"},
    {"id": "gl_skull", "name": "Horor Jump", "cat": "glass", "badge": "💀 JUMPSCARE!", "sub": "AWAS KAGET"},
    {"id": "gl_money", "name": "Gacha Lucky", "cat": "glass", "badge": "🎁 GACHA AKTIF", "sub": "COBA HOKI"},
    {"id": "gl_sword", "name": "Tarik Tambang", "cat": "glass", "badge": "⚔️ TEAM BATTLE", "sub": "PILIH KUBU"},
    {"id": "gl_crown_gold", "name": "King Tahta", "cat": "glass", "badge": "👑 TAHTA KOSONG", "sub": "KUDETA NOW"},
    {"id": "gl_bolt", "name": "Sabotage Warn", "cat": "glass", "badge": "⚡ SABOTASE ON", "sub": "GANGGU HOST"},
    {"id": "gl_disco", "name": "Party Beat", "cat": "glass", "badge": "🪩 JEDAG JEDUG", "sub": "DANCE TIME"},
    {"id": "gl_verified", "name": "Host Verified", "cat": "glass", "badge": "✓ LIVE HOST", "sub": "INTERAKTIF"},
    {"id": "gl_radar", "name": "Radar Ping", "cat": "glass", "badge": "📡 LOW LATENCY", "sub": "0.1MS LOCAL"},
    {"id": "gl_rainbow", "name": "Aurora Glow", "cat": "glass", "badge": "🌈 AURORA FX", "sub": "AESTHETIC"},
    {"id": "gl_star", "name": "Star VIP", "cat": "glass", "badge": "⭐ THANK YOU!", "sub": "APPRECIATE U"},
]


def default_studio_state() -> dict[str, Any]:
    return {
        "username": "@gijeenn",
        "auto_connect": True,
        "connected": False,
        "viewer_count": 0,
        "tap_likes": 0,
        "lite_mode": False,
        "canvas_aspect": "9:16",
        "sfx_local_monitor": True,
        "youtube": {
            "target": "@gijeenn",
            "auto_connect": False,
            "connected": False,
            "video_id": "",
            "title": "",
            "error": "",
        },
        "chibi": {
            "enabled": True,
            "mode": "auto",
            "threshold": 0.045,
            "scale": 1.0,
        },
        "chibi_suzie": {
            "enabled": True,
            "source": "discord",
            "mode": "auto",
            "threshold": 0.035,
            "scale": 1.0,
        },
        "toggles": {
            "gift_popup": True,
            "tts_comment": True,
            "follow_alert": True,
            "share_alert": True,
            "pin_comment": True,
            "top_gifter": True,
            "tap_counter": True,
            "sound_on_gift": True,
            "camera_shake_on_big_gift": True,
        },
        "gift_theme": "cyber_neon",
        "tts": {
            "voice": "id-ID-GadisNeural",
            "read_all_comments": False,
            "min_len": 3,
            "prefix": "",
            "volume": 0.9,
        },
        "running_text": {
            "enabled": True,
            "text": "SELAMAT DATANG DI LIVE! 🔥 TAP-TAP LAYAR & KIRIM GIFT BIAR MAKIN SERU • KOMEN KALIAN DIBACA AI!",
            "template": "neon_glow",
            "font": "Plus Jakarta Sans",
            "color": "#38bdf8",
            "tilt_deg": -2.5,
            "speed": 22,
        },
        "subtitle": {
            "enabled": True,
            "layout": "inline",
            "style": "cyber_kinetic",
            "font_size": 36,
            "color": "#ffffff",
            "accent_color": "#38bdf8",
            "lang": "id-ID",
            "dual_translate": False,
        },
        "games": {
            "king": {
                "enabled": True,
                "min_coup_coins": 50,
                "holder": "Belum Ada Raja",
                "holder_avatar": "",
                "coins": 0,
                "since_ts": 0,
            },
            "tug": {
                "enabled": True,
                "name_a": "TIM SURVIVOR",
                "name_b": "TIM KILLER",
                "score_a": 50,
                "score_b": 50,
            },
            "gacha": {
                "enabled": True,
                "min_coins": 5,
                "last_drop": None,
            },
            "sabotage": {
                "enabled": True,
                "min_coins": 10,
                "repair_coins": 30,
                "active_fx": None,
            },
            "billboard": {
                "enabled": True,
                "min_coins": 20,
                "duration_sec": 35,
                "message": "Kirim Gift ≥ 20 Koin untuk pasang pesanmu di Billboard Sultan!",
                "author": "VIP Billboard",
                "expires_at": 0,
            },
        },
        "active_stickers": ["gl_onair", "gl_taptap"],
        "widget_transforms": {
            "sticker_dock": {"x": 50, "y": 5, "scale": 0.92, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "running_text": {"x": 50, "y": 11, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "king_throne": {"x": 50, "y": 21, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "tug_of_war": {"x": 50, "y": 32, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "billboard": {"x": 50, "y": 43, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "gift_stage": {"x": 50, "y": 57, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "top_gifters": {"x": 50, "y": 71, "scale": 0.95, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "chat_pin": {"x": 50, "y": 81, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "subtitle_box": {"x": 50, "y": 91, "scale": 1.0, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
        },
        "widget_transforms_land": {
            "sticker_dock": {"x": 83, "y": 8, "scale": 0.85, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "running_text": {"x": 36, "y": 8, "scale": 0.95, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "king_throne": {"x": 18, "y": 23, "scale": 0.82, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "tug_of_war": {"x": 18, "y": 40, "scale": 0.82, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "billboard": {"x": 18, "y": 57, "scale": 0.82, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "gift_stage": {"x": 80, "y": 42, "scale": 0.9, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "top_gifters": {"x": 25, "y": 88, "scale": 0.9, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "chat_pin": {"x": 78, "y": 74, "scale": 0.9, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
            "subtitle_box": {"x": 58, "y": 90, "scale": 0.95, "rotX": 0, "rotY": 0, "skew": 0, "locked": False},
        },
        "hotkey_sfx": {
            "Numpad1": "vine-boom",
            "Numpad2": "mgs-alert",
            "Numpad3": "prowler",
            "Numpad4": "among-us-sus",
            "Numpad5": "bruh",
            "Numpad6": "sheesh",
            "Numpad7": "record-scratch",
            "Numpad8": "tuco-get-out",
            "Numpad9": "cihuy",
            "End": "ara-ara",
            "Numpad0": "airhorn",
        },
        "top_gifters": [],
    }

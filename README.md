# LiveStage Studio v1.1.0 — All-in-One TikTok Live Overlay Cockpit

Studio overlay lokal ringan & gratis berbasis Python + FastAPI + WebSockets untuk kreator **TikTok LIVE**, **OBS Studio**, dan **TikTok LIVE Studio** — cukup pakai **1-Link Browser Source** (`http://localhost:3500/live`).

## Fitur Utama

- **1-Link Transparan OBS / TikTok LIVE Studio (`/live` & `/overlay`)**
  - Kanvas `9:16` (Portrait) & `16:9` (Landscape) dengan drag-and-drop widget + rotasi **Tembok 3D (`RotX`, `RotY`, `Skew`, `Scale`, `Lock`)**.
  - **Mode Ringan (`⚡`)**: matikan efek blur agar tetap enteng di laptop RAM 8 GB.
- **Koneksi Langsung TikTok LIVE (`TikTokLive`)**
  - Tanpa kuota/token berbayar, plus endpoint webhook **`POST /api/event`** kompatibel dengan **IndoFinity**, serta tombol **Simulasi Instan** (*Tes Rose*, *Tes Sultan 50*, *Tes Komen AI*, *Follow*, *Tap-Tap +50*).
- **5 Interaksi Cuan + Leaderboard & Tap-Tap**
  1. **Rebutan Tahta (King of the Screen)** — perebutan tahta otomatis dari gift.
  2. **Tarik Tambang 2 Kubu** — didorong via gift & komentar (`#a` / `#b`).
  3. **Mystery Box / Gacha** — drop tier `COMMON` hingga `MYTHIC`.
  4. **Sabotase Layar (8 Efek) + Perbaiki** — *Blur Total*, *Layar Terbalik 180°*, *Hujan Emoji*, *Glitch Gila*, *Layar Gelap Senter*, *Goyang Gempa*, *Sticker Bom*, *Beku Es*.
  5. **Billboard Sultan** — pin pesan VIP pengirim gift.
  - **Penghitung Tap-Tap Layar (`❤️`)** & **Top Gifter Card**.
- **Pembaca Komen AI (`Edge-TTS`) & Subtitle Kinetik Real-Time**
  - Suara neural Indonesia (`id-ID-GadisNeural`, `id-ID-ArdiNeural`) + Inggris/Jepang, dengan **14 Tema Kartu Pop-up Gift**.
  - Live Subtitle via Web Speech API (Chrome/Edge) dengan **8 Pola Layout Kata**, **12 Gaya Teks**, dan export **`.SRT` / `.TXT`**.
- **Running Text, Stiker, Efek Layar OBS & Soundboard**
  - **20 Template Running Text** + **13 Font** + **54 Stiker Bawaan** + upload stiker **`PNG / GIF / WebP`**.
  - **7 Efek Kamera & Layar OBS** (*Ngamuk Getar Merah*, *Gempa Bass*, *Cyber Glitch RGB*, *Beku Es*, *Noir Sinematik*, *VHS 90s*, *Jedag-Jedug*).
  - **27 Soundboard SFX** siap pencet (`F1`–`F9`).

## Cara Menjalankan di Windows

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\Jalankan_LiveOverlayStudio.bat
```

Atau jalankan langsung:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:fast_app --host 127.0.0.1 --port 3500 --workers 1
```

Lalu:
1. Buka Cockpit di browser: **`http://localhost:3500`**
2. Tambahkan **Browser Source** di OBS Studio / TikTok LIVE Studio menuju: **`http://localhost:3500/live`** (`1080×1920`).

## Menjalankan Tes

```powershell
.\.venv\Scripts\python.exe tests\test_studio_api.py
```

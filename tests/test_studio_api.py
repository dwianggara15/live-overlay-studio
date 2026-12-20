import sys
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import fast_app


def run_tests() -> None:
    client = TestClient(fast_app)

    # 1. Health & HTML pages
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True and "youtube_connected" in r.json()

    st_r = client.get("/api/state")
    assert st_r.status_code == 200 and "Numpad1" in st_r.json().get("hotkey_sfx", {}) and "End" in st_r.json().get("hotkey_sfx", {})

    r_home = client.get("/")
    assert r_home.status_code == 200 and "LiveStage Studio" in r_home.text

    r_live = client.get("/live")
    assert r_live.status_code == 200 and "overlay_engine.js" in r_live.text

    r_overlay = client.get("/overlay")
    assert r_overlay.status_code == 200

    r_chibi = client.get("/chibi")
    assert r_chibi.status_code == 200 and "/static/chibi" in r_chibi.text

    r_suzie = client.get("/chibi/suzie")
    assert r_suzie.status_code == 200 and "/static/chibi_suzie" in r_suzie.text

    r_sub = client.get("/subathon")
    assert r_sub.status_code == 200 and "03:00:00" in r_sub.text

    r_hud = client.get("/roblox-hud")
    assert r_hud.status_code == 200 and "SUBATHON" in r_hud.text

    r_sa = client.post("/api/subathon/action", json={"action": "start"})
    assert r_sa.status_code == 200 and r_sa.json()["subathon"]["running"] is True
    r_sa2 = client.post("/api/subathon/action", json={"action": "add_rp", "rp": 25000})
    assert r_sa2.status_code == 200 and r_sa2.json()["subathon"]["current_rp"] >= 25000
    r_sa3 = client.post("/api/subathon/action", json={"action": "reset"})
    assert r_sa3.status_code == 200 and r_sa3.json()["subathon"]["remaining_sec"] == 10800

    r_mic = client.get("/api/mic/level")
    assert r_mic.status_code == 200 and "level" in r_mic.json() and "suzie_level" in r_mic.json()

    r_src = client.get("/api/chibi/sources")
    assert r_src.status_code == 200 and "devices" in r_src.json() and "apps" in r_src.json()

    r_react = client.post("/api/chibi/react/shock")
    assert r_react.status_code == 200

    r_react_sz = client.post("/api/chibi/react/talk?char=suzie")
    assert r_react_sz.status_code == 200

    # 2. Catalog counts match full TriVisual/LiveThree feature parity
    cat = client.get("/api/catalog").json()
    assert len(cat["running_text_templates"]) == 20
    assert len(cat["running_text_fonts"]) == 13
    assert len(cat["gift_themes"]) == 14
    assert len(cat["subtitle_layouts"]) == 8
    assert len(cat["subtitle_styles"]) == 12
    assert len(cat["screen_fx"]) == 7
    assert len(cat["sabotage_fx"]) == 8
    assert len(cat["builtin_stickers"]) == 54
    assert len(cat["sfx_list"]) >= 25

    # 3. WebSocket live broadcast + Simulate Gift (King coup, Tug, Gacha, Sabotage, Billboard, TTS)
    with client.websocket_connect("/ws") as ws:
        init_msg = ws.receive_json()
        assert init_msg["type"] == "state_sync"

        sim = client.post(
            "/api/simulate/gift",
            json={"user": "SultanTest", "gift_name": "Crown", "count": 1, "coins_each": 60, "note": "Gas Live!"},
        )
        assert sim.status_code == 200
        ev = ws.receive_json()
        assert ev["type"] == "gift"
        assert ev["king_changed"] is True
        assert ev["state_games"]["king"]["holder"] == "SultanTest"
        assert ev["state_games"]["billboard"]["author"] == "SultanTest"
        assert ev["gacha_drop"] is not None

        # 4. Screen FX & Soundboard SFX
        fx_r = client.post("/api/fx/trigger", json={"fx_id": "jedag_jedug"})
        assert fx_r.status_code == 200
        assert ws.receive_json()["type"] == "screen_fx"

        sfx_r = client.post("/api/sfx/play/vine-boom")
        assert sfx_r.status_code == 200
        assert ws.receive_json()["type"] == "sfx"

        stop_r = client.post("/api/sfx/stop")
        assert stop_r.status_code == 200

        sc_r = client.post("/api/simulate/superchat?user=SultanYT&amount=Rp%2020.000&note=Test%20YT")
        assert sc_r.status_code == 200 and sc_r.json()["coins"] == 100
        ev_sc = ws.receive_json()
        assert ev_sc["type"] == "gift" and "Super Chat" in ev_sc["gift_name"]

    # 5. Reset state cleanly after test
    client.post("/api/state/reset_games")
    print("ALL LIVESTAGE STUDIO API & WEBSOCKET TESTS PASSED!")


if __name__ == "__main__":
    run_tests()

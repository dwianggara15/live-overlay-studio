let STUDIO_STATE = null;
let STUDIO_CATALOG = null;
let PREVIEW_ENGINE = null;
let SELECTED_WIDGET = "running_text";
let TRANSCRIPT_LOG = [];
let RECOGNITION = null;
let MIC_ACTIVE = false;

const TOGGLE_LABELS = {
  gift_popup: "🎁 Pop-up Gift",
  tts_comment: "🎙️ Baca Komen AI",
  follow_alert: "➕ Notif Follow",
  share_alert: "↗️ Notif Share",
  pin_comment: "📌 Pin Komen ke Layar",
  top_gifter: "🏆 Top Gifter Card",
  tap_counter: "❤️ Penghitung Tap-Tap",
  sound_on_gift: "🔊 SFX Otomatis Gift",
  camera_shake_on_big_gift: "⚡ Jedag-Jedug Gift Sultan",
};

async function apiJson(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function patchState(patch) {
  STUDIO_STATE = await apiJson("/api/state", { method: "POST", body: JSON.stringify(patch) });
  syncUI();
}

function copyText(txt) {
  navigator.clipboard?.writeText(txt).catch(() => {});
  const btn = document.getElementById("btnCopyLive");
  const prev = btn.textContent;
  btn.textContent = "✓ Link OBS Tersalin!";
  setTimeout(() => (btn.textContent = prev), 1800);
}

window.copyText = copyText;

window.simGift = (name, count, coins, note = "") =>
  apiJson("/api/simulate/gift", {
    method: "POST",
    body: JSON.stringify({ user: coins >= 40 ? "SultanRaka" : "MochiViewer", gift_name: name, count, coins_each: coins, note }),
  });

window.simComment = () =>
  apiJson("/api/simulate/comment", {
    method: "POST",
    body: JSON.stringify({ user: "angga_fans", text: "Keren banget kak livenya! Semangat clutch!" }),
  });

window.simCustomComment = (text) =>
  apiJson("/api/simulate/comment", {
    method: "POST",
    body: JSON.stringify({ user: "TimPlayer", text }),
  });

window.simFollow = () => apiJson("/api/simulate/follow?user=FabarNewbie", { method: "POST" });
window.simLike = () => apiJson("/api/simulate/like?user=TapMaster&count=50", { method: "POST" });
window.resetGames = () => apiJson("/api/state/reset_games", { method: "POST" });
window.triggerFx = (fx_id) => apiJson("/api/fx/trigger", { method: "POST", body: JSON.stringify({ fx_id }) });
window.testBillboard = () => {
  const msg = document.getElementById("inBbTest").value.trim() || "Pesan Sultan: Gas terus bang jangan kasih kendor!";
  simGift("Crown", 1, 25, msg);
};

window.sendManualSub = () => {
  const inp = document.getElementById("inManualSub");
  const text = inp.value.trim();
  if (!text) return;
  pushSubtitleText(text, true);
  inp.value = "";
};

async function pushSubtitleText(text, isFinal) {
  await apiJson("/api/subtitle", { method: "POST", body: JSON.stringify({ text, translated: "", is_final: isFinal }) });
  if (isFinal) {
    TRANSCRIPT_LOG.push({ t: new Date(), text });
  }
}

window.exportTranscript = (fmt) => {
  if (!TRANSCRIPT_LOG.length) return alert("Belum ada transkrip suara yang tercatat!");
  let content = "";
  if (fmt === "txt") {
    content = TRANSCRIPT_LOG.map((r) => `[${r.t.toLocaleTimeString()}] ${r.text}`).join("\n");
  } else {
    content = TRANSCRIPT_LOG.map((r, i) => {
      const s = String(i * 3).padStart(2, "0");
      const e = String(i * 3 + 3).padStart(2, "0");
      return `${i + 1}\n00:00:${s},000 --> 00:00:${e},000\n${r.text}\n`;
    }).join("\n");
  }
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `livestage_subtitle.${fmt}`;
  a.click();
};

window.uploadSticker = async () => {
  const f = document.getElementById("inStickerUpload").files[0];
  if (!f) return;
  const fd = new FormData();
  fd.append("file", f);
  await fetch("/api/stickers/upload", { method: "POST", body: fd });
  STUDIO_CATALOG = await apiJson("/api/catalog");
  renderCatalogGrids();
};

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });
}

function loadTransformControls(slotId) {
  SELECTED_WIDGET = slotId;
  document.getElementById("selectedSlotBadge").textContent = slotId;
  document.getElementById("trTargetName").textContent = slotId;
  const t = (STUDIO_STATE?.widget_transforms || {})[slotId] || { scale: 1, rotX: 0, rotY: 0, skew: 0, locked: false };
  document.getElementById("trScale").value = t.scale ?? 1;
  document.getElementById("trRotX").value = t.rotX ?? 0;
  document.getElementById("trRotY").value = t.rotY ?? 0;
  document.getElementById("trSkew").value = t.skew ?? 0;
  document.getElementById("btnLockWidget").textContent = t.locked ? "🔒 Locked" : "🔓 Unlock";
}

function renderCatalogGrids() {
  const cat = STUDIO_CATALOG;
  const st = STUDIO_STATE;

  // Gift Themes (14)
  const gGrid = document.getElementById("giftThemesGrid");
  gGrid.innerHTML = "";
  cat.gift_themes.forEach((th) => {
    const b = document.createElement("button");
    b.className = `chip ${st.gift_theme === th.id ? "active" : ""}`;
    b.textContent = th.name;
    b.onclick = () => patchState({ gift_theme: th.id });
    gGrid.appendChild(b);
  });

  // Sabotage FX (8)
  const sabGrid = document.getElementById("sabotageGrid");
  sabGrid.innerHTML = "";
  cat.sabotage_fx.forEach((s) => {
    const b = document.createElement("button");
    b.className = "chip";
    b.textContent = `${s.icon} ${s.name}`;
    b.onclick = () => triggerFx(s.id);
    sabGrid.appendChild(b);
  });

  // Subtitle Layouts (8)
  const slGrid = document.getElementById("subLayoutsGrid");
  slGrid.innerHTML = "";
  cat.subtitle_layouts.forEach((l) => {
    const b = document.createElement("button");
    b.className = `chip ${st.subtitle?.layout === l.id ? "active" : ""}`;
    b.textContent = l.name;
    b.onclick = () => patchState({ subtitle: { layout: l.id } });
    slGrid.appendChild(b);
  });

  // Subtitle Styles (12)
  const ssGrid = document.getElementById("subStylesGrid");
  ssGrid.innerHTML = "";
  cat.subtitle_styles.forEach((sId) => {
    const b = document.createElement("button");
    b.className = `chip ${st.subtitle?.style === sId ? "active" : ""}`;
    b.textContent = sId.replace("_", " ").toUpperCase();
    b.onclick = () => patchState({ subtitle: { style: sId } });
    ssGrid.appendChild(b);
  });

  // Running Text Fonts (13) & Templates (20)
  const selFont = document.getElementById("selRtFont");
  if (!selFont.options.length) {
    cat.running_text_fonts.forEach((f) => {
      const opt = document.createElement("option");
      opt.value = f;
      opt.textContent = f;
      selFont.appendChild(opt);
    });
  }
  selFont.value = st.running_text?.font || "Plus Jakarta Sans";

  const rtGrid = document.getElementById("rtTemplatesGrid");
  rtGrid.innerHTML = "";
  cat.running_text_templates.forEach((t) => {
    const b = document.createElement("button");
    b.className = `chip ${st.running_text?.template === t.id ? "active" : ""}`;
    b.textContent = t.name;
    b.title = t.desc;
    b.onclick = () => patchState({ running_text: { template: t.id } });
    rtGrid.appendChild(b);
  });

  // Stickers (54 built-in + custom)
  const stGrid = document.getElementById("stickersGrid");
  stGrid.innerHTML = "";
  const activeSet = new Set(st.active_stickers || []);
  [...cat.custom_stickers, ...cat.builtin_stickers].forEach((stk) => {
    const b = document.createElement("button");
    b.className = `chip ${activeSet.has(stk.id) ? "active" : ""}`;
    b.textContent = stk.badge || `🖼️ ${stk.name}`;
    b.title = stk.name;
    b.onclick = () => {
      const next = new Set(STUDIO_STATE.active_stickers || []);
      if (next.has(stk.id)) next.delete(stk.id);
      else next.add(stk.id);
      patchState({ active_stickers: Array.from(next) });
    };
    stGrid.appendChild(b);
  });

  // Screen FX (7)
  const fxGrid = document.getElementById("screenFxGrid");
  fxGrid.innerHTML = "";
  cat.screen_fx.forEach((fx) => {
    const b = document.createElement("button");
    b.className = "btn";
    b.style.padding = "12px";
    b.textContent = `⚡ ${fx.name}`;
    b.onclick = () => triggerFx(fx.id);
    fxGrid.appendChild(b);
  });

  // Soundboard (27 SFX)
  const sfxGrid = document.getElementById("sfxGrid");
  sfxGrid.innerHTML = "";
  const hotkeyRev = {};
  Object.entries(st.hotkey_sfx || {}).forEach(([hk, sName]) => (hotkeyRev[sName] = hk));
  cat.sfx_list.forEach((name) => {
    const b = document.createElement("button");
    b.className = "sfx-pad";
    const hk = hotkeyRev[name] ? `<span class="sfx-hotkey">${hotkeyRev[name]}</span>` : "";
    b.innerHTML = `<span style="font-weight:800;font-size:12px">🔊 ${name}</span>${hk}`;
    b.onclick = () => apiJson(`/api/sfx/play/${encodeURIComponent(name)}`, { method: "POST" });
    sfxGrid.appendChild(b);
  });

  // TTS voices
  const selV = document.getElementById("selTtsVoice");
  if (!selV.options.length) {
    Object.entries(cat.tts_voices).forEach(([id, label]) => {
      const opt = document.createElement("option");
      opt.value = id;
      opt.textContent = label;
      selV.appendChild(opt);
    });
  }
  selV.value = st.tts?.voice || "id-ID-GadisNeural";
}

function syncUI() {
  const st = STUDIO_STATE;
  if (!st) return;
  document.body.classList.toggle("lite-mode", Boolean(st.lite_mode));
  document.getElementById("btnLiteMode").textContent = `⚡ Mode Ringan: ${st.lite_mode ? "ON" : "OFF"}`;
  document.getElementById("btnLiteMode").classList.toggle("active", Boolean(st.lite_mode));

  const badge = document.getElementById("statusBadge");
  badge.textContent = st.connected ? `● LIVE ${st.username}` : "● READY";
  badge.classList.toggle("live", Boolean(st.connected));
  document.getElementById("statCounts").textContent = `👁️ ${st.viewer_count || 0} • ❤️ ${Number(st.tap_likes || 0).toLocaleString("id-ID")}`;

  const box = document.getElementById("previewCanvasBox");
  box.classList.toggle("landscape", st.canvas_aspect === "16:9");
  document.getElementById("btnAspect").textContent = st.canvas_aspect === "16:9" ? "🖥️ 16:9" : "📱 9:16";

  document.getElementById("inUsername").value = st.username || "@gijeenn";
  document.getElementById("inMinLen").value = st.tts?.min_len ?? 3;
  document.getElementById("inKingMin").value = st.games?.king?.min_coup_coins ?? 50;
  document.getElementById("inTugA").value = st.games?.tug?.name_a || "TIM SURVIVOR";
  document.getElementById("inTugB").value = st.games?.tug?.name_b || "TIM KILLER";
  document.getElementById("inGachaMin").value = st.games?.gacha?.min_coins ?? 5;
  document.getElementById("inRtText").value = st.running_text?.text || "";
  document.getElementById("inRtColor").value = st.running_text?.color || "#38bdf8";
  document.getElementById("inRtTilt").value = st.running_text?.tilt_deg ?? -2.5;

  const tGrid = document.getElementById("togglesGrid");
  tGrid.innerHTML = "";
  Object.entries(TOGGLE_LABELS).forEach(([k, label]) => {
    const row = document.createElement("label");
    row.className = "toggle-item";
    row.innerHTML = `<span>${label}</span><input type="checkbox" ${st.toggles?.[k] ? "checked" : ""} />`;
    row.querySelector("input").onchange = (e) => patchState({ toggles: { [k]: e.target.checked } });
    tGrid.appendChild(row);
  });

  renderCatalogGrids();
  PREVIEW_ENGINE.renderState(st, STUDIO_CATALOG);
}

function bindInputs() {
  document.getElementById("btnCopyLive").onclick = () => copyText(`${location.origin}/live`);
  document.getElementById("btnLiteMode").onclick = () => patchState({ lite_mode: !STUDIO_STATE.lite_mode });
  document.getElementById("btnAspect").onclick = () =>
    patchState({ canvas_aspect: STUDIO_STATE.canvas_aspect === "9:16" ? "16:9" : "9:16" });

  document.getElementById("btnConnect").onclick = () =>
    apiJson("/api/tiktok/connect", { method: "POST", body: JSON.stringify({ username: document.getElementById("inUsername").value }) });
  document.getElementById("btnDisconnect").onclick = () => apiJson("/api/tiktok/disconnect", { method: "POST" });

  document.getElementById("selTtsVoice").onchange = (e) => patchState({ tts: { voice: e.target.value } });
  document.getElementById("inMinLen").onchange = (e) => patchState({ tts: { min_len: Number(e.target.value) } });
  document.getElementById("inKingMin").onchange = (e) => patchState({ games: { king: { min_coup_coins: Number(e.target.value) } } });
  document.getElementById("inTugA").onchange = (e) => patchState({ games: { tug: { name_a: e.target.value } } });
  document.getElementById("inTugB").onchange = (e) => patchState({ games: { tug: { name_b: e.target.value } } });
  document.getElementById("inGachaMin").onchange = (e) => patchState({ games: { gacha: { min_coins: Number(e.target.value) } } });

  document.getElementById("inRtText").onchange = (e) => patchState({ running_text: { text: e.target.value } });
  document.getElementById("selRtFont").onchange = (e) => patchState({ running_text: { font: e.target.value } });
  document.getElementById("inRtColor").onchange = (e) => patchState({ running_text: { color: e.target.value } });
  document.getElementById("inRtTilt").oninput = (e) => patchState({ running_text: { tilt_deg: Number(e.target.value) } });

  document.getElementById("inManualSub").addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendManualSub();
  });

  // 3D Transform sliders
  ["trScale", "trRotX", "trRotY", "trSkew"].forEach((id) => {
    document.getElementById(id).oninput = () => {
      const patch = {
        scale: Number(document.getElementById("trScale").value),
        rotX: Number(document.getElementById("trRotX").value),
        rotY: Number(document.getElementById("trRotY").value),
        skew: Number(document.getElementById("trSkew").value),
      };
      patchState({ widget_transforms: { [SELECTED_WIDGET]: patch } });
    };
  });
  document.getElementById("btnLockWidget").onclick = () => {
    const cur = (STUDIO_STATE.widget_transforms || {})[SELECTED_WIDGET] || {};
    patchState({ widget_transforms: { [SELECTED_WIDGET]: { locked: !cur.locked } } }).then(() => loadTransformControls(SELECTED_WIDGET));
  };

  // Hotkeys F1-F9 inside Cockpit
  window.addEventListener("keydown", (e) => {
    const sfxName = (STUDIO_STATE?.hotkey_sfx || {})[e.key];
    if (sfxName) {
      e.preventDefault();
      apiJson(`/api/sfx/play/${encodeURIComponent(sfxName)}`, { method: "POST" });
    }
  });

  // Web Speech API Real-Time Mic Subtitle
  const btnMic = document.getElementById("btnMicSub");
  btnMic.onclick = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return alert("Gunakan Google Chrome atau Microsoft Edge untuk Mic Live Subtitle.");
    if (MIC_ACTIVE) {
      MIC_ACTIVE = false;
      RECOGNITION?.stop();
      btnMic.textContent = "🎙️ Mulai Mic Subtitle";
      btnMic.classList.remove("danger");
      return;
    }
    RECOGNITION = new SR();
    RECOGNITION.lang = document.getElementById("selSubLang").value;
    RECOGNITION.continuous = true;
    RECOGNITION.interimResults = true;
    RECOGNITION.onresult = (ev) => {
      const last = ev.results[ev.results.length - 1];
      if (!last) return;
      pushSubtitleText(last[0].transcript, last.isFinal);
    };
    RECOGNITION.onend = () => { if (MIC_ACTIVE) RECOGNITION.start(); };
    MIC_ACTIVE = true;
    RECOGNITION.start();
    btnMic.textContent = "⏹️ Stop Mic Subtitle";
    btnMic.classList.add("danger");
  };
}

function connectWS() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws`);
  ws.onmessage = (e) => {
    try {
      const msg = JSON.parse(e.data);
      if (msg.type === "state_sync") {
        STUDIO_STATE = msg.state;
        syncUI();
      } else {
        if (msg.type === "tiktok_status") {
          STUDIO_STATE.connected = msg.connected;
          syncUI();
        } else if (msg.type === "viewer_count") {
          STUDIO_STATE.viewer_count = msg.viewer_count;
          document.getElementById("statCounts").textContent = `👁️ ${msg.viewer_count} • ❤️ ${Number(STUDIO_STATE.tap_likes || 0).toLocaleString("id-ID")}`;
        } else if (msg.type === "like") {
          STUDIO_STATE.tap_likes = msg.tap_likes;
          document.getElementById("statCounts").textContent = `👁️ ${STUDIO_STATE.viewer_count || 0} • ❤️ ${Number(msg.tap_likes || 0).toLocaleString("id-ID")}`;
        }
        PREVIEW_ENGINE.handleEvent(msg);
      }
    } catch (_) {}
  };
  ws.onclose = () => setTimeout(connectWS, 1500);
}

(async function init() {
  setupTabs();
  const canvasBox = document.getElementById("previewCanvasBox");
  PREVIEW_ENGINE = window.LiveStageOverlay.createOverlayEngine(canvasBox, {
    editMode: true,
    playAudio: false, // keep audio on OBS /live or explicit click to avoid double echo
    onSelectWidget: (id) => loadTransformControls(id),
    onDragWidget: (id, t) => patchState({ widget_transforms: { [id]: { x: t.x, y: t.y } } }),
  });

  [STUDIO_STATE, STUDIO_CATALOG] = await Promise.all([apiJson("/api/state"), apiJson("/api/catalog")]);
  bindInputs();
  syncUI();
  loadTransformControls("running_text");
  connectWS();
})();

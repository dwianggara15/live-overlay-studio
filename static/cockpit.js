let STUDIO_STATE = null;
let STUDIO_CATALOG = null;
let PREVIEW_ENGINE = null;
let SELECTED_WIDGET = "running_text";
let TRANSCRIPT_LOG = [];
let RECOGNITION = null;
let MIC_ACTIVE = false;

const TOGGLE_LABELS = {
  gift_popup: "Pop-up Gift",
  tts_comment: "Baca Komen AI",
  follow_alert: "Notif Follow",
  share_alert: "Notif Share",
  pin_comment: "Pin Komen ke Layar",
  top_gifter: "Top Gifter Card",
  tap_counter: "Penghitung Tap-Tap",
  sound_on_gift: "SFX Otomatis Gift",
  camera_shake_on_big_gift: "Jedag-Jedug Gift Sultan",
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

window.copyText = function (txt, btn) {
  navigator.clipboard?.writeText(txt).catch(() => {});
  const target = btn || document.getElementById("btnCopyLive");
  const prev = target.textContent;
  target.textContent = "Tersalin!";
  setTimeout(() => (target.textContent = prev), 1500);
};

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
window.simSuperChat = () =>
  apiJson("/api/simulate/superchat?user=SultanYT&amount=Rp%2020.000&note=Gacor%20mainnya%20Bang!", { method: "POST" });
window.simLike = () => apiJson("/api/simulate/like?user=TapMaster&count=50", { method: "POST" });
window.resetGames = () => apiJson("/api/state/reset_games", { method: "POST" });
window.subAction = (action, seconds = 0, rp = 0) =>
  apiJson("/api/subathon/action", { method: "POST", body: JSON.stringify({ action, seconds, rp }) }).then((r) => {
    if (r?.subathon && STUDIO_STATE) {
      STUDIO_STATE.subathon = r.subathon;
      syncSubathonUI();
    }
  });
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
  if (isFinal) TRANSCRIPT_LOG.push({ t: new Date(), text });
}

window.exportTranscript = (fmt) => {
  if (!TRANSCRIPT_LOG.length) return alert("Belum ada transkrip suara yang tercatat!");
  const content =
    fmt === "txt"
      ? TRANSCRIPT_LOG.map((r) => `[${r.t.toLocaleTimeString()}] ${r.text}`).join("\n")
      : TRANSCRIPT_LOG.map((r, i) => `${i + 1}\n00:00:${String(i * 3).padStart(2, "0")},000 --> 00:00:${String(i * 3 + 3).padStart(2, "0")},000\n${r.text}\n`).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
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
  document.querySelectorAll("#sceneModeSeg button").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#sceneModeSeg button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      PREVIEW_ENGINE.setScene(btn.dataset.scene);
    });
  });
}

function activeTransformKey() {
  return STUDIO_STATE?.canvas_aspect === "16:9" ? "widget_transforms_land" : "widget_transforms";
}

function loadTransformControls(slotId) {
  SELECTED_WIDGET = slotId;
  document.getElementById("trTargetName").textContent = slotId;
  const t = ((STUDIO_STATE || {})[activeTransformKey()] || {})[slotId] || { scale: 1, rotX: 0, rotY: 0, skew: 0, locked: false };
  document.getElementById("trScale").value = t.scale ?? 1;
  document.getElementById("trRotX").value = t.rotX ?? 0;
  document.getElementById("trRotY").value = t.rotY ?? 0;
  document.getElementById("trSkew").value = t.skew ?? 0;
  document.getElementById("btnLockWidget").textContent = t.locked ? "Locked" : "Unlock";
}

function renderCatalogGrids() {
  const cat = STUDIO_CATALOG;
  const st = STUDIO_STATE;

  const gGrid = document.getElementById("giftThemesGrid");
  gGrid.innerHTML = "";
  cat.gift_themes.forEach((th) => {
    const b = document.createElement("button");
    b.className = `chip ${st.gift_theme === th.id ? "active" : ""}`;
    b.textContent = th.name;
    b.onclick = () => patchState({ gift_theme: th.id });
    gGrid.appendChild(b);
  });

  const sabGrid = document.getElementById("sabotageGrid");
  sabGrid.innerHTML = "";
  cat.sabotage_fx.forEach((s) => {
    const b = document.createElement("button");
    b.className = "chip";
    b.textContent = `${s.icon} ${s.name}`;
    b.onclick = () => triggerFx(s.id);
    sabGrid.appendChild(b);
  });

  const slGrid = document.getElementById("subLayoutsGrid");
  slGrid.innerHTML = "";
  cat.subtitle_layouts.forEach((l) => {
    const b = document.createElement("button");
    b.className = `chip ${st.subtitle?.layout === l.id ? "active" : ""}`;
    b.textContent = l.name;
    b.onclick = () => patchState({ subtitle: { layout: l.id } });
    slGrid.appendChild(b);
  });

  const ssGrid = document.getElementById("subStylesGrid");
  ssGrid.innerHTML = "";
  cat.subtitle_styles.forEach((sId) => {
    const b = document.createElement("button");
    b.className = `chip ${st.subtitle?.style === sId ? "active" : ""}`;
    b.textContent = sId.replace("_", " ").toUpperCase();
    b.onclick = () => patchState({ subtitle: { style: sId } });
    ssGrid.appendChild(b);
  });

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

  const stGrid = document.getElementById("stickersGrid");
  stGrid.innerHTML = "";
  const activeSet = new Set(st.active_stickers || []);
  [...cat.custom_stickers, ...cat.builtin_stickers].forEach((stk) => {
    const b = document.createElement("button");
    b.className = `chip ${activeSet.has(stk.id) ? "active" : ""}`;
    b.textContent = stk.badge || stk.name;
    b.title = stk.name;
    b.onclick = () => {
      const next = new Set(STUDIO_STATE.active_stickers || []);
      if (next.has(stk.id)) next.delete(stk.id);
      else next.add(stk.id);
      patchState({ active_stickers: Array.from(next) });
    };
    stGrid.appendChild(b);
  });

  const fxGrid = document.getElementById("screenFxGrid");
  fxGrid.innerHTML = "";
  cat.screen_fx.forEach((fx) => {
    const b = document.createElement("button");
    b.className = "btn";
    b.style.padding = "12px";
    b.textContent = fx.name;
    b.onclick = () => triggerFx(fx.id);
    fxGrid.appendChild(b);
  });

  const sfxGrid = document.getElementById("sfxGrid");
  sfxGrid.innerHTML = "";
  const hotkeyRev = {};
  Object.entries(st.hotkey_sfx || {}).forEach(([hk, sName]) => {
    if (!hotkeyRev[sName]) hotkeyRev[sName] = hk.replace("Numpad", "Num ");
  });
  cat.sfx_list.forEach((name) => {
    const b = document.createElement("button");
    b.className = "sfx-pad";
    const hk = hotkeyRev[name] ? `<span class="sfx-hk">${hotkeyRev[name]}</span>` : "";
    b.innerHTML = `<span style="font-weight:700;font-size:12px">${name}</span>${hk}`;
    b.onclick = () => apiJson(`/api/sfx/play/${encodeURIComponent(name)}`, { method: "POST" });
    sfxGrid.appendChild(b);
  });

  const numGrid = document.getElementById("numpadBindGrid");
  if (numGrid) {
    const KEYS = [
      ["Numpad1", "Num 1"], ["Numpad2", "Num 2"], ["Numpad3", "Num 3"],
      ["Numpad4", "Num 4"], ["Numpad5", "Num 5"], ["Numpad6", "Num 6"],
      ["Numpad7", "Num 7"], ["Numpad8", "Num 8"], ["Numpad9", "Num 9"],
      ["Numpad0", "Num 0"], ["End", "End"],
    ];
    numGrid.innerHTML = "";
    KEYS.forEach(([keyId, keyLabel]) => {
      const row = document.createElement("div");
      row.className = "row";
      row.style.gap = "6px";
      const tag = document.createElement("span");
      tag.className = "pill cyan";
      tag.style.minWidth = "56px";
      tag.style.justifyContent = "center";
      tag.textContent = keyLabel;
      const sel = document.createElement("select");
      sel.style.flex = "1";
      const emptyOpt = document.createElement("option");
      emptyOpt.value = "";
      emptyOpt.textContent = "— Nonaktif —";
      sel.appendChild(emptyOpt);
      cat.sfx_list.forEach((s) => {
        const o = document.createElement("option");
        o.value = s;
        o.textContent = s;
        sel.appendChild(o);
      });
      sel.value = (st.hotkey_sfx || {})[keyId] || "";
      sel.onchange = () => patchState({ hotkey_sfx: { [keyId]: sel.value } });
      row.appendChild(tag);
      row.appendChild(sel);
      numGrid.appendChild(row);
    });
  }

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

  document.getElementById("btnLiteMode").textContent = `Mode Ringan: ${st.lite_mode ? "ON" : "OFF"}`;
  document.getElementById("btnLiteMode").classList.toggle("active", Boolean(st.lite_mode));

  const yt = st.youtube || {};
  const badge = document.getElementById("statusBadge");
  const liveParts = [];
  if (st.connected) liveParts.push(`TT ${st.username}`);
  if (yt.connected) liveParts.push(`YT LIVE`);
  badge.textContent = liveParts.length ? `● ${liveParts.join(" + ")}` : (st.auto_connect || yt.auto_connect ? "● AUTO-READY" : "● STANDBY");
  badge.classList.toggle("live", Boolean(st.connected || yt.connected));
  document.getElementById("statCounts").innerHTML = `${window.LSIcons.svg("eye", 13)} ${st.viewer_count || 0} · ${window.LSIcons.svg("heart", 13)} ${Number(st.tap_likes || 0).toLocaleString("id-ID")}`;

  const box = document.getElementById("previewCanvasBox");
  box.classList.toggle("land", st.canvas_aspect === "16:9");
  document.getElementById("btnAspect").textContent = st.canvas_aspect === "16:9" ? "16:9" : "9:16";

  document.getElementById("chkAutoConnect").checked = st.auto_connect !== false;
  document.getElementById("inUsername").value = st.username || "@gijeenn";
  if (document.getElementById("inYtTarget")) {
    document.getElementById("inYtTarget").value = yt.target || "@gijeenn";
    document.getElementById("chkYtAuto").checked = Boolean(yt.auto_connect);
    const ytNote = document.getElementById("ytStatusNote");
    if (yt.connected) {
      ytNote.textContent = `● Terhubung ke YouTube Live (${yt.video_id || ""}) ${yt.title ? "— " + yt.title : ""}`;
      ytNote.style.color = "var(--emerald)";
    } else if (yt.error) {
      ytNote.textContent = `Status YouTube: ${yt.error}`;
      ytNote.style.color = "var(--pink)";
    } else {
      ytNote.textContent = "Status YouTube: Standby (siap dipakai untuk YouTube Live saat TikTok sedang suspend).";
      ytNote.style.color = "var(--muted)";
    }
  }
  if (document.getElementById("chkSfxLocal")) {
    document.getElementById("chkSfxLocal").checked = st.sfx_local_monitor !== false;
  }
  syncSubathonUI();
  document.getElementById("inMinLen").value = st.tts?.min_len ?? 3;
  document.getElementById("inKingMin").value = st.games?.king?.min_coup_coins ?? 50;
  document.getElementById("inTugA").value = st.games?.tug?.name_a || "TIM SURVIVOR";
  document.getElementById("inTugB").value = st.games?.tug?.name_b || "TIM KILLER";
  document.getElementById("inGachaMin").value = st.games?.gacha?.min_coins ?? 5;
  document.getElementById("inRtText").value = st.running_text?.text || "";
  document.getElementById("inRtColor").value = st.running_text?.color || "#38bdf8";
  document.getElementById("inRtTilt").value = st.running_text?.tilt_deg ?? -2.5;

  // Chibi controls sync
  const ch = st.chibi || {};
  document.getElementById("inChibiThresh").value = ch.threshold ?? 0.045;
  document.getElementById("lblChibiTh").textContent = Number(ch.threshold ?? 0.045).toFixed(3);
  document.getElementById("chibiMeterTh").style.left = `${Math.min(100, ((ch.threshold ?? 0.045) / 0.25) * 100)}%`;
  document.getElementById("inChibiScale").value = ch.scale ?? 1.0;
  document.getElementById("lblChibiScale").textContent = `${Number(ch.scale ?? 1.0).toFixed(2)}x`;
  document.querySelectorAll("#chibiModesGrid button").forEach((b) => {
    b.classList.toggle("active", b.dataset.cmode === (ch.mode || "auto"));
  });

  // Suzie controls sync
  const sz = st.chibi_suzie || {};
  const selSz = document.getElementById("selSuzieSource");
  if (selSz && sz.source) {
    if (![...selSz.options].some((o) => o.value === sz.source)) {
      const opt = document.createElement("option");
      opt.value = sz.source;
      opt.textContent = sz.source;
      selSz.appendChild(opt);
    }
    selSz.value = sz.source;
  }
  if (document.getElementById("inSuzieThresh")) {
    document.getElementById("inSuzieThresh").value = sz.threshold ?? 0.035;
    document.getElementById("lblSuzieTh").textContent = Number(sz.threshold ?? 0.035).toFixed(3);
    document.getElementById("suzieMeterTh").style.left = `${Math.min(100, ((sz.threshold ?? 0.035) / 0.25) * 100)}%`;
    document.getElementById("inSuzieScale").value = sz.scale ?? 1.0;
    document.getElementById("lblSuzieScale").textContent = `${Number(sz.scale ?? 1.0).toFixed(2)}x`;
    document.querySelectorAll("#suzieModesGrid button[data-smode]").forEach((b) => {
      b.classList.toggle("active", b.dataset.smode === (sz.mode || "auto"));
    });
  }

  const tGrid = document.getElementById("togglesGrid");
  tGrid.innerHTML = "";
  Object.entries(TOGGLE_LABELS).forEach(([k, label]) => {
    const row = document.createElement("label");
    row.className = "switch-card";
    row.innerHTML = `<span>${label}</span><input type="checkbox" ${st.toggles?.[k] ? "checked" : ""} />`;
    row.querySelector("input").onchange = (e) => patchState({ toggles: { [k]: e.target.checked } });
    tGrid.appendChild(row);
  });

  renderCatalogGrids();
  PREVIEW_ENGINE.renderState(st, STUDIO_CATALOG);
}

function syncSubathonUI() {
  const sb = STUDIO_STATE?.subathon;
  if (!sb || !document.getElementById("cockpitSubClock")) return;
  let rem = Number(sb.remaining_sec ?? 10800);
  if (sb.running && Number(sb.last_tick_ts || 0) > 0) {
    rem = Math.max(0, rem - Math.max(0, Date.now() / 1000 - Number(sb.last_tick_ts)));
  }
  const s = Math.floor(rem);
  const clk = [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map((v) => String(v).padStart(2, "0")).join(":");
  document.getElementById("cockpitSubClock").textContent = clk;
  document.getElementById("inSubLabel").value = sb.goal_label || "GRINDING PAYLATER";
  document.getElementById("inSubSecPerCoin").value = sb.sec_per_coin ?? 5;
  document.getElementById("inSubCurRp").value = sb.current_rp ?? 0;
  document.getElementById("inSubTgtRp").value = sb.target_rp ?? 1500000;
  document.getElementById("inSubHint").value = sb.hint_text || "";
}

function updateCockpitChibi(m) {
  const isSuzie = (m.char || "daegun") === "suzie";
  const img = document.getElementById(isSuzie ? "cockpitSuzieImg" : "cockpitChibiImg");
  const fill = document.getElementById(isSuzie ? "suzieMeterFill" : "chibiMeterFill");
  if (!img || !fill) return;
  fill.style.width = `${Math.min(100, (Number(m.level || 0) / 0.25) * 100)}%`;
  let key = "idle";
  const isTalk = Boolean(m.talking) || m.mode === "talk";
  if (m.mode === "angry" || m.mode === "shock" || m.mode === "afk" || m.mode === "deafen") key = m.mode;
  else key = isTalk ? "talk" : "idle";
  const folder = isSuzie ? "/static/chibi_suzie" : "/static/chibi";
  const src = `${folder}/${key}.webp`;
  if (!img.src.endsWith(src)) img.src = src;
  img.classList.toggle("talk", isTalk);
}

async function refreshSuzieSources() {
  try {
    const data = await apiJson("/api/chibi/sources");
    const sel = document.getElementById("selSuzieSource");
    if (!sel) return;
    const current = STUDIO_STATE?.chibi_suzie?.source || sel.value || "discord";
    const baseOpts = [
      { value: "discord", label: `Discord Voice Call (${data.apps?.some((a) => a.toLowerCase().includes("discord")) ? "Discord Terdeteksi ✓" : "Discord.exe"})` },
      { value: "whatsapp", label: `WhatsApp Call (${data.apps?.some((a) => a.toLowerCase().includes("whatsapp")) ? "WhatsApp Terdeteksi ✓" : "WhatsApp.exe"})` },
    ];
    (data.devices || []).forEach((d) => {
      baseOpts.push({ value: `device:${d.id}`, label: `Mic Lokal: ${d.name}` });
    });
    baseOpts.push({ value: "manual", label: "Manual / Mode Tes" });
    sel.innerHTML = "";
    baseOpts.forEach((o) => {
      const opt = document.createElement("option");
      opt.value = o.value;
      opt.textContent = o.label;
      sel.appendChild(opt);
    });
    sel.value = current;
  } catch (_) {}
}

function bindInputs() {
  document.getElementById("btnCopyLive").onclick = () => copyText(`${location.origin}/live`);
  document.getElementById("btnLiteMode").onclick = () => patchState({ lite_mode: !STUDIO_STATE.lite_mode });
  document.getElementById("btnAspect").onclick = () =>
    patchState({ canvas_aspect: STUDIO_STATE.canvas_aspect === "9:16" ? "16:9" : "9:16" });

  document.getElementById("chkAutoConnect").onchange = (e) => patchState({ auto_connect: e.target.checked });
  document.getElementById("btnConnect").onclick = () =>
    apiJson("/api/tiktok/connect", { method: "POST", body: JSON.stringify({ username: document.getElementById("inUsername").value }) });
  document.getElementById("btnDisconnect").onclick = () => apiJson("/api/tiktok/disconnect", { method: "POST" });

  if (document.getElementById("btnYtConnect")) {
    document.getElementById("chkYtAuto").onchange = (e) => patchState({ youtube: { auto_connect: e.target.checked } });
    document.getElementById("btnYtConnect").onclick = async () => {
      try {
        await apiJson("/api/youtube/connect", { method: "POST", body: JSON.stringify({ target: document.getElementById("inYtTarget").value }) });
      } catch (err) {
        const ytNote = document.getElementById("ytStatusNote");
        if (ytNote) {
          ytNote.textContent = `Gagal konek YT: ${err.message}`;
          ytNote.style.color = "var(--pink)";
        }
      }
    };
    document.getElementById("btnYtDisconnect").onclick = () => apiJson("/api/youtube/disconnect", { method: "POST" });
  }
  if (document.getElementById("chkSfxLocal")) {
    document.getElementById("chkSfxLocal").onchange = (e) => patchState({ sfx_local_monitor: e.target.checked });
    document.getElementById("btnStopSfx").onclick = () => apiJson("/api/sfx/stop", { method: "POST" });
  }

  if (document.getElementById("inSubLabel")) {
    document.getElementById("inSubLabel").onchange = (e) => patchState({ subathon: { goal_label: e.target.value } });
    document.getElementById("inSubSecPerCoin").onchange = (e) => patchState({ subathon: { sec_per_coin: Number(e.target.value) } });
    document.getElementById("inSubCurRp").onchange = (e) => patchState({ subathon: { current_rp: Number(e.target.value) } });
    document.getElementById("inSubTgtRp").onchange = (e) => patchState({ subathon: { target_rp: Number(e.target.value) } });
    document.getElementById("inSubHint").onchange = (e) => patchState({ subathon: { hint_text: e.target.value } });
    setInterval(() => {
      if (STUDIO_STATE?.subathon?.running) syncSubathonUI();
    }, 1000);
  }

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

  document.getElementById("inChibiThresh").oninput = (e) => patchState({ chibi: { threshold: Number(e.target.value) } });
  document.getElementById("inChibiScale").oninput = (e) => patchState({ chibi: { scale: Number(e.target.value) } });
  document.querySelectorAll("#chibiModesGrid button").forEach((b) => {
    b.onclick = () => patchState({ chibi: { mode: b.dataset.cmode } });
  });

  if (document.getElementById("selSuzieSource")) {
    document.getElementById("selSuzieSource").onchange = (e) => patchState({ chibi_suzie: { source: e.target.value } });
    document.getElementById("inSuzieThresh").oninput = (e) => patchState({ chibi_suzie: { threshold: Number(e.target.value) } });
    document.getElementById("inSuzieScale").oninput = (e) => patchState({ chibi_suzie: { scale: Number(e.target.value) } });
    document.querySelectorAll("#suzieModesGrid button[data-smode]").forEach((b) => {
      b.onclick = () => patchState({ chibi_suzie: { mode: b.dataset.smode } });
    });
    document.getElementById("btnTestSuzieTalk").onclick = () =>
      apiJson("/api/chibi/react/talk?char=suzie&duration=2.5", { method: "POST" });
    setTimeout(refreshSuzieSources, 900);
  }

  document.getElementById("inManualSub").addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendManualSub();
  });

  ["trScale", "trRotX", "trRotY", "trSkew"].forEach((id) => {
    document.getElementById(id).oninput = () => {
      const k = activeTransformKey();
      patchState({
        [k]: {
          [SELECTED_WIDGET]: {
            scale: Number(document.getElementById("trScale").value),
            rotX: Number(document.getElementById("trRotX").value),
            rotY: Number(document.getElementById("trRotY").value),
            skew: Number(document.getElementById("trSkew").value),
          },
        },
      });
    };
  });

  document.getElementById("btnLockWidget").onclick = () => {
    const k = activeTransformKey();
    const cur = (STUDIO_STATE[k] || {})[SELECTED_WIDGET] || {};
    patchState({ [k]: { [SELECTED_WIDGET]: { locked: !cur.locked } } }).then(() => loadTransformControls(SELECTED_WIDGET));
  };

  // Global Numpad & End hotkeys are handled natively in Windows by backend GlobalHotkeyService (avoids double-trigger)

  const btnMic = document.getElementById("btnMicSub");
  btnMic.onclick = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return alert("Gunakan Google Chrome / Microsoft Edge untuk Mic Live Subtitle.");
    if (MIC_ACTIVE) {
      MIC_ACTIVE = false;
      RECOGNITION?.stop();
      btnMic.textContent = "Mulai Mic Subtitle";
      btnMic.classList.remove("danger");
      return;
    }
    RECOGNITION = new SR();
    RECOGNITION.lang = document.getElementById("selSubLang").value;
    RECOGNITION.continuous = true;
    RECOGNITION.interimResults = true;
    RECOGNITION.onresult = (ev) => {
      const last = ev.results[ev.results.length - 1];
      if (last) pushSubtitleText(last[0].transcript, last.isFinal);
    };
    RECOGNITION.onend = () => { if (MIC_ACTIVE) RECOGNITION.start(); };
    MIC_ACTIVE = true;
    RECOGNITION.start();
    btnMic.textContent = "Stop Mic Subtitle";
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
      } else if (msg.type === "chibi_state") {
        updateCockpitChibi(msg);
      } else {
        if (msg.type === "tiktok_status") {
          STUDIO_STATE.connected = msg.connected;
          syncUI();
        } else if (msg.type === "youtube_status") {
          STUDIO_STATE.youtube = { ...(STUDIO_STATE.youtube || {}), ...msg };
          syncUI();
        } else if (msg.type === "subathon_update" && msg.subathon) {
          STUDIO_STATE.subathon = msg.subathon;
          syncSubathonUI();
        } else if (msg.type === "viewer_count") {
          STUDIO_STATE.viewer_count = msg.viewer_count;
        } else if (msg.type === "like") {
          STUDIO_STATE.tap_likes = msg.tap_likes;
        }
        PREVIEW_ENGINE.handleEvent(msg);
      }
    } catch (_) {}
  };
  ws.onclose = () => setTimeout(connectWS, 1500);
}

(async function init() {
  window.LSIcons?.hydrate();
  setupTabs();
  PREVIEW_ENGINE = window.LiveStageOverlay.createOverlayEngine(document.getElementById("previewCanvasBox"), {
    editMode: true,
    scene: true,
    playAudio: false,
    onSelectWidget: (id) => loadTransformControls(id),
    onDragWidget: (id, t, key) => patchState({ [key]: { [id]: { x: t.x, y: t.y } } }),
  });

  [STUDIO_STATE, STUDIO_CATALOG] = await Promise.all([apiJson("/api/state"), apiJson("/api/catalog")]);
  bindInputs();
  syncUI();
  loadTransformControls("running_text");
  connectWS();
})();

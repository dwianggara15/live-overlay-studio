/**
 * Shared overlay engine used by both OBS /live browser source and Pilot Cockpit 9:16 canvas.
 */
(function (global) {
  const SLOT_META = [
    { id: "running_text", label: "Running Text" },
    { id: "king_throne", label: "1. Rebutan Tahta" },
    { id: "tug_of_war", label: "2. Tarik Tambang" },
    { id: "billboard", label: "5. Billboard Sultan" },
    { id: "gift_stage", label: "Gift & Gacha Stage" },
    { id: "top_gifters", label: "Top Gifter & Tap-Tap" },
    { id: "chat_pin", label: "Komen & Reader" },
    { id: "subtitle_box", label: "Subtitle Kinetik" },
    { id: "sticker_dock", label: "Stiker & Badges" },
  ];

  function escHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function createOverlayEngine(container, opts = {}) {
    const editMode = Boolean(opts.editMode);
    const playAudio = opts.playAudio !== false;
    const onSelectWidget = opts.onSelectWidget || (() => {});
    const onDragWidget = opts.onDragWidget || (() => {});

    let state = null;
    let catalog = null;
    let selectedSlot = null;
    let audioCtxUnlocked = false;
    const activeGiftTimers = new Map();
    let activeFxTimer = null;
    let activeSabTimer = null;
    let rainInterval = null;
    let subtitleClearTimer = null;

    container.innerHTML = `
      <div class="ov-stage ${editMode ? "edit-mode" : ""}" id="ovStageRoot">
        <div class="ov-widgets-wrap" id="ovWidgetsWrap"></div>
        <div class="ov-fx-layer" id="ovFxLayer"></div>
        <div id="ovSabBannerMount"></div>
      </div>
    `;

    const stageRoot = container.querySelector("#ovStageRoot");
    const widgetsWrap = container.querySelector("#ovWidgetsWrap");
    const sabBannerMount = container.querySelector("#ovSabBannerMount");

    SLOT_META.forEach((m) => {
      const slot = document.createElement("div");
      slot.className = "ov-slot";
      slot.dataset.slot = m.id;
      slot.innerHTML = `<span class="ov-slot-tag">${m.label}</span><div class="ov-slot-body"></div>`;
      widgetsWrap.appendChild(slot);

      if (editMode) {
        let dragging = false;
        let startX = 0, startY = 0, origX = 50, origY = 50;
        slot.addEventListener("pointerdown", (e) => {
          e.stopPropagation();
          selectSlot(m.id);
          const t = (state?.widget_transforms || {})[m.id] || { x: 50, y: 50 };
          if (t.locked) return;
          dragging = true;
          startX = e.clientX;
          startY = e.clientY;
          origX = t.x ?? 50;
          origY = t.y ?? 50;
          slot.setPointerCapture(e.pointerId);
        });
        slot.addEventListener("pointermove", (e) => {
          if (!dragging) return;
          const rect = stageRoot.getBoundingClientRect();
          const dxPct = ((e.clientX - startX) / rect.width) * 100;
          const dyPct = ((e.clientY - startY) / rect.height) * 100;
          const nx = Math.max(8, Math.min(92, Math.round((origX + dxPct) * 10) / 10));
          const ny = Math.max(5, Math.min(95, Math.round((origY + dyPct) * 10) / 10));
          const t = state.widget_transforms[m.id] || {};
          t.x = nx;
          t.y = ny;
          state.widget_transforms[m.id] = t;
          applySlotTransform(slot, t);
        });
        slot.addEventListener("pointerup", () => {
          if (!dragging) return;
          dragging = false;
          const t = (state?.widget_transforms || {})[m.id];
          if (t) onDragWidget(m.id, t);
        });
      }
    });

    function selectSlot(id) {
      selectedSlot = id;
      widgetsWrap.querySelectorAll(".ov-slot").forEach((el) => {
        el.classList.toggle("selected", el.dataset.slot === id);
      });
      onSelectWidget(id);
    }

    function applySlotTransform(slotEl, t) {
      const x = t?.x ?? 50;
      const y = t?.y ?? 50;
      const sc = t?.scale ?? 1;
      const rx = t?.rotX ?? 0;
      const ry = t?.rotY ?? 0;
      const sk = t?.skew ?? 0;
      slotEl.style.left = `${x}%`;
      slotEl.style.top = `${y}%`;
      slotEl.style.transform = `translate(-50%, -50%) scale(${sc}) rotateX(${rx}deg) rotateY(${ry}deg) skewX(${sk}deg)`;
    }

    function playSound(url, vol = 0.85) {
      if (!playAudio || !url) return;
      try {
        const a = new Audio(url);
        a.volume = Math.max(0, Math.min(1, vol));
        a.play().catch(() => {});
      } catch (_) {}
    }

    function fallbackWebTTS(text) {
      if (!playAudio || !("speechSynthesis" in window)) return;
      try {
        const u = new SpeechSynthesisUtterance(text);
        u.lang = "id-ID";
        window.speechSynthesis.speak(u);
      } catch (_) {}
    }

    function renderState(nextState, nextCatalog) {
      if (nextCatalog) catalog = nextCatalog;
      state = nextState;
      if (!state) return;

      stageRoot.classList.toggle("lite-mode", Boolean(state.lite_mode));

      const transforms = state.widget_transforms || {};
      widgetsWrap.querySelectorAll(".ov-slot").forEach((slotEl) => {
        applySlotTransform(slotEl, transforms[slotEl.dataset.slot] || {});
      });

      renderRunningText();
      renderKing();
      renderTug();
      renderBillboard();
      renderTopGifters();
      renderStickers();
      if (!state.toggles?.pin_comment) {
        getBody("chat_pin").innerHTML = "";
      }
      if (!state.subtitle?.enabled) {
        getBody("subtitle_box").innerHTML = "";
      }
    }

    function getBody(id) {
      return widgetsWrap.querySelector(`.ov-slot[data-slot="${id}"] .ov-slot-body`);
    }

    function renderRunningText() {
      const rt = state.running_text || {};
      const body = getBody("running_text");
      if (!rt.enabled) {
        body.innerHTML = "";
        return;
      }
      const speedSec = Math.max(6, 42 - Number(rt.speed || 22));
      body.innerHTML = `
        <div class="rt-wrap rt-${escHtml(rt.template || "neon_glow")}" style="--rt-color:${escHtml(rt.color || "#38bdf8")}; --rt-speed:${speedSec}s; font-family:'${escHtml(rt.font || "Plus Jakarta Sans")}', sans-serif; transform: rotate(${Number(rt.tilt_deg || 0)}deg);">
          <div class="rt-track" style="color:${escHtml(rt.color || "#38bdf8")}">${escHtml(rt.text)}</div>
        </div>
      `;
    }

    function renderKing() {
      const king = state.games?.king || {};
      const body = getBody("king_throne");
      if (!king.enabled) { body.innerHTML = ""; return; }
      body.innerHTML = `
        <div class="cuan-card king-card">
          <div>
            <div class="king-title">👑 1. REBUTAN TAHTA (KING OF THE SCREEN)</div>
            <div class="king-holder">${escHtml(king.holder || "Belum Ada Raja")}</div>
          </div>
          <div class="king-badge">Kudeta ≥ ${Number(king.min_coup_coins || 50)} Koin • ${Number(king.coins || 0)}🪙</div>
        </div>
      `;
    }

    function renderTug() {
      const tug = state.games?.tug || {};
      const body = getBody("tug_of_war");
      if (!tug.enabled) { body.innerHTML = ""; return; }
      const a = Number(tug.score_a ?? 50);
      const b = Number(tug.score_b ?? 50);
      body.innerHTML = `
        <div class="cuan-card">
          <div class="tug-head">
            <span style="color:#fb7185">⚔️ ${escHtml(tug.name_a || "KUBU A")} (${a}%)</span>
            <span style="color:#94a3b8;font-size:10px">2. TARIK TAMBANG</span>
            <span style="color:#38bdf8">${escHtml(tug.name_b || "KUBU B")} (${b}%)</span>
          </div>
          <div class="tug-bar-bg">
            <div class="tug-a" style="width:${a}%"></div>
            <div class="tug-b" style="width:${b}%"></div>
          </div>
        </div>
      `;
    }

    function renderBillboard() {
      const bb = state.games?.billboard || {};
      const body = getBody("billboard");
      if (!bb.enabled) { body.innerHTML = ""; return; }
      body.innerHTML = `
        <div class="cuan-card billboard-card">
          <div class="bb-label">📌 BILLBOARD SULTAN • ${escHtml(bb.author || "VIP")}</div>
          <div class="bb-msg">"${escHtml(bb.message || "")}"</div>
        </div>
      `;
    }

    function renderTopGifters() {
      const body = getBody("top_gifters");
      const showTop = state.toggles?.top_gifter;
      const showTap = state.toggles?.tap_counter;
      if (!showTop && !showTap) { body.innerHTML = ""; return; }
      const list = (state.top_gifters || []).slice(0, 3);
      const rows = list.map((g, i) =>
        `<div style="display:flex;justify-content:space-between;margin-top:3px"><span>#${i+1} ${escHtml(g.user)}</span><b style="color:#fbbf24">${g.coins}🪙</b></div>`
      ).join("") || `<div style="opacity:0.6">Belum ada gift masuk</div>`;
      body.innerHTML = `
        <div>
          ${showTap ? `<div class="tap-pill">❤️ TAP-TAP: <span>${Number(state.tap_likes || 0).toLocaleString("id-ID")}</span></div>` : ""}
          ${showTop ? `<div class="top-gifters-card"><div style="font-weight:900;color:#fbbf24;font-size:10px;letter-spacing:.06em">🏆 TOP GIFTER</div>${rows}</div>` : ""}
        </div>
      `;
    }

    function renderStickers() {
      const body = getBody("sticker_dock");
      const activeIds = state.active_stickers || [];
      if (!activeIds.length || !catalog) { body.innerHTML = ""; return; }
      const builtinMap = new Map((catalog.builtin_stickers || []).map((s) => [s.id, s]));
      const customMap = new Map((catalog.custom_stickers || []).map((s) => [s.id, s]));
      const html = activeIds.map((id) => {
        const b = builtinMap.get(id);
        if (b) {
          return `<div class="ov-sticker ${b.cat}"><span>${escHtml(b.badge)}</span><span class="ov-sticker-sub">${escHtml(b.sub)}</span></div>`;
        }
        const c = customMap.get(id);
        if (c) {
          return `<img class="ov-sticker-img" src="${escHtml(c.url)}" alt="${escHtml(c.name)}">`;
        }
        return "";
      }).join("");
      body.innerHTML = `<div class="sticker-dock">${html}</div>`;
    }

    function pushGiftPopup(ev) {
      const giftBody = getBody("gift_stage");
      const theme = state?.gift_theme || "cyber_neon";
      if (state?.toggles?.gift_popup) {
        const card = document.createElement("div");
        card.className = `gift-popup theme-${theme}`;
        card.innerHTML = `
          <div style="font-size:32px">${ev.gift_img ? `<img src="${escHtml(ev.gift_img)}" style="width:44px;height:44px;object-fit:contain;border-radius:8px">` : "🌹"}</div>
          <div style="flex:1">
            <div style="font-size:10px;font-weight:800;opacity:0.8;letter-spacing:.08em">GIFT MASUK • ${escHtml(state?.username || "@LIVE")}</div>
            <div style="font-size:16px;font-weight:900">${escHtml(ev.user)}</div>
            <div style="font-size:13px;font-weight:700;opacity:0.9">Kirim ${escHtml(ev.gift_name)} ×${ev.count}</div>
          </div>
          <div style="font-size:16px;font-weight:900;color:#fbbf24">+${ev.coins}🪙</div>
        `;
        giftBody.appendChild(card);
        setTimeout(() => card.remove(), 4200);
      }

      if (ev.gacha_drop) {
        const d = ev.gacha_drop;
        const gCard = document.createElement("div");
        gCard.className = `gift-popup theme-gold_sultan`;
        gCard.style.borderColor = d.color || "#fbbf24";
        gCard.innerHTML = `
          <div style="font-size:30px">${escHtml(d.icon || "🎁")}</div>
          <div style="flex:1">
            <div style="font-size:10px;font-weight:900;color:${escHtml(d.color)}">🎁 MYSTERY BOX GACHA • ${escHtml(d.rarity)}</div>
            <div style="font-size:14px;font-weight:900">${escHtml(d.user)} dapet: ${escHtml(d.prize)}</div>
          </div>
        `;
        giftBody.appendChild(gCard);
        setTimeout(() => gCard.remove(), 4800);
      }

      if (ev.tts_url) playSound(ev.tts_url, state?.tts?.volume ?? 0.9);
      if (ev.sfx) playSound(`/api/sfx/file/${ev.sfx}.mp3`, 0.78);
      if (ev.shake) triggerScreenFx("jedag_jedug", 1800);
    }

    function pushComment(ev) {
      if (state?.toggles?.pin_comment) {
        const body = getBody("chat_pin");
        body.innerHTML = `
          <div class="chat-pin-card">
            <span style="font-size:10px;font-weight:900;color:#38bdf8;letter-spacing:.06em">${ev.tts_url ? "🎙️ BACA KOMEN AI" : "💬 KOMEN LIVE"}</span>
            <div style="margin-top:2px"><b>${escHtml(ev.user)}:</b> ${escHtml(ev.text)}</div>
          </div>
        `;
      }
      if (ev.tts_url) {
        playSound(ev.tts_url, state?.tts?.volume ?? 0.9);
      } else if (state?.toggles?.tts_comment && ev.text && !ev.tts_url) {
        fallbackWebTTS(`${ev.user} bilang ${ev.text}`);
      }
    }

    function pushToast(text, borderColor = "#10b981") {
      const giftBody = getBody("gift_stage");
      const p = document.createElement("div");
      p.className = "toast-pill";
      p.style.borderColor = borderColor;
      p.textContent = text;
      giftBody.appendChild(p);
      setTimeout(() => p.remove(), 3400);
    }

    function pushSubtitle(ev) {
      if (!state?.subtitle?.enabled) return;
      const body = getBody("subtitle_box");
      const s = state.subtitle;
      const words = String(ev.text || "").trim().split(/\s+/).filter(Boolean).slice(-8);
      if (!words.length) { body.innerHTML = ""; return; }
      const mid = Math.floor(words.length / 2);
      const wordHtml = words.map((w, idx) =>
        `<span class="sub-w ${idx === mid ? "spot" : ""}" style="--idx:${idx}; font-size:${Number(s.font_size || 34)}px; color:${escHtml(s.color || "#fff")}">${escHtml(w)}</span>`
      ).join("");
      body.innerHTML = `
        <div class="sub-stage sub-style-${escHtml(s.style || "cyber_kinetic")}">
          <div class="sub-words layout-${escHtml(s.layout || "inline")}">${wordHtml}</div>
          ${s.dual_translate && ev.translated ? `<div class="sub-trans">${escHtml(ev.translated)}</div>` : ""}
        </div>
      `;
      clearTimeout(subtitleClearTimer);
      if (ev.is_final) {
        subtitleClearTimer = setTimeout(() => { body.innerHTML = ""; }, 4500);
      }
    }

    function triggerScreenFx(fxId, durationMs = 2400) {
      const cls = `fx-${fxId}`;
      stageRoot.className = stageRoot.className.replace(/\bfx-\S+/g, "").trim() + " " + cls;
      clearTimeout(activeFxTimer);
      activeFxTimer = setTimeout(() => {
        stageRoot.classList.remove(cls);
      }, durationMs);
    }

    function triggerSabotage(ev) {
      clearSabotage();
      const cls = `sab-${ev.id}`;
      stageRoot.classList.add(cls);
      sabBannerMount.innerHTML = `<div class="sab-banner">${escHtml(ev.icon || "⚡")} SABOTASE: ${escHtml(ev.name)} (${escHtml(ev.by || "Viewer")})!</div>`;
      if (ev.id === "emoji_rain" || ev.id === "sticker_bomb") {
        const emojis = ev.id === "emoji_rain" ? ["🔥", "💀", "🌹", "⚡", "😂", "👑"] : ["💥", "💢", "✨", "👾", "🚨"];
        rainInterval = setInterval(() => {
          const drop = document.createElement("div");
          drop.className = "emoji-rain-drop";
          drop.style.left = `${Math.random() * 90 + 5}%`;
          drop.textContent = emojis[Math.floor(Math.random() * emojis.length)];
          stageRoot.appendChild(drop);
          setTimeout(() => drop.remove(), 2500);
        }, 160);
      }
      activeSabTimer = setTimeout(clearSabotage, 11000);
    }

    function clearSabotage() {
      stageRoot.className = stageRoot.className.replace(/\bsab-\S+/g, "").trim();
      sabBannerMount.innerHTML = "";
      clearInterval(rainInterval);
      clearTimeout(activeSabTimer);
    }

    function handleEvent(msg) {
      if (!msg || !msg.type) return;
      if (msg.type === "state_sync") {
        renderState(msg.state);
      } else if (msg.type === "gift") {
        if (state) {
          state.games = msg.state_games;
          state.top_gifters = msg.top_gifters;
          renderKing();
          renderTug();
          renderBillboard();
          renderTopGifters();
        }
        pushGiftPopup(msg);
        if (msg.sabotage_event) {
          if (msg.sabotage_event.action === "repair") clearSabotage();
          else triggerSabotage(msg.sabotage_event);
        }
      } else if (msg.type === "comment") {
        if (state) renderTug();
        pushComment(msg);
      } else if (msg.type === "follow") {
        pushToast(`➕ ${msg.user} mulai mengikuti LIVE!`, "#10b981");
      } else if (msg.type === "share") {
        pushToast(`↗️ ${msg.user} membagikan LIVE ini!`, "#38bdf8");
      } else if (msg.type === "like") {
        if (state) {
          state.tap_likes = msg.tap_likes;
          renderTopGifters();
        }
      } else if (msg.type === "subtitle") {
        pushSubtitle(msg);
      } else if (msg.type === "screen_fx") {
        triggerScreenFx(msg.fx_id, msg.duration_ms);
      } else if (msg.type === "sabotage") {
        triggerSabotage(msg);
      } else if (msg.type === "sabotage_clear") {
        clearSabotage();
      } else if (msg.type === "sfx") {
        playSound(msg.url, 0.88);
      } else if (msg.type === "stickers_updated") {
        fetch("/api/catalog").then((r) => r.json()).then((cat) => { catalog = cat; renderStickers(); });
      }
    }

    return {
      renderState,
      handleEvent,
      selectSlot,
      triggerScreenFx,
      getSelectedSlot: () => selectedSlot,
    };
  }

  global.LiveStageOverlay = { createOverlayEngine, SLOT_META };
})(window);

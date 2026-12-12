/**
 * LiveStage Studio v2 — shared overlay engine.
 * Renders on a fixed logical canvas (540x960 portrait / 960x540 landscape) that is
 * scaled to fit its container, so the Cockpit preview is pixel-identical to OBS (/live).
 */
(function (global) {
  "use strict";

  const icon = (n, s = 16) => (global.LSIcons ? global.LSIcons.svg(n, s) : "");
  const BASE = { "9:16": [540, 960], "16:9": [960, 540] };

  const SLOT_META = [
    { id: "sticker_dock", label: "Stiker & Badge", ghost: "Area Stiker" },
    { id: "running_text", label: "Running Text", ghost: "Running Text" },
    { id: "king_throne", label: "Rebutan Tahta", ghost: "Rebutan Tahta" },
    { id: "tug_of_war", label: "Tarik Tambang", ghost: "Tarik Tambang" },
    { id: "billboard", label: "Billboard Sultan", ghost: "Billboard Sultan" },
    { id: "top_gifters", label: "Top Gifter & Tap", ghost: "Top Gifter & Tap" },
    { id: "gift_stage", label: "Gift & Gacha", ghost: "Area Pop-up Gift & Gacha" },
    { id: "chat_pin", label: "Komentar & AI Reader", ghost: "Komentar Terpin" },
    { id: "subtitle_box", label: "Subtitle Kinetik", ghost: "Subtitle Kinetik" },
  ];

  const GIFT_EMOJI = {
    rose: "🌹", galaxy: "🌌", crown: "👑", "mystery box": "🎁", doughnut: "🍩", perfume: "🧴",
    tiktok: "🎵", "finger heart": "🫰", gg: "🎮", lion: "🦁", universe: "🪐", rocket: "🚀",
    "heart me": "💖", coffee: "☕", "ice cream cone": "🍦", sunglasses: "😎", hat: "🎩",
    "hand hearts": "🫶", corgi: "🐶", money: "💸", diamond: "💎", confetti: "🎉",
  };

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  function hue(str) {
    let h = 0;
    for (const c of String(str || "")) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return h % 360;
  }
  function initials(name) {
    const clean = String(name || "?").replace(/[^A-Za-z0-9\u00C0-\u024F]/g, "");
    return (clean.slice(0, 2) || "?").toUpperCase();
  }
  function avatar(name, url, size) {
    return `<span class="av" style="--h:${hue(name)};--s:${size}px"><span>${esc(initials(name))}</span>${
      url ? `<img src="${esc(url)}" alt="" referrerpolicy="no-referrer" onerror="this.remove()">` : ""
    }</span>`;
  }
  const fmt = (n) => Number(n || 0).toLocaleString("id-ID");
  function fmtDur(sec) {
    sec = Math.max(0, Math.floor(sec));
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    const p = (x) => String(x).padStart(2, "0");
    return h ? `${h}:${p(m)}:${p(s)}` : `${p(m)}:${p(s)}`;
  }
  const giftEmoji = (name) => GIFT_EMOJI[String(name || "").toLowerCase()] || "🎁";
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  function stickerHtml(s) {
    if (!s) return "";
    if (s.url) return `<img class="stk-img" src="${esc(s.url)}" alt="${esc(s.name)}">`;
    const kind = s.cat === "editorial" ? "editorial" : "glass";
    return `<span class="stk stk-${kind}"><b>${esc(s.badge)}</b><small>${esc(s.sub)}</small></span>`;
  }

  function sceneHtml() {
    return `
      <div class="sc-game"><i class="sc-orb o1"></i><i class="sc-orb o2"></i><i class="sc-orb o3"></i></div>
      <div class="sc-vignette"></div>
      <div class="sc-top">
        <div class="sc-host">${avatar("gijeenn", "", 30)}<div class="sc-host-txt"><b>gijeenn</b><small>12,4 rb suka</small></div><span class="sc-follow">Ikuti</span></div>
        <div class="sc-right">
          <div class="sc-viewers">${avatar("Nadia", "", 22)}${avatar("Raka", "", 22)}${avatar("Bima", "", 22)}</div>
          <span class="sc-count">1,2 rb</span>
          <span class="sc-x">${icon("x", 14)}</span>
        </div>
      </div>
      <div class="sc-bottom">
        <div class="sc-input">Tambahkan komentar…</div>
        <span class="sc-btn">${icon("share", 16)}</span>
        <span class="sc-btn pink">${icon("gift", 16)}</span>
        <span class="sc-btn">${icon("heart", 16)}</span>
      </div>`;
  }

  function createOverlayEngine(container, opts = {}) {
    const editMode = Boolean(opts.editMode);
    const withScene = Boolean(opts.scene);
    const audioAllowed = () =>
      typeof opts.playAudio === "function" ? Boolean(opts.playAudio()) : opts.playAudio !== false;
    const onSelectWidget = opts.onSelectWidget || (() => {});
    const onDragWidget = opts.onDragWidget || (() => {});

    let state = null;
    let catalog = null;
    let aspect = "9:16";
    let scale = 1;
    let selected = null;
    let fxTimer = null;
    let sabTimer = null;
    let rainTimer = null;
    let subClearTimer = null;
    let bbExpiryTimer = null;

    container.innerHTML = `
      <div class="ls-viewport">
        <div class="ls-stage${editMode ? " edit" : ""}">
          ${withScene ? `<div class="ls-scene">${sceneHtml()}</div>` : ""}
          <div class="ls-widgets"></div>
          <div class="ls-fx"></div>
          <div class="ls-sab"></div>
        </div>
      </div>`;

    const viewport = container.querySelector(".ls-viewport");
    const stage = container.querySelector(".ls-stage");
    const widgets = container.querySelector(".ls-widgets");
    const sabMount = container.querySelector(".ls-sab");
    const sceneEl = container.querySelector(".ls-scene");

    const tKey = () => (aspect === "16:9" ? "widget_transforms_land" : "widget_transforms");
    const getT = (id) =>
      ((state && state[tKey()]) || {})[id] || { x: 50, y: 50, scale: 1, rotX: 0, rotY: 0, skew: 0 };
    const body = (id) => widgets.querySelector(`.ls-slot[data-slot="${id}"] .ls-slot-body`);

    function setHtml(id, html) {
      const b = body(id);
      if (!b) return false;
      if (b._sig === html) return false;
      b._sig = html;
      b.innerHTML = html;
      return true;
    }

    function applyT(el, t) {
      el.style.left = `${t.x ?? 50}%`;
      el.style.top = `${t.y ?? 50}%`;
      el.style.transform = `translate(-50%, -50%) scale(${t.scale ?? 1}) rotateX(${t.rotX ?? 0}deg) rotateY(${
        t.rotY ?? 0
      }deg) skewX(${t.skew ?? 0}deg)`;
    }

    function fit() {
      const [W, H] = BASE[aspect];
      stage.style.width = `${W}px`;
      stage.style.height = `${H}px`;
      stage.style.setProperty("--fall", `${H + 80}px`);
      const r = viewport.getBoundingClientRect();
      if (!r.width || !r.height) return;
      scale = Math.min(r.width / W, r.height / H);
      const ox = (r.width - W * scale) / 2;
      const oy = (r.height - H * scale) / 2;
      stage.style.transform = `translate(${ox}px, ${oy}px) scale(${scale})`;
    }
    if (global.ResizeObserver) new ResizeObserver(fit).observe(viewport);
    global.addEventListener("resize", fit);

    function select(id) {
      selected = id;
      widgets.querySelectorAll(".ls-slot").forEach((el) => el.classList.toggle("selected", el.dataset.slot === id));
      onSelectWidget(id);
    }

    function bindDrag(el, id) {
      let drag = null;
      el.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        e.stopPropagation();
        select(id);
        const t = getT(id);
        if (t.locked) return;
        drag = { sx: e.clientX, sy: e.clientY, ox: t.x ?? 50, oy: t.y ?? 50 };
        el.setPointerCapture(e.pointerId);
        el.classList.add("dragging");
      });
      el.addEventListener("pointermove", (e) => {
        if (!drag || !state) return;
        const [W, H] = BASE[aspect];
        const nx = clamp(drag.ox + ((e.clientX - drag.sx) / (W * scale)) * 100, 2, 98);
        const ny = clamp(drag.oy + ((e.clientY - drag.sy) / (H * scale)) * 100, 2, 98);
        const t = { ...getT(id), x: Math.round(nx * 10) / 10, y: Math.round(ny * 10) / 10 };
        state[tKey()] = { ...(state[tKey()] || {}), [id]: t };
        applyT(el, t);
      });
      const end = () => {
        if (!drag) return;
        drag = null;
        el.classList.remove("dragging");
        onDragWidget(id, getT(id), tKey());
      };
      el.addEventListener("pointerup", end);
      el.addEventListener("pointercancel", end);
    }

    SLOT_META.forEach((m) => {
      const el = document.createElement("div");
      el.className = "ls-slot";
      el.dataset.slot = m.id;
      el.innerHTML = `<span class="ls-tag">${esc(m.label)}</span><div class="ls-slot-body" data-ghost="${esc(m.ghost)}"></div>`;
      widgets.appendChild(el);
      if (editMode) bindDrag(el, m.id);
    });

    /* ---------------- AUDIO ---------------- */
    function playSound(url, vol = 0.85) {
      if (!audioAllowed() || !url) return;
      try {
        const a = new Audio(url);
        a.volume = clamp(vol, 0, 1);
        a.play().catch(() => {});
      } catch (_) {}
    }

    /* ---------------- PERSISTENT WIDGETS ---------------- */
    function renderRunningText() {
      const rt = state.running_text || {};
      if (!rt.enabled) return setHtml("running_text", "");
      const sp = Math.max(8, 48 - Number(rt.speed || 22));
      const text = esc(rt.text || "");
      setHtml(
        "running_text",
        `<div class="rt-wrap" style="transform:rotate(${Number(rt.tilt_deg || 0)}deg)">
          <div class="rt rt-${esc(rt.template || "dynamic_island")}" style="--rt-color:${esc(rt.color || "#ffffff")};--rt-speed:${sp}s;--rt-font:'${esc(rt.font || "Inter")}'">
            <span class="rt-badge"><i></i>LIVE</span>
            <div class="rt-mask"><div class="rt-track"><span>${text}</span><span aria-hidden="true">${text}</span></div></div>
          </div>
        </div>`
      );
    }

    function renderKing() {
      const k = (state.games || {}).king || {};
      if (!k.enabled) return setHtml("king_throne", "");
      const empty = !k.holder || k.holder === "Belum Ada Raja";
      const changed = setHtml(
        "king_throne",
        `<div class="w-card king ${empty ? "empty" : ""}">
          <div class="king-crown">${icon("crown", 24)}</div>
          <div class="king-body">
            <div class="w-eyebrow">Raja Layar · Rebutan Tahta</div>
            <div class="king-name">${empty ? "Tahta Kosong" : esc(k.holder)}</div>
            <div class="king-meta">${
              empty
                ? `Kirim gift ≥ ${fmt(k.min_coup_coins)} koin untuk merebut`
                : `${icon("timer", 11)} <span class="king-timer" data-since="${Number(k.since_ts || 0)}"></span>`
            }</div>
          </div>
          <div class="king-side">
            <div class="coin-amt"><i class="coin"></i>${fmt(k.coins)}</div>
            <div class="king-req">Kudeta ≥ ${fmt(k.min_coup_coins)}</div>
          </div>
        </div>`
      );
      if (changed) tick();
    }

    function renderTug() {
      const t = (state.games || {}).tug || {};
      if (!t.enabled) return setHtml("tug_of_war", "");
      const a = clamp(Number(t.score_a ?? 50), 0, 100);
      const b = 100 - a;
      const b_body = body("tug_of_war");
      const existing = b_body && b_body.querySelector(".tug");
      if (existing && b_body._names === `${t.name_a}|${t.name_b}`) {
        existing.querySelector(".tug-fill.a").style.width = `${a}%`;
        existing.querySelector(".tug-fill.b").style.width = `${b}%`;
        existing.querySelector(".tug-knot").style.left = `${a}%`;
        existing.querySelector(".tug-team.a .tug-pct").textContent = `${a}%`;
        existing.querySelector(".tug-team.b .tug-pct").textContent = `${b}%`;
        return;
      }
      setHtml(
        "tug_of_war",
        `<div class="w-card tug">
          <div class="tug-top">
            <div class="tug-team a"><span class="tug-pct">${a}%</span><span class="tug-name">${esc(t.name_a || "Kubu A")}</span></div>
            <div class="tug-label">${icon("swords", 12)}Tarik Tambang</div>
            <div class="tug-team b"><span class="tug-pct">${b}%</span><span class="tug-name">${esc(t.name_b || "Kubu B")}</span></div>
          </div>
          <div class="tug-track">
            <div class="tug-fill a" style="width:${a}%"></div>
            <div class="tug-fill b" style="width:${b}%"></div>
            <div class="tug-knot" style="left:${a}%">VS</div>
          </div>
          <div class="tug-hint">Komen <b>#a</b> / <b>#b</b> atau kirim gift buat dorong kubumu</div>
        </div>`
      );
      if (b_body) b_body._names = `${t.name_a}|${t.name_b}`;
    }

    function renderBillboard() {
      const bb = (state.games || {}).billboard || {};
      if (!bb.enabled) return setHtml("billboard", "");
      const now = Date.now() / 1000;
      const remain = Number(bb.expires_at || 0) - now;
      const active = remain > 0;
      const dur = Math.max(1, Number(bb.duration_sec || 35));
      clearTimeout(bbExpiryTimer);
      if (active) bbExpiryTimer = setTimeout(renderBillboard, remain * 1000 + 50);
      setHtml(
        "billboard",
        `<div class="w-card bb ${active ? "live" : "idle"}">
          <div class="bb-head">
            <span class="bb-ic">${icon("megaphone", 13)}</span>
            <span class="w-eyebrow">Billboard Sultan</span>
            <span class="bb-author">${active ? `${avatar(bb.author, "", 18)}${esc(bb.author)}` : "Slot tersedia"}</span>
          </div>
          <div class="bb-msg">${
            active ? esc(bb.message) : `Kirim gift ≥ ${fmt(bb.min_coins)} koin — pesanmu nangkring di sini`
          }</div>
          ${
            active
              ? `<div class="bb-timer"><i style="--start:${clamp(remain / dur, 0, 1).toFixed(3)};animation-duration:${remain.toFixed(1)}s"></i></div>`
              : ""
          }
        </div>`
      );
    }

    function renderLeaderboard() {
      const showTop = state.toggles?.top_gifter;
      const showTap = state.toggles?.tap_counter;
      if (!showTop && !showTap) return setHtml("top_gifters", "");
      const list = (state.top_gifters || []).slice(0, 3);
      const pills = list.length
        ? list
            .map(
              (g, i) =>
                `<div class="lb-pill r${i}"><span class="lb-rank">${i + 1}</span>${avatar(g.user, g.avatar, 20)}<span class="lb-name">${esc(
                  g.user
                )}</span><span class="lb-coins"><i class="coin"></i>${fmt(g.coins)}</span></div>`
            )
            .join("")
        : `<div class="lb-empty">${icon("trophy", 12)} Belum ada top gifter — jadilah yang pertama!</div>`;
      const b = body("top_gifters");
      const tapNumEl = b && b.querySelector(".tap-num");
      const html = `<div class="w-card lb-strip">
          ${showTap ? `<div class="tap"><span class="tap-heart">${icon("heart", 13)}</span><span class="tap-num">__TAP__</span><span class="tap-lbl">tap</span></div>` : ""}
          ${showTop ? `<div class="lb-pills">${pills}</div>` : ""}
        </div>`;
      if (b && b._tpl === html && tapNumEl) {
        tapNumEl.textContent = fmt(state.tap_likes);
        return;
      }
      b._tpl = html;
      b._sig = null;
      b.innerHTML = html.replace("__TAP__", fmt(state.tap_likes));
    }

    function bumpTap() {
      const b = body("top_gifters");
      const tap = b && b.querySelector(".tap");
      if (!tap) return;
      tap.querySelector(".tap-num").textContent = fmt(state.tap_likes);
      tap.classList.remove("bump");
      void tap.offsetWidth;
      tap.classList.add("bump");
    }

    function renderStickers() {
      const ids = state.active_stickers || [];
      if (!ids.length || !catalog) return setHtml("sticker_dock", "");
      const map = new Map([...(catalog.builtin_stickers || []), ...(catalog.custom_stickers || [])].map((s) => [s.id, s]));
      setHtml("sticker_dock", `<div class="stk-dock">${ids.map((id) => stickerHtml(map.get(id))).join("")}</div>`);
    }

    function tick() {
      const now = Date.now() / 1000;
      stage.querySelectorAll(".king-timer[data-since]").forEach((el) => {
        const since = Number(el.dataset.since || 0);
        el.textContent = since > 0 ? `berkuasa ${fmtDur(now - since)}` : "";
      });
    }
    setInterval(tick, 1000);

    function renderState(nextState, nextCatalog) {
      if (nextCatalog) catalog = nextCatalog;
      state = nextState;
      if (!state) return;
      const nextAspect = state.canvas_aspect === "16:9" ? "16:9" : "9:16";
      if (nextAspect !== aspect) {
        aspect = nextAspect;
        stage.classList.toggle("land", aspect === "16:9");
      }
      fit();
      stage.classList.toggle("lite", Boolean(state.lite_mode));
      widgets.querySelectorAll(".ls-slot").forEach((el) => applyT(el, getT(el.dataset.slot)));
      renderRunningText();
      renderKing();
      renderTug();
      renderBillboard();
      renderLeaderboard();
      renderStickers();
      if (!state.toggles?.pin_comment) setHtml("chat_pin", "");
      if (!state.subtitle?.enabled) setHtml("subtitle_box", "");
    }

    /* ---------------- EVENT DRIVEN ---------------- */
    function stackPush(el, ttl) {
      const b = body("gift_stage");
      b._sig = null;
      b.appendChild(el);
      const items = b.children;
      while (items.length > 3) items[0].remove();
      setTimeout(() => {
        el.classList.add("is-out");
        setTimeout(() => el.remove(), 420);
      }, ttl);
    }

    function pushGift(ev) {
      const theme = state?.gift_theme || "tiktok_pulse";
      if (state?.toggles?.gift_popup) {
        const card = document.createElement("div");
        card.className = `gift-pop theme-${theme}`;
        card.innerHTML = `
          ${avatar(ev.user, ev.avatar, 40)}
          <div class="gift-info">
            <div class="gift-user">${esc(ev.user)}</div>
            <div class="gift-desc">mengirim <b>${esc(ev.gift_name)}</b> · <i class="coin"></i>${fmt(ev.coins)}</div>
          </div>
          <div class="gift-icon">${ev.gift_img ? `<img src="${esc(ev.gift_img)}" alt="">` : giftEmoji(ev.gift_name)}</div>
          <div class="gift-combo"><span class="x">x</span>${fmt(ev.count)}</div>`;
        stackPush(card, 4600);
      }
      if (ev.gacha_drop) {
        const d = ev.gacha_drop;
        const r = String(d.rarity || "COMMON").toLowerCase();
        const g = document.createElement("div");
        g.className = `gacha-pop r-${r}`;
        g.innerHTML = `
          <div class="gacha-box">${icon("box", 22)}</div>
          <div class="gacha-info">
            <div class="gacha-rarity">${icon("sparkles", 10)} ${esc(d.rarity)} DROP</div>
            <div class="gacha-prize">${esc(d.prize)}</div>
            <div class="gacha-user">${esc(d.user)} membuka Mystery Box</div>
          </div>`;
        setTimeout(() => stackPush(g, 5200), 350);
      }
      if (ev.king_changed) {
        const kc = body("king_throne")?.querySelector(".king");
        if (kc) {
          kc.classList.remove("coup");
          void kc.offsetWidth;
          kc.classList.add("coup");
        }
      }
      if (ev.tts_url) playSound(ev.tts_url, state?.tts?.volume ?? 0.9);
      if (ev.sfx) playSound(`/api/sfx/file/${ev.sfx}.mp3`, 0.78);
      if (ev.shake) triggerScreenFx("jedag_jedug", 1800);
    }

    function pushToast(kind, user) {
      const meta =
        kind === "follow"
          ? { ic: "userplus", txt: "mulai mengikuti" }
          : { ic: "share", txt: "membagikan LIVE ini" };
      const el = document.createElement("div");
      el.className = `ev-toast ${kind}`;
      el.innerHTML = `<span class="ev-ic">${icon(meta.ic, 13)}</span><span><b>${esc(user)}</b> ${meta.txt}</span>`;
      stackPush(el, 3600);
    }

    function pushComment(ev) {
      if (state?.toggles?.pin_comment) {
        const b = body("chat_pin");
        b._sig = null;
        b.innerHTML = `
          <div class="w-card chat ${ev.tts_url ? "reading" : ""}">
            ${avatar(ev.user, ev.avatar, 34)}
            <div class="chat-body">
              <div class="chat-head">
                ${ev.platform === "youtube" ? `<span class="chat-tag" style="background:rgba(239,68,68,.22);color:#fca5a5;border:1px solid rgba(239,68,68,.4)">YT</span>` : ""}
                <span class="chat-user">${esc(ev.user)}</span>
                ${
                  ev.tts_url
                    ? `<span class="chat-ai"><span class="wave"><i></i><i></i><i></i><i></i></span>AI membaca</span>`
                    : `<span class="chat-tag">komentar</span>`
                }
              </div>
              <div class="chat-text">${esc(ev.text)}</div>
            </div>
          </div>`;
      }
      if (ev.tts_url) playSound(ev.tts_url, state?.tts?.volume ?? 0.9);
    }

    function pushSubtitle(ev) {
      if (!state?.subtitle?.enabled) return;
      const s = state.subtitle;
      const words = String(ev.text || "").trim().split(/\s+/).filter(Boolean).slice(-8);
      const b = body("subtitle_box");
      b._sig = null;
      if (!words.length) {
        b.innerHTML = "";
        return;
      }
      const mid = Math.floor(words.length / 2);
      b.innerHTML = `
        <div class="sub-stage sub-style-${esc(s.style || "cyber_kinetic")}" style="--sub-accent:${esc(s.accent_color || "#25f4ee")}">
          <div class="sub-words layout-${esc(s.layout || "inline")}">
            ${words
              .map(
                (w, i) =>
                  `<span class="sub-w ${i === mid ? "spot" : ""}" style="--idx:${i};font-size:${Number(s.font_size || 30)}px;color:${esc(
                    s.color || "#fff"
                  )}">${esc(w)}</span>`
              )
              .join("")}
          </div>
          ${s.dual_translate && ev.translated ? `<div class="sub-trans">${esc(ev.translated)}</div>` : ""}
        </div>`;
      clearTimeout(subClearTimer);
      if (ev.is_final) subClearTimer = setTimeout(() => (b.innerHTML = ""), 4500);
    }

    function triggerScreenFx(fxId, durationMs = 2400) {
      stage.className = stage.className.replace(/\bfx-\S+/g, "").trim();
      void stage.offsetWidth;
      stage.classList.add(`fx-${fxId}`);
      clearTimeout(fxTimer);
      fxTimer = setTimeout(() => stage.classList.remove(`fx-${fxId}`), durationMs);
    }

    const SAB_ICON = {
      blur_total: "eye", upside_down: "refresh", emoji_rain: "sparkles", glitch_chaos: "zap",
      flashlight: "gauge", earthquake: "bomb", sticker_bomb: "sticker", ice_freeze: "timer",
    };

    function triggerSabotage(ev) {
      clearSabotage();
      stage.classList.add(`sab-${ev.id}`);
      sabMount.innerHTML = `
        <div class="sab-banner">
          <div class="sab-ic">${icon(SAB_ICON[ev.id] || "bomb", 22)}</div>
          <div>
            <div class="sab-title">Layar Disabotase!</div>
            <div class="sab-name">${esc(ev.name)}</div>
            <div class="sab-by">oleh ${esc(ev.by || "Penonton")} · kirim gift buat perbaiki</div>
          </div>
        </div>`;
      if (ev.id === "emoji_rain" || ev.id === "sticker_bomb") {
        const pool = ev.id === "emoji_rain" ? ["🔥", "💀", "🌹", "⚡", "😂", "👑"] : ["💥", "💢", "✨", "👾", "🚨"];
        rainTimer = setInterval(() => {
          const d = document.createElement("div");
          d.className = "rain-drop";
          d.style.left = `${Math.random() * 92 + 4}%`;
          d.style.fontSize = `${22 + Math.random() * 18}px`;
          d.textContent = pool[Math.floor(Math.random() * pool.length)];
          stage.appendChild(d);
          setTimeout(() => d.remove(), 2600);
        }, 150);
      }
      sabTimer = setTimeout(clearSabotage, 11000);
    }

    function clearSabotage() {
      stage.className = stage.className.replace(/\bsab-\S+/g, "").trim();
      sabMount.innerHTML = "";
      clearInterval(rainTimer);
      clearTimeout(sabTimer);
    }

    function handleEvent(msg) {
      if (!msg || !msg.type) return;
      switch (msg.type) {
        case "state_sync":
          renderState(msg.state);
          break;
        case "gift":
          if (state) {
            state.games = msg.state_games;
            state.top_gifters = msg.top_gifters;
            renderKing();
            renderTug();
            renderBillboard();
            renderLeaderboard();
          }
          pushGift(msg);
          if (msg.sabotage_event) {
            if (msg.sabotage_event.action === "repair") clearSabotage();
            else triggerSabotage(msg.sabotage_event);
          }
          break;
        case "comment":
          pushComment(msg);
          break;
        case "follow":
          pushToast("follow", msg.user);
          break;
        case "share":
          pushToast("share", msg.user);
          break;
        case "like":
          if (state) {
            state.tap_likes = msg.tap_likes;
            bumpTap();
          }
          break;
        case "subtitle":
          pushSubtitle(msg);
          break;
        case "screen_fx":
          triggerScreenFx(msg.fx_id, msg.duration_ms);
          break;
        case "sabotage":
          triggerSabotage(msg);
          break;
        case "sabotage_clear":
          clearSabotage();
          break;
        case "sfx":
          if (!msg.local_played) playSound(msg.url, 0.88);
          break;
        case "stickers_updated":
          fetch("/api/catalog")
            .then((r) => r.json())
            .then((cat) => {
              catalog = cat;
              renderStickers();
            });
          break;
        default:
          break;
      }
    }

    function setScene(mode) {
      if (!sceneEl) return;
      sceneEl.classList.remove("transparent", "green");
      if (mode === "transparent" || mode === "green") sceneEl.classList.add(mode);
    }

    fit();
    return { renderState, handleEvent, select, triggerScreenFx, setScene, getSelected: () => selected };
  }

  global.LiveStageOverlay = { createOverlayEngine, SLOT_META, stickerHtml, avatar, esc };
})(window);

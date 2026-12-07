/* ==========================================================================
   Razzle Showcase — 60fps Lerped Scroll Choreography & Interactive Controls
   Strictly GPU-composited (transform, opacity) + FLIP rankings + Espresso Flip
   ========================================================================== */

(function () {
  "use strict";

  const REDUCED_MOTION =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const invLerp = (v, a, b) => clamp((v - a) / (b - a), 0, 1);
  const easeOutCubic = (t) => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeOutBack = (t) => {
    const c1 = 1.70158;
    const c3 = c1 + 1;
    const x = clamp(t, 0, 1);
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  };
  const fmtInt = (n) => Math.round(n).toLocaleString("en-US");

  /* ------------------------------------------------------------------------
     1. Graceful Mascot Mounting (unique SVG IDs when same art mounts twice)
  ------------------------------------------------------------------------- */
  function namespaceSvgIds(svgText, suffix) {
    const ids = new Set();
    const idRe = /\bid="([^"]+)"/g;
    let m;
    while ((m = idRe.exec(svgText)) !== null) {
      ids.add(m[1]);
    }
    if (!ids.size) return svgText;
    let out = svgText;
    ids.forEach((id) => {
      const escaped = id.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const nextId = id + suffix;
      out = out.replace(new RegExp(`\\bid="${escaped}"`, "g"), `id="${nextId}"`);
      out = out.replace(new RegExp(`url\\(#${escaped}\\)`, "g"), `url(#${nextId})`);
      out = out.replace(new RegExp(`href="#${escaped}"`, "g"), `href="#${nextId}"`);
    });
    return out;
  }

  function mountArt() {
    const art = window.RazzleArt;
    if (!art) return false;
    const counts = {};
    document.querySelectorAll("[data-art]").forEach((el) => {
      const key = el.getAttribute("data-art");
      if (!key || typeof art[key] !== "function") return;
      counts[key] = (counts[key] || 0) + 1;
      let svg = art[key]();
      if (typeof svg !== "string" || !svg.trim()) return;
      if (counts[key] > 1) {
        svg = namespaceSvgIds(svg, `-dup${counts[key]}`);
      }
      el.innerHTML = svg;
      el.setAttribute("data-art-mounted", "1");
    });
    return true;
  }

  window.RazzleShowcaseMount = mountArt;

  /* ------------------------------------------------------------------------
     2. Sand <-> Espresso Theme Flip
  ------------------------------------------------------------------------- */
  function initThemeToggle() {
    const btn = document.getElementById("themeToggle");
    const label = document.getElementById("themeLabel");
    if (!btn) return;

    function syncLabel() {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (label) label.textContent = isDark ? "Sand" : "Espresso";
      btn.setAttribute("aria-pressed", String(isDark));
    }

    syncLabel();
    btn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("razzle_showcase_theme", next);
      } catch (e) {}
      syncLabel();
    });
  }

  /* ------------------------------------------------------------------------
     3. Hero Pointer Parallax (Subtle, GPU-only)
  ------------------------------------------------------------------------- */
  function initHeroParallax() {
    if (REDUCED_MOTION) return;
    const stage = document.getElementById("heroStage");
    const artLayer = document.getElementById("heroArtLayer");
    if (!stage || !artLayer) return;

    let tx = 0;
    let ty = 0;
    let cx = 0;
    let cy = 0;
    let active = false;

    function tick() {
      cx = lerp(cx, tx, 0.1);
      cy = lerp(cy, ty, 0.1);
      artLayer.style.transform = `translate3d(${cx.toFixed(2)}px, ${cy.toFixed(2)}px, 0)`;
      if (active || Math.abs(tx - cx) > 0.05 || Math.abs(ty - cy) > 0.05) {
        requestAnimationFrame(tick);
      }
    }

    stage.addEventListener("pointermove", (ev) => {
      if (ev.pointerType === "touch") return;
      const rect = stage.getBoundingClientRect();
      const nx = ((ev.clientX - rect.left) / rect.width - 0.5) * 2;
      const ny = ((ev.clientY - rect.top) / rect.height - 0.5) * 2;
      tx = clamp(nx * 10, -10, 10);
      ty = clamp(ny * 7, -7, 7);
      if (!active) {
        active = true;
        requestAnimationFrame(tick);
      }
    });

    stage.addEventListener("pointerleave", () => {
      tx = 0;
      ty = 0;
      active = false;
      requestAnimationFrame(tick);
    });
  }

  /* ------------------------------------------------------------------------
     4. Act II: Exploded Player Valuation Card Assembly + Act V War Morph
  ------------------------------------------------------------------------- */
  const PLAYERS = {
    bijan: {
      key: "bijan",
      pos: "rb",
      jersey: "#7",
      name: "BIJAN ROBINSON",
      meta: "RB · ATL · AGE 24 · DYNASTY SF",
      eqvLabel: "INTRINSIC EQV",
      eqvBase: 9340,
      eqvFinal: 9480,
      eqvDropMode: false,
      pillars: [
        { val: "9,640", sub: "24.4 PPG · 5y horizon" },
        { val: "9,310", sub: "Gibbs · Hall · Achane" },
        { val: "9,420", sub: "+2.3% edge vs market" },
        { val: "9,550", sub: "R1.08 · elite pedigree" },
      ],
      filmStat: "24.4 PPG · σ 10.5",
      weekly: [68, 56, 86, 48, 94, 78, 62, 100, 72, 81, 88, 64, 92],
      weeklyOutFrom: 99,
      gutName: "GUT LEVER · TD SKEPTICISM",
      gutFinalDelta: 140,
      gutSwing: 220,
      statusLabel: "ACTIVE",
      isIR: false,
      ringTarget: 1.0,
      weeks: [
        { label: "W14 100%", out: false },
        { label: "W15 100%", out: false },
        { label: "W16 100%", out: false },
        { label: "W17 100%", out: false },
      ],
      bridgeText: "9,340 + 140 Gut = 9,480",
      verdict: "CORE HOLD",
      verdictDrop: false,
      peekingNote: "all the math. none of the noise.",
      chapters: [
        {
          step: "01 / 05 · CHASSIS",
          kicker: "CHAPTER 01 · CHASSIS",
          title: "Start with the frame, never the hype.",
          body: "Every player card locks to your Sleeper scoring rules, league horizon, and positional scarcity before a single projection runs.",
          note: "position color never lies.",
        },
        {
          step: "02 / 05 · FOUR PILLARS",
          kicker: "CHAPTER 02 · FOUR PILLARS",
          title: "Four independent lenses, one truth.",
          body: "DCF cash flows, peer comps, real trade precedent, and draft pedigree glide together so one noisy stat can never hijack a call.",
          note: "quadrant math beats gut panic.",
        },
        {
          step: "03 / 05 · FILM & GUT",
          kicker: "CHAPTER 03 · FILM & GUT",
          title: "Weekly tape meets your conviction.",
          body: "Thirteen weeks of actual PPR output pair with live gut levers — nudge TD skepticism and watch the valuation ripple immediately.",
          note: "volume holds up when luck blinks.",
        },
        {
          step: "04 / 05 · LIVE INTEL",
          kicker: "CHAPTER 04 · LIVE INTEL",
          title: "Dr. Dolphin bridges every snap.",
          body: "Practice logs convert into week-by-week W14–W17 play probabilities and reconcile cleanly in an exact CPA Valuation Bridge.",
          note: "100% green light for playoffs.",
        },
        {
          step: "05 / 05 · VERDICT",
          kicker: "CHAPTER 05 · LOCK-IN",
          title: "Flush comic ink. Clear call.",
          body: "No hedging, no ten-tab spreadsheet fatigue. All four pillars lock into one unmistakable tear sheet — signed by Razzle.",
          note: "signed in espresso ink.",
        },
      ],
    },
    puka: {
      key: "puka",
      pos: "wr",
      jersey: "#12",
      name: "PUKA NACUA",
      meta: "WR · LAR · AGE 25 · REDRAFT IR",
      eqvLabel: "REDRAFT ROS EQV",
      eqvBase: 9601,
      eqvFinal: 0,
      eqvDropMode: true,
      pillars: [
        { val: "0", sub: "IR · 0 ROS playoff wks" },
        { val: "9,720", sub: "Dynasty ref · WR3 tier" },
        { val: "1,180", sub: "Redraft panic trades" },
        { val: "8,940", sub: "R5 · elite hit rate" },
      ],
      filmStat: "21.7 PPG · W10–13 IR",
      weekly: [78, 92, 63, 84, 74, 96, 61, 82, 68, 12, 12, 12, 12],
      weeklyOutFrom: 9,
      gutName: "GUT LEVER · REDRAFT HORIZON",
      gutFinalDelta: 0,
      gutSwing: 140,
      statusLabel: "ON IR",
      isIR: true,
      ringTarget: 0.0,
      weeks: [
        { label: "W14 0%", out: true },
        { label: "W15 0%", out: true },
        { label: "W16 0%", out: true },
        { label: "W17 OUT", out: true },
      ],
      bridgeText: "Dynasty 9,601 − 9,601 IR = 0",
      verdict: "REDRAFT DROP",
      verdictDrop: true,
      peekingNote: "great receiver. zero playoff snaps.",
      chapters: [
        {
          step: "01 / 05 · CHASSIS",
          kicker: "CHAPTER 01 · CHASSIS",
          title: "Format changes everything.",
          body: "Flip the same superstar from Dynasty into a Redraft playoff run and the card frame immediately switches horizon to Weeks 14–17.",
          note: "same talent, different calendar.",
        },
        {
          step: "02 / 05 · FOUR PILLARS",
          kicker: "CHAPTER 02 · FOUR PILLARS",
          title: "Spot the gap between name and cash flow.",
          body: "Comps and pedigree still scream WR3 (9,720), while rest-of-season cash flows warn that zero snaps means zero playoff points.",
          note: "market clings to the jersey.",
        },
        {
          step: "03 / 05 · FILM & GUT",
          kicker: "CHAPTER 03 · FILM & GUT",
          title: "Nine elite weeks, then silence.",
          body: "The W1–W9 film strip proves the talent was never in doubt — Weeks 10–13 show the flatline that breaks redraft rosters.",
          note: "no gut lever can heal a meniscus.",
        },
        {
          step: "04 / 05 · LIVE INTEL",
          kicker: "CHAPTER 04 · LIVE INTEL",
          title: "The IR Bridge zeroes out ROS equity.",
          body: "Dr. Dolphin maps W14–W17 play probability straight to 0%, reconciling Dynasty 9,601 minus 9,601 IR directly to 0 Redraft EQV.",
          note: "exact math, zero wishful thinking.",
        },
        {
          step: "05 / 05 · VERDICT",
          kicker: "CHAPTER 05 · LOCK-IN",
          title: "Cold clarity when your season's on the line.",
          body: "In Dynasty he's an untouchable cornerstone. In Redraft IR without a stash slot, Razzle stamps it clean so you grab a playoff starter.",
          note: "save the stash spot for a starter.",
        },
      ],
    },
  };

  function initScrollChoreography() {
    const assembly = document.getElementById("assembly");
    const warSection = document.getElementById("war-room");
    const warBackdrop = document.getElementById("warBackdrop");
    if (!assembly) return;

    const el = {
      card: document.getElementById("valuationCard"),
      rig: document.getElementById("cardRig"),
      inkFrame: document.getElementById("cardInkFrame"),
      stripe: document.getElementById("cardStripe"),
      chassis: document.getElementById("layerChassis"),
      pillars: [
        document.getElementById("pillar0"),
        document.getElementById("pillar1"),
        document.getElementById("pillar2"),
        document.getElementById("pillar3"),
      ],
      film: document.getElementById("layerFilm"),
      filmBars: document.getElementById("filmBars"),
      filmAvgStat: document.getElementById("filmAvgStat"),
      gutName: document.getElementById("gutScrubName"),
      gutDelta: document.getElementById("gutScrubDelta"),
      gutFill: document.getElementById("gutFill"),
      gutThumb: document.getElementById("gutThumb"),
      intel: document.getElementById("layerIntel"),
      intelStatus: document.getElementById("intelStatusPill"),
      intelRing: document.getElementById("intelRingArc"),
      intelWeeks: document.getElementById("intelWeeks"),
      bridgeEq: document.getElementById("bridgeEq"),
      verdictWrap: document.getElementById("layerVerdict"),
      verdictStamp: document.getElementById("verdictStamp"),
      peekingWrap: document.getElementById("peekingWrap"),
      peekingNote: document.getElementById("peekingNote"),
      jersey: document.getElementById("cardJersey"),
      playerName: document.getElementById("cardPlayerName"),
      playerMeta: document.getElementById("cardPlayerMeta"),
      eqvVal: document.getElementById("cardEqvValue"),
      eqvLabel: document.getElementById("cardEqvLabel"),
      stepLabel: document.getElementById("assemblyStepLabel"),
      progressFill: document.getElementById("assemblyProgressFill"),
      pct: document.getElementById("assemblyPct"),
      narrKicker: document.getElementById("narrKicker"),
      narrTitle: document.getElementById("narrTitle"),
      narrBody: document.getElementById("narrBody"),
      narrNote: document.getElementById("narrNote"),
    };

    const pValEls = [
      document.getElementById("p0Val"),
      document.getElementById("p1Val"),
      document.getElementById("p2Val"),
      document.getElementById("p3Val"),
    ];
    const pSubEls = [
      document.getElementById("p0Sub"),
      document.getElementById("p1Sub"),
      document.getElementById("p2Sub"),
      document.getElementById("p3Sub"),
    ];

    const chapterBtns = Array.from(document.querySelectorAll(".chapter-item"));
    const playerBtns = Array.from(document.querySelectorAll(".player-switch-btn"));

    let activePlayerKey = "bijan";
    let barEls = [];
    let currentChapter = -1;

    let targetP = REDUCED_MOTION ? 1 : 0;
    let currentP = REDUCED_MOTION ? 1 : 0;
    let targetWar = 0;
    let currentWar = 0;
    let rafId = 0;

    function buildFilmBars(player) {
      if (!el.filmBars) return;
      el.filmBars.innerHTML = "";
      barEls = player.weekly.map((h, i) => {
        const bar = document.createElement("span");
        bar.className = "film-bar";
        if (i >= player.weeklyOutFrom) {
          bar.classList.add("is-out");
        } else if (h < 58) {
          bar.classList.add("is-low");
        }
        bar.style.setProperty("--bar-h", `${h}%`);
        el.filmBars.appendChild(bar);
        return bar;
      });
    }

    function applyPlayerData(key) {
      const player = PLAYERS[key] || PLAYERS.bijan;
      activePlayerKey = player.key;

      if (el.card) el.card.setAttribute("data-pos", player.pos);
      if (el.jersey) el.jersey.textContent = player.jersey;
      if (el.playerName) el.playerName.textContent = player.name;
      if (el.playerMeta) el.playerMeta.textContent = player.meta;
      if (el.eqvLabel) el.eqvLabel.textContent = player.eqvLabel;
      if (el.filmAvgStat) el.filmAvgStat.textContent = player.filmStat;
      if (el.gutName) el.gutName.textContent = player.gutName;
      if (el.bridgeEq) el.bridgeEq.textContent = player.bridgeText;
      if (el.peekingNote) el.peekingNote.textContent = player.peekingNote;

      player.pillars.forEach((p, idx) => {
        if (pValEls[idx]) pValEls[idx].textContent = p.val;
        if (pSubEls[idx]) pSubEls[idx].textContent = p.sub;
      });

      if (el.intelStatus) {
        el.intelStatus.textContent = player.statusLabel;
        el.intelStatus.classList.toggle("is-ir", player.isIR);
      }
      if (el.intelRing) {
        el.intelRing.classList.toggle("is-ir", player.isIR);
      }
      if (el.intelWeeks) {
        el.intelWeeks.innerHTML = player.weeks
          .map((w) => `<span class="wk-chip ${w.out ? "is-out" : "is-go"}">${w.label}</span>`)
          .join("");
      }
      if (el.verdictStamp) {
        el.verdictStamp.textContent = player.verdict;
        el.verdictStamp.classList.toggle("is-drop", player.verdictDrop);
      }

      buildFilmBars(player);
      currentChapter = -1; // force narrative refresh

      playerBtns.forEach((b) => {
        const on = b.getAttribute("data-player") === player.key;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-selected", String(on));
      });

      renderAssembly(currentP);
    }

    function computeTargets() {
      // Assembly progress 0..1 across sticky scroll span
      const rect = assembly.getBoundingClientRect();
      const scrollable = Math.max(1, assembly.offsetHeight - window.innerHeight);
      targetP = REDUCED_MOTION ? 1 : clamp(-rect.top / scrollable, 0, 1);

      // War Room backdrop morph 0..1
      if (warSection) {
        const wr = warSection.getBoundingClientRect();
        const vh = window.innerHeight;
        const enter = invLerp(vh * 0.85 - wr.top, 0, vh * 0.65);
        const exit = invLerp(wr.bottom - vh * 0.12, 0, vh * 0.42);
        targetWar = clamp(Math.min(enter, exit), 0, 1);
      }
    }

    function renderAssembly(p) {
      const player = PLAYERS[activePlayerKey];
      const mobile = window.innerWidth < 768;
      const dx = mobile ? 12 : 42;
      const dy = mobile ? 10 : 22;

      // Telemetry bar & percentage
      if (el.progressFill) {
        el.progressFill.style.transform = `scaleX(${p.toFixed(4)})`;
      }
      if (el.pct) {
        el.pct.textContent = `${String(Math.round(p * 100)).padStart(2, "0")}%`;
      }

      // Chapter index 0..4
      let chIdx = 0;
      if (p >= 0.88) chIdx = 4;
      else if (p >= 0.68) chIdx = 3;
      else if (p >= 0.45) chIdx = 2;
      else if (p >= 0.20) chIdx = 1;

      if (chIdx !== currentChapter) {
        currentChapter = chIdx;
        const ch = player.chapters[chIdx];
        if (el.stepLabel) el.stepLabel.textContent = ch.step;
        if (el.narrKicker) el.narrKicker.textContent = ch.kicker;
        if (el.narrTitle) el.narrTitle.textContent = ch.title;
        if (el.narrBody) el.narrBody.textContent = ch.body;
        if (el.narrNote) el.narrNote.textContent = ch.note;

        chapterBtns.forEach((btn, idx) => {
          btn.classList.toggle("is-active", idx === chIdx);
          btn.classList.toggle("is-passed", idx < chIdx);
        });
      }

      // --- Phase 1 (0.00 - 0.20): Chassis Tilt & Top Stripe ---
      const chT = easeOutCubic(invLerp(p, 0.0, 0.22));
      const lockFlat = easeOutCubic(invLerp(p, 0.78, 0.92));
      const rotX = lerp(mobile ? 9 : 19, mobile ? 2 : 4.5, chT) * (1 - lockFlat);
      const rotY = lerp(mobile ? -5 : -12, mobile ? -1 : -2.5, chT) * (1 - lockFlat);
      const rigY = lerp(mobile ? 12 : 26, 0, chT);
      const rigScale = lerp(0.94, 1.0, Math.max(chT * 0.75, lockFlat));

      if (el.rig) {
        el.rig.style.transform =
          `translate3d(0, ${rigY.toFixed(2)}px, 0) rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg) scale(${rigScale.toFixed(4)})`;
      }

      const stripeT = easeOutCubic(invLerp(p, 0.02, 0.19));
      if (el.stripe) {
        el.stripe.style.transform = `scaleX(${stripeT.toFixed(4)})`;
      }

      if (el.chassis) {
        const cY = lerp(12, 0, chT);
        const cOp = lerp(0.45, 1, chT);
        el.chassis.style.transform = `translate3d(0, ${cY.toFixed(2)}px, 0)`;
        el.chassis.style.opacity = cOp.toFixed(3);
      }

      // --- Phase 2 (0.20 - 0.45): 4-Pillar Modules Glide Inward from 4 Quadrants ---
      const offsets = [
        [-dx, -dy],
        [dx, -dy],
        [-dx, dy],
        [dx, dy],
      ];
      el.pillars.forEach((node, idx) => {
        if (!node) return;
        const start = 0.16 + idx * 0.035;
        const end = 0.36 + idx * 0.032;
        const t = easeOutCubic(invLerp(p, start, end));
        const px = offsets[idx][0] * (1 - t);
        const py = offsets[idx][1] * (1 - t);
        const pz = (mobile ? 12 : 34) * (1 - t);
        const sc = lerp(0.92, 1, t);
        const op = lerp(0.24, 1, t);
        node.style.transform =
          `translate3d(${px.toFixed(2)}px, ${py.toFixed(2)}px, ${pz.toFixed(2)}px) scale(${sc.toFixed(4)})`;
        node.style.opacity = op.toFixed(3);
      });

      // --- Phase 3 (0.45 - 0.70): Film Strip Bars Grow + Live Gut Lever Scrubs ---
      const filmEnter = easeOutCubic(invLerp(p, 0.40, 0.56));
      if (el.film) {
        const fy = lerp(mobile ? 18 : 36, 0, filmEnter);
        const fz = lerp(mobile ? 8 : 24, 0, filmEnter);
        el.film.style.transform = `translate3d(0, ${fy.toFixed(2)}px, ${fz.toFixed(2)}px)`;
        el.film.style.opacity = lerp(0.22, 1, filmEnter).toFixed(3);
      }

      barEls.forEach((bar, i) => {
        const bStart = 0.45 + i * 0.011;
        const bEnd = bStart + 0.09;
        const bt = easeOutCubic(invLerp(p, bStart, bEnd));
        bar.style.transform = `scaleY(${bt.toFixed(4)})`;
      });

      // Gut Lever visible scrub sweep across 0.48 -> 0.72
      const scrubPhase = invLerp(p, 0.47, 0.71);
      // Smooth wave: starts centered (0), dips left (-0.55), sweeps right (+0.65) and locks at final ratio
      let leverNorm = 0;
      if (scrubPhase > 0 && scrubPhase < 1) {
        leverNorm = Math.sin(scrubPhase * Math.PI * 1.45 - 0.45) * 0.68;
      } else if (scrubPhase >= 1) {
        leverNorm = player.isIR ? 0 : 0.64;
      }
      const thumbPct = 50 + leverNorm * 40;
      const liveGutDelta =
        scrubPhase >= 1
          ? player.gutFinalDelta
          : Math.round(leverNorm * player.gutSwing);

      if (el.gutThumb) {
        el.gutThumb.style.left = `${thumbPct.toFixed(1)}%`;
      }
      if (el.gutFill) {
        const fillLeft = Math.min(50, thumbPct);
        const fillW = Math.abs(thumbPct - 50);
        el.gutFill.style.left = `${fillLeft.toFixed(1)}%`;
        el.gutFill.style.width = `${fillW.toFixed(1)}%`;
      }
      if (el.gutDelta) {
        const sign = liveGutDelta > 0 ? "+" : "";
        el.gutDelta.textContent = `${sign}${liveGutDelta} EQV`;
        el.gutDelta.classList.toggle("is-neg", liveGutDelta < 0);
      }

      // --- Phase 4 (0.70 - 0.88): Live Intel & Dr. Dolphin Bridge ---
      const intelEnter = easeOutCubic(invLerp(p, 0.65, 0.82));
      if (el.intel) {
        const ix = lerp(mobile ? 14 : 46, 0, intelEnter);
        const iz = lerp(mobile ? 8 : 26, 0, intelEnter);
        el.intel.style.transform = `translate3d(${ix.toFixed(2)}px, 0, ${iz.toFixed(2)}px)`;
        el.intel.style.opacity = lerp(0.22, 1, intelEnter).toFixed(3);
      }

      if (el.intelRing) {
        const circumference = 138.2;
        const ringT = easeOutCubic(invLerp(p, 0.70, 0.86));
        const fillFraction = player.ringTarget * ringT;
        el.intelRing.style.strokeDashoffset = (circumference * (1 - fillFraction)).toFixed(2);
      }

      // Headline Equity Score Ticking Logic
      if (el.eqvVal) {
        let eqvNum = 0;
        if (!player.eqvDropMode) {
          // Bijan: ticks 0 -> 9,340 during Pillars, ripples live with Gut lever to 9,480
          const pillarScoreT = easeOutCubic(invLerp(p, 0.18, 0.46));
          const gutRipple = scrubPhase > 0 ? liveGutDelta : 0;
          eqvNum = Math.round(player.eqvBase * pillarScoreT + gutRipple * invLerp(p, 0.47, 0.54));
          el.eqvVal.classList.remove("is-zero");
        } else {
          // Puka Redraft IR: ticks up to Dynasty ref 9,601 during Pillars, then drops 9,601 -> 0 as IR Bridge locks in!
          const upT = easeOutCubic(invLerp(p, 0.16, 0.42));
          const irDropT = easeOutCubic(invLerp(p, 0.68, 0.86));
          eqvNum = Math.round(player.eqvBase * upT * (1 - irDropT));
          el.eqvVal.classList.toggle("is-zero", irDropT > 0.75);
        }
        el.eqvVal.textContent = fmtInt(Math.max(0, eqvNum));
      }

      // --- Phase 5 (0.88 - 1.00): Comic-Ink Lock-In + Verdict Slap + Peeking Tiger ---
      const inkT = easeOutCubic(invLerp(p, 0.86, 0.94));
      if (el.inkFrame) {
        el.inkFrame.style.opacity = inkT.toFixed(3);
      }

      const stampT = invLerp(p, 0.87, 0.95);
      if (el.verdictWrap) {
        const sEase = easeOutBack(stampT);
        const sScale = lerp(1.42, 1.0, sEase);
        const sRot = lerp(-9, -3, sEase);
        el.verdictWrap.style.opacity = clamp(stampT * 2.2, 0, 1).toFixed(3);
        el.verdictWrap.style.transform = `scale(${sScale.toFixed(3)}) rotate(${sRot.toFixed(2)}deg)`;
      }

      const peekT = easeOutCubic(invLerp(p, 0.89, 0.985));
      if (el.peekingWrap) {
        const peekY = lerp(44, 0, peekT);
        el.peekingWrap.style.opacity = peekT.toFixed(3);
        el.peekingWrap.style.transform = `translate3d(0, ${peekY.toFixed(2)}px, 0)`;
      }
    }

    function renderWarBackdrop(blend) {
      if (warBackdrop) {
        warBackdrop.style.opacity = blend.toFixed(4);
      }
      document.body.classList.toggle("in-war-zone", blend > 0.48);
    }

    function frame() {
      rafId = 0;
      const factor = REDUCED_MOTION ? 1 : 0.12;
      currentP = lerp(currentP, targetP, factor);
      currentWar = lerp(currentWar, targetWar, REDUCED_MOTION ? 1 : 0.11);

      if (Math.abs(targetP - currentP) < 0.00025) currentP = targetP;
      if (Math.abs(targetWar - currentWar) < 0.0005) currentWar = targetWar;

      renderAssembly(currentP);
      renderWarBackdrop(currentWar);

      if (currentP !== targetP || currentWar !== targetWar) {
        rafId = requestAnimationFrame(frame);
      }
    }

    function scheduleTick() {
      computeTargets();
      if (!rafId) {
        rafId = requestAnimationFrame(frame);
      }
    }

    // Chapter click -> smooth scroll to exact percentage of #assembly
    chapterBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetRatio = parseFloat(btn.getAttribute("data-target") || "0");
        const top = assembly.getBoundingClientRect().top + window.scrollY;
        const scrollable = Math.max(1, assembly.offsetHeight - window.innerHeight);
        window.scrollTo({
          top: top + scrollable * targetRatio,
          behavior: REDUCED_MOTION ? "auto" : "smooth",
        });
      });
    });

    // Player toggle (Bijan <-> Puka Redraft IR)
    playerBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextKey = btn.getAttribute("data-player") || "bijan";
        if (nextKey !== activePlayerKey) {
          applyPlayerData(nextKey);
        }
      });
    });

    window.addEventListener("scroll", scheduleTick, { passive: true });
    window.addEventListener("resize", scheduleTick, { passive: true });

    applyPlayerData("bijan");
    computeTargets();
    currentP = targetP;
    currentWar = targetWar;
    renderAssembly(currentP);
    renderWarBackdrop(currentWar);
  }

  /* ------------------------------------------------------------------------
     5. Act III: Comic Strip Staggered Reveal
  ------------------------------------------------------------------------- */
  function initComicReveal() {
    const panels = Array.from(document.querySelectorAll(".comic-panel"));
    if (!panels.length) return;
    if (REDUCED_MOTION || !("IntersectionObserver" in window)) {
      panels.forEach((p) => p.classList.add("is-revealed"));
      return;
    }

    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const idx = parseInt(entry.target.getAttribute("data-reveal") || "0", 10);
          entry.target.style.transitionDelay = `${idx * 110}ms`;
          entry.target.classList.add("is-revealed");
          io.unobserve(entry.target);
        });
      },
      { threshold: 0.18 }
    );
    panels.forEach((p) => io.observe(p));
  }

  /* ------------------------------------------------------------------------
     6. Act IV: Interactive Gut Soundboard (FLIP Animated 5-Player Mini Board)
  ------------------------------------------------------------------------- */
  function initSoundboard() {
    const boardEl = document.getElementById("miniBoard");
    const sTd = document.getElementById("sliderTd");
    const sRb = document.getElementById("sliderRb");
    const sQb = document.getElementById("sliderQb");
    const rTd = document.getElementById("readoutTd");
    const rRb = document.getElementById("readoutRb");
    const rQb = document.getElementById("readoutQb");
    const noteEl = document.getElementById("soundboardNote");
    const presetBtns = Array.from(document.querySelectorAll(".preset-chip"));
    if (!boardEl || !sTd || !sRb || !sQb) return;

    const ROSTER = [
      { id: "bijan", name: "Bijan Robinson", pos: "RB", posCls: "pos-rb", team: "ATL", base: 9480, td: -2.4, rb: 6.2, qb: -1.4 },
      { id: "gibbs", name: "Jahmyr Gibbs", pos: "RB", posCls: "pos-rb", team: "DET", base: 9420, td: 5.1, rb: 5.9, qb: -1.4 },
      { id: "chase", name: "Ja'Marr Chase", pos: "WR", posCls: "pos-wr", team: "CIN", base: 9360, td: -3.6, rb: -3.4, qb: -1.2 },
      { id: "lamar", name: "Lamar Jackson", pos: "QB", posCls: "pos-qb", team: "BAL", base: 9150, td: 1.8, rb: -1.2, qb: 9.2 },
      { id: "puka", name: "Puka Nacua", pos: "WR", posCls: "pos-wr", team: "LAR", base: 9090, td: -6.2, rb: -2.8, qb: -1.0 },
    ];

    const PRESETS = {
      consensus: { td: 0, rb: 0, qb: 0 },
      zerorb: { td: -75, rb: -85, qb: 10 },
      konami: { td: 25, rb: -25, qb: 90 },
    };

    const rowMap = new Map();
    ROSTER.forEach((p) => {
      const row = document.createElement("div");
      row.className = "board-row";
      row.setAttribute("data-id", p.id);
      row.innerHTML =
        `<span class="board-rk">#1</span>` +
        `<div class="board-player">` +
          `<span class="board-pos ${p.posCls}">${p.pos}</span>` +
          `<span class="board-name">${p.name}</span>` +
          `<span class="board-team">${p.team}</span>` +
        `</div>` +
        `<span class="board-eqv">${fmtInt(p.base)}</span>` +
        `<span class="board-delta">—</span>`;
      rowMap.set(p.id, row);
      boardEl.appendChild(row);
    });

    function formatReadout(val, negWord, posWord) {
      if (val === 0) return "0 · Balanced";
      return `${val > 0 ? "+" : ""}${val} · ${val < 0 ? negWord : posWord}`;
    }

    function updateNote(td, rb, qb, leader) {
      if (!noteEl) return;
      if (td === 0 && rb === 0 && qb === 0) {
        noteEl.textContent = "drag any slider — the whole board shifts with your thesis.";
      } else if (leader.id === "lamar") {
        noteEl.textContent = "konami maxi unlocked — Lamar's rushing floor takes #1 overall.";
      } else if (leader.id === "chase" || leader.id === "puka") {
        noteEl.textContent = `fading RB shelf-life and TD spikes pushes ${leader.name.split(" ")[0]} straight to the top.`;
      } else if (leader.id === "gibbs") {
        noteEl.textContent = "riding explosive TD upside vaults Gibbs past Bijan.";
      } else {
        noteEl.textContent = "volume and shelf-life keep Bijan locked on the #1 line.";
      }
    }

    function updateBoard(animate) {
      const td = parseInt(sTd.value, 10) || 0;
      const rb = parseInt(sRb.value, 10) || 0;
      const qb = parseInt(sQb.value, 10) || 0;

      if (rTd) rTd.textContent = formatReadout(td, "Fade TDs", "Ride TDs");
      if (rRb) rRb.textContent = formatReadout(rb, "Age 24 Cliff", "Marathon");
      if (rQb) rQb.textContent = formatReadout(qb, "Pocket", "Konami");

      // FLIP First: measure current top positions
      const firstTops = new Map();
      if (animate && !REDUCED_MOTION) {
        rowMap.forEach((node, id) => {
          firstTops.set(id, node.getBoundingClientRect().top);
        });
      }

      const scored = ROSTER.map((p) => {
        const delta = Math.round(td * p.td + rb * p.rb + qb * p.qb);
        return { ...p, delta, eqv: p.base + delta };
      }).sort((a, b) => b.eqv - a.eqv);

      scored.forEach((p, idx) => {
        const row = rowMap.get(p.id);
        row.querySelector(".board-rk").textContent = `#${idx + 1}`;
        row.querySelector(".board-eqv").textContent = fmtInt(p.eqv);
        const dEl = row.querySelector(".board-delta");
        dEl.classList.remove("is-up", "is-down");
        if (p.delta === 0) {
          dEl.textContent = "—";
        } else if (p.delta > 0) {
          dEl.textContent = `+${fmtInt(p.delta)}`;
          dEl.classList.add("is-up");
        } else {
          dEl.textContent = fmtInt(p.delta);
          dEl.classList.add("is-down");
        }
        boardEl.appendChild(row);
      });

      // FLIP Last + Invert + Play
      if (animate && !REDUCED_MOTION) {
        rowMap.forEach((node, id) => {
          const prev = firstTops.get(id);
          const next = node.getBoundingClientRect().top;
          const dy = prev - next;
          if (Math.abs(dy) > 0.5) {
            node.style.transition = "none";
            node.style.transform = `translate3d(0, ${dy}px, 0)`;
          }
        });
        // Force single layout flush
        void boardEl.offsetHeight;
        rowMap.forEach((node) => {
          node.style.transition = "transform 0.38s cubic-bezier(0.22, 1, 0.36, 1)";
          node.style.transform = "translate3d(0, 0, 0)";
        });
      }

      updateNote(td, rb, qb, scored[0]);

      // Sync preset highlight
      presetBtns.forEach((btn) => {
        const preset = PRESETS[btn.getAttribute("data-preset")];
        const matches = preset && preset.td === td && preset.rb === rb && preset.qb === qb;
        btn.classList.toggle("is-active", Boolean(matches));
      });
    }

    [sTd, sRb, sQb].forEach((slider) => {
      slider.addEventListener("input", () => updateBoard(true));
    });

    presetBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = PRESETS[btn.getAttribute("data-preset")];
        if (!p) return;
        sTd.value = String(p.td);
        sRb.value = String(p.rb);
        sQb.value = String(p.qb);
        updateBoard(true);
      });
    });

    updateBoard(false);
  }

  /* ------------------------------------------------------------------------
     7. Act IV: Tear Sheet 3-Mode Density Switcher
  ------------------------------------------------------------------------- */
  function initModeSwitcher() {
    const tabs = Array.from(document.querySelectorAll(".mode-tab"));
    const panes = Array.from(document.querySelectorAll(".mode-pane"));
    const stage = document.getElementById("modeStage");
    if (!tabs.length || !panes.length) return;

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const mode = tab.getAttribute("data-mode");
        if (!mode) return;
        if (stage) stage.setAttribute("data-mode", mode);
        tabs.forEach((t) => {
          const active = t === tab;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", String(active));
        });
        panes.forEach((p) => {
          p.classList.toggle("is-active", p.getAttribute("data-pane") === mode);
        });
      });
    });
  }

  /* ------------------------------------------------------------------------
     Boot
  ------------------------------------------------------------------------- */
  function boot() {
    mountArt();
    initThemeToggle();
    initHeroParallax();
    initScrollChoreography();
    initComicReveal();
    initSoundboard();
    initModeSwitcher();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  window.addEventListener("load", () => {
    if (!document.querySelector("[data-art-mounted='1']")) {
      mountArt();
    }
  });
})();

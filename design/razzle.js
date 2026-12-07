/* Razzle client helpers: Espresso Flip theme, Global Model Drawer, Cockpit tabs & auditable team compare, universal searchable player pickers, and PNG export. */
(function () {
  const KEY = "razzle_theme";
  const root = document.documentElement;

  function esc(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtI(v) {
    if (v == null || isNaN(Number(v))) return "—";
    return Math.round(Number(v)).toLocaleString("en-US");
  }

  function fmtSigned(v, dec) {
    const n = Number(v || 0);
    const fixed = dec ? n.toFixed(dec) : Math.round(n).toLocaleString("en-US");
    return (n > 0 ? "+" : "") + fixed;
  }

  function syncThemeBtn() {
    const isDark = root.getAttribute("data-theme") === "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.textContent = isDark ? "☀ Sand" : "☾ Espresso";
    });
  }

  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "dark") root.setAttribute("data-theme", "dark");
  } catch (_) {}

  /* ── Shared Lazy Player Search Index (/api/players/search.json) ─────────── */
  let _searchPromise = null;
  let _searchData = null;
  window.RazzlePlayerIndex = {
    load: function () {
      if (_searchData) return Promise.resolve(_searchData);
      if (!_searchPromise) {
        _searchPromise = fetch("/api/players/search.json")
          .then(function (r) {
            if (!r.ok) throw new Error("HTTP " + r.status);
            return r.json();
          })
          .then(function (d) {
            _searchData = d;
            return d;
          })
          .catch(function () {
            _searchPromise = null;
            return { isDynasty: true, leagueConnected: false, players: [], picks: [] };
          });
      }
      return _searchPromise;
    },
    getCached: function () {
      return _searchData;
    },
  };

  function normQuery(s) {
    return String(s || "")
      .toLowerCase()
      .replace(/['’.]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function matchPlayers(data, rawQ, opts) {
    const q = normQuery(rawQ);
    const players = (data && data.players) || [];
    const picks = opts.includePicks ? (data && data.picks) || [] : [];
    const rosterRid = Number(opts.rosterRid || 0);
    const freeAgentsOnly = Boolean(opts.freeAgentsOnly);
    const scored = [];

    if (picks.length) {
      for (let i = 0; i < picks.length; i++) {
        const pk = picks[i];
        const hay = normQuery(pk.label + " pick draft round");
        if (!q || hay.includes(q)) {
          scored.push({
            score: q ? (normQuery(pk.label).startsWith(q) ? 900 : 720) : 450 - i,
            item: {
              kind: "pick",
              key: pk.key,
              label: pk.label,
              value: pk.value,
              meta: "Draft Pick · " + fmtI(pk.value),
            },
          });
        }
      }
    }

    for (let i = 0; i < players.length; i++) {
      const p = players[i];
      if (freeAgentsOnly && p.ownerRid && Number(p.ownerRid) !== 0) continue;
      const nName = normQuery(p.name);
      const nHay = nName + " " + normQuery(p.pos + " " + p.team + " " + (p.ownerLabel || ""));
      let matchScore = 0;
      if (!q) {
        matchScore = p.intrinsic / 50;
      } else if (nName.startsWith(q)) {
        matchScore = 1000 + p.intrinsic / 100;
      } else if (nName.includes(" " + q)) {
        matchScore = 880 + p.intrinsic / 100;
      } else if (nName.includes(q)) {
        matchScore = 760 + p.intrinsic / 100;
      } else if (nHay.includes(q)) {
        matchScore = 620 + p.intrinsic / 100;
      } else {
        continue;
      }
      if (rosterRid && Number(p.ownerRid) === rosterRid) {
        matchScore += 320;
      }
      scored.push({
        score: matchScore,
        item: {
          kind: "player",
          gsisId: p.gsisId,
          sleeperId: p.sleeperId,
          name: p.name,
          pos: p.pos,
          team: p.team,
          age: p.age,
          ppg: p.ppg,
          intrinsic: p.intrinsic,
          market: p.market,
          ownerRid: p.ownerRid || 0,
          ownerLabel: p.ownerLabel || "",
          injury: p.injury || "",
        },
      });
    }

    scored.sort(function (a, b) {
      return b.score - a.score;
    });
    return scored.slice(0, 14).map(function (x) {
      return x.item;
    });
  }

  function setupPicker(el) {
    if (!el || el.dataset.pickerBound === "1") return;
    el.dataset.pickerBound = "1";

    const mode = el.getAttribute("data-picker-mode") || "navigate";
    const includePicks = el.getAttribute("data-picker-picks") === "1";
    const freeAgentsOnly = el.getAttribute("data-picker-fa-only") === "1";
    const autoSubmit = el.getAttribute("data-picker-submit") === "1";
    const input = el.querySelector(".rz-picker-input");
    const hidden = el.querySelector('input[type="hidden"]');
    if (!input) return;

    let menu = el.querySelector(".rz-picker-menu");
    if (!menu) {
      menu = document.createElement("div");
      menu.className = "rz-picker-menu";
      menu.hidden = true;
      el.appendChild(menu);
    }

    if (mode === "form" && !el.querySelector(".rz-picker-clear")) {
      const clr = document.createElement("button");
      clr.type = "button";
      clr.className = "rz-picker-clear";
      clr.title = "Clear";
      clr.textContent = "×";
      clr.hidden = !(hidden && hidden.value);
      clr.addEventListener("mousedown", function (ev) {
        ev.preventDefault();
        if (hidden) hidden.value = "";
        input.value = "";
        clr.hidden = true;
        input.focus();
        renderMenu("");
      });
      el.appendChild(clr);
    }

    let items = [];
    let activeIdx = -1;

    function syncClearBtn() {
      const clr = el.querySelector(".rz-picker-clear");
      if (clr) clr.hidden = !(input.value || (hidden && hidden.value));
    }

    function closeMenu() {
      menu.hidden = true;
      activeIdx = -1;
    }

    function selectItem(item) {
      if (!item) return;
      closeMenu();
      if (mode === "navigate") {
        if (item.gsisId) {
          window.location.href = "/player?gsis=" + encodeURIComponent(item.gsisId);
        }
        return;
      }
      if (mode === "form") {
        if (item.kind === "pick") {
          if (hidden) hidden.value = item.key;
          input.value = item.label;
        } else {
          if (hidden) hidden.value = item.gsisId;
          input.value = item.name + " (" + item.pos + " " + (item.team || "FA") + " · DCF " + fmtI(item.intrinsic) + ")";
        }
        syncClearBtn();
        if (autoSubmit && input.form) {
          input.form.submit();
        }
        return;
      }
      if (mode === "callback") {
        input.value = "";
        syncClearBtn();
        el.dispatchEvent(new CustomEvent("razzle:pick", { bubbles: true, detail: item }));
      }
    }

    function renderMenu(q) {
      const cached = window.RazzlePlayerIndex.getCached();
      if (!cached) {
        menu.innerHTML = '<div class="rz-picker-empty">running the numbers…</div>';
        menu.hidden = false;
        window.RazzlePlayerIndex.load().then(function () {
          if (document.activeElement === input) renderMenu(input.value);
        });
        return;
      }
      const rosterRid = el.getAttribute("data-picker-roster-rid") || 0;
      items = matchPlayers(cached, q, {
        includePicks: includePicks,
        rosterRid: rosterRid,
        freeAgentsOnly: freeAgentsOnly,
      });
      if (!items.length) {
        menu.innerHTML = '<div class="rz-picker-empty">No matching player or pick.</div>';
        menu.hidden = false;
        activeIdx = -1;
        return;
      }
      activeIdx = 0;
      menu.innerHTML = items
        .map(function (it, idx) {
          if (it.kind === "pick") {
            return (
              '<button type="button" class="rz-picker-item' + (idx === 0 ? " active" : "") + '" data-idx="' + idx + '">' +
              '<span class="pos PICK">PICK</span>' +
              '<span class="rz-pi-main"><strong>' + esc(it.label) + "</strong></span>" +
              '<span class="rz-pi-val">Mkt ' + fmtI(it.value) + "</span></button>"
            );
          }
          const isMine = rosterRid && Number(it.ownerRid) === Number(rosterRid);
          const ownTxt = it.ownerLabel
            ? ' · <span class="rz-pi-own' + (isMine ? " on-roster" : "") + '">' + esc(it.ownerLabel) + "</span>"
            : "";
          const injTxt = it.injury ? ' <span class="ticker-inj">' + esc(it.injury) + "</span>" : "";
          return (
            '<button type="button" class="rz-picker-item' + (idx === 0 ? " active" : "") + '" data-idx="' + idx + '">' +
            '<span class="pos ' + esc(it.pos) + '">' + esc(it.pos) + "</span>" +
            '<span class="rz-pi-main"><strong>' + esc(it.name) + "</strong>" + injTxt +
            '<small>' + esc(it.team || "FA") + " · " + Number(it.ppg || 0).toFixed(1) + " PPG" + ownTxt + "</small></span>" +
            '<span class="rz-pi-val">DCF ' + fmtI(it.intrinsic) + "</span></button>"
          );
        })
        .join("");
      menu.hidden = false;
    }

    input.addEventListener("focus", function () {
      window.RazzlePlayerIndex.load();
      renderMenu(input.value);
    });

    input.addEventListener("input", function () {
      if (mode === "form" && hidden && !input.value.trim()) {
        hidden.value = "";
      }
      syncClearBtn();
      renderMenu(input.value);
    });

    input.addEventListener("keydown", function (ev) {
      if (menu.hidden && (ev.key === "ArrowDown" || ev.key === "ArrowUp")) {
        renderMenu(input.value);
        return;
      }
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (items.length) {
          activeIdx = (activeIdx + 1) % items.length;
          menu.querySelectorAll(".rz-picker-item").forEach(function (b, i) {
            b.classList.toggle("active", i === activeIdx);
          });
        }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (items.length) {
          activeIdx = (activeIdx - 1 + items.length) % items.length;
          menu.querySelectorAll(".rz-picker-item").forEach(function (b, i) {
            b.classList.toggle("active", i === activeIdx);
          });
        }
      } else if (ev.key === "Enter") {
        if (!menu.hidden && items.length && activeIdx >= 0) {
          ev.preventDefault();
          selectItem(items[activeIdx]);
        }
      } else if (ev.key === "Escape") {
        closeMenu();
      }
    });

    menu.addEventListener("mousedown", function (ev) {
      const btn = ev.target.closest(".rz-picker-item");
      if (btn) {
        ev.preventDefault();
        selectItem(items[Number(btn.getAttribute("data-idx"))]);
      }
    });

    document.addEventListener("mousedown", function (ev) {
      if (!el.contains(ev.target)) closeMenu();
    });
  }

  window.initPlayerPickers = function (scope) {
    (scope || document).querySelectorAll("[data-player-picker]").forEach(setupPicker);
  };

  /* ── /home Cockpit: Clickable Auditable Rosters, Math Proof & Team Compare ─ */
  function initCockpitCompare() {
    const jsonEl = document.getElementById("rz-cockpit-rosters");
    const mount = document.getElementById("rz-compare-mount");
    if (!jsonEl || !mount) return;

    let data;
    try {
      data = JSON.parse(jsonEl.textContent || "{}");
    } catch (_) {
      return;
    }
    const teams = data.teams || [];
    if (!teams.length) return;
    const byRid = {};
    teams.forEach(function (t) {
      byRid[Number(t.roster_id)] = t;
    });

    const state = {
      mode: "single", // "single" | "compare"
      ridA: Number(data.myRid || teams[0].roster_id),
      ridB: Number((teams.find(function (t) { return Number(t.roster_id) !== Number(data.myRid || teams[0].roster_id); }) || teams[0]).roster_id),
      activeSlot: "A", // which slot team pills edit when mode === "compare"
      roleFilter: "ALL",
      rosterFilter: "",
    };

    function activateCompareTab() {
      const btn = document.querySelector('[data-tab-target="tab-compare"]');
      if (btn) btn.click();
    }

    function renderStarterMathTable(team) {
      const starters = team.optStarters || [];
      let sumPpg = 0;
      let sumVar = 0;
      const rows = starters
        .map(function (s) {
          const raw = Number(s.rawPpg != null ? s.rawPpg : s.ppg || 0);
          const avail = Number(s.avail != null ? s.avail : 1);
          const eff = Number(s.ppg || 0);
          const sd = Number(s.sd || 0);
          sumPpg += eff;
          sumVar += sd * sd;
          const nmHtml = s.gsisId
            ? '<a href="/player?gsis=' + encodeURIComponent(s.gsisId) + '"><strong>' + esc(s.name) + "</strong></a>"
            : '<span class="meta-sm">' + esc(s.name) + "</span>";
          const availTxt = avail < 0.99 ? Math.round(avail * 100) + "%" : "100%";
          return (
            "<tr>" +
            '<td><span class="slot-pill slot-starter">' + esc(s.slot || s.pos) + "</span></td>" +
            "<td>" + nmHtml + (s.injury ? ' <span class="ticker-inj">' + esc(s.injury) + "</span>" : "") + "</td>" +
            '<td class="num">' + raw.toFixed(1) + "</td>" +
            '<td class="num">' + availTxt + "</td>" +
            '<td class="num"><strong>' + eff.toFixed(1) + "</strong></td>" +
            '<td class="num">±' + sd.toFixed(1) + "</td>" +
            '<td class="num">' + (s.intrinsic ? fmtI(s.intrinsic) : "—") + "</td>" +
            "</tr>"
          );
        })
        .join("");

      const calcSd = Math.sqrt(Math.max(16, sumVar));
      return (
        '<div class="math-card">' +
        '<div class="math-head">' +
        '<div><p class="kicker" style="margin:0;">1. Optimal Lineup Projection Math</p>' +
        '<p class="meta-sm" style="margin:2px 0 0;">Best healthy players slotted into ' + esc(team.label) + "'s active lineup slots</p></div>" +
        '<div class="math-total-pill"><strong>' + sumPpg.toFixed(2) + " ± " + calcSd.toFixed(2) + "</strong> PPG</div>" +
        "</div>" +
        '<div class="standings-wrap"><table class="standings compact">' +
        '<thead><tr><th>Slot</th><th>Starter</th><th class="num">Raw PPG</th><th class="num">Avail</th><th class="num">Active PPG</th><th class="num">σ</th><th class="num">DCF</th></tr></thead>' +
        "<tbody>" + rows + "</tbody>" +
        '<tfoot><tr class="math-sum-row"><td colspan="4"><strong>Lineup Sum (Σ Active PPG) · Variance √(Σ σ²)</strong></td>' +
        '<td class="num"><strong>' + sumPpg.toFixed(2) + "</strong></td>" +
        '<td class="num"><strong>±' + calcSd.toFixed(2) + "</strong></td>" +
        '<td class="num meta-sm">exact</td></tr></tfoot>' +
        "</table></div></div>"
      );
    }

    function renderFullRosterTable(team, compactMode) {
      const q = normQuery(state.rosterFilter);
      const assets = (team.assets || []).filter(function (a) {
        if (state.roleFilter !== "ALL" && a.slotTag !== state.roleFilter) return false;
        if (q && !normQuery(a.name + " " + a.pos + " " + a.team + " " + (a.optSlot || a.slotTag)).includes(q)) return false;
        return true;
      });

      const rows = assets
        .map(function (a) {
          const ep = a.mispricingPct;
          const eCls = (ep || 0) >= 12 ? "edge-up" : ((ep || 0) <= -12 ? "edge-down" : "");
          const roleLbl = a.slotTag === "STARTER" ? "START · " + a.optSlot : a.slotTag;
          const roleCls = a.slotTag === "STARTER" ? "slot-starter" : (a.slotTag === "IR" ? "slot-ir" : (a.slotTag === "TAXI" ? "slot-taxi" : "slot-bench"));
          const inj = a.injury ? ' <span class="ticker-inj">' + esc(a.injury) + "</span>" : "";
          const availNote = a.avail != null && a.avail < 0.99 ? ' <span class="meta-sm">(' + Math.round(a.avail * 100) + "%)</span>" : "";
          return (
            "<tr>" +
            '<td><span class="slot-pill ' + roleCls + '">' + esc(roleLbl) + "</span></td>" +
            '<td><span class="pos ' + esc(a.pos) + '">' + esc(a.pos) + '</span> <a href="/player?gsis=' + encodeURIComponent(a.gsisId) + '"><strong>' + esc(a.name) + "</strong></a>" + inj + "</td>" +
            (compactMode ? "" : "<td>" + esc(a.team) + '</td><td class="num">' + Number(a.age || 0).toFixed(1) + "</td>") +
            '<td class="num">' + Number(a.effPpg != null ? a.effPpg : a.ppg || 0).toFixed(1) + availNote + "</td>" +
            '<td class="num"><strong>' + fmtI(a.intrinsic) + "</strong></td>" +
            (compactMode ? "" : '<td class="num">' + fmtI(a.comps) + "</td>") +
            '<td class="num">' + fmtI(a.market) + "</td>" +
            '<td class="num"><span class="' + eCls + '">' + (ep != null ? fmtSigned(ep, 1) + "%" : "—") + "</span></td>" +
            "</tr>"
          );
        })
        .join("");

      const picksHtml = (team.picks || []).length
        ? '<p class="sheet-note" style="margin:8px 0 0;"><strong>Draft Picks (' + team.picks.length + "):</strong> " +
          team.picks.map(function (p) { return esc(p.label) + " (" + fmtI(p.value) + ")"; }).join(" · ") + "</p>"
        : "";

      const posMap = team.posIntrinsic || {};
      const posStrip = ["QB", "RB", "WR", "TE"].concat(data.isDynasty ? ["PICK"] : [])
        .map(function (k) {
          return '<div class="pos-eq-chip"><span class="pos ' + k + '">' + k + "</span><strong>" + fmtI(posMap[k] || 0) + "</strong></div>";
        })
        .join("");

      return (
        '<div class="math-card">' +
        '<div class="math-head">' +
        '<div><p class="kicker" style="margin:0;">2. Auditable Portfolio Equity Math</p>' +
        '<p class="meta-sm" style="margin:2px 0 0;">Every rostered asset summed below (IR &amp; Taxi count toward franchise value, not active PPG)</p></div>' +
        '<div class="pos-eq-row">' + posStrip + "</div>" +
        "</div>" +
        '<div class="math-reconcile-box">' +
        "<span>Players DCF: <strong>" + fmtI(team.playerIntrinsic) + "</strong></span>" +
        "<span>+ Picks: <strong>" + fmtI(team.picksValue) + "</strong></span>" +
        "<span>= Total Intrinsic: <strong>" + fmtI(team.intrinsicValue) + "</strong></span>" +
        '<span class="reconcile-sep">|</span>' +
        "<span>Players Mkt: <strong>" + fmtI(team.playerMarket) + "</strong></span>" +
        "<span>+ Picks: <strong>" + fmtI(team.picksValue) + "</strong></span>" +
        "<span>= Total Mkt: <strong>" + fmtI(team.marketValue) + "</strong></span>" +
        "</div>" +
        '<div class="standings-wrap"><table class="standings compact">' +
        "<thead><tr><th>Role</th><th>Player</th>" + (compactMode ? "" : '<th>Tm</th><th class="num">Age</th>') +
        '<th class="num">PPG</th><th class="num">Your DCF</th>' + (compactMode ? "" : '<th class="num">Comps</th>') +
        '<th class="num">Market</th><th class="num">Edge</th></tr></thead>' +
        "<tbody>" + (rows || '<tr><td colspan="9">No players match filter.</td></tr>') + "</tbody>" +
        "</table></div>" +
        picksHtml +
        "</div>"
      );
    }

    function render() {
      const tA = byRid[state.ridA] || teams[0];
      const tB = byRid[state.ridB] || teams[1] || teams[0];
      const activeRid = state.mode === "compare" && state.activeSlot === "B" ? tB.roster_id : tA.roster_id;

      const pills = teams
        .map(function (t) {
          const isA = Number(t.roster_id) === Number(tA.roster_id);
          const isB = state.mode === "compare" && Number(t.roster_id) === Number(tB.roster_id);
          const cls = "team-pill-btn" + (isA ? " is-a" : "") + (isB ? " is-b" : "");
          const tag = isA && isB ? "A/B" : (isA ? "A" : (isB ? "B" : ""));
          return (
            '<button type="button" class="' + cls + '" data-cmp-pick-rid="' + t.roster_id + '">' +
            (tag ? '<span class="pill-slot">' + tag + "</span> " : "") +
            esc(t.label) + ' <span class="meta-sm">' + esc(t.record) + "</span></button>"
          );
        })
        .join("");

      const roleBtns = ["ALL", "STARTER", "BENCH", "IR", "TAXI"]
        .map(function (r) {
          return '<button type="button" class="preset-chip' + (state.roleFilter === r ? " on" : "") + '" data-cmp-role="' + r + '">' + r + "</button>";
        })
        .join("");

      const topBar =
        '<div class="compare-controls">' +
        '<div class="compare-mode-row">' +
        '<div class="compare-seg">' +
        '<button type="button" class="preset-chip' + (state.mode === "single" ? " on" : "") + '" data-cmp-mode="single">Single Roster Math</button>' +
        '<button type="button" class="preset-chip' + (state.mode === "compare" ? " on" : "") + '" data-cmp-mode="compare">Compare 2 Teams</button>' +
        "</div>" +
        (state.mode === "compare"
          ? '<div class="compare-seg"><span class="meta-sm">Pick sets:</span>' +
            '<button type="button" class="preset-chip' + (state.activeSlot === "A" ? " on" : "") + '" data-cmp-slot="A">Team A (' + esc(tA.label) + ")</button>" +
            '<button type="button" class="preset-chip' + (state.activeSlot === "B" ? " on" : "") + '" data-cmp-slot="B">Team B (' + esc(tB.label) + ")</button>" +
            "</div>"
          : "") +
        '<a class="btn-export" href="/league-lab?a=' + tA.roster_id + "&b=" + tB.roster_id + '">Move Players Between These Teams in League Lab ⇄</a>' +
        "</div>" +
        '<div class="compare-pill-bar">' + pills + "</div>" +
        '<div class="compare-filter-row">' +
        '<div class="compare-seg">' + roleBtns + "</div>" +
        '<input type="search" id="rz-cmp-roster-filter" class="side-search" style="width:220px;" value="' + esc(state.rosterFilter) + '" placeholder="Filter player or pos…">' +
        "</div>" +
        "</div>";

      let bodyHtml = "";
      if (state.mode === "single") {
        const splitStr = data.leagueAverageMatch && tA.h2hRecord && tA.medianRecord
          ? " (" + esc(tA.h2hRecord) + " H2H · " + esc(tA.medianRecord) + " Med)"
          : "";
        bodyHtml =
          '<div class="compare-summary-strip">' +
          '<div><h3 style="margin:0;">' + esc(tA.label) + ' <span class="arch-tag">' + esc(tA.archetype) + "</span></h3>" +
          '<p class="meta-sm" style="margin:2px 0 0;">Record: <strong>' + esc(tA.record) + "</strong>" + splitStr + " · PF <strong>" + Number(tA.pf).toFixed(1) + "</strong> · Exp <strong>" + Number(tA.expWins).toFixed(1) + " W</strong></p></div>" +
          '<div class="kpi-rail">' +
          '<div class="kpi-mini"><span class="label">Title %</span><span class="value">' + Number(tA.titlePct).toFixed(1) + "%</span></div>" +
          '<div class="kpi-mini"><span class="label">Playoff %</span><span class="value">' + Number(tA.playoffPct).toFixed(1) + "%</span></div>" +
          '<div class="kpi-mini"><span class="label">Lineup Mu</span><span class="value">' + Number(tA.weeklyMu).toFixed(1) + "</span></div>" +
          '<div class="kpi-mini"><span class="label">Intrinsic</span><span class="value">' + fmtI(tA.intrinsicValue) + "</span></div>" +
          "</div></div>" +
          renderStarterMathTable(tA) +
          renderFullRosterTable(tA, false);
      } else {
        const dTitle = tA.titlePct - tB.titlePct;
        const dPlay = tA.playoffPct - tB.playoffPct;
        const dMu = tA.weeklyMu - tB.weeklyMu;
        const dIntr = tA.intrinsicValue - tB.intrinsicValue;
        const posKeys = ["QB", "RB", "WR", "TE"].concat(data.isDynasty ? ["PICK"] : []);
        const posCompare = posKeys
          .map(function (k) {
            const vA = Number((tA.posIntrinsic || {})[k] || 0);
            const vB = Number((tB.posIntrinsic || {})[k] || 0);
            const diff = vA - vB;
            return (
              '<div class="pos-cmp-cell">' +
              '<span class="pos ' + k + '">' + k + "</span>" +
              '<div class="pos-cmp-vals"><strong>' + fmtI(vA) + '</strong> <span class="meta-sm">vs</span> <strong>' + fmtI(vB) + "</strong></div>" +
              '<span class="edge-pill ' + (diff > 0 ? "edge-pos" : (diff < 0 ? "edge-neg" : "edge-fair")) + '">' + fmtSigned(diff, 0) + "</span>" +
              "</div>"
            );
          })
          .join("");

        bodyHtml =
          '<div class="compare-delta-banner">' +
          '<div class="cmp-team-hd a"><strong>' + esc(tA.label) + '</strong><span>' + esc(tA.record) + " · Title " + tA.titlePct.toFixed(1) + "% · Mu " + tA.weeklyMu.toFixed(1) + " · Intr " + fmtI(tA.intrinsicValue) + "</span></div>" +
          '<div class="cmp-delta-mid">' +
          '<span class="edge-pill ' + (dMu >= 0 ? "edge-pos" : "edge-neg") + '">PPG ' + fmtSigned(dMu, 1) + "</span>" +
          '<span class="edge-pill ' + (dTitle >= 0 ? "edge-pos" : "edge-neg") + '">Title ' + fmtSigned(dTitle, 1) + "pp</span>" +
          '<span class="edge-pill ' + (dPlay >= 0 ? "edge-pos" : "edge-neg") + '">Playoff ' + fmtSigned(dPlay, 1) + "pp</span>" +
          '<span class="edge-pill ' + (dIntr >= 0 ? "edge-pos" : "edge-neg") + '">DCF ' + fmtSigned(dIntr, 0) + "</span>" +
          "</div>" +
          '<div class="cmp-team-hd b"><strong>' + esc(tB.label) + '</strong><span>' + esc(tB.record) + " · Title " + tB.titlePct.toFixed(1) + "% · Mu " + tB.weeklyMu.toFixed(1) + " · Intr " + fmtI(tB.intrinsicValue) + "</span></div>" +
          "</div>" +
          '<div class="pos-cmp-grid">' + posCompare + "</div>" +
          '<div class="compare-two-col">' +
          '<div class="compare-col"><h4>' + esc(tA.label) + "</h4>" + renderStarterMathTable(tA) + renderFullRosterTable(tA, true) + "</div>" +
          '<div class="compare-col"><h4>' + esc(tB.label) + "</h4>" + renderStarterMathTable(tB) + renderFullRosterTable(tB, true) + "</div>" +
          "</div>";
      }

      mount.innerHTML = topBar + bodyHtml;
      const filterEl = document.getElementById("rz-cmp-roster-filter");
      if (filterEl) {
        filterEl.addEventListener("input", function () {
          const pos = filterEl.selectionStart;
          state.rosterFilter = filterEl.value;
          render();
          const f2 = document.getElementById("rz-cmp-roster-filter");
          if (f2) {
            f2.focus();
            try { f2.setSelectionRange(pos, pos); } catch (_) {}
          }
        });
      }
      void activeRid;
    }

    mount.addEventListener("click", function (ev) {
      const pickBtn = ev.target.closest("[data-cmp-pick-rid]");
      if (pickBtn) {
        const rid = Number(pickBtn.getAttribute("data-cmp-pick-rid"));
        if (state.mode === "single") {
          state.ridA = rid;
        } else if (state.activeSlot === "B") {
          state.ridB = rid;
        } else {
          state.ridA = rid;
        }
        render();
        return;
      }
      const modeBtn = ev.target.closest("[data-cmp-mode]");
      if (modeBtn) {
        state.mode = modeBtn.getAttribute("data-cmp-mode");
        render();
        return;
      }
      const slotBtn = ev.target.closest("[data-cmp-slot]");
      if (slotBtn) {
        state.activeSlot = slotBtn.getAttribute("data-cmp-slot");
        render();
        return;
      }
      const roleBtn = ev.target.closest("[data-cmp-role]");
      if (roleBtn) {
        state.roleFilter = roleBtn.getAttribute("data-cmp-role");
        render();
      }
    });

    document.addEventListener("click", function (ev) {
      if (ev.target.closest("a")) return;
      const cmpBtn = ev.target.closest("[data-compare-team]");
      if (cmpBtn) {
        const rid = Number(cmpBtn.getAttribute("data-compare-team"));
        state.mode = "compare";
        state.ridA = Number(data.myRid || teams[0].roster_id);
        state.ridB = rid === state.ridA && teams[1] ? Number(teams[1].roster_id) : rid;
        state.activeSlot = "B";
        render();
        activateCompareTab();
        return;
      }
      const inspBtn = ev.target.closest("[data-inspect-team]");
      if (inspBtn) {
        const rid = Number(inspBtn.getAttribute("data-inspect-team"));
        state.mode = "single";
        state.ridA = rid;
        render();
        activateCompareTab();
      }
    });

    // League-wide player search across all 12 rosters
    const leagueSearch = document.getElementById("rz-league-player-search");
    const searchRes = document.getElementById("rz-league-search-results");
    if (leagueSearch && searchRes) {
      leagueSearch.addEventListener("input", function () {
        const q = normQuery(leagueSearch.value);
        if (q.length < 2) {
          searchRes.hidden = true;
          searchRes.innerHTML = "";
          return;
        }
        const hits = [];
        teams.forEach(function (t) {
          (t.assets || []).forEach(function (a) {
            if (normQuery(a.name + " " + a.pos + " " + a.team).includes(q)) {
              hits.push({ team: t, asset: a });
            }
          });
        });
        hits.sort(function (x, y) { return y.asset.intrinsic - x.asset.intrinsic; });
        if (!hits.length) {
          searchRes.innerHTML = '<p class="meta-sm" style="margin:6px 0;">No rostered player in your league matches "' + esc(leagueSearch.value) + '".</p>';
          searchRes.hidden = false;
          return;
        }
        searchRes.innerHTML = hits.slice(0, 12).map(function (h) {
          const a = h.asset;
          const t = h.team;
          return (
            '<div class="league-hit-row">' +
            '<span class="pos ' + esc(a.pos) + '">' + esc(a.pos) + "</span>" +
            '<a href="/player?gsis=' + encodeURIComponent(a.gsisId) + '"><strong>' + esc(a.name) + "</strong></a>" +
            '<span class="meta-sm">' + esc(a.team) + " · " + Number(a.ppg).toFixed(1) + " PPG</span>" +
            '<span class="slot-pill ' + (a.slotTag === "STARTER" ? "slot-starter" : "slot-bench") + '">' + esc(a.optSlot || a.slotTag) + "</span>" +
            '<span class="meta-sm">Owner: <strong>' + esc(t.label) + "</strong></span>" +
            '<span class="num">DCF <strong>' + fmtI(a.intrinsic) + "</strong> · Mkt " + fmtI(a.market) + "</span>" +
            '<button type="button" class="link-chip" data-inspect-team="' + t.roster_id + '">Inspect Roster →</button>' +
            "</div>"
          );
        }).join("");
        searchRes.hidden = false;
      });
    }

    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    syncThemeBtn();
    const thread = document.querySelector(".war-thread");
    if (thread) thread.scrollTop = thread.scrollHeight;
    window.initPlayerPickers(document);
    initCockpitCompare();
  });

  function setDrawerOpen(open) {
    const drawer = document.getElementById("razzle-model-drawer");
    const backdrop = document.getElementById("razzle-drawer-backdrop");
    if (!drawer || !backdrop) return;
    drawer.classList.toggle("open", open);
    backdrop.classList.toggle("open", open);
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    document.body.classList.toggle("drawer-open", open);
  }

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") setDrawerOpen(false);
    if (ev.key === "/" && !/INPUT|TEXTAREA|SELECT/.test((ev.target && ev.target.tagName) || "")) {
      const navSearch = document.querySelector(".nav-search-input");
      if (navSearch) {
        ev.preventDefault();
        navSearch.focus();
      }
    }
  });

  document.addEventListener("click", function (ev) {
    const toggle = ev.target.closest("[data-theme-toggle]");
    if (toggle) {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      if (next === "dark") root.setAttribute("data-theme", "dark");
      else root.removeAttribute("data-theme");
      try { localStorage.setItem(KEY, next); } catch (_) {}
      syncThemeBtn();
      return;
    }

    if (ev.target.closest("[data-open-drawer]")) {
      ev.preventDefault();
      setDrawerOpen(true);
      return;
    }
    if (ev.target.closest("[data-close-drawer]") || ev.target.id === "razzle-drawer-backdrop") {
      ev.preventDefault();
      setDrawerOpen(false);
      return;
    }

    const tabBtn = ev.target.closest("[data-tab-target]");
    if (tabBtn) {
      const group = tabBtn.getAttribute("data-tab-group") || "cockpit";
      const targetId = tabBtn.getAttribute("data-tab-target");
      document.querySelectorAll('[data-tab-group="' + group + '"]').forEach(function (b) {
        b.classList.toggle("on", b === tabBtn);
        b.setAttribute("aria-selected", b === tabBtn ? "true" : "false");
      });
      document.querySelectorAll('[data-tab-panel="' + group + '"]').forEach(function (panel) {
        panel.hidden = panel.id !== targetId;
      });
      return;
    }

    const copyBtn = ev.target.closest("[data-copy-thesis]");
    if (copyBtn) {
      const token = copyBtn.getAttribute("data-copy-thesis") || "";
      const url = new URL(window.location.href);
      if (token) url.searchParams.set("t", token);
      else url.searchParams.delete("t");
      const text = url.toString();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          const orig = copyBtn.textContent;
          copyBtn.textContent = "Copied link!";
          setTimeout(function () { copyBtn.textContent = orig; }, 1800);
        });
      }
      return;
    }

    const expBtn = ev.target.closest("[data-export-svg]");
    if (expBtn) {
      const svgId = expBtn.getAttribute("data-export-svg");
      const name = (expBtn.getAttribute("data-export-name") || "razzle-chart") + ".png";
      const svg = document.getElementById(svgId);
      if (!svg) return;
      const clone = svg.cloneNode(true);
      const vb = (svg.getAttribute("viewBox") || "0 0 700 320").split(/\s+/).map(Number);
      const w = vb[2] || 700;
      const h = vb[3] || 320;
      clone.setAttribute("width", String(w));
      clone.setAttribute("height", String(h));
      const xml = new XMLSerializer().serializeToString(clone);
      const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = function () {
        const scale = 2;
        const canvas = document.createElement("canvas");
        canvas.width = w * scale;
        canvas.height = h * scale;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#f7efe5";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.scale(scale, scale);
        ctx.drawImage(img, 0, 0, w, h);
        URL.revokeObjectURL(url);
        const a = document.createElement("a");
        a.download = name;
        a.href = canvas.toDataURL("image/png");
        document.body.appendChild(a);
        a.click();
        a.remove();
      };
      img.src = url;
    }
  });
})();

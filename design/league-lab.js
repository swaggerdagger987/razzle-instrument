/* Interactive League Lab client controller (/league-lab). */
(function () {
  const stateEl = document.getElementById("rz-league-lab-state");
  if (!stateEl) return;

  let init;
  try {
    init = JSON.parse(stateEl.textContent || "{}");
  } catch (_) {
    return;
  }
  if (!init || !Array.isArray(init.teams) || !init.teams.length) return;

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

  function fmtDelta(v, dec, suffix) {
    const n = Number(v || 0);
    if (Math.abs(n) < (dec ? 0.05 : 1)) return "";
    const txt = (n > 0 ? "+" : "") + (dec ? n.toFixed(dec) : Math.round(n).toLocaleString("en-US")) + (suffix || "");
    const cls = n > 0 ? "edge-up" : "edge-down";
    return ' <span class="' + cls + '">(' + txt + ")</span>";
  }

  const model = {
    isDynasty: Boolean(init.isDynasty),
    leagueAverageMatch: Boolean(init.leagueAverageMatch),
    selA: Number(init.selA),
    selB: Number(init.selB),
    activeTarget: "A",
    moves: [],
    teams: init.teams,
    verdict: init.verdict || [],
    filterA: "",
    filterB: "",
    simulating: false,
  };

  function teamByRid(rid) {
    return model.teams.find(function (t) { return Number(t.roster_id) === Number(rid); }) || model.teams[0];
  }

  function ownerName(rid) {
    if (!rid || Number(rid) === 0) return "Waivers / FA";
    return teamByRid(rid).label;
  }

  function runSimulation() {
    const pill = document.getElementById("ll-sim-status");
    const undoBtn = document.getElementById("ll-undo-btn");
    const resetBtn = document.getElementById("ll-reset-btn");
    if (undoBtn) undoBtn.disabled = model.moves.length === 0;
    if (resetBtn) resetBtn.disabled = model.moves.length === 0;

    if (model.moves.length === 0) {
      model.teams = init.teams;
      model.verdict = init.verdict || [];
      if (pill) pill.textContent = "Baseline · 2,000 Monte Carlo draws";
      renderAll();
      return;
    }

    model.simulating = true;
    if (pill) pill.textContent = "running the numbers…";

    fetch("/api/league-lab/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ moves: model.moves }),
    })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (res) {
        model.simulating = false;
        if (Array.isArray(res.teams)) model.teams = res.teams;
        if (Array.isArray(res.verdict)) model.verdict = res.verdict;
        if (pill) pill.textContent = res.movesApplied + " move(s) simulated · live";
        renderAll();
      })
      .catch(function () {
        model.simulating = false;
        if (pill) pill.textContent = "Simulation error — retry";
      });
  }

  function pushMove(mv) {
    model.moves.push(mv);
    runSimulation();
  }

  function renderStrip() {
    const strip = document.getElementById("ll-standings-strip");
    if (!strip) return;
    const tgtLabel = document.getElementById("ll-target-label");
    if (tgtLabel) tgtLabel.textContent = model.activeTarget === "A" ? "Side A" : "Side B";

    document.querySelectorAll("[data-ll-target]").forEach(function (b) {
      b.classList.toggle("on", b.getAttribute("data-ll-target") === model.activeTarget);
    });

    strip.innerHTML = model.teams
      .map(function (t) {
        const isA = Number(t.roster_id) === Number(model.selA);
        const isB = Number(t.roster_id) === Number(model.selB);
        const badge = (isA ? '<span class="ll-badge a">A</span>' : "") + (isB ? '<span class="ll-badge b">B</span>' : "");
        const cls = "ll-team-chip" + (isA ? " is-a" : "") + (isB ? " is-b" : "") + (t.touched ? " touched" : "");
        return (
          '<button type="button" class="' + cls + '" data-ll-select-rid="' + t.roster_id + '">' +
          '<div class="ll-chip-top"><strong>' + esc(t.label) + "</strong>" + badge + "</div>" +
          '<div class="ll-chip-stats">' +
          "<span>" + esc(t.record) + "</span>" +
          "<span>Title <strong>" + Number(t.afterTitle).toFixed(1) + "%</strong>" + fmtDelta(t.deltaTitle, 1, "") + "</span>" +
          "<span>Playoff <strong>" + Number(t.afterPlayoff).toFixed(0) + "%</strong>" + fmtDelta(t.deltaPlayoff, 1, "") + "</span>" +
          "<span>Mu <strong>" + Number(t.afterMu).toFixed(1) + "</strong>" + fmtDelta(t.deltaMu, 1, "") + "</span>" +
          "</div></button>"
        );
      })
      .join("");
  }

  function renderMovesAndVerdict() {
    const row = document.getElementById("ll-moves-row");
    const vGrid = document.getElementById("ll-verdict-grid");
    if (row) {
      if (!model.moves.length) {
        row.innerHTML = '<span class="meta-sm">No moves staged yet. Click <strong>Send →</strong>, pick any destination team, drop to waivers, or search a Free Agent below.</span>';
      } else {
        row.innerHTML = model.moves
          .map(function (m, idx) {
            const label = m.label || m.name || m.gsisId;
            return (
              '<span class="ll-move-chip">' +
              "<strong>" + esc(label) + "</strong>: " +
              '<span class="meta-sm">' + esc(ownerName(m.fromRid)) + " → " + esc(ownerName(m.toRid)) + "</span>" +
              '<button type="button" class="chip-x" data-ll-remove-move="' + idx + '" title="Remove move">×</button>' +
              "</span>"
            );
          })
          .join("");
      }
    }
    if (vGrid) {
      vGrid.innerHTML = model.verdict
        .map(function (v) {
          return (
            '<div class="staff-note staff-' + esc(v.tone || "razzle") + '">' +
            '<p class="staff-who">' + esc(v.staff) + "</p>" +
            '<p class="staff-body">' + esc(v.body) + "</p></div>"
          );
        })
        .join("");
    }
  }

  function renderPanel(side) {
    const panel = document.getElementById("ll-panel-" + side);
    if (!panel) return;
    const rid = side === "A" ? model.selA : model.selB;
    const otherRid = side === "A" ? model.selB : model.selA;
    const team = teamByRid(rid);
    const other = teamByRid(otherRid);
    const filterKey = side === "A" ? "filterA" : "filterB";
    const q = (model[filterKey] || "").trim().toLowerCase();

    const teamOpts = model.teams
      .map(function (t) {
        return '<option value="' + t.roster_id + '"' + (Number(t.roster_id) === Number(team.roster_id) ? " selected" : "") + ">" + esc(t.label) + " (" + esc(t.record) + ")</option>";
      })
      .join("");

    const sendLabel = side === "A" ? "Send →" : "← Send";
    const destOpts = model.teams
      .filter(function (t) { return Number(t.roster_id) !== Number(team.roster_id); })
      .map(function (t) {
        return '<option value="' + t.roster_id + '">→ ' + esc(t.label) + "</option>";
      })
      .join("") + '<option value="0">Drop to Waivers</option>';

    const assets = (team.assets || []).filter(function (a) {
      if (!q) return true;
      return (a.name + " " + a.pos + " " + a.team + " " + (a.optSlot || a.slotTag)).toLowerCase().includes(q);
    });

    const assetRows = assets
      .map(function (a) {
        const roleLbl = a.slotTag === "STARTER" ? a.optSlot : a.slotTag;
        const roleCls = a.slotTag === "STARTER" ? "slot-starter" : (a.slotTag === "IR" ? "slot-ir" : (a.slotTag === "TAXI" ? "slot-taxi" : "slot-bench"));
        const canDirectSend = Number(team.roster_id) !== Number(other.roster_id);
        return (
          "<tr>" +
          '<td><span class="slot-pill ' + roleCls + '">' + esc(roleLbl) + "</span></td>" +
          '<td><span class="pos ' + esc(a.pos) + '">' + esc(a.pos) + '</span> <a href="/player?gsis=' + encodeURIComponent(a.gsisId) + '"><strong>' + esc(a.name) + "</strong></a></td>" +
          '<td class="num">' + Number(a.effPpg != null ? a.effPpg : a.ppg || 0).toFixed(1) + "</td>" +
          '<td class="num"><strong>' + fmtI(a.intrinsic) + "</strong></td>" +
          '<td class="num">' + fmtI(a.market) + "</td>" +
          '<td class="num nowrap">' +
          (canDirectSend
            ? '<button type="button" class="link-chip" data-ll-send="' + side + '" data-sid="' + esc(a.sleeperId) + '" data-gid="' + esc(a.gsisId) + '" data-name="' + esc(a.name) + '">' + sendLabel + "</button> "
            : "") +
          '<select class="ll-dest-select" data-ll-dest="' + side + '" data-sid="' + esc(a.sleeperId) + '" data-gid="' + esc(a.gsisId) + '" data-name="' + esc(a.name) + '">' +
          '<option value="">Move…</option>' + destOpts + "</select>" +
          "</td></tr>"
        );
      })
      .join("");

    const picksHtml = model.isDynasty && (team.picks || []).length
      ? '<div class="ll-picks-box"><span class="meta-sm"><strong>Draft Picks (click to send to ' + esc(other.label) + "):</strong></span> " +
        team.picks
          .map(function (pk) {
            return (
              '<button type="button" class="link-chip" data-ll-send-pick="' + side + '" data-label="' + esc(pk.label) +
              '" data-season="' + esc(pk.season) + '" data-round="' + esc(pk.round) + '">' +
              esc(pk.label) + " (" + fmtI(pk.value) + ") " + (side === "A" ? "→" : "←") + "</button>"
            );
          })
          .join(" ") +
        "</div>"
      : "";

    const starterDiffs = ((team.addedStarters && team.addedStarters.length) || (team.droppedStarters && team.droppedStarters.length))
      ? '<div class="ll-starter-diff">' +
        (team.addedStarters.length ? '<span class="edge-up"><strong>+Starter In:</strong> ' + esc(team.addedStarters.join(" · ")) + "</span> " : "") +
        (team.droppedStarters.length ? '<span class="edge-down"><strong>−Starter Out:</strong> ' + esc(team.droppedStarters.join(" · ")) + "</span>" : "") +
        "</div>"
      : '<p class="meta-sm" style="margin:4px 0 0;">No starter slot changes staged yet for this roster.</p>';

    const sumPpg = (team.optStarters || []).reduce(function (acc, s) { return acc + Number(s.ppg || 0); }, 0);
    const starterListHtml = (team.optStarters || [])
      .map(function (s) {
        return esc(s.slot || s.pos) + " " + esc(s.name) + " (" + Number(s.ppg || 0).toFixed(1) + ")";
      })
      .join(" · ");

    const tipBtn = function (key, lbl) {
      return '<button type="button" class="gl-tip-btn" data-glossary="' + key + '" aria-label="Explain ' + esc(lbl) + '">?</button>';
    };

    const mathDisclosure =
      '<details class="math-disclosure" style="margin:10px 0;">' +
      '<summary>Show the Math · Starters &amp; Roster Value <span class="math-summary-meta">' +
      sumPpg.toFixed(1) + " PPG · " + fmtI(team.afterIntrinsic) + " Eq</span></summary>" +
      '<div class="math-body">' +
      '<div class="math-step">' +
      '<div class="math-step-head"><span class="math-step-num">01</span><span class="math-step-title">Starter In / Out Diff</span><span class="math-step-out">' +
      (team.touched ? "Δ " + (team.deltaMu >= 0 ? "+" : "") + Number(team.deltaMu || 0).toFixed(1) + " PPG" : "Baseline") +
      "</span></div>" + starterDiffs + "</div>" +
      '<div class="math-step">' +
      '<div class="math-step-head"><span class="math-step-num">02</span><span class="math-step-title">Optimal Lineup Sum</span><span class="math-step-out">' +
      sumPpg.toFixed(2) + " ± " + Number(team.afterSd).toFixed(2) + " PPG</span></div>" +
      '<div class="math-formula-bar">Σ Active PPG = ' + sumPpg.toFixed(2) + " · √(Σ σ²) = ±" + Number(team.afterSd).toFixed(2) + "</div>" +
      '<p class="meta-sm" style="margin:6px 0 0;">' + starterListHtml + "</p></div>" +
      '<div class="math-step">' +
      '<div class="math-step-head"><span class="math-step-num">03</span><span class="math-step-title">Roster Equity Reconciliation</span><span class="math-step-out">' +
      fmtI(team.afterIntrinsic) + "</span></div>" +
      '<div class="math-formula-bar">Players (' + fmtI(team.playerIntrinsic) + ") + Picks (" + fmtI(team.picksValue) + ") = " + fmtI(team.afterIntrinsic) + "</div>" +
      "</div></div></details>";

    panel.innerHTML =
      '<div class="ll-panel-head">' +
      '<div><span class="ll-badge ' + side.toLowerCase() + '">' + side + "</span> " +
      '<select class="ll-team-select" data-ll-panel-select="' + side + '">' + teamOpts + "</select></div>" +
      '<span class="arch-tag">' + esc(team.record) + " · " + esc(team.archetype) + " · P" + team.pressure + " " + tipBtn("trade_pressure", "Trade Pressure") + "</span>" +
      "</div>" +
      '<div class="ll-kpi-grid">' +
      '<div class="kpi-mini"><span class="label">Title % ' + tipBtn("monte_carlo", "Title Odds") + '</span><span class="value">' + Number(team.afterTitle).toFixed(1) + "%" + fmtDelta(team.deltaTitle, 1, "") + "</span></div>" +
      '<div class="kpi-mini"><span class="label">Playoff % ' + tipBtn("playoff_reseed", "Playoff Odds") + '</span><span class="value">' + Number(team.afterPlayoff).toFixed(1) + "%" + fmtDelta(team.deltaPlayoff, 1, "") + "</span></div>" +
      '<div class="kpi-mini"><span class="label">Lineup Proj ' + tipBtn("optimal_lineup", "Optimal Lineup") + '</span><span class="value">' + Number(team.afterMu).toFixed(1) + fmtDelta(team.deltaMu, 1, "") + "</span></div>" +
      '<div class="kpi-mini"><span class="label">Roster Value ' + tipBtn("equity_scale", "Roster Value") + '</span><span class="value">' + fmtI(team.afterIntrinsic) + fmtDelta(team.deltaIntrinsic, 0, "") + "</span></div>" +
      "</div>" +
      mathDisclosure +
      '<div class="ll-add-bar">' +
      '<input type="search" class="side-search ll-roster-filter" data-ll-filter="' + side + '" value="' + esc(model[filterKey]) + '" placeholder="Filter roster…">' +
      '<div class="rz-picker ll-fa-picker" data-player-picker data-picker-mode="callback" data-ll-add-side="' + side + '">' +
      '<input type="search" class="rz-picker-input" autocomplete="off" placeholder="+ Add any NFL / Free Agent player…">' +
      "</div>" +
      "</div>" +
      '<div class="standings-wrap"><table class="standings compact ledger-clean">' +
      '<thead><tr><th>Role</th><th>Player</th><th class="num">PPG</th><th class="num">DCF</th><th class="num">Mkt</th><th class="num">Move</th></tr></thead>' +
      "<tbody>" + (assetRows || '<tr><td colspan="6">No matching players on this roster.</td></tr>') + "</tbody>" +
      "</table></div>" +
      picksHtml;

    if (window.initPlayerPickers) window.initPlayerPickers(panel);
  }

  function renderAll() {
    renderStrip();
    renderMovesAndVerdict();
    renderPanel("A");
    renderPanel("B");
  }

  document.addEventListener("DOMContentLoaded", function () {
    renderAll();

    const rootEl = document.getElementById("rz-league-lab-root");
    if (!rootEl) return;

    rootEl.addEventListener("click", function (ev) {
      const tgtBtn = ev.target.closest("[data-ll-target]");
      if (tgtBtn) {
        model.activeTarget = tgtBtn.getAttribute("data-ll-target");
        renderStrip();
        return;
      }

      const chipBtn = ev.target.closest("[data-ll-select-rid]");
      if (chipBtn) {
        const rid = Number(chipBtn.getAttribute("data-ll-select-rid"));
        if (model.activeTarget === "B") model.selB = rid;
        else model.selA = rid;
        renderAll();
        return;
      }

      if (ev.target.id === "ll-swap-sides") {
        const tmp = model.selA;
        model.selA = model.selB;
        model.selB = tmp;
        renderAll();
        return;
      }

      if (ev.target.id === "ll-undo-btn") {
        if (model.moves.length) {
          model.moves.pop();
          runSimulation();
        }
        return;
      }

      if (ev.target.id === "ll-reset-btn") {
        model.moves = [];
        runSimulation();
        return;
      }

      const remBtn = ev.target.closest("[data-ll-remove-move]");
      if (remBtn) {
        const idx = Number(remBtn.getAttribute("data-ll-remove-move"));
        model.moves.splice(idx, 1);
        runSimulation();
        return;
      }

      const sendBtn = ev.target.closest("[data-ll-send]");
      if (sendBtn) {
        const side = sendBtn.getAttribute("data-ll-send");
        const fromRid = side === "A" ? model.selA : model.selB;
        const toRid = side === "A" ? model.selB : model.selA;
        pushMove({
          kind: "player",
          sleeperId: sendBtn.getAttribute("data-sid") || "",
          gsisId: sendBtn.getAttribute("data-gid") || "",
          name: sendBtn.getAttribute("data-name") || "",
          fromRid: fromRid,
          toRid: toRid,
        });
        return;
      }

      const pickBtn = ev.target.closest("[data-ll-send-pick]");
      if (pickBtn) {
        const side = pickBtn.getAttribute("data-ll-send-pick");
        const fromRid = side === "A" ? model.selA : model.selB;
        const toRid = side === "A" ? model.selB : model.selA;
        pushMove({
          kind: "pick",
          label: pickBtn.getAttribute("data-label") || "",
          season: pickBtn.getAttribute("data-season") || "",
          round: Number(pickBtn.getAttribute("data-round") || 1),
          fromRid: fromRid,
          toRid: toRid,
        });
      }
    });

    rootEl.addEventListener("change", function (ev) {
      const panelSel = ev.target.closest("[data-ll-panel-select]");
      if (panelSel) {
        const side = panelSel.getAttribute("data-ll-panel-select");
        if (side === "A") model.selA = Number(panelSel.value);
        else model.selB = Number(panelSel.value);
        renderAll();
        return;
      }

      const destSel = ev.target.closest("[data-ll-dest]");
      if (destSel && destSel.value !== "") {
        const side = destSel.getAttribute("data-ll-dest");
        const fromRid = side === "A" ? model.selA : model.selB;
        const toRid = Number(destSel.value);
        pushMove({
          kind: "player",
          sleeperId: destSel.getAttribute("data-sid") || "",
          gsisId: destSel.getAttribute("data-gid") || "",
          name: destSel.getAttribute("data-name") || "",
          fromRid: fromRid,
          toRid: toRid,
        });
      }
    });

    rootEl.addEventListener("input", function (ev) {
      const f = ev.target.closest("[data-ll-filter]");
      if (f) {
        const side = f.getAttribute("data-ll-filter");
        const pos = f.selectionStart;
        if (side === "A") model.filterA = f.value;
        else model.filterB = f.value;
        renderPanel(side);
        const f2 = document.querySelector('[data-ll-filter="' + side + '"]');
        if (f2) {
          f2.focus();
          try { f2.setSelectionRange(pos, pos); } catch (_) {}
        }
      }
    });

    rootEl.addEventListener("razzle:pick", function (ev) {
      const picker = ev.target.closest("[data-ll-add-side]");
      if (!picker || !ev.detail) return;
      const side = picker.getAttribute("data-ll-add-side");
      const toRid = side === "A" ? model.selA : model.selB;
      const item = ev.detail;
      if (item.kind !== "player") return;
      // Locate current owner on simulated teams (in case already moved!)
      let curOwner = 0;
      model.teams.forEach(function (t) {
        if ((t.assets || []).some(function (a) { return a.gsisId === item.gsisId; })) {
          curOwner = Number(t.roster_id);
        }
      });
      if (curOwner === Number(toRid)) return;
      pushMove({
        kind: "player",
        sleeperId: item.sleeperId || "",
        gsisId: item.gsisId || "",
        name: item.name || "",
        fromRid: curOwner,
        toRid: toRid,
      });
    });
  });
})();

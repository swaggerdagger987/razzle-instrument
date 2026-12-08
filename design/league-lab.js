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

  function encodeShareToken() {
    const compactMoves = model.moves.map(function (m) {
      if (m.kind === "pick") {
        return ["p", m.label || "", m.fromRid, m.toRid, m.season || "2027", m.round || 1];
      }
      return ["g", m.gsisId || "", m.fromRid, m.toRid, m.name || "", m.sleeperId || ""];
    });
    const raw = JSON.stringify({ a: model.selA, b: model.selB, m: compactMoves });
    const bytes = new TextEncoder().encode(raw);
    let bin = "";
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function decodeShareToken(tok) {
    if (!tok) return null;
    try {
      let b64 = tok.replace(/-/g, "+").replace(/_/g, "/");
      while (b64.length % 4) b64 += "=";
      const bin = atob(b64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const parsed = JSON.parse(new TextDecoder().decode(bytes));
      if (!parsed || typeof parsed !== "object") return null;
      return parsed;
    } catch (_) {
      return null;
    }
  }

  function lookupAssetMeta(key) {
    for (let i = 0; i < init.teams.length; i++) {
      const assets = init.teams[i].assets || [];
      for (let j = 0; j < assets.length; j++) {
        if (assets[j].gsisId === key || assets[j].sleeperId === key) {
          return assets[j];
        }
      }
    }
    return null;
  }

  function hydrateInitialScenario() {
    const urlParams = new URLSearchParams(window.location.search);
    const shareTok = urlParams.get("s") || init.shareParam || "";
    const stageStr = urlParams.get("stage") || init.stageParam || "";

    if (shareTok) {
      const dec = decodeShareToken(shareTok);
      if (dec) {
        if (dec.a) model.selA = Number(dec.a);
        if (dec.b) model.selB = Number(dec.b);
        if (Array.isArray(dec.m) && dec.m.length) {
          model.moves = dec.m.map(function (row) {
            if (row[0] === "p") {
              return { kind: "pick", label: row[1], fromRid: Number(row[2]), toRid: Number(row[3]), season: String(row[4] || "2027"), round: Number(row[5] || 1) };
            }
            const meta = lookupAssetMeta(row[1]) || {};
            return { kind: "player", gsisId: row[1], fromRid: Number(row[2]), toRid: Number(row[3]), name: row[4] || meta.name || row[1], sleeperId: row[5] || meta.sleeperId || "" };
          });
          return true;
        }
      }
    }

    if (stageStr) {
      const parts = stageStr.split(",").map(function (x) { return x.trim(); }).filter(Boolean);
      const stagedMoves = [];
      parts.forEach(function (part) {
        const bits = part.split(":");
        if (bits[0] === "PICK" && bits.length >= 6) {
          // PICK:2027:1:Mid:fromRid:toRid
          stagedMoves.push({
            kind: "pick",
            label: bits[1] + " Rd " + bits[2] + " (" + bits[3] + ")",
            season: bits[1],
            round: Number(bits[2] || 1),
            fromRid: Number(bits[4]),
            toRid: Number(bits[5]),
          });
        } else if (bits.length >= 3) {
          const gid = bits[0];
          const fromRid = Number(bits[1]);
          const toRid = Number(bits[2]);
          const meta = lookupAssetMeta(gid) || {};
          stagedMoves.push({
            kind: "player",
            gsisId: gid,
            sleeperId: meta.sleeperId || "",
            name: meta.name || gid,
            fromRid: fromRid,
            toRid: toRid,
          });
        }
      });
      if (stagedMoves.length) {
        model.moves = stagedMoves;
        return true;
      }
    }
    return false;
  }

  function flashBtn(btn, msg) {
    if (!btn) return;
    const orig = btn.dataset.origLabel || btn.textContent;
    btn.dataset.origLabel = orig;
    btn.textContent = msg;
    btn.classList.add("is-copied");
    setTimeout(function () {
      btn.textContent = orig;
      btn.classList.remove("is-copied");
    }, 1800);
  }

  function copyText(text, btn, okLabel) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        flashBtn(btn, okLabel);
      }).catch(function () {
        flashBtn(btn, okLabel);
      });
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); } catch (_) {}
      ta.remove();
      flashBtn(btn, okLabel);
    }
  }

  function buildRedditMarkdown() {
    const shareUrl = new URL(window.location.href);
    shareUrl.searchParams.set("a", String(model.selA));
    shareUrl.searchParams.set("b", String(model.selB));
    shareUrl.searchParams.delete("stage");
    if (model.moves.length) shareUrl.searchParams.set("s", encodeShareToken());
    else shareUrl.searchParams.delete("s");

    const lines = [];
    lines.push("### " + (init.leagueName || "Razzle League Lab") + " (" + (init.formatBadge || "") + ")");
    if (model.moves.length) {
      lines.push("**Moves:** " + model.moves.map(function (m) {
        return (m.label || m.name || m.gsisId) + " (" + ownerName(m.fromRid) + " → " + ownerName(m.toRid) + ")";
      }).join(" | "));
    }
    lines.push("");
    lines.push("| Team | Title % (Δ) | Playoff % (Δ) | Lineup PPG (Δ) | Roster Value (Δ) |");
    lines.push("|:---|---:|---:|---:|---:|");
    const focusTeams = model.teams.filter(function (t) {
      return t.touched || Number(t.roster_id) === Number(model.selA) || Number(t.roster_id) === Number(model.selB);
    });
    focusTeams.forEach(function (t) {
      const dT = Number(t.deltaTitle || 0);
      const dP = Number(t.deltaPlayoff || 0);
      const dM = Number(t.deltaMu || 0);
      const dI = Number(t.deltaIntrinsic || 0);
      lines.push(
        "| **" + t.label + "** | " +
        Number(t.afterTitle).toFixed(1) + "% (" + (dT >= 0 ? "+" : "") + dT.toFixed(1) + "pp) | " +
        Number(t.afterPlayoff).toFixed(1) + "% (" + (dP >= 0 ? "+" : "") + dP.toFixed(1) + "pp) | " +
        Number(t.afterMu).toFixed(1) + " (" + (dM >= 0 ? "+" : "") + dM.toFixed(1) + ") | " +
        fmtI(t.afterIntrinsic) + " (" + (dI >= 0 ? "+" : "") + fmtI(dI) + ") |"
      );
    });
    if (model.verdict && model.verdict.length) {
      lines.push("");
      lines.push("> **" + model.verdict[0].staff + ":** " + model.verdict[0].body);
    }
    lines.push("");
    lines.push("*Simulated live on [razzle.lol](" + shareUrl.toString() + ")*");
    return lines.join("\n");
  }

  function exportScenarioPng(btn) {
    const scale = 2;
    const W = 820;
    const focusTeams = model.teams.filter(function (t) {
      return t.touched || Number(t.roster_id) === Number(model.selA) || Number(t.roster_id) === Number(model.selB);
    }).slice(0, 4);
    const H = 220 + focusTeams.length * 46 + (model.moves.length ? 42 : 0);
    const canvas = document.createElement("canvas");
    canvas.width = W * scale;
    canvas.height = H * scale;
    const ctx = canvas.getContext("2d");
    ctx.scale(scale, scale);

    // Anthropic Sand backdrop + Warm Card frame
    ctx.fillStyle = "#ede0cf";
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#f7efe5";
    ctx.strokeStyle = "#2d1f14";
    ctx.lineWidth = 2.5;
    ctx.fillRect(20, 20, W - 40, H - 40);
    ctx.strokeRect(20, 20, W - 40, H - 40);
    ctx.fillStyle = "#d97757";
    ctx.fillRect(21, 21, W - 42, 7);

    ctx.fillStyle = "#8a7565";
    ctx.font = "700 11px 'Space Mono', monospace";
    ctx.fillText((init.leagueName || "RAZZLE LEAGUE LAB").toUpperCase() + " · " + (init.formatBadge || ""), 42, 54);
    ctx.fillStyle = "#2d1f14";
    ctx.font = "700 22px 'Plus Jakarta Sans', sans-serif";
    ctx.fillText("League Lab Trade & Playoff Impact", 42, 82);

    let y = 110;
    if (model.moves.length) {
      ctx.fillStyle = "#5c4a3d";
      ctx.font = "600 13px 'Space Mono', monospace";
      const mvTxt = model.moves.map(function (m) {
        return (m.label || m.name || m.gsisId) + " (" + ownerName(m.fromRid) + " → " + ownerName(m.toRid) + ")";
      }).join("  ·  ");
      ctx.fillText(mvTxt.slice(0, 88), 42, y);
      y += 32;
    }

    ctx.fillStyle = "#8a7565";
    ctx.font = "700 11px 'Space Mono', monospace";
    ctx.fillText("TEAM", 42, y);
    ctx.fillText("TITLE %", 310, y);
    ctx.fillText("PLAYOFF %", 455, y);
    ctx.fillText("LINEUP PPG", 590, y);
    ctx.fillText("ROSTER EQ", 700, y);
    y += 10;
    ctx.strokeStyle = "rgba(45,31,20,0.16)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(42, y); ctx.lineTo(W - 42, y); ctx.stroke();
    y += 28;

    focusTeams.forEach(function (t) {
      ctx.fillStyle = "#2d1f14";
      ctx.font = "700 14px 'Plus Jakarta Sans', sans-serif";
      ctx.fillText(String(t.label).slice(0, 24), 42, y);
      ctx.font = "700 13px 'Space Mono', monospace";
      const dT = Number(t.deltaTitle || 0);
      const dP = Number(t.deltaPlayoff || 0);
      const dM = Number(t.deltaMu || 0);
      ctx.fillStyle = dT > 0.05 ? "#1f8a7f" : (dT < -0.05 ? "#c8323e" : "#2d1f14");
      ctx.fillText(Number(t.afterTitle).toFixed(1) + "% (" + (dT >= 0 ? "+" : "") + dT.toFixed(1) + ")", 310, y);
      ctx.fillStyle = "#2d1f14";
      ctx.fillText(Number(t.afterPlayoff).toFixed(1) + "% (" + (dP >= 0 ? "+" : "") + dP.toFixed(1) + ")", 455, y);
      ctx.fillText(Number(t.afterMu).toFixed(1) + " (" + (dM >= 0 ? "+" : "") + dM.toFixed(1) + ")", 590, y);
      ctx.fillText(fmtI(t.afterIntrinsic), 700, y);
      y += 44;
    });

    ctx.fillStyle = "#8a7565";
    ctx.font = "italic 600 16px 'Caveat', cursive";
    ctx.textAlign = "right";
    ctx.fillText("razzle.lol — let's razzle dazzle em baby", W - 40, H - 34);

    const a = document.createElement("a");
    a.download = "razzle-league-lab-scenario.png";
    a.href = canvas.toDataURL("image/png");
    document.body.appendChild(a);
    a.click();
    a.remove();
    flashBtn(btn, "PNG Saved ✓");
  }

  document.addEventListener("DOMContentLoaded", function () {
    const hadStaged = hydrateInitialScenario();
    if (hadStaged) {
      runSimulation();
    } else {
      renderAll();
    }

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

      if (ev.target.id === "ll-copy-link") {
        const shareUrl = new URL(window.location.href);
        shareUrl.searchParams.set("a", String(model.selA));
        shareUrl.searchParams.set("b", String(model.selB));
        shareUrl.searchParams.delete("stage");
        if (model.moves.length) shareUrl.searchParams.set("s", encodeShareToken());
        else shareUrl.searchParams.delete("s");
        try { window.history.replaceState({}, "", shareUrl.toString()); } catch (_) {}
        copyText(shareUrl.toString(), ev.target, "Link Copied ✓");
        return;
      }

      if (ev.target.id === "ll-copy-md") {
        copyText(buildRedditMarkdown(), ev.target, "Reddit Table Copied ✓");
        return;
      }

      if (ev.target.id === "ll-save-png") {
        exportScenarioPng(ev.target);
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

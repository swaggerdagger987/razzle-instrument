/* Razzle client helpers: Espresso Flip theme, Global Model Drawer, Cockpit tabs, Copy Thesis URL, Trade search, and PNG export. */
(function () {
  const KEY = "razzle_theme";
  const root = document.documentElement;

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

  document.addEventListener("DOMContentLoaded", function () {
    syncThemeBtn();
    const thread = document.querySelector(".war-thread");
    if (thread) thread.scrollTop = thread.scrollHeight;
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
  });

  document.addEventListener("input", function (ev) {
    const filterInput = ev.target.closest("[data-asset-filter]");
    if (filterInput) {
      const side = filterInput.getAttribute("data-asset-filter");
      const q = filterInput.value.trim().toLowerCase();
      document.querySelectorAll('[data-trade-side="' + side + '"] select').forEach(function (sel) {
        Array.from(sel.options).forEach(function (opt) {
          if (!opt.value || opt.selected) {
            opt.hidden = false;
            return;
          }
          opt.hidden = q.length > 0 && !opt.textContent.toLowerCase().includes(q);
        });
      });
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

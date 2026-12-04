/* Razzle client helpers: Espresso Flip theme toggle & 2x Retina SVG -> PNG export. */
(function () {
  const KEY = "razzle_theme";
  const root = document.documentElement;
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "dark") root.setAttribute("data-theme", "dark");
  } catch (_) {}

  document.addEventListener("click", function (ev) {
    const toggle = ev.target.closest("[data-theme-toggle]");
    if (toggle) {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      if (next === "dark") root.setAttribute("data-theme", "dark");
      else root.removeAttribute("data-theme");
      try { localStorage.setItem(KEY, next); } catch (_) {}
      toggle.textContent = next === "dark" ? "Sand" : "Espresso";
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

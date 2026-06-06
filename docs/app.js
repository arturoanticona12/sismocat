"use strict";

const FONT = { family: "-apple-system, Segoe UI, Roboto, sans-serif", size: 12, color: "#16202b" };
const CLASS_COLORS = { "<=3": "#c0392b", "3-7": "#2563c0", ">=7": "#1f9d55" };
const CLASS_LABEL = { "<=3": "N° cat ≤ 3", "3-7": "3 < N° < 7", ">=7": "N° cat ≥ 7" };

const baseLayout = (extra) => Object.assign({
  font: FONT,
  margin: { l: 56, r: 16, t: 10, b: 46 },
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  hoverlabel: { font: { size: 12 } },
}, extra || {});

const CONFIG = { responsive: true, displayModeBar: false };

function fmt(n) { return n.toLocaleString("es-PE"); }

function renderCards(m) {
  const cards = [
    { num: fmt(m.n_total), lbl: "Eventos de entrada" },
    { num: fmt(m.n_kept), lbl: "Conservados", cls: "accent" },
    { num: fmt(m.n_removed), lbl: "Duplicados eliminados", cls: "warn" },
    { num: m.pct_removed + "%", lbl: "% eliminado", cls: "warn" },
    { num: fmt(m.n_groups), lbl: "Grupos" },
    { num: fmt(m.n_catalogs), lbl: "Catálogos" },
  ];
  document.getElementById("cards").innerHTML = cards.map(c =>
    `<div class="card ${c.cls || ""}"><div class="num">${c.num}</div><div class="lbl">${c.lbl}</div></div>`
  ).join("");
}

function renderMap(map) {
  const kept = { lon: [], lat: [], mag: [] };
  const rem = { lon: [], lat: [], mag: [] };
  for (let i = 0; i < map.lon.length; i++) {
    const dst = map.removed[i] ? rem : kept;
    dst.lon.push(map.lon[i]); dst.lat.push(map.lat[i]); dst.mag.push(map.mag[i]);
  }
  const trace = (d, name, color, size) => ({
    type: "scattergl", mode: "markers", name,
    x: d.lon, y: d.lat,
    marker: { size, color, opacity: 0.55, line: { width: 0 } },
    hovertemplate: "lon %{x}°, lat %{y}°<extra>" + name + "</extra>",
  });
  Plotly.newPlot("map", [
    trace(kept, "Conservados", "#0f6e8c", 3),
    trace(rem, "Eliminados", "#c0392b", 6),
  ], baseLayout({
    legend: { orientation: "h", y: 1.04, x: 0 },
    xaxis: { title: "Longitud", zeroline: false, gridcolor: "#eef2f5" },
    yaxis: { title: "Latitud", zeroline: false, gridcolor: "#eef2f5", scaleanchor: "x", scaleratio: 1 },
  }), CONFIG);
}

function renderFig2a(fig) {
  const byClass = { "<=3": { x: [], y: [] }, "3-7": { x: [], y: [] }, ">=7": { x: [], y: [] } };
  for (let i = 0; i < fig.temporal_s.length; i++) {
    const c = fig.ncat_class[i];
    byClass[c].x.push(fig.temporal_s[i]);
    byClass[c].y.push(fig.spatial_km[i]);
  }
  const traces = Object.keys(byClass).map(c => ({
    type: "scattergl", mode: "markers", name: CLASS_LABEL[c],
    x: byClass[c].x, y: byClass[c].y,
    marker: { size: 7, color: CLASS_COLORS[c], opacity: 0.7, line: { width: 0.5, color: "#fff" } },
    hovertemplate: "Δt %{x:.1f} s<br>Δd %{y:.1f} km<extra></extra>",
  }));
  Plotly.newPlot("fig2a", traces, baseLayout({
    legend: { orientation: "h", y: 1.06, x: 0 },
    xaxis: { title: "Variación temporal promedio (s)", gridcolor: "#eef2f5", zeroline: false },
    yaxis: { title: "Variación espacial promedio (km)", gridcolor: "#eef2f5", zeroline: false },
  }), CONFIG);
}

function renderFig2b(fig) {
  Plotly.newPlot("fig2b", [{
    type: "histogram2d", x: fig.temporal_s, y: fig.spatial_km,
    colorscale: "YlOrRd", reversescale: false,
    nbinsx: 30, nbinsy: 30,
    colorbar: { title: { text: "n.° subgrupos", side: "right" }, thickness: 12 },
    hovertemplate: "Δt %{x:.0f} s<br>Δd %{y:.0f} km<br>%{z} subgrupos<extra></extra>",
  }], baseLayout({
    xaxis: { title: "Variación temporal promedio (s)", gridcolor: "#eef2f5", zeroline: false },
    yaxis: { title: "Variación espacial promedio (km)", gridcolor: "#eef2f5", zeroline: false },
  }), CONFIG);
}

function renderByCat(rbc) {
  const entries = Object.entries(rbc).sort((a, b) => b[1] - a[1]);
  Plotly.newPlot("bycat", [{
    type: "bar", orientation: "h",
    y: entries.map(e => e[0]).reverse(),
    x: entries.map(e => e[1]).reverse(),
    marker: { color: "#0f6e8c" },
    hovertemplate: "%{y}: %{x} eliminados<extra></extra>",
  }], baseLayout({
    margin: { l: 110, r: 16, t: 10, b: 40 },
    xaxis: { title: "Duplicados eliminados", gridcolor: "#eef2f5", zeroline: false },
    yaxis: { automargin: true },
  }), CONFIG);
}

function renderSens(sens) {
  Plotly.newPlot("sens", [{
    type: "scatter", mode: "lines+markers",
    x: sens.map(s => s.t), y: sens.map(s => s.removed),
    line: { color: "#c0392b", width: 2 }, marker: { size: 8 },
    hovertemplate: "Δt < %{x} s → %{y} duplicados<extra></extra>",
  }], baseLayout({
    shapes: [{ type: "line", x0: 90, x1: 90, y0: 0, y1: 1, yref: "paper",
      line: { color: "#0f6e8c", width: 1, dash: "dot" } }],
    annotations: [{ x: 90, y: 1, yref: "paper", text: "def. 90 s", showarrow: false,
      font: { color: "#0f6e8c", size: 11 }, yshift: 8 }],
    xaxis: { title: "Ventana temporal Δt (s)", gridcolor: "#eef2f5", zeroline: false },
    yaxis: { title: "Duplicados detectados", gridcolor: "#eef2f5", zeroline: false },
  }), CONFIG);
}

fetch("data/results.json")
  .then(r => r.json())
  .then(d => {
    renderCards(d.meta);
    renderMap(d.map);
    renderFig2a(d.fig2);
    renderFig2b(d.fig2);
    renderByCat(d.removed_by_cat);
    renderSens(d.sensitivity);
  })
  .catch(err => {
    document.getElementById("cards").innerHTML =
      '<div class="card warn"><div class="num">!</div><div class="lbl">No se pudo cargar data/results.json</div></div>';
    console.error(err);
  });

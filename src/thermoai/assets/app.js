"use strict";

const byId = (id) => document.getElementById(id);
const fmt = (v, digits = 1) => Number(v).toFixed(digits);
const time = (m) =>
  String(Math.floor(m / 60)).padStart(2, "0") +
  ":" +
  String(m % 60).padStart(2, "0");
const names = {
  rule: "Rule-based",
  physics: "Physics only",
  hybrid: "Physics-guided residual",
  ridge: "Ridge regression",
  neural: "Neural network",
  persistence: "Persistence",
  extended_ridge: "Feature-matched ridge",
};
const controllers = {
  rule: "Rule-based",
  physics: "Physics predictive",
  hybrid: "Hybrid predictive",
};
const roomLimitC = 27;
const eventLabels = {
  degradation: "Cooling degradation",
  failure: "Cooling failure",
  heat_surge: "Heat surge",
  sensor_bias: "Sensor bias",
  heatwave: "Heatwave",
};
let episode,
  timer,
  revision = 0,
  forecastVersion = 0;

async function request(path, payload) {
  const options = payload
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    : {};
  const response = await fetch("/api/" + path, options);
  if (!response.ok)
    throw new Error(
      "Request failed (" + response.status + "). Check the inputs and retry.",
    );
  return response.json();
}
function rows(id, values) {
  const body = byId(id);
  body.replaceChildren(
    ...values.map((row) => {
      const tr = document.createElement("tr");
      row.forEach((value) => {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      });
      return tr;
    }),
  );
}
function spark(values) {
  const low = Math.min(...values),
    span = Math.max(...values) - low || 1;
  const line = values
    .map((v, i) =>
      [
        (i * 68) / Math.max(1, values.length - 1),
        24 - ((v - low) * 18) / span,
      ].join(","),
    )
    .join(" ");
  return (
    '<svg aria-hidden="true" viewBox="0 0 70 28"><polyline points="' +
    line +
    '" fill="none" stroke="#549f8f" stroke-width="1.8"/></svg>'
  );
}
function metrics(index) {
  const points = episode.points.slice(0, index + 1),
    last = points[index];
  let electric = 0,
    it = 0;
  const history = points.map((p) => {
    electric += p.electric_kw / 12;
    it += p.it_kw / 12;
    return { ...p, cooling_kwh: electric, pue_proxy: 1 + electric / it };
  });
  const cards = [
    ["Room sensor", fmt(last.room_c, 2), "°C", `Room limit ${roomLimitC} °C`, "room_c"],
    [
      "Heat removed now",
      fmt(last.cooling_kw),
      "kWₜₕ",
      "Thermal power",
      "cooling_kw",
    ],
    [
      "Cooling energy so far",
      fmt(electric),
      "kWh",
      "Since episode start",
      "cooling_kwh",
    ],
    [
      "PUE proxy",
      fmt(1 + electric / it, 3),
      "",
      "Cumulative energy ratio",
      "pue_proxy",
    ],
  ];
  byId("kpis").innerHTML = cards
    .map(
      ([label, value, unit, detail, key]) =>
        '<div class="metric"><div class="metric-title">' +
        label +
        "</div><strong>" +
        value +
        " <small>" +
        unit +
        '</small></strong><div class="metric-detail">' +
        detail +
        "</div>" +
        spark(history.slice(-20).map((p) => p[key])) +
        "</div>",
    )
    .join("");
  const meters = [
    ["IT power", last.it_kw, "kW", 200, "#35797b"],
    ["Cooling power now", last.electric_kw, "kW", 80, "#699d80"],
    ["Server sensor", last.server_c, "°C", 50, "#a48252"],
    ["Outdoor air", last.ambient_c, "°C", 50, "#7e94b4"],
  ];
  byId("plant").innerHTML = meters
    .map(
      ([l, v, u, m, c]) =>
        '<div><div class="bar-title"><span>' +
        l +
        "</span><b>" +
        fmt(v) +
        " " +
        u +
        '</b></div><div class="track"><div style="width:' +
        Math.min(100, Math.max(1, (100 * v) / m)) +
        "%;background:" +
        c +
        '"></div></div></div>',
    )
    .join("");
  byId("sensorQuality").textContent =
    (last.missing.some(Boolean)
      ? "Missing channel · last value held"
      : "Sensor sample complete") +
    (last.fallback ? " · fallback command" : "");
  const alerts = episode.alerts.filter((a) => a.minute <= last.minute);
  byId("alerts").replaceChildren(
    ...(alerts.length
      ? alerts
          .slice(-8)
          .reverse()
          .map((a) => time(a.minute) + "  ·  " + a.reason)
      : ["No learned-detector alarms through " + time(last.minute) + "."]
    ).map((s) => {
      const p = document.createElement("p");
      p.textContent = s;
      return p;
    }),
  );
  byId("clock").textContent = byId("cursorTime").textContent = time(
    last.minute,
  );
}

function thermal(index, prediction, status = "") {
  const history = episode.points
    .slice(Math.max(0, index - 47), index + 1)
    .map((p) => [p.minute, p.room_c]);
  const last = history.at(-1),
    future = prediction?.path ?? [];
  const lower = future.map((p) => [last[0] + p.ahead_min, p.lower_c[0]]),
    upper = future.map((p) => [last[0] + p.ahead_min, p.upper_c[0]]);
  const line = [
    last,
    ...future.map((p) => [last[0] + p.ahead_min, p.mean_c[0]]),
  ];
  const values = [...history, ...lower, ...upper].map((p) => p[1]);
  values.push(roomLimitC);
  const lo = Math.floor(Math.min(...values) * 2 - 0.5) / 2,
    hi = Math.ceil(Math.max(...values) * 2 + 0.5) / 2;
  const start = history[0][0],
    end = Math.max(start + 5, line.at(-1)[0]),
    x = (t) => 48 + ((t - start) / (end - start)) * 695,
    y = (v) => 183 - ((v - lo) / (hi - lo)) * 156;
  const coords = (pts) =>
    pts.map(([t, v]) => fmt(x(t), 1) + "," + fmt(y(v), 1)).join(" ");
  let svg = '<text x="12" y="13">°C</text>';
  for (let i = 0; i < 5; i++) {
    const v = lo + ((hi - lo) * i) / 4;
    svg +=
      '<path d="M48 ' +
      y(v) +
      ' H743" stroke="#dce6e2"/><text x="4" y="' +
      (y(v) + 4) +
      '">' +
      fmt(v, 1) +
      "</text>";
  }
  for (let i = 0; i < 6; i++) {
    const t = Math.round((start + ((end - start) * i) / 5) / 5) * 5;
    svg +=
      '<text x="' +
      x(t) +
      '" y="208" text-anchor="middle">' +
      time(t) +
      "</text>";
  }
  if (future.length) {
    svg += '<polygon points="' + coords([last, ...upper, ...[...lower].reverse()]) +
      '" fill="#d9def3"/><polyline points="' + coords(line) +
      '" fill="none" stroke="#405995" stroke-width="2.5" stroke-dasharray="6 4"/>';
  }
  const limitY = y(roomLimitC);
  svg += `<path d="M48 ${limitY} H743" class="limit-line"/>
    <text x="54" y="${limitY - 5}" class="limit-label">${roomLimitC} °C room limit</text>`;
  svg += '<polyline points="' + coords(history) +
    '" fill="none" stroke="#007e72" stroke-width="2.8"/><path d="M' + x(last[0]) +
    ' 24 V183" stroke="#909eaa" stroke-dasharray="3 4"/><circle cx="' +
    x(last[0]) +
    '" cy="' +
    y(last[1]) +
    '" r="4" fill="#087e71"/>';
  byId("thermal").innerHTML =
    '<g font-family="Segoe UI, sans-serif" font-size="12" fill="#526663">' +
    svg +
    "</g>";
  byId("forecastLegend").hidden = byId("intervalLegend").hidden = !future.length;
  const note = byId("forecastNote");
  if (!future.length) {
    note.textContent = status;
    return;
  }
  const horizon = future.at(-1);
  note.textContent =
    "Fixed command · nominal room-holding load at +" + horizon.ahead_min +
    " min: " + fmt(horizon.room_hold_demand_kw_th) + " kW thermal." +
    (prediction.outside_training_range ? " Outside training range." : "");
}
async function render() {
  if (!episode) return;
  const token = ++forecastVersion,
    index = Number(byId("cursor").value),
    current = episode.points[index];
  metrics(index);
  const warning = byId("forecastWarning");
  const event = current.event_active ? eventLabels[episode.scenario.scenario] : "";
  const signal = event ? `${event} active.` : current.alert ? "Sensor alarm active." : "";
  warning.hidden = !signal || index === episode.points.length - 1;
  warning.textContent = warning.hidden ? "" : signal + " The forecast range assumes healthy equipment.";
  const plan = episode.points.slice(index + 1, index + 7).map((p) => ({
    it_kw: p.it_kw,
    ambient_c: p.ambient_c,
    command_kw: current.command_kw,
  }));
  if (plan.length === 0) {
    thermal(index, null, "End of episode. All measurements are included in the totals.");
    return;
  }
  try {
    const f = await request("forecast", {
      room_c: current.room_c,
      server_c: current.server_c,
      model: byId("model").value,
      plan,
    });
    if (token === forecastVersion) thermal(index, f);
  } catch (e) {
    if (token === forecastVersion) thermal(index, null, e.message);
  }
}
function pause() {
  clearInterval(timer);
  timer = null;
  byId("play").textContent = "▶ Replay";
}
async function run(event) {
  event?.preventDefault();
  pause();
  const token = ++revision;
  byId("run").disabled = true;
  byId("status").textContent = "Computing paired trajectories…";
  const config = {
    seed: +byId("seed").value,
    load: +byId("load").value,
    ambient_offset: +byId("offset").value,
    scenario: byId("scenario").value,
    strategy: byId("strategy").value,
  };
  try {
    const [e, c, b] = await Promise.all([
      request("simulation", config),
      request("optimisation", config),
      request("evaluation"),
    ]);
    if (token !== revision) return;
    episode = e;
    byId("cursor").max = e.points.length - 1;
    byId("cursor").value = Math.min(71, e.points.length - 1);
    rows(
      "controls",
      Object.entries(c).map(([k, v]) => [
        controllers[k],
        v.violation_minutes + " min",
        fmt(v.cooling_kwh) + " kWh",
        fmt(v.delivered_kwh_th) + " kWhₜₕ",
        fmt(v.pue_proxy, 3),
        v.fallback_steps,
      ]),
    );
    rows(
      "models",
      Object.entries(b.forecast).map(([k, v]) => [
        names[k],
        fmt(v.test["30"].mae_c[0], 3) + " °C",
        fmt(v.test["30"].rmse_c[1], 3) + " °C",
        fmt(v.hot_high_load["30"].mae_c[0], 3) + " °C",
        v.test["30"].coverage
          ? fmt(v.test["30"].coverage[0] * 100, 1) + "%"
          : "—",
      ]),
    );
    byId("status").textContent =
      "Synthetic run · " +
      e.date +
      " · Seed " +
      config.seed +
      " · 5-minute sampling";
    await render();
  } catch (e) {
    byId("status").textContent = e.message;
  } finally {
    if (token === revision) byId("run").disabled = false;
  }
}
byId("settings").addEventListener("submit", run);
byId("cursor").oninput = () => {
  pause();
  render();
};
byId("model").onchange = render;
byId("play").onclick = () => {
  if (!episode) return;
  if (timer) {
    pause();
    return;
  }
  const slider = byId("cursor");
  if (+slider.value >= +slider.max) {
    slider.value = 0;
    render();
  }
  byId("play").textContent = "Ⅱ Pause";
  timer = setInterval(() => {
    if (+slider.value >= +slider.max) {
      pause();
      return;
    }
    slider.value = +slider.value + 1;
    render();
  }, 700);
};
function markNav() {
  document
    .querySelectorAll("nav a")
    .forEach((a) =>
      a.classList.toggle("active", a.hash === (location.hash || "#overview")),
    );
}
window.addEventListener("hashchange", markNav);
markNav();
run();

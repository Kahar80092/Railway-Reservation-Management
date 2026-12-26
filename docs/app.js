"use strict";

const $ = id => document.getElementById(id);
const { stations, capacity, trips, metrics, splits, byLeg } = railway;
const seats = Object.values(capacity).reduce((x, y) => x + y, 0);
const last = stations.length - 2;
const classes = { SL: "Sleeper", "3A": "AC 3 Tier", "2A": "AC 2 Tier" };
const format = new Intl.DateTimeFormat("en-GB", {
  weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC"
});
let index = 0;
let timer = null;

function card(title, value, caption) {
  return `<div class="metric"><small>${title}</small><b>${value}</b><small>${caption}</small></div>`;
}

function drawProfile(legs) {
  const width = window.innerWidth < 690 ? 396 : 650;
  const x = i => 40 + i * ((width - 62) / last);
  const y = n => 177 - n * 152 / seats;
  const points = key => legs.map((leg, i) => `${x(i)},${y(leg[key])}`).join(" ");
  const actual = points("onboard");
  let svg = `<svg viewBox="0 0 ${width} 215" font-size="${width < 500 ? 12 : 14}" fill="#52687a" text-anchor="middle">
    <defs><linearGradient id="fade" x2="0" y2="1">
    <stop stop-color="#0aa593" stop-opacity=".19"/><stop offset="1" stop-color="#0aa593" stop-opacity="0"/></linearGradient></defs>`;
  for (const n of [0, 66, 132, 198, 264]) {
    svg += `<path d="M34 ${y(n)}H${width - 6}" stroke="#e0e9ec"/>
    <text x="14" y="${y(n) + 4}">${n}</text>`;
  }
  svg += `<polygon fill="url(#fade)" points="${x(0)},177 ${actual} ${x(last)},177"/>
    <path d="M${x(index)} 15V177" stroke="#7d9f9c" stroke-dasharray="3 4"/>
    <polyline points="${actual}" stroke="#007668" stroke-width="3" fill="none"/>
    <polyline points="${points("forecast")}" stroke="#cd641f" stroke-width="2.5" stroke-dasharray="6 4" fill="none"/>`;
  legs.forEach((d, i) => {
    const active = i === index;
    svg += `<g data-leg="${i}">
      <title>${stations[i].station} to ${stations[i+1].station} · Final ${d.onboard} · Forecast ${d.forecast}</title>
      <circle cx="${x(i)}" cy="${y(d.onboard)}" r="${active ? 6 : 4}" fill="#007668" stroke="white" stroke-width="2"/>
      <text x="${x(i)}" y="201" ${active ? 'fill="#007668" font-weight="bold"' : ""}>${stations[i].code}</text>
      <rect x="${x(i)-20}" width="40" height="213" fill="transparent"/>
    </g>`;
  });
  $("profile").innerHTML = svg + "</svg>";
}

function render() {
  const trip = trips[$("date").value];
  const d = trip.legs[index];
  const from = stations[index].station, to = stations[index + 1].station;
  $("leg").textContent = `Leg ${index + 1} of ${last + 1}`;
  $("segment").textContent = from + " → " + to;
  const fraction = index / last;
  $("train").style.left = `${2 + 96 * fraction}%`;
  $("train").style.transform = `translateX(${-100 * fraction}%)`;
  $("progress").style.width = (index + 1) * 100 / (last + 1) + "%";
  [...$("stations").children].forEach((btn, i) => {
    btn.className = i === index ? "current" : i === index + 1 ? "target" : i < index ? "passed" : "";
    btn.setAttribute("aria-pressed", i === index ? "true" : "false");
  });
  $("previous").disabled = index === 0;
  $("next").disabled = index === last;
  $("play").textContent = timer ? "Pause" : index === last ? "Replay" : "Play journey";
  $("play").classList.toggle("playing", !!timer);
  $("numbers").innerHTML =
    card("On board", d.onboard, `${(100*d.onboard/seats).toFixed(1)}% of ${seats} seats`) +
    card("7-day forecast", d.forecast, `${Math.abs(d.forecast-d.onboard)} off final count`) +
    card("Boarding", "+" + d.boarding, "At " + from) +
    card("Alighting", d.alighting ? "−" + d.alighting : "0", "At " + from);
  $("availability").textContent = index === last
    ? `${d.onboard} passengers alight at Amritsar`
    : `${seats - d.onboard} seats available on this leg`;
  $("classes").innerHTML = Object.entries(classes).map(([key, label]) =>
    `<div class="load"><b>${label}</b><span>${d[key]} / ${capacity[key]}</span></div>
     <meter aria-label="${label} occupied seats" value="${d[key]}" max="${capacity[key]}"></meter>`
  ).join("");
  $("totals").innerHTML = ["Requests", "Confirmed", "Waitlisted", "Cancelled"].map(k =>
    `<div class="hint">${k}<b>${trip[k.toLowerCase()]}</b></div>`).join("");
  drawProfile(trip.legs);
}

function stop() {
  clearInterval(timer);
  timer = null;
}

function choose(i) {
  stop();
  index = Math.min(last, Math.max(0, i));
  render();
}

function showModel() {
  $("splits").innerHTML = ["train", "gap", "test"].map((k, i) => {
    const s = splits[k];
    return card(["Training", "Excluded gap", "Testing"][i], s.departures + " departures",
      s.first + " – " + s.last);
  }).join("");
  const reduction = 100 * (1 - metrics.forecast.MAE / metrics.average_pickup.MAE);
  $("finding").textContent = `Across ${splits.test.rows.toLocaleString("en-IN")} test legs, the random forest missed by ${metrics.forecast.MAE.toFixed(2)} passengers on average. That is ${reduction.toFixed(1)}% lower error than adding the historical average change in bookings to the seven-day count. These results describe simulated demand only.`;
  $("scores").innerHTML = Object.entries({
    leg_mean: "Historical leg mean", average_pickup: "7-day count + average change", forecast: "Random forest"
  }).map(([key, label]) => {
    const m = metrics[key];
    return `<tr><td>${label}</td><td>${m.MAE.toFixed(2)}</td><td>${m.RMSE.toFixed(2)}</td><td>${m.R2.toFixed(3)}</td></tr>`;
  }).join("");
  const peak = byLeg.reduce((a, b) => a.mean_onboard > b.mean_onboard ? a : b);
  $("peak").textContent = `${stations[peak.leg].station} to ${stations[peak.leg+1].station} was the busiest leg, averaging ${peak.mean_onboard.toFixed(1)} passengers out of ${seats} seats. It reached full capacity on ${(100*peak.full_rate).toFixed(1)}% of departures.`;
  $("detail").innerHTML = byLeg.map(d =>
    `<tr><td>${d.origin} → ${d.destination}</td><td>${d.mean_onboard.toFixed(1)}</td><td>${d.mean_forecast.toFixed(1)}</td><td>${d.mae.toFixed(2)}</td><td>${(100*d.full_rate).toFixed(1)}%</td></tr>`
  ).join("");
}

function navigate() {
  const analysis = location.hash === "#analysis";
  stop();
  $("analysis").hidden = !analysis;
  $("journey").hidden = analysis;
  for (const link of document.querySelectorAll("nav a")) {
    if (link.hash === (analysis ? "#analysis" : "#journey")) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  render();
  window.scrollTo(0, 0);
}

trips.forEach((t, i) => $("date").add(new Option(format.format(new Date(t.date)), i)));
$("date").value = trips.length - 1;
$("date").onchange = () => choose(index);
stations.forEach(({ code, station }, i) => {
  const btn = document.createElement("button");
  btn.textContent = code;
  btn.title = station;
  btn.setAttribute("aria-label", station + (i > last ? " · Final leg" : " · Departing leg"));
  btn.onclick = () => choose(i);
  $("stations").appendChild(btn);
});
$("profile").onclick = event => {
  const target = event.target.closest("g[data-leg]");
  if (target) choose(Number(target.dataset.leg));
};
$("next").onclick = () => choose(index + 1);
$("previous").onclick = () => choose(index - 1);
$("play").onclick = () => {
  if (timer) return choose(index);
  if (index === last) index = 0;
  timer = setInterval(() => {
    index++;
    if (index === last) stop();
    render();
  }, 2300);
  render();
};
window.addEventListener("hashchange", navigate);
window.addEventListener("resize", () => drawProfile(trips[$("date").value].legs));
showModel();
navigate();

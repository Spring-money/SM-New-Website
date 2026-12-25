/* Manthan pricing page: billing switch, comparison search, cost calculator, chart tooltips. No libraries, no tracking.
   The first part has no DOM access, so _pricing_test.js can run it in Node. Prices come from _pricing.json. */
(function () {
  "use strict";
  var num = function (n) { return Math.round(n).toLocaleString("en-IN"); };
  var inr = function (n) { return "₹" + num(n); };
  var trim = function (n) { return n.toFixed(2).replace(/\.?0+$/, ""); };
  var short = function (n) { return n >= 1e7 ? "₹" + trim(n / 1e7) + " Cr" : n >= 1e5 ? "₹" + trim(n / 1e5) + " lakh" : inr(n); };
  var cr = function (v) { return "₹" + (v >= 100 ? Math.round(v) : Math.round(v * 10) / 10).toLocaleString("en-IN") + " Cr"; };

  /* Market benchmark: flat, then a marginal rate on each AUM slab. Not published above the last slab. */
  function marketYear(aum, C) {
    if (!C.SHOW_COMPETITOR || aum > C.MARKET_SLABS[C.MARKET_SLABS.length - 1][1]) return null;
    return C.MARKET_SLABS.reduce(function (sum, s) { return aum > s[0] ? sum + (Math.min(aum, s[1]) - s[0]) * s[2] : sum; }, C.MARKET_FLAT);
  }

  var band = function (v, maxes) { var i = 0; while (i < maxes.length && v > maxes[i]) i++; return i; };

  /* Five years: the plan each year is the highest one that any single input needs. */
  function project(p, C) {
    var rows = [], plusYears = 0;
    for (var y = 1; y <= 5; y++) {
      var aum = p.aum * Math.pow(1 + p.aumG, y - 1), clients = Math.round(p.clients * Math.pow(1 + p.cliG, y - 1));
      var needs = [
        [band(aum, C.AUM_MAX), "AUM of " + cr(aum)],
        [band(clients, C.CLIENT_MAX), num(clients) + " clients"],
        [band(p.seats, C.SEAT_MAX), p.seats + " AI seats"],
        [band(p.recs, C.REC_MAX), p.recs + " AI meeting transcripts a month"],
        [p.assets, p.assets === 2 ? "all asset classes" : "the equity module"],
        [p.network ? 2 : 0, "sub-brokers or several cities"],
        [p.app ? 1 : 0, "an app in your own brand"]
      ];
      var tier = Math.max.apply(null, needs.map(function (n) { return n[0]; }));
      var drivers = needs.filter(function (n) { return tier > 0 && n[0] === tier; }).map(function (n) { return n[1]; });
      var offer = p.yearly && y <= C.OFFER_YEARS ? 1 - C.YEARLY_DISCOUNT : 1, cost;
      if (tier === 0) cost = Math.max(C.BASE_MIN, aum * C.BASE_PER_CR);
      else if (tier === 1) cost = C.GROWTH_YEAR * offer + (p.app ? C.BRANDED_APP_GROWTH : 0);
      else if (tier === 2) cost = C.PLUS_YEAR * Math.pow(1 + C.PLUS_ESCALATION, plusYears++) * offer + Math.max(0, p.seats - C.PLUS_SEATS) * C.EXTRA_SEAT_YEAR;
      else cost = C.ENT_YEAR;
      rows.push({ y: y, aum: aum, clients: clients, tier: tier, drivers: drivers, cost: cost, market: marketYear(aum, C) });
    }
    return rows;
  }

  if (typeof document === "undefined") { module.exports = { project: project, marketYear: marketYear }; return; }

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var data = JSON.parse($("#px-config").textContent), C = data.config, TIERS = data.tiers;

  /* ---------- Billing switch on the plan cards ---------- */
  $$("[data-billing]").forEach(function (b, _, all) {
    b.addEventListener("click", function () {
      all.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      $$("[data-bill]").forEach(function (el) { el.hidden = el.dataset.bill !== b.dataset.billing; });
    });
  });

  /* ---------- Chart tooltips ---------- */
  $$("[data-chart]").forEach(function (box) {
    var svg = $("svg", box), tip = $(".px-tip", box);
    var hide = function () { tip.hidden = true; var xh = $(".xh", svg); if (xh) xh.setAttribute("visibility", "hidden"); };
    svg.addEventListener("pointerover", function (e) {
      var d = e.target.dataset, xh = $(".xh", svg);
      if (!d.tip) { hide(); return; }
      var k = svg.clientWidth / svg.viewBox.baseVal.width;
      xh.setAttribute("x1", d.x); xh.setAttribute("x2", d.x); xh.setAttribute("visibility", "visible");
      tip.textContent = d.tip.split("|").join("\n");
      tip.hidden = false;
      var half = tip.offsetWidth / 2;
      tip.style.left = Math.max(half, Math.min(box.clientWidth - half, d.x * k)) + "px";
      tip.style.top = Math.max(tip.offsetHeight - 24, d.y * k - 10) + "px";
    });
    svg.addEventListener("pointerleave", hide);
  });

  /* ---------- Comparison ---------- */
  var cmp = $("#px-compare"), toggle = $("#px-toggle"), find = $("#px-find"), count = $("#px-count"), total = count.textContent;
  toggle.addEventListener("click", function () {
    cmp.hidden = !cmp.hidden;
    toggle.setAttribute("aria-expanded", cmp.hidden ? "false" : "true");
    toggle.textContent = (cmp.hidden ? "Show" : "Hide") + " detailed comparison";
  });
  find.addEventListener("input", function () {
    var q = find.value.trim().toLowerCase(), shown = 0, all = 0;
    $$("tbody", cmp).forEach(function (section) {
      var hits = 0;
      $$("tr[data-t]", section).forEach(function (tr) { tr.hidden = tr.dataset.t.indexOf(q) < 0; all++; if (!tr.hidden) hits++; });
      section.hidden = !hits; shown += hits;
    });
    count.textContent = q ? shown + " of " + all + " features match" : total;
  });

  /* ---------- Calculator ---------- */
  var calc = $("#px-calc"), tabs = $$(".px-steps button", calc), panes = $$(".px-pane", calc);
  var back = $("[data-go='-1']", calc), next = $("[data-go='1']", calc), step = 0;
  var out = function (k) { return $("[data-r=" + k + "]", calc); };
  var val = function (id) { var el = $("#px-" + id), lo = +el.min; return Math.min(+el.max, Math.max(lo, parseFloat(el.value) || lo)); };
  var pick = function (name) { return $("input[name=px-" + name + "]:checked", calc).value; };
  var sum = function (rows, k) { return rows.reduce(function (a, r) { return a + r[k]; }, 0); };
  var bps = function (r) { return (r.cost / (r.aum * 1000)).toFixed(1); };
  var known = function (r) { return r.market !== null; };
  var ent = function (r) { return r.tier === 3; };

  function render() {
    var p = { aum: val("aum"), clients: val("clients"), aumG: val("aumG") / 100, cliG: val("cliG") / 100, seats: val("seats"), recs: val("recs"),
      assets: +pick("assets"), network: +pick("network"), app: +pick("app"), yearly: pick("billing") === "yearly" };
    var rows = project(p, C), first = rows[0], last = rows[4], mkt = C.SHOW_COMPETITOR;
    out("title").textContent = "You would start on " + TIERS[first.tier];
    out("sub").textContent = (first.tier === last.tier ? "and stay on it for all five years" : "and reach " + TIERS[last.tier] + " by year 5,")
      + " as your book grows from " + cr(first.aum) + " to " + cr(last.aum) + ".";

    out("totals").innerHTML = [1, 3, 5].map(function (n) {
      var part = rows.slice(0, n);
      return "<div><small>Total over " + n + " year" + (n > 1 ? "s" : "") + "</small><b>" + (part.some(ent) ? "from " : "") + short(sum(part, "cost")) + "</b>"
        + (mkt ? "<small>" + C.COMPETITOR_NAME + (part.every(known) ? ", list price: " + short(sum(part, "market")) : ": not published above ₹1,000 Cr") + "</small>" : "") + "</div>";
    }).join("");

    var aumUp = Math.round((last.aum / first.aum - 1) * 100), costUp = Math.round((last.cost / first.cost - 1) * 100);
    var why = [first.drivers.length ? TIERS[first.tier] + " fits because you need " + first.drivers.join(", ") + "." : "Base covers everything you selected."];
    rows.slice(1).forEach(function (r, i) { if (r.tier !== rows[i].tier) why.push("In year " + r.y + " you move to " + TIERS[r.tier] + ": " + r.drivers.join(", ") + "."); });
    why.push("Over five years your AUM grows " + aumUp + "% while your annual bill " + (costUp > 0 ? "grows " + costUp + "%" : costUp < 0 ? "falls " + -costUp + "%" : "does not change")
      + ". Cost as a share of AUM goes from " + bps(first) + " bps to " + bps(last) + " bps.");
    if (first.tier < 2) why.push(TIERS[first.tier] + " includes " + TIERS[first.tier + 1] + " features free for your first 3 months.");
    out("why").innerHTML = why.map(function (w) { return "<li>" + w + "</li>"; }).join("");

    out("years").innerHTML = '<thead><tr><th scope="col">Year</th><th scope="col">AUM</th><th scope="col">Plan</th><th scope="col">Manthan</th><th scope="col">bps of AUM</th>'
      + (mkt ? '<th scope="col">' + C.COMPETITOR_NAME + "</th>" : "") + "</tr></thead><tbody>" + rows.map(function (r) {
        return '<tr><th scope="row">' + r.y + "</th><td>" + cr(r.aum) + "</td><td>" + TIERS[r.tier] + "</td><td>" + (ent(r) ? "from " : "") + short(r.cost) + "</td><td>" + bps(r) + "</td>"
          + (mkt ? "<td>" + (known(r) ? short(r.market) : "n/a") + "</td>" : "") + "</tr>"; }).join("") + "</tbody>";

    draw(rows);
    var note = ["Estimates only, excluding GST and third-party charges. AUM is taken at the start of each year."];
    if (p.yearly) note.push("The " + Math.round(C.YEARLY_DISCOUNT * 100) + "% yearly offer is applied to year " + (C.OFFER_YEARS === 1 ? "1 only" : "1 to " + C.OFFER_YEARS) + "; later years are at list price.");
    if (rows.some(function (r) { return r.tier === 2; })) note.push("Growth Plus list price rises " + Math.round(C.PLUS_ESCALATION * 100) + "% a year from your first year on it.");
    if (rows.some(ent)) note.push("Enterprise is shown at its " + inr(C.ENT_YEAR / 12) + " a month minimum; the final price depends on scope.");
    if (mkt) note.push("The market figures are illustrative. They use " + C.COMPETITOR_SOURCE + ", are based on average mutual fund AUM, and exclude GST and separately charged items. Plans differ in what they include, so compare features as well as price.");
    out("note").textContent = note.join(" ");
  }

  function draw(rows) {
    var W = 400, H = 250, L = 64, R = 100, T = 16, B = 32, pw = W - L - R, ph = H - T - B;
    var series = [{ name: "Manthan", label: "Manthan", cls: "us", k: "cost" }];
    if (rows.every(known)) series.push({ name: C.COMPETITOR_NAME, label: "AUM-linked", cls: "mkt", k: "market" });
    var max = 1.12 * Math.max.apply(null, rows.map(function (r) { return Math.max.apply(null, series.map(function (s) { return r[s.k]; })); }));
    var gap = [1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6, 2e6, 5e6].filter(function (s) { return max / s <= 5; })[0] || 1e7;
    var x = function (i) { return L + pw * i / 4; }, y = function (v) { return T + ph - ph * v / max; }, g = "";
    for (var v = 0; v <= max; v += gap) g += '<line class="grid" x1="' + L + '" x2="' + (L + pw) + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text x="' + (L - 8) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + (v ? short(v).slice(1) : 0) + "</text>";
    rows.forEach(function (r, i) { g += '<text x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="middle">Year ' + r.y + "</text>"; });
    var ends = series.map(function (s) { return y(rows[4][s.k]); });
    if (series.length === 2 && Math.abs(ends[0] - ends[1]) < 18) { var up = ends[0] < ends[1] ? 0 : 1; ends[up] -= 9; ends[1 - up] += 9; }
    series.forEach(function (s, n) {
      g += '<polyline class="' + s.cls + '" points="' + rows.map(function (r, i) { return x(i) + "," + y(r[s.k]); }).join(" ") + '"/>'
        + rows.map(function (r, i) { return '<circle class="' + s.cls + '-dot" cx="' + x(i) + '" cy="' + y(r[s.k]) + '" r="4"/>'; }).join("")
        + '<text class="lb" x="' + (x(4) + 10) + '" y="' + (ends[n] + 4) + '">' + s.label + "</text>";
    });
    g += '<line class="xh" y1="' + T + '" y2="' + (T + ph) + '" visibility="hidden"/>';
    rows.forEach(function (r, i) {
      g += '<rect class="hit" x="' + (x(i) - pw / 8) + '" y="' + T + '" width="' + pw / 4 + '" height="' + ph + '" data-x="' + x(i) + '" data-y="' + Math.min.apply(null, series.map(function (s) { return y(r[s.k]); }))
        + '" data-tip="Year ' + r.y + " · " + cr(r.aum) + series.map(function (s) { return "|" + s.name + ": " + short(r[s.k]); }).join("") + '"/>';
    });
    $(".px-line svg", calc).innerHTML = g;
    out("key").innerHTML = series.length > 1 ? series.map(function (s) { return '<span><i class="' + s.cls + '"></i>' + s.name + "</span>"; }).join("") : "";
  }

  function go(n) {
    step = n;
    panes.forEach(function (p, i) { p.hidden = i !== n; });
    tabs.forEach(function (t, i) { if (i === n) t.setAttribute("aria-current", "step"); else t.removeAttribute("aria-current"); });
    tabs[n].parentNode.scrollLeft = tabs[n].offsetLeft - 24;
    back.hidden = n === 0;
    next.textContent = n === 4 ? "See my cost" : n === 5 ? "Start again" : "Next";
    if (n === 5) render();
  }
  tabs.forEach(function (t, i) { t.addEventListener("click", function () { go(i); }); });
  [back, next].forEach(function (b) {
    b.addEventListener("click", function () {
      go((step + +b.dataset.go) % 6);
      $("h3", panes[step]).focus();
    });
  });
  calc.addEventListener("input", function (e) {
    if (e.target.type === "range") {
      $("output[for=" + e.target.id + "]", calc).textContent = e.target.value + "%";
      e.target.style.setProperty("--p", (e.target.value / e.target.max * 100) + "%");
    }
    if (step === 5) render();
  });
})();

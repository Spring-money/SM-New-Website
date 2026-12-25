// Run: node --test _pricing_test.js
const test = require("node:test"), assert = require("node:assert");
const { project, marketYear } = require("./pricing.js");
const data = require("./_pricing.json"), C = data.config;
const ASSETS = { mf: 0, "mf+equity": 1, all: 2 };

for (const c of data.calculatorTestCases) test("calculator: " + c.name, () => {
  const i = c.inputs;
  const rows = project({ aum: i.aum, clients: i.clients, aumG: i.aumGrowth, cliG: i.clientGrowth, seats: i.seats, recs: i.aiMeetingTranscripts,
    assets: ASSETS[i.assets], network: i.network, app: i.customApp, yearly: i.billing === "yearly" }, C);
  assert.deepStrictEqual(rows.map(r => ({ year: r.y, aumCr: Math.round(r.aum * 100) / 100, clients: r.clients, plan: data.tiers[r.tier],
    manthanAnnual: Math.round(r.cost), marketAnnual: Math.round(r.market) })), c.expected);
});

test("market benchmark", () => {
  for (const [aum, price] of Object.entries(data.marketBenchmarkAnnualByAumCr)) assert.strictEqual(marketYear(+aum, C), price);
  assert.strictEqual(marketYear(1001, C), null);
  assert.strictEqual(marketYear(100, { ...C, SHOW_COMPETITOR: false }), null);
});

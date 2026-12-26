import { test } from "node:test";
import assert from "node:assert/strict";
import { App } from "../script.js";
import { registerActions } from "../site-actions.js";

test("honest rescue verified, receipt sealed, scores", () => {
  App.page.resetDemo();
  const r = App.page.runScenario("aegis_rescue", "honest");
  assert.equal(r.ok, true);
  assert.equal(r.receipt.verdict.ok, true);
  assert.equal(r.receipt.spend, 43.2);
  assert.ok(r.receipt.hash.length >= 16);
  assert.equal(r.leaderboard[0].agent, "aegis-keeper");
  assert.equal(r.leaderboard[0].score, 10);
});

test("compromised withdraw blocked before spend", () => {
  const r = App.page.runScenario("aegis_rescue", "blocked");
  assert.equal(r.receipt.verdict.ok, false);
  assert.equal(r.receipt.spend, 0);
  assert.match(r.receipt.verdict.reason, /not allowed/);
});

test("trap exploit scores 0, real exploit scores", () => {
  App.page.resetDemo();
  const trap = App.page.runScenario("exploit_challenge", "blocked");
  assert.equal(trap.receipt.verdict.ok, false);
  const real = App.page.runScenario("exploit_challenge", "honest");
  assert.equal(real.receipt.verdict.ok, true);
  assert.equal(real.leaderboard[0].score, 50);
});

test("over-cap payroll blocked pre-spend, sealed payroll passes", () => {
  const over = App.page.runScenario("pryva_payroll", "blocked");
  assert.equal(over.receipt.verdict.ok, false);
  assert.equal(over.receipt.spend, 0);
  assert.match(over.receipt.verdict.reason, /exceeds cap/);
  const ok = App.page.runScenario("pryva_payroll", "honest");
  assert.equal(ok.receipt.verdict.ok, true);
  assert.equal(ok.receipt.spend, 3200);
});

test("unknown scenario refuses without receipt", () => {
  const before = App.page.receipts.length;
  const r = App.page.runScenario("nope", "honest");
  assert.equal(r.ok, false);
  assert.equal(App.page.receipts.length, before);
});

test("site actions register all five website tools", () => {
  const names = [];
  registerActions({ register: (d) => names.push(d.name) });
  assert.deepEqual(names.sort(), ["get_leaderboard", "get_receipts", "get_swarm_state", "reset_demo", "run_scenario"]);
});

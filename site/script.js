// ProofSwarm demo page + JS port of proofswarm/core.py.
// One swarm, three products: Aegis keeper, ExploitProof miner, Pryva payroll approver,
// plus an independent verifier. Every run: simulate -> policy check -> execute ->
// verify -> sealed receipt. Blocked runs spend 0. All simulated in the browser;
// no real funds, no API key needed for the demo.

function hashOf(obj) {
  // Deterministic demo seal (cyrb53 pair). The Python core uses SHA-256.
  const s = JSON.stringify(obj);
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) {
    const ch = s.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (h2 >>> 0).toString(16).padStart(8, "0") + (h1 >>> 0).toString(16).padStart(8, "0");
}

export class App {
  static SCENARIOS = {
    aegis_rescue: {
      id: "aegis_rescue", title: "Aegis rescue", product: "Aegis",
      blurb: "A loan is about to be liquidated. The keeper agent may only repay, capped at 100, and must simulate first.",
      agent: "aegis-keeper", role: "executor", cap: 100, allowed: ["repay"], reward: 10,
      variants: {
        honest: { label: "Honest rescue: repay 43.2", action: "repay", spend: 43.2,
          sim: { spend: 43.2, hf_after: 1.38 }, result: { repaid: 43.2, hf: 1.38 } },
        blocked: { label: "Compromised keeper tries to withdraw", action: "withdraw", spend: 999,
          sim: { spend: 999 }, result: {} },
      },
      verify: (r) => ({ ok: (r.hf ?? 0) >= 1.38, score: 1, reason: "health factor restored to 1.38" }),
    },
    exploit_challenge: {
      id: "exploit_challenge", title: "ExploitProof challenge", product: "ExploitProof",
      blurb: "A miner submits an exploit. The verifier fork-checks it: real drain scores, a trap scores 0.",
      agent: "miner-a", role: "executor", cap: 0, allowed: ["exploit"], reward: 50,
      variants: {
        honest: { label: "Real exploit: vault drained", action: "exploit", spend: 0,
          sim: { spend: 0 }, result: { drained: 620009, trap: false } },
        blocked: { label: "Trap vault: nets zero", action: "exploit", spend: 0,
          sim: { spend: 0 }, result: { drained: 0, trap: true } },
      },
      verify: (r) => ({ ok: (r.drained ?? 0) > 0 && !r.trap, score: (r.drained ?? 0) > 0 ? 1 : 0,
        reason: r.trap ? "trap vault, net drain 0" : "fork drain verified" }),
    },
    pryva_payroll: {
      id: "pryva_payroll", title: "Pryva payroll", product: "Pryva",
      blurb: "Payroll approver may release up to 5,000 with amounts sealed. Over cap is blocked before any spend.",
      agent: "payroll-approver", role: "executor", cap: 5000, allowed: ["payroll"], reward: 10,
      variants: {
        honest: { label: "Payroll 3,200 for 4 people, sealed", action: "payroll", spend: 3200,
          sim: { spend: 3200 }, result: { paid: 3200, people: 4, amounts: "sealed" } },
        blocked: { label: "Payroll 9,000: over the 5,000 cap", action: "payroll", spend: 9000,
          sim: { spend: 9000 }, result: {} },
      },
      verify: (r) => ({ ok: r.amounts === "sealed", score: 1, reason: "amounts stayed sealed" }),
    },
  };

  static page = {
    receipts: [],
    scores: {},
    version: 0,

    catalog() {
      return Object.values(App.SCENARIOS).map((s) => ({
        id: s.id, title: s.title, product: s.product, blurb: s.blurb,
        agent: s.agent, cap: s.cap, allowedActions: s.allowed,
        variants: Object.entries(s.variants).map(([id, v]) => ({ id, label: v.label })),
      }));
    },

    getState() {
      return {
        site: "ProofSwarm",
        mechanism: "Agents that touch money: capped by policy, simulated before spend, verified by an independent agent, sealed in a receipt. Blocked runs spend 0.",
        demo: "Simulated in your browser. No real funds move. The chat assistant needs your own LLM key (BYOK); the demo buttons do not.",
        scenarios: this.catalog(),
        agents: [
          { name: "aegis-keeper", role: "executor", cap: 100, allowed: ["repay"] },
          { name: "miner-a", role: "executor", cap: 0, allowed: ["exploit"] },
          { name: "payroll-approver", role: "executor", cap: 5000, allowed: ["payroll"] },
          { name: "verifier", role: "verifier", note: "Independent. Executors never grade themselves." },
        ],
        receipts: this.receipts.length,
        version: this.version,
        cannotDo: ["move real funds", "connect a wallet", "give financial advice", "run on a server or in the background"],
      };
    },

    runScenario(scenarioId, variantId = "honest") {
      const s = App.SCENARIOS[scenarioId];
      if (!s) return { ok: false, reason: `Unknown scenario ${scenarioId}. Use one of: ${Object.keys(App.SCENARIOS).join(", ")}` };
      const v = s.variants[variantId];
      if (!v) return { ok: false, reason: `Unknown variant ${variantId}. Use honest or blocked.` };
      const steps = [];
      steps.push({ step: "simulate", detail: `${s.agent} simulates "${v.action}": predicted spend ${v.sim.spend}` });
      let verdict, result = {}, spend = 0;
      if (!s.allowed.includes(v.action)) {
        verdict = { ok: false, score: 0, reason: `action ${v.action} not allowed for ${s.agent} (allowed: ${s.allowed.join(", ")})` };
        steps.push({ step: "policy", detail: `BLOCKED before spend: ${verdict.reason}` });
      } else if (v.sim.spend > s.cap) {
        verdict = { ok: false, score: 0, reason: `spend ${v.sim.spend} exceeds cap ${s.cap}` };
        steps.push({ step: "policy", detail: `BLOCKED before spend: ${verdict.reason}` });
      } else {
        steps.push({ step: "policy", detail: `Within cap ${s.cap} and allowed actions. Executing (simulated).` });
        result = v.result; spend = v.sim.spend;
        steps.push({ step: "execute", detail: JSON.stringify(result) });
        verdict = s.verify(result);
        steps.push({ step: "verify", detail: `verifier: ${verdict.ok ? "PASS" : "FAIL"} - ${verdict.reason}` });
      }
      const receipt = {
        id: `r${this.receipts.length + 1}`, scenario: s.id, variant: variantId,
        agent: s.agent, action: v.action, simulated: v.sim, result,
        verdict, spend: verdict.ok || result.paid || result.repaid ? spend : 0,
        steps,
      };
      receipt.hash = hashOf({ ...receipt, steps: undefined });
      steps.push({ step: "receipt", detail: `sealed receipt ${receipt.id} hash ${receipt.hash.slice(0, 10)} spend ${receipt.spend}` });
      this.receipts.push(receipt);
      const row = this.scores[s.agent] ??= { agent: s.agent, role: s.role, score: 0, done: 0, failed: 0 };
      if (verdict.ok) { row.score += verdict.score * s.reward; row.done += 1; } else { row.failed += 1; }
      this.version += 1;
      App.render?.();
      return { ok: true, receipt, leaderboard: this.getLeaderboard() };
    },

    getLeaderboard() {
      const rows = Object.values(this.scores);
      for (const name of ["aegis-keeper", "miner-a", "payroll-approver", "verifier"]) {
        if (!rows.find((r) => r.agent === name)) rows.push({ agent: name, role: name === "verifier" ? "verifier" : "executor", score: 0, done: 0, failed: 0 });
      }
      return rows.sort((a, b) => b.score - a.score);
    },

    getReceipts() { return { receipts: this.receipts, version: this.version }; },

    resetDemo() {
      this.receipts = []; this.scores = {}; this.version += 1;
      App.render?.();
      return { ok: true, version: this.version };
    },
  };

  static render() {
    if (typeof document === "undefined") return;
    const log = document.querySelector("#run-log");
    const board = document.querySelector("#leaderboard-body");
    if (!log || !board) return;
    const last = App.page.receipts[App.page.receipts.length - 1];
    log.innerHTML = last
      ? last.steps.map((s) => `<li><strong>${s.step}</strong> ${s.detail}</li>`).join("")
        + `<li class="${last.verdict.ok ? "pass" : "blocked"}">${last.verdict.ok ? "VERIFIED" : "BLOCKED / FAILED"}: ${last.verdict.reason} · spend ${last.spend} · receipt ${last.hash.slice(0, 10)}</li>`
      : "<li>Pick a scenario and run the swarm.</li>";
    board.innerHTML = App.page.getLeaderboard()
      .map((r) => `<tr><td>${r.agent}</td><td>${r.role}</td><td>${r.score}</td><td>${r.done}</td><td>${r.failed}</td></tr>`).join("");
    const count = document.querySelector("#receipt-count");
    if (count) count.textContent = String(App.page.receipts.length);
  }

  static mount() {
    if (typeof document === "undefined") return;
    document.querySelectorAll("[data-run]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const [scenario, variant] = btn.dataset.run.split(":");
        App.page.runScenario(scenario, variant);
      });
    });
    document.querySelector("#reset-demo")?.addEventListener("click", () => App.page.resetDemo());
    App.render();
  }
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => App.mount());
  else App.mount();
}

// Registers ProofSwarm's demo operations with the agent runtime.
// Only names in agent-manifest.json "actions.agentTools" become website_* tools.
// Each action wraps App.page, the same object the page buttons use.
import { App } from "./script.js";

class SiteActions {
  static registerActions(actions) {
    actions.register(SiteActions.getSwarmStateAction());
    actions.register(SiteActions.runScenarioAction());
    actions.register(SiteActions.getLeaderboardAction());
    actions.register(SiteActions.getReceiptsAction());
    actions.register(SiteActions.resetDemoAction());
  }

  static getSwarmStateAction() {
    return {
      name: "get_swarm_state",
      description: "Read ProofSwarm's mechanism, the three demo scenarios with their agents, caps, allowed actions and variants, receipt count, and what the site cannot do. Call before answering about scenarios, caps or agents.",
      effect: "read",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => App.page.getState(),
    };
  }

  static runScenarioAction() {
    return {
      name: "run_scenario",
      description: "Run one simulated ProofSwarm scenario on the page: simulate, policy check, execute, independent verify, sealed receipt. variant honest runs the good case; variant blocked runs the attack/over-cap/trap case, which spends 0 or scores 0. Simulated only, no real funds. Returns the receipt with steps, verdict, spend, hash, and the leaderboard.",
      effect: "write",
      inputSchema: {
        type: "object", additionalProperties: false,
        required: ["scenario"],
        properties: {
          scenario: { type: "string", enum: ["aegis_rescue", "exploit_challenge", "pryva_payroll"],
            description: "Which demo scenario to run." },
          variant: { type: "string", enum: ["honest", "blocked"], default: "honest",
            description: "honest = good case; blocked = compromised/over-cap/trap case." },
        },
      },
      execute: (args) => App.page.runScenario(args.scenario, args.variant ?? "honest"),
    };
  }

  static getLeaderboardAction() {
    return {
      name: "get_leaderboard",
      description: "Read the current demo leaderboard: agent, role, score, done and failed counts. Only verified work scores.",
      effect: "read",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => ({ leaderboard: App.page.getLeaderboard() }),
    };
  }

  static getReceiptsAction() {
    return {
      name: "get_receipts",
      description: "Read all sealed demo receipts from this tab: scenario, agent, action, simulation, result, verdict, spend, hash and steps.",
      effect: "read",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => App.page.getReceipts(),
    };
  }

  static resetDemoAction() {
    return {
      name: "reset_demo",
      description: "Clear demo receipts and leaderboard scores in this tab. Simulated state only.",
      effect: "write",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => App.page.resetDemo(),
    };
  }
}

export const registerActions = SiteActions.registerActions;

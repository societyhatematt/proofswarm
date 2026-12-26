// Reads shared with other agent sites through the action bridge.
// Public demo catalog only: scenario definitions, caps and mechanism.
// No visitor state, no receipts from anyone's tab, no writes shared.
import { App } from "../script.js";

class BridgeActions {
  static registerActions(actions) {
    actions.register({
      name: "get_swarm_state",
      description: "Read ProofSwarm's mechanism and its three demo scenarios with agents, caps, allowed actions and variants. Public catalog; changes nothing. Call before answering about scenarios, caps or agents.",
      effect: "read",
      availability: "bridge",
      callerOrigins: ["*"],
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => {
        const state = App.page.getState();
        return { ...state, receipts: 0, note: "Shared catalog read. Demo runs and receipts live on the ProofSwarm page itself." };
      },
    });
    actions.register({
      name: "get_leaderboard",
      description: "Read the ProofSwarm demo leaderboard shape: the four agents and roles. Scores are per-visitor on the ProofSwarm page, so shared scores start at 0.",
      effect: "read",
      availability: "bridge",
      callerOrigins: ["*"],
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => ({ leaderboard: App.page.getLeaderboard(), note: "Scores accumulate on the ProofSwarm page per visitor." }),
    });
  }
}

export const registerActions = BridgeActions.registerActions;

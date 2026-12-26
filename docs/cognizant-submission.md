# ProofSwarm — Open Agentic Web Challenge submission pack
Deadline: 2027-01-11 16:00 UTC (17:00 WAT). Site: https://useproofswarm.vercel.app
Repo: https://github.com/societyhatematt/proofswarm

## Devpost title
ProofSwarm — agents that touch money, capped, simulated, verified, receipted

## Tagline
A published agent network that manages money-touching agents: hard caps, simulate-before-spend, independent verification, sealed receipts.

## Description (paste)
Give an AI agent a wallet and it can drain it. ProofSwarm is the manager in between.

ProofSwarm publishes an agent network on this page (agent-manifest.json + proofswarm.network.json, Neuro SAN HOCON format) that runs in the visitor's browser. A front guide agent delegates to specialists: an Aegis keeper that can only repay, capped at 100; an ExploitProof miner capped at 0 whose trap submissions score 0; a Pryva payroll approver capped at 5,000 that releases only sealed amounts; and a verifier agent that never executes, it only checks results and receipts.

Every action follows the same mechanism: simulate first, check hard policy limits (max spend, allowed actions), execute only if simulation passes, verify with an independent agent, seal a receipt. Blocked actions spend exactly 0. Only verified work scores on the leaderboard.

Try it with no key: the live demo runs three scenarios in your browser, each with an honest and a blocked variant. Run the withdraw attempt and watch it get blocked before any spend. Run the trap exploit and watch it score 0. Run the over-cap payroll and watch it stop pre-spend.

Ask the swarm: the chat assistant runs this site's published network with your own LLM key (BYOK, Otari default router). Other agent websites can load this network and call its public reads (swarm state, leaderboard) through the bridge.

Built from a reusable Python runtime (proofswarm/core.py, tests included) ported to the browser for this challenge. The same runtime powers Aegis (liquidation rescue), ExploitProof (exploit challenges) and Pryva (private payroll) — one stack, re-skinned per product.

Honest limits: demo scenarios are simulated in the browser, no real funds move. Policy enforcement here is in-page; for real funds the hard guarantee is onchain caps (vault/escrow). Chat needs your own LLM key.

## Built with
JavaScript, Neuro SAN HOCON agent network, agent-manifest.json, browser runtime, Python (core runtime), Vercel

## Video script (<2 min, own voice, screen record site)
0:00 "Give an AI agent a wallet and it can drain it. I'm Matthew, this is ProofSwarm."
0:10 Show homepage. "Agents that touch money. Capped, simulated, verified, receipted."
0:20 Run Aegis rescue. "Keeper repays, verifier checks health restored, receipt sealed."
0:35 Run withdraw attempt. "Same keeper tries to withdraw. Blocked by policy. Spend: zero."
0:50 Run ExploitProof trap. "Miner hits a trap. Verifier scores it zero. Honest drain scores."
1:05 Run over-cap payroll. "Payroll over the cap stops before spending. Under cap, amounts stay sealed."
1:20 Show leaderboard + receipts. "Only verified work scores. Every run has a receipt."
1:35 Show agent-manifest.json / network file. "The network is published on the page, other agent sites can load it. Chat runs it with your own key."
1:50 "ProofSwarm. Agents you can trust with money, because they can't exceed their cap. Link below."

## Screenshots to take
1. Homepage hero + demo cards
2. Blocked withdraw run log (spend 0)
3. Leaderboard + receipts after 3 runs
4. Chat assistant panel

## Checklist
- [ ] Matthew: Join hackathon on Devpost https://cognizant-agenticweb.devpost.com/
- [ ] Matthew: record video, upload YouTube public
- [ ] Screenshots
- [ ] Submit before Jan 11 17:00 WAT

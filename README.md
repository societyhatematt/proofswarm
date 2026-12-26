# ProofSwarm

Reusable multi-agent runtime for hackathons and products: every agent action is
**simulated first, capped by policy, verified by an independent agent, and sealed in a receipt.**

Built to be re-skinned per hackathon (the Steve Kuo pattern: one stack, many sponsor tracks)
and integrated into real products, not thrown away after judging.

## The mechanism
1. **Policy cap** - each agent has hard limits (max spend, allowed actions) enforced by the swarm, not the agent. A keeper that can only `repay` cannot `withdraw`, even if compromised.
2. **Simulate before spend** - executor predicts outcome/cost; over-cap or predicted-fail tasks are blocked before any money moves.
3. **Independent verifier** - executor never grades itself; a separate verifier agent approves the result.
4. **Sealed receipts + leaderboard** - every run produces a hash-sealed receipt; only verified work scores.

## Integrations (examples/demo.py)
- **Aegis**: keeper swarm member, repay-only, capped reserve, HF verified after rescue.
- **ExploitProof**: miners submit, validator verifies fork drain; trap submissions score 0.
- **Pryva**: payroll approver releases only under cap, verifier checks amounts stayed sealed.
- Next: LeakLeads scouts, Callout market settlers, GreenGate crew - same runtime, new roles.

## Run
```bash
cd examples && python3 demo.py
cd ../tests && python3 -m pytest -q   # or run test functions directly
```
Stdlib only. No API keys. Agents are callables, so an LLM, a Foundry fork, an RPC call,
or a smart-contract call can sit behind `simulate` / `act` / `verify`.

## Honest limits
- Policy enforcement is in-process; onchain caps (Aegis vault, escrow) remain the hard guarantee for real funds.
- Verifier quality is only as good as its check; deterministic checks (fork delta, HF, sealed flag) beat LLM grading.
- No networking/transport yet; agents are local objects. HTTP/FastAPI layer is the next step for distributed miners.

## Open Agentic Web entry (Cognizant, deadline 2027-01-11 16:00 UTC)

`site/` is a conforming open agentic website built with the agentify-website skill
from cognizant-ai-labs/agentic-web:

- Landing page in normie terms + live in-browser demo (JS port of the core):
  pick Aegis rescue / ExploitProof challenge / Pryva payroll, honest or blocked
  variant, see simulate -> policy check (blocked spends 0) -> execute -> verifier
  -> sealed receipt + leaderboard. No API key needed for the demo.
- Published network `proofswarm` (`site/proofswarm.hocon` -> `proofswarm.network.json`):
  front agent `proofswarm_guide` delegates to `aegis_keeper`, `exploit_miner`,
  `payroll_approver` specialists (caps/allowed actions in their instructions) and
  `proof_verifier` (reads receipts/leaderboard, never executes).
- Site actions (`site/site-actions.js`): `website_get_swarm_state`,
  `website_run_scenario`, `website_get_leaderboard`, `website_get_receipts`,
  `website_reset_demo`, grounded in page state. Bridge shares only public catalog
  reads (`get_swarm_state`, `get_leaderboard`) with other agent sites.
- Chat runs the published network in the visitor's browser via the copied runtime;
  BYOK (Otari default router, visitor's own key) for chat only.

Run locally:
```bash
node <agentic-web>/skills/agentify-website/scripts/serve_site.mjs site --port 8899
# open http://127.0.0.1:8899/
cd site && node --test "tests/*.test.mjs"   # 6/6
```

Conformance (2026-12-26, local): skill build + `--check` pass; official
`conformance/check_site.mjs --local-site` file check: all PASS (one WARN: local
http, published site must be https). Page check could not run in this VM
(Chrome sandbox/root), so re-run it after deploy. Headless Chrome dump-dom
confirmed the page boots and the assistant mounts asking for a BYOK key.

Honest limits: demo scenarios are simulated in the browser, no real funds;
receipt seal in the JS demo is a deterministic hash, Python core uses SHA-256;
chat needs the visitor's own LLM key; not yet deployed or submitted.

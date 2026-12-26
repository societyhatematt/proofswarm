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

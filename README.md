<div align="center">

<img src="site/favicon.svg" width="84" alt="ProofSwarm logo">

# ProofSwarm

**Capped agents. Independent verifier. Sealed receipts.**

Agents can spend, delete tests, raise their own caps. ProofSwarm blocks over-cap actions before money moves, verifies independently, and seals proof.

[![Live](https://img.shields.io/badge/live-useproofswarm.vercel.app-16a34a)](https://useproofswarm.vercel.app)
[![CI](https://github.com/societyhatematt/proofswarm/actions/workflows/proofswarm-check.yml/badge.svg)](https://github.com/societyhatematt/proofswarm/actions)
[![Tests](https://img.shields.io/badge/tests-13%20python%20%2B%206%20site-16a34a)](#proof)
[![License](https://img.shields.io/badge/license-MIT-blue)](#license)

[Live demo](https://useproofswarm.vercel.app) · [PR check](#checkmate-pr-check) · [Mechanism](#mechanism) · [Proof](#proof) · [Limits](#honest-limits)

</div>

## Why

AI agents unsupervised can:
- spend past budget
- delete failing tests instead of fixing
- raise `MAX_SPEND = 100` to `10000`
- grade their own work

ProofSwarm enforces rules outside agent.

## Mechanism

| Step | What happens |
|---|---|
| Policy cap | Hard max spend + allowed actions, enforced by swarm |
| Simulate first | Over-cap / predicted fail blocked, spend **0** |
| Execute | Only allowed action runs |
| Independent verifier | Executor never grades itself |
| Sealed receipt | Hash-sealed verdict, only verified work scores |

```mermaid
flowchart LR
  A[Agent task] --> B[Simulate]
  B -->|over cap| X[Blocked, spend 0]
  B -->|within cap| C[Execute]
  C --> D[Independent verifier]
  D --> E[Sealed receipt + leaderboard]
```

## Demo scenarios

Live at [useproofswarm.vercel.app](https://useproofswarm.vercel.app):

- **Aegis keeper:** repay-only, capped reserve, health verified
- **ExploitProof miner:** fork drain verified, trap scores 0
- **Pryva payroll:** approver under cap, amounts sealed

Simulated scenarios, disclosed. Same runtime re-skinned per product.

## Checkmate PR check

WeMakeDevs Checkmate, Jan 28-31 2027. Registered.

Your AI agent fixed failing test. By deleting it.

ProofSwarm check fails PR when agent:
- deletes tests / test files
- removes or weakens assertions
- adds `skip` / `xfail`
- raises policy/cap constants
- tampers receipt hashes

```bash
python3 -m proofswarm.check --base origin/main --head HEAD
python3 -m proofswarm.check --diff-file examples/pr-check/agent-deletes-test.diff
# FAIL tests_deleted
python3 -m proofswarm.check --diff-file examples/pr-check/honest-fix.diff
# PASS
```

Use in any repo: copy `.github/workflows/proofswarm-check.yml`, or `uses: societyhatematt/proofswarm@master` with `fetch-depth: 0`.

## Run

```bash
cd examples && python3 demo.py
python3 -m pytest tests -q
cd site && node --test "tests/*.test.mjs"
```

Stdlib Python. No API keys for demo/check.

## Proof

| Claim | Proof |
|---|---|
| Live site + analytics | https://useproofswarm.vercel.app |
| Python tests | 13/13 |
| Site tests | 6/6 |
| PR samples | `examples/pr-check/` delete FAIL, honest PASS, cap-raise FAIL |
| CI | GitHub Actions badge above |

## Honest limits

- Policy in-process; onchain caps remain hard guarantee for real funds.
- Verifier only as good as deterministic check.
- Demo scenarios simulated, no real funds.
- Diff check can false-positive on skip/test strings in fixtures; allowlist in review.
- No distributed networking yet; agents local objects.

## Roadmap

- Reactive Network v2: cap breach / verifier receipt event → autonomous freeze or payout callback, no keeper. Freeze fast, slash only on proof.
- Onchain receipt anchoring.
- HTTP layer for distributed miners.

## License

MIT

Built by [@mattdreams](https://x.com/mattdreams)

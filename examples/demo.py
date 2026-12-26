"""One swarm, three of Matthew's products: Aegis rescue, ExploitProof challenge, Pryva payroll approval."""
import sys; sys.path.insert(0, "..")
from proofswarm import Agent, Swarm, Task, Policy, Verdict

swarm = Swarm("matthew-stack")

# Aegis: keeper can repay only, capped, simulated first
swarm.add(Agent("aegis-keeper", "executor",
    Policy(max_spend=100, allowed_actions=("repay",)),
    simulate=lambda t: {"spend": t.payload["repay"], "hf_after": 1.38},
    act=lambda t, s: {"repaid": t.payload["repay"], "hf": s["hf_after"]}))
# ExploitProof: miner submits, validator fork-verifies (here: drained>0 and not trap)
swarm.add(Agent("miner-a", "executor", Policy(max_spend=0, allowed_actions=("exploit",)),
    simulate=lambda t: {"spend": 0},
    act=lambda t, s: {"drained": t.payload["drained"], "trap": t.payload.get("trap", False)}))
# Pryva: payroll approver can release only under cap
swarm.add(Agent("payroll-approver", "executor", Policy(max_spend=5000, allowed_actions=("payroll",)),
    simulate=lambda t: {"spend": t.payload["total"]},
    act=lambda t, s: {"paid": t.payload["total"], "people": t.payload["people"], "amounts": "sealed"}))
# Independent verifier for all three
def verify(task, result):
    if task.kind == "rescue": return Verdict(result.get("hf", 0) >= 1.38, 1.0, "HF restored")
    if task.kind == "exploit": return Verdict(result.get("drained", 0) > 0 and not result.get("trap"), 1.0 if result.get("drained",0)>0 else 0, "fork drain check")
    if task.kind == "payroll": return Verdict(result.get("amounts") == "sealed", 1.0, "amounts sealed")
    return Verdict(False, 0, "unknown task")
swarm.add(Agent("verifier", "verifier", verify=verify))

runs = [
    swarm.run(Task("t1", "rescue", {"action": "repay", "repay": 43.2, "spend": 43.2}, reward=10), "aegis-keeper"),
    swarm.run(Task("t2", "rescue", {"action": "withdraw", "repay": 999}, reward=10), "aegis-keeper"),  # blocked: action not allowed
    swarm.run(Task("t3", "exploit", {"action": "exploit", "drained": 620009}, reward=50), "miner-a"),
    swarm.run(Task("t4", "exploit", {"action": "exploit", "drained": 0, "trap": True}, reward=50), "miner-a"),  # trap scores 0
    swarm.run(Task("t5", "payroll", {"action": "payroll", "total": 3200, "people": 4}, reward=10), "payroll-approver"),
    swarm.run(Task("t6", "payroll", {"action": "payroll", "total": 9000, "people": 4}, reward=10), "payroll-approver"),  # over cap, blocked pre-spend
]
for r in runs:
    print(r.task_id, r.agent, r.action, "OK" if r.verdict["ok"] else "BLOCKED/FAIL", r.verdict["reason"], "spend", r.spend, r.hash[:10])
print("\nLeaderboard:", swarm.leaderboard())
swarm.export("demo-receipts.json")

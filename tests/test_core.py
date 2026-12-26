import sys; sys.path.insert(0, "..")
from proofswarm import Agent, Swarm, Task, Policy, Verdict

def make():
    s = Swarm("t")
    s.add(Agent("ex", "executor", Policy(max_spend=10, allowed_actions=("pay",)),
        simulate=lambda t: {"spend": t.payload.get("spend", 0)},
        act=lambda t, sim: {"paid": sim["spend"]}))
    s.add(Agent("vf", "verifier", verify=lambda t, r: Verdict(r.get("paid", 0) > 0, 1.0, "paid")))
    return s

def test_happy_path_receipt_sealed():
    r = make().run(Task("1", "pay", {"action": "pay", "spend": 5}), "ex")
    assert r.verdict["ok"] and len(r.hash) == 64 and r.spend == 5

def test_over_cap_blocked_before_spend():
    r = make().run(Task("2", "pay", {"action": "pay", "spend": 50}), "ex")
    assert not r.verdict["ok"] and r.spend == 0 and r.result == {}

def test_disallowed_action_blocked():
    r = make().run(Task("3", "pay", {"action": "withdraw", "spend": 1}), "ex")
    assert not r.verdict["ok"] and "not allowed" in r.verdict["reason"]

def test_executor_cannot_self_verify():
    s = Swarm("t")
    s.add(Agent("solo", "executor", Policy(max_spend=10), simulate=lambda t: {"spend": 1}, act=lambda t, sim: {"x": 1}))
    r = s.run(Task("4", "pay", {"action": "pay"}), "solo")
    assert not r.verdict["ok"] and "verifier" in r.verdict["reason"]

def test_leaderboard_scores_only_verified():
    s = make(); s.run(Task("5", "pay", {"action": "pay", "spend": 5}, reward=7), "ex")
    s.run(Task("6", "pay", {"action": "pay", "spend": 99}, reward=7), "ex")
    top = s.leaderboard()[0]; assert top["agent"] == "ex" and top["score"] == 7 and top["done"] == 1

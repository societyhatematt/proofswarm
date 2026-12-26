from __future__ import annotations
import hashlib, json, time
from dataclasses import dataclass, field, asdict
from typing import Callable

def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()

@dataclass
class Policy:
    """Hard limits an agent can never exceed, enforced by the swarm not the agent."""
    max_spend: float = 0.0          # money units per task
    allowed_actions: tuple = ()     # empty = all allowed
    require_simulation: bool = True # simulate before execute
    require_verifier: bool = True   # independent agent must approve result

@dataclass
class Task:
    id: str
    kind: str
    payload: dict = field(default_factory=dict)
    reward: float = 0.0

@dataclass
class Verdict:
    ok: bool
    score: float = 0.0
    reason: str = ""

@dataclass
class Receipt:
    task_id: str
    agent: str
    action: str
    simulated: dict
    result: dict
    verdict: dict
    spend: float
    ts: float
    hash: str = ""
    def seal(self):
        self.hash = _hash({k: v for k, v in asdict(self).items() if k != "hash"})
        return self

class Agent:
    """One role in the swarm. Subclass or pass callables.
    simulate(task)->dict predicts outcome; act(task,sim)->dict executes;
    verify(task,result)->Verdict judges another agent's work."""
    def __init__(self, name, role, policy=None, simulate=None, act=None, verify=None):
        self.name, self.role = name, role
        self.policy = policy or Policy()
        self._simulate, self._act, self._verify = simulate, act, verify
        self.score = 0.0; self.tasks_done = 0; self.tasks_failed = 0
    def simulate(self, task): return self._simulate(task) if self._simulate else {}
    def act(self, task, sim): return self._act(task, sim) if self._act else {}
    def verify(self, task, result):
        return self._verify(task, result) if self._verify else Verdict(True, 1.0, "default ok")

class Swarm:
    """Runs tasks through scout -> executor -> verifier, with caps and receipts.
    The executor never grades itself; the verifier never spends."""
    def __init__(self, name="proofswarm"):
        self.name = name; self.agents = {}; self.receipts = []; self.ledger = []
    def add(self, agent): self.agents[agent.name] = agent; return agent
    def by_role(self, role): return [a for a in self.agents.values() if a.role == role]
    def run(self, task: Task, executor: str, verifier: str = None) -> Receipt:
        ex = self.agents[executor]
        action = task.payload.get("action", task.kind)
        if ex.policy.allowed_actions and action not in ex.policy.allowed_actions:
            return self._receipt(task, ex, action, {}, {}, Verdict(False, 0, f"action {action} not allowed for {ex.name}"), 0.0)
        sim = ex.simulate(task) if ex.policy.require_simulation else {}
        spend = float(sim.get("spend", task.payload.get("spend", 0.0)))
        if spend > ex.policy.max_spend:
            return self._receipt(task, ex, action, sim, {}, Verdict(False, 0, f"spend {spend} exceeds cap {ex.policy.max_spend}"), 0.0)
        if sim.get("would_fail"):
            return self._receipt(task, ex, action, sim, {}, Verdict(False, 0, sim.get("reason", "simulation predicted failure")), 0.0)
        result = ex.act(task, sim)
        verdict = Verdict(True, 1.0, "no verifier required")
        if ex.policy.require_verifier:
            v = self.agents[verifier] if verifier else next((a for a in self.by_role("verifier") if a.name != ex.name), None)
            if v is None:
                return self._receipt(task, ex, action, sim, result, Verdict(False, 0, "no independent verifier available"), spend)
            verdict = v.verify(task, result)
        r = self._receipt(task, ex, action, sim, result, verdict, spend if verdict.ok else spend)
        if verdict.ok:
            ex.score += verdict.score * (task.reward or 1.0); ex.tasks_done += 1
        else:
            ex.tasks_failed += 1
        return r
    def _receipt(self, task, ex, action, sim, result, verdict, spend):
        r = Receipt(task.id, ex.name, action, sim, result, asdict(verdict), spend, time.time()).seal()
        self.receipts.append(r); self.ledger.append(asdict(r)); return r
    def leaderboard(self):
        return sorted(({"agent": a.name, "role": a.role, "score": a.score, "done": a.tasks_done, "failed": a.tasks_failed} for a in self.agents.values()), key=lambda x: -x["score"])
    def export(self, path):
        pathlib_write(path, {"swarm": self.name, "leaderboard": self.leaderboard(), "receipts": self.ledger})

def pathlib_write(path, obj):
    import pathlib; pathlib.Path(path).write_text(json.dumps(obj, indent=2))

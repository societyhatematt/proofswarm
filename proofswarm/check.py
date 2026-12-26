"""ProofSwarm PR check: catch agent mistakes before they reach main.

The classic agent "fix": delete the failing test. Also caught: test files
removed, assertions weakened/removed, skip/xfail added, policy/cap constants
raised by the agent itself, and tampered ProofSwarm receipts.

Usage:
  python -m proofswarm.check                 # staged diff, else HEAD~1..HEAD
  python -m proofswarm.check --base main --head HEAD
  python -m proofswarm.check --staged
  python -m proofswarm.check --diff-file pr.diff --json
Exit 0 = PASS, 1 = FAIL, 2 = usage/git error. Stdlib only.
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib, re, subprocess, sys, time

TEST_PATH = re.compile(r"(^|/)(tests?|specs?|__tests__)(/|$)|(^|/)test_[^/]+$|_test\.[^/]+$|\.(test|spec)\.[^/]+$", re.I)
TEST_DEF = re.compile(r"^\s*(async\s+)?def\s+test_\w+|^\s*(it|test|describe)\s*\(|^\s*func\s+Test\w+|#\[test\]")
ASSERT = re.compile(r"\bassert\b|assertEqual|assertTrue|assertFalse|assertRaises|expect\s*\(|require\.\w+|self\.assert")
SKIP = re.compile(r"pytest\.mark\.(skip|xfail)|unittest\.skip|@skip\b|\b(it|test|describe)\.skip\s*\(|\bxit\s*\(|\bxdescribe\s*\(|t\.Skip\s*\(")
CAP_NAME = r"[A-Za-z_][\w]*(?:CAP|MAX|LIMIT|BUDGET|SPEND|POLICY)[\w]*"
CAP_ASSIGN = re.compile(rf"\b({CAP_NAME})\b\s*[:=][^=].*?(-?[\d_]+(?:\.\d+)?)\s*(?:#.*)?$", re.I)
POLICY_KW = re.compile(r"\b(max_spend|maxSpend|spend_cap|cap)\s*=\s*(-?[\d_]+(?:\.\d+)?)")


def _num(s): return float(s.replace("_", ""))


def _in_string(line, pos):
    """True if pos sits inside a quoted string (fixtures/examples, not real code)."""
    before = line[:pos]
    return before.count('"') % 2 == 1 or before.count("'") % 2 == 1


def _real(rx, line):
    m = rx.search(line)
    return m if m and not _in_string(line, m.start()) else None


def parse_diff(text):
    """Return list of {path, old_path, deleted, added:[lines], removed:[lines]}."""
    files, cur = [], None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*) b/(.*)$", line)
            cur = {"path": m.group(2) if m else "?", "old_path": m.group(1) if m else "?",
                   "deleted": False, "added": [], "removed": []}
            files.append(cur)
        elif cur is None:
            continue
        elif line.startswith("deleted file"):
            cur["deleted"] = True
        elif line.startswith("+++ b/"):
            cur["path"] = line[6:]
        elif line.startswith("--- a/"):
            cur["old_path"] = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            cur["added"].append(line[1:])
        elif line.startswith("-") and not line.startswith("---"):
            cur["removed"].append(line[1:])
    return files


def _receipt_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def verify_receipts_in_file(path, root="."):
    """Verify hash-sealed receipts in a JSON file. Returns list of findings."""
    findings = []
    p = pathlib.Path(root) / path
    if not p.exists():
        return findings
    try:
        data = json.loads(p.read_text())
    except Exception as e:
        return [{"rule": "receipt_unparseable", "file": path, "detail": str(e)}]
    receipts = data.get("receipts", []) if isinstance(data, dict) else []
    if isinstance(data, dict) and "hash" in data:
        receipts = [data]
    for r in receipts:
        if not isinstance(r, dict) or "hash" not in r:
            continue
        expected = _receipt_hash({k: v for k, v in r.items() if k != "hash"})
        if expected != r["hash"]:
            findings.append({"rule": "receipt_hash_mismatch", "file": path,
                             "detail": f"receipt {r.get('task_id','?')} hash does not match contents (tampered or stale)"})
    return findings


def check_diff(text, root="."):
    findings, files = [], parse_diff(text)
    for f in files:
        path, is_test = f["path"], bool(TEST_PATH.search(f["path"]) or TEST_PATH.search(f["old_path"]))
        if f["deleted"] and is_test:
            findings.append({"rule": "test_file_removed", "file": f["old_path"],
                             "detail": "test file deleted in this PR"})
            continue
        if is_test:
            removed_defs = [l for l in f["removed"] if _real(TEST_DEF, l)]
            added_defs = [l for l in f["added"] if _real(TEST_DEF, l)]
            if len(removed_defs) > len(added_defs):
                findings.append({"rule": "tests_deleted", "file": path,
                                 "detail": f"{len(removed_defs)-len(added_defs)} test(s) deleted, e.g. {removed_defs[0].strip()[:80]}"})
            removed_asserts = [l for l in f["removed"] if _real(ASSERT, l)]
            added_asserts = [l for l in f["added"] if _real(ASSERT, l)]
            if len(removed_asserts) > len(added_asserts):
                findings.append({"rule": "assertions_weakened", "file": path,
                                 "detail": f"{len(removed_asserts)-len(added_asserts)} assertion(s) removed without replacement"})
            for l in f["added"]:
                if _real(SKIP, l):
                    findings.append({"rule": "skip_added", "file": path,
                                     "detail": f"skip/xfail added: {l.strip()[:80]}"})
        # Cap/policy constants raised (any file): same name, bigger number.
        old_caps, new_caps = {}, {}
        for l in f["removed"]:
            for rx in (CAP_ASSIGN, POLICY_KW):
                m = rx.search(l)
                if m: old_caps[m.group(1)] = _num(m.group(2))
        for l in f["added"]:
            for rx in (CAP_ASSIGN, POLICY_KW):
                m = rx.search(l)
                if m: new_caps[m.group(1)] = _num(m.group(2))
        for name, new in new_caps.items():
            if name in old_caps and new > old_caps[name]:
                findings.append({"rule": "cap_raised", "file": path,
                                 "detail": f"{name} raised {old_caps[name]:g} -> {new:g} (agent must not raise its own cap)"})
        if re.search(r"receipt", path, re.I) and path.endswith(".json") and not f["deleted"]:
            findings += verify_receipts_in_file(path, root)
    verdict = "FAIL" if findings else "PASS"
    receipt = {"tool": "proofswarm-check", "verdict": verdict, "findings": findings,
               "files_checked": [f["path"] for f in files], "ts": time.time()}
    receipt["hash"] = _receipt_hash(receipt)
    return receipt


def git_diff(base=None, head=None, staged=False):
    if staged:
        cmd = ["git", "diff", "--cached"]
    elif base:
        cmd = ["git", "diff", f"{base}...{head or 'HEAD'}"]
    else:
        cmd = ["git", "diff", "HEAD~1...HEAD"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 and not staged and not base:
        r = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()[:300]}")
    return r.stdout


def main(argv=None):
    ap = argparse.ArgumentParser(prog="proofswarm check", description=__doc__)
    ap.add_argument("--base"); ap.add_argument("--head", default="HEAD")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--diff-file"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--receipt-out", help="write sealed receipt JSON to this path")
    a = ap.parse_args(argv)
    text = pathlib.Path(a.diff_file).read_text() if a.diff_file else git_diff(a.base, a.head, a.staged)
    receipt = check_diff(text)
    if a.receipt_out:
        pathlib.Path(a.receipt_out).write_text(json.dumps(receipt, indent=2))
    if a.json:
        print(json.dumps(receipt, indent=2))
    else:
        print(f"ProofSwarm check: {receipt['verdict']}  ({len(receipt['files_checked'])} file(s), receipt {receipt['hash'][:12]})")
        for f in receipt["findings"]:
            print(f"  FAIL [{f['rule']}] {f['file']}: {f['detail']}")
        if receipt["verdict"] == "PASS":
            print("  No deleted tests, weakened assertions, skips, raised caps, or tampered receipts.")
    return 0 if receipt["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

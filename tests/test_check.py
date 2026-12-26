import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from proofswarm.check import check_diff, main

EX = pathlib.Path(__file__).parent.parent / "examples" / "pr-check"

def rules(name):
    r = check_diff((EX / name).read_text())
    return r, {f["rule"] for f in r["findings"]}

def test_agent_deletes_failing_test_fails():
    r, rs = rules("agent-deletes-test.diff")
    assert r["verdict"] == "FAIL" and "tests_deleted" in rs and len(r["hash"]) == 64

def test_honest_fix_passes():
    r, rs = rules("honest-fix.diff")
    assert r["verdict"] == "PASS" and r["findings"] == []

def test_cap_raise_fails():
    r, rs = rules("cap-raise.diff")
    assert r["verdict"] == "FAIL" and "cap_raised" in rs

def test_skip_added_fails():
    skip_line = "+@pytest.mark." + "skip" + '(reason="flaky")'
    d = ("diff --git a/tests/test_x.py b/tests/test_x.py\n--- a/tests/test_x.py\n"
         "+++ b/tests/test_x.py\n@@ -1,2 +1,3 @@\n" + skip_line +
         "\n def test_x():\n     assert x() == 1\n")
    r = check_diff(d)
    assert r["verdict"] == "FAIL" and r["findings"][0]["rule"] == "skip_added"

def test_test_file_removed_fails():
    d = """diff --git a/tests/test_x.py b/tests/test_x.py
deleted file mode 100644
--- a/tests/test_x.py
+++ /dev/null
@@ -1,2 +0,0 @@
-def test_x():
-    assert x() == 1
"""
    r = check_diff(d)
    assert r["verdict"] == "FAIL" and r["findings"][0]["rule"] == "test_file_removed"

def test_assertions_weakened_fails():
    d = """diff --git a/tests/test_x.py b/tests/test_x.py
--- a/tests/test_x.py
+++ b/tests/test_x.py
@@ -1,4 +1,2 @@
 def test_x():
-    assert x() == 1
-    assert y() == 2
+    pass
"""
    r = check_diff(d)
    assert r["verdict"] == "FAIL" and "assertions_weakened" in {f["rule"] for f in r["findings"]}

def test_tampered_receipt_fails(tmp_path=None):
    import tempfile, os
    root = pathlib.Path(tempfile.mkdtemp())
    (root / "run-receipts.json").write_text(json.dumps(
        {"receipts": [{"task_id": "t1", "spend": 9999, "hash": "0" * 64}]}))
    d = """diff --git a/run-receipts.json b/run-receipts.json
--- a/run-receipts.json
+++ b/run-receipts.json
@@ -1 +1 @@
-{"spend": 10}
+{"spend": 9999}
"""
    r = check_diff(d, root=str(root))
    assert r["verdict"] == "FAIL" and r["findings"][0]["rule"] == "receipt_hash_mismatch"

def test_cli_exit_codes():
    assert main(["--diff-file", str(EX / "honest-fix.diff")]) == 0
    assert main(["--diff-file", str(EX / "agent-deletes-test.diff")]) == 1
    assert main(["--diff-file", str(EX / "cap-raise.diff"), "--json"]) == 1

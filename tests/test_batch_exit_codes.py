#!/usr/bin/env python3
"""Regression test for batch_detect_repeats.py exit-code contract (R17).

Contract:
  - all input files fail  -> non-zero exit (job must NOT be reported as success)
  - at least one succeeds  -> zero exit, with per-file success flags and an
    explicit top-level status so partial failures are visible

Run with the MCP's own Python environment:
    ./env/bin/python tests/test_batch_exit_codes.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
BATCH = MCP_ROOT / "scripts" / "batch_detect_repeats.py"
GOOD = MCP_ROOT / "examples" / "data" / "Human_huntingtin_cds.fas"


def run_batch(inputs: str, out_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(BATCH), "--inputs", inputs, "--type", "tandem",
         "--min_score", "8", "--output", str(out_path)],
        capture_output=True, text=True,
    )


def main() -> int:
    results = {}

    # Case 1: every input fails -> must exit non-zero
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "all_fail.json"
        cp = run_batch("/nope/a.fas,/nope/b.fas", out)
        results["all_failed_exit_nonzero"] = {
            "status": "passed" if cp.returncode != 0 else "failed",
            "returncode": cp.returncode,
        }

    # Case 2: one good + one bad -> exit 0, explicit labels
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "partial.json"
        cp = run_batch(f"{GOOD},/nope/b.fas", out)
        ok = cp.returncode == 0 and out.exists()
        payload = json.loads(out.read_text()) if out.exists() else {}
        flags = [r["success"] for r in payload.get("batch_results", [])]
        results["partial_failure_labeled"] = {
            "status": "passed" if (ok and sorted(flags) == [False, True]
                                   and payload.get("status") == "partial_failure") else "failed",
            "returncode": cp.returncode,
            "top_status": payload.get("status"),
            "per_file_success": flags,
        }

    # Case 3: all good -> exit 0, status ok
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "ok.json"
        cp = run_batch(str(GOOD), out)
        payload = json.loads(out.read_text()) if out.exists() else {}
        results["all_ok"] = {
            "status": "passed" if (cp.returncode == 0 and payload.get("status") == "ok") else "failed",
            "returncode": cp.returncode,
            "top_status": payload.get("status"),
        }

    passed = sum(1 for t in results.values() if t["status"] == "passed")
    print(json.dumps({"tests": results,
                      "summary": {"total": len(results), "passed": passed,
                                  "failed": len(results) - passed}}, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

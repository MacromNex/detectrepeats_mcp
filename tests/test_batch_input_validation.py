#!/usr/bin/env python3
"""Regression test for empty / blank batch input handling (BUG-G).

Before the fix, an empty input list degenerated into a single phantom path "."
(Path("") == "."), so:
  - the CLI reported the misleading "all 1 input file(s) failed", and
  - the MCP tool returned {"status": "submitted"} and created a job destined to fail.

Contract:
  - CLI  : an empty/blank --inputs list -> non-zero exit + "no input files" on stderr
  - MCP  : submit_batch_repeat_detection([]) or [""] -> status "error" (no job created)

Run with the MCP's own Python environment:
    ./env/bin/python tests/test_batch_input_validation.py
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MCP_ROOT))

BATCH = MCP_ROOT / "scripts" / "batch_detect_repeats.py"
GOOD = MCP_ROOT / "examples" / "data" / "Human_huntingtin_cds.fas"


def cli(inputs):
    return subprocess.run([sys.executable, str(BATCH), "--inputs", inputs, "--type", "tandem",
                           "--output", "/tmp/_bv.json"], capture_output=True, text=True)


async def mcp_cases():
    from fastmcp import Client
    from src.server import mcp
    out = {}
    async with Client(mcp) as c:
        for label, files in (("empty_list", []), ("blank_string", [""]), ("blank_spaces", ["   "])):
            r = await c.call_tool("submit_batch_repeat_detection", {"input_files": files})
            out[label] = {"status": r.data.get("status"), "has_job": "job_id" in r.data}
        r = await c.call_tool("submit_batch_repeat_detection", {"input_files": [str(GOOD)]})
        out["valid_list"] = {"status": r.data.get("status"), "has_job": "job_id" in r.data}
    return out


def main() -> int:
    results = {}
    results["cli_empty"] = (lambda cp: {"status": "passed" if cp.returncode != 0 and "no input files" in cp.stderr else "failed", "rc": cp.returncode})(cli(""))
    results["cli_all_blank"] = (lambda cp: {"status": "passed" if cp.returncode != 0 and "no input files" in cp.stderr else "failed", "rc": cp.returncode})(cli(",,"))
    for k, v in asyncio.run(mcp_cases()).items():
        if k == "valid_list":
            results["mcp_valid_list_submits"] = {"status": "passed" if v["status"] == "submitted" and v["has_job"] else "failed", "mcp_status": v["status"], "has_job": v["has_job"]}
        else:
            results[f"mcp_{k}_rejected"] = {"status": "passed" if v["status"] == "error" and not v["has_job"] else "failed", "mcp_status": v["status"], "has_job": v["has_job"]}

    passed = sum(1 for t in results.values() if t["status"] == "passed")
    print(json.dumps({"tests": results,
                      "summary": {"total": len(results), "passed": passed,
                                  "failed": len(results) - passed}}, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

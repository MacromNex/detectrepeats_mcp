#!/usr/bin/env python3
"""Automated integration test runner for the DetectRepeats MCP server.

Run with the MCP's own Python environment:
    ./env/bin/python tests/run_integration_tests.py
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

MCP_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(MCP_ROOT))

from fastmcp import Client  # noqa: E402
from src.server import mcp  # noqa: E402

HUNTINGTIN_FASTA = str(MCP_ROOT / "examples" / "data" / "Human_huntingtin_cds.fas")
JOB_POLL_INTERVAL_SECONDS = 1
JOB_POLL_MAX_ATTEMPTS = 120  # R job takes ~7-26s; allow headroom on a loaded host


async def wait_for_job(client: Client, job_id: str) -> dict[str, Any]:
    for _ in range(JOB_POLL_MAX_ATTEMPTS):
        status = await client.call_tool("get_job_status", {"job_id": job_id})
        if status.data["status"] in ("completed", "failed", "cancelled"):
            return status.data
        await asyncio.sleep(JOB_POLL_INTERVAL_SECONDS)
    return {"status": "timeout"}


async def run_tests() -> dict[str, Any]:
    results: dict[str, Any] = {}

    async with Client(mcp) as client:
        tools = await client.list_tools()
        results["tool_listing"] = {
            "status": "passed" if len(tools) == 9 else "failed",
            "found": len(tools),
            "names": sorted(t.name for t in tools),
        }

        r = await client.call_tool(
            "detect_tandem_repeats", {"input_file": HUNTINGTIN_FASTA, "min_score": 8}
        )
        results["sync_tool_detect_tandem_repeats"] = {
            "status": "passed" if r.data.get("num_repeats_found") == 1 else "failed",
            "output": r.data,
        }

        r = await client.call_tool(
            "detect_tandem_repeats", {"input_file": "/nonexistent/file.fasta"}
        )
        results["sync_tool_error_handling"] = {
            "status": "passed" if r.data.get("status") == "error" else "failed",
            "output": r.data,
        }

        submit = await client.call_tool(
            "submit_batch_repeat_detection",
            {
                "input_files": [HUNTINGTIN_FASTA],
                "repeat_type": "tandem",
                "job_name": "integration_test",
            },
        )
        job_id = submit.data["job_id"]
        final_status = await wait_for_job(client, job_id)
        result = await client.call_tool("get_job_result", {"job_id": job_id})
        results["submit_workflow"] = {
            "status": "passed" if final_status.get("status") == "completed" else "failed",
            "final_status": final_status,
            "result": result.data,
        }

        jobs = await client.call_tool("list_jobs", {})
        results["job_listing"] = {
            "status": "passed" if jobs.data.get("status") == "success" else "failed",
            "output": jobs.data,
        }

    return results


def main() -> int:
    results = asyncio.run(run_tests())

    total = len(results)
    passed = sum(1 for t in results.values() if t["status"] == "passed")
    summary = {
        "test_date": datetime.now().isoformat(),
        "server_path": str(MCP_ROOT / "src" / "server.py"),
        "tests": results,
        "summary": {
            "total_tests": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": f"{passed / total * 100:.1f}%" if total else "N/A",
        },
    }

    report = json.dumps(summary, indent=2, default=str)
    print(report)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

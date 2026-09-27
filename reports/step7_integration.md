# Step 7: Integration Test Results

## Test Information
- **Test Date**: 2026-09-27
- **Server Name**: DetectRepeats-MCP-Server
- **Server Path**: `src/server.py`
- **Environment**: `./env` (Python 3.10, fastmcp 4.0.10) + `./env_r` (R 4.3, DECIPHER)

## Test Results Summary

| Test Category | Status | Notes |
|---|---|---|
| Server Startup / Pre-flight | ✅ Passed | Syntax check, import, 9 tools listed |
| Claude Code Installation | ✅ Passed | `claude mcp add` + `claude mcp list` → Connected |
| Gemini CLI Installation | ✅ Passed | Registered in `~/.gemini/settings.json` → Connected |
| Sync Tools | ✅ Passed | All 3 tools verified on real data |
| Submit API (submit/status/result/log) | ✅ Passed | Full workflow verified |
| Job Management (list/cancel) | ✅ Passed (after fix) | Found and fixed a cancel/status race condition |
| Batch Processing | ✅ Passed | Multi-file and partial-failure cases verified |
| Error Handling | ✅ Passed | Invalid file paths and invalid job IDs return structured errors |

## Detailed Results

### Pre-flight Validation
- `python -m py_compile src/server.py` — OK
- `from src.server import mcp` — OK
- Tool listing (via `await mcp.list_tools()`) — 9 tools found:
  `get_job_status`, `get_job_result`, `get_job_log`, `cancel_job`, `list_jobs`,
  `detect_tandem_repeats`, `detect_interspersed_repeats`,
  `compare_repeat_accuracy_settings`, `submit_batch_repeat_detection`

**Note on tooling docs mismatch**: the generic Step 7 playbook's example commands
(`mcp.list_tools()` returning a dict, `mcp.call_tool(name, args)` as sync calls)
do not match this project's installed `fastmcp` version (4.0.10), which exposes
an **async** API (`await mcp.list_tools()` returns a list of `Tool` objects;
tool calls go through `fastmcp.Client`). All testing in this report used the
actual async API. See `tests/run_integration_tests.py` for a working example.

### Claude Code Installation
- **Status**: ✅ Passed
- **Command**: `claude mcp add DetectRepeats-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py`
- **Verification**: `claude mcp list` → `DetectRepeats-MCP-Server: ... ✔ Connected`
- **Scope**: Local config (project-scoped, private to this project directory)

### Gemini CLI Installation
- **Status**: ✅ Passed
- **Method**: Added a `DetectRepeats-MCP-Server` entry to `~/.gemini/settings.json` `mcpServers` (additive edit, existing entries untouched)
- **Verification**: `gemini mcp list` → `✓ DetectRepeats-MCP-Server: ... Connected`

### Sync Tools
- **Status**: ✅ Passed
- **`detect_tandem_repeats`**: on `examples/data/Human_huntingtin_cds.fas` → 1 repeat found, `NumCopies=14`, `Score≈50.2` (the known CAG/glutamine expansion). Runtime < 1s.
- **`detect_interspersed_repeats`**: on `examples/data/yeast_chr1.fasta` (230 KB chromosome) → 6 repeat pairs found. Runtime ≈4.6s.
- **`compare_repeat_accuracy_settings`**: on the huntingtin CDS → 4-row comparison table (default, `useEmpirical` off, `correctBackground` off, higher-accuracy search), scores differ as expected (50.2 / 35.4 / 24.9 / 49.5).
- **Error handling**: `detect_tandem_repeats` with `/nonexistent/file.pdb` → `{"status": "error", "error": "Input file not found: ..."}`, no crash/traceback leaked.

### Submit API
- **Status**: ✅ Passed
- **Workflow tested**: `submit_batch_repeat_detection` → `get_job_status` (running → completed) → `get_job_result` → `get_job_log` → `list_jobs`.
- All steps returned correctly structured responses. Verified with the server process kept alive for the duration of the job (see Known Issue #1 below for why this matters).

### Batch Processing
- **Status**: ✅ Passed
- Multi-file batch (huntingtin + yeast chromosome, tandem) — both processed, aggregated into one `output.json`.
- **Partial failure**: batch with one valid file + one nonexistent path — job-level status is `completed`, with a per-file `success: false` and the underlying R error message captured in that file's entry. The batch driver does not fail the whole job for one bad input, which is the correct behavior for a multi-file scan.

### Job Management (cancel/list)
- **Status**: ✅ Passed, after a fix (see Issues Found & Fixed #1)
- `get_job_status`/`get_job_log`/`cancel_job` on an unknown job ID all return structured `{"status": "error", ...}` responses.
- `cancel_job` on a running job now correctly leaves the final status as `cancelled` (previously raced with the job thread and got overwritten to `failed`).

### Error Handling
- **Status**: ✅ Passed
- **Scenarios tested**: nonexistent input file (sync tools), nonexistent job ID (all job-management tools), partial-failure batch, cancelling a running job.
- All error paths return structured JSON (`status`, `error`) rather than raising uncaught exceptions to the client.

---

## Issues Found & Fixed

### Issue #001: `cancel_job` race condition overwrites status to `failed`
- **Description**: `cancel_job()` in `src/jobs/manager.py` sends `SIGTERM` and writes `status: "cancelled"` to the job's metadata. But the background thread running the job is still blocked in `process.wait()`; once the terminated process exits with code `-15`, that thread's own completion handler treats it as a non-zero exit and overwrites the metadata to `status: "failed"`, discarding the `cancelled` status. Observed via `list_jobs` reporting a just-cancelled job as `failed`.
- **Severity**: Medium (user-visible incorrect job status after a documented operation — `cancel_job`)
- **Fix Applied**: The job thread now re-checks the on-disk status after `process.wait()` returns; if it is already `cancelled`, the thread skips overwriting `status`/`completed_at`.
- **File Modified**: `src/jobs/manager.py`
- **Verified**: ✅ Yes — re-ran the cancel scenario; final status is `cancelled` with a correct `completed_at` timestamp. Regression-tested normal completion and script-level failure paths to confirm they still report `completed`/`failed` correctly.

## Known Issues (not fixed — design limitations, documented for awareness)

### Known Issue #1: No job-state reconciliation across server restarts
- **Description**: Job status is tracked by an in-process daemon thread that calls `process.wait()` on the spawned subprocess. If the MCP server process itself is restarted or killed while a job is running, the subprocess is orphaned (reparented to init) and keeps running to completion, but nothing ever updates that job's `metadata.json` — it stays `"running"` forever, even though `output.json` and `job.log` are written correctly to disk.
- **Impact**: Only matters if the MCP server process is restarted mid-job (e.g., client reconnect, crash, `claude mcp` config reload). Normal single-session usage (server stays alive for the life of the Claude Code / Gemini CLI session) is unaffected — this was confirmed working correctly in all tests above.
- **Not fixed**: out of scope for this testing pass — would require persisting a PID/output-file check on startup to reconcile orphaned jobs, which is a larger design change than the bug found above.

### Known Issue #2: `DetectRepeats(type="tandem")` runtime scales poorly on chromosome-scale input
- **Description**: Tandem repeat detection on the 9 KB huntingtin CDS completes in under a second, but on the 230 KB yeast chromosome it took **several minutes** — much slower than `detect_interspersed_repeats` on the same file (~4.6s), which uses the more efficient `FindSynteny`-based approach. This matches previously observed behavior (see prior session notes on tandem repeat runtime scaling).
- **Impact**: Users submitting `submit_batch_repeat_detection(repeat_type="tandem")` on chromosome-scale sequences should expect multi-minute runtimes per file; this is inherent to the underlying `DECIPHER::DetectRepeats(type="tandem")` algorithm, not an MCP-layer bug.
- **Not fixed**: not an MCP bug — documented in `tests/test_prompts.md` so it isn't mistaken for a hang during manual testing.

---

## Summary

| Metric | Value |
|---|---|
| Total Tests | 8 categories (5 automated in `tests/run_integration_tests.py`, 3 manual/CLI) |
| Passed | 8 |
| Failed | 0 |
| Bugs Found | 1 (fixed) |
| Known Limitations Documented | 2 |
| Ready for Production | ✅ Yes, for single-session usage (see Known Issue #1 for the restart caveat) |

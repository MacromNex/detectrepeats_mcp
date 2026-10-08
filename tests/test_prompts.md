# DetectRepeats MCP — Test Prompts

Manual test prompts for exercising `DetectRepeats-MCP-Server` from Claude Code
or Gemini CLI. Paths are relative to the repository root (`detectrepeats_mcp/`).

## Tool Discovery

1. "What tools are available from DetectRepeats-MCP-Server? List them with descriptions."
2. "Explain how to use `detect_tandem_repeats`, including all parameters."

## Sync Tools

3. "Use `detect_tandem_repeats` on `examples/data/Human_huntingtin_cds.fas` and show the results."
   Expect one repeat region, `NumCopies=14`, `Score≈50.2` (the CAG/glutamine expansion).
4. "Use `detect_interspersed_repeats` on `examples/data/yeast_chr1.fasta`."
   Expect 6 repeat pairs, completes in a few seconds.
5. "Run `compare_repeat_accuracy_settings` on `examples/data/Human_huntingtin_cds.fas` and summarize how each setting changes the score."
6. "Try running `detect_tandem_repeats` with input_file `/nonexistent/file.fasta`."
   Expect a structured `{"status": "error", "error": "Input file not found: ..."}`, not a crash.

## Submit API (background jobs)

7. "Submit a batch repeat detection job for `examples/data/Human_huntingtin_cds.fas` and `examples/data/yeast_chr1.fasta` with repeat_type=tandem."
   Note: tandem detection on the full yeast chromosome takes a few minutes — this is expected (see Known Issues in `reports/step7_integration.md`).
8. "Check the status of job `<job_id>`."
9. "Get the results for job `<job_id>` once it's completed."
10. "Show me the last 20 lines of logs for job `<job_id>`."
11. "List all jobs and their status."
12. "Cancel job `<job_id>` while it's still running, then check its status again." Expect final status `cancelled`, not `failed`.

## Batch / Partial Failure

13. "Submit a batch job with `examples/data/Human_huntingtin_cds.fas` and a bad path `/nonexistent/bad.fasta`, repeat_type=tandem."
   Expect the job to complete overall, with per-file `success: true/false` inside the result — the bad file's entry reports an error but does not fail the whole batch.

## End-to-End Scenario

14. "Analyze `examples/data/Human_huntingtin_cds.fas` for tandem repeats, then compare accuracy settings on the same file, and summarize what the huntingtin CAG repeat's score tells us."
15. "Submit an interspersed repeat scan of `examples/data/yeast_chr1.fasta` as a batch job. While it runs, poll its status every few seconds until it completes, then report the top-scoring repeat pair."

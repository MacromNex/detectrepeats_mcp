# DetectRepeats MCP

**Tandem and interspersed repeat detection in biological sequences with DECIPHER via Docker**

An MCP (Model Context Protocol) server built on `DetectRepeats()` from the [DECIPHER](http://DECIPHER.codes) R/Bioconductor package. It finds approximate copies of a sequence pattern that likely arose from duplication and reports a background-corrected significance score for each repeat:
- Detect tandem (contiguous) repeats, e.g. the CAG expansion in human huntingtin
- Detect interspersed (dispersed) repeats on the same or opposite strand via synteny
- Compare scoring and search-accuracy settings (`useEmpirical`, `correctBackground`, ...) on the same input
- Scan multiple FASTA files in one background job with full job tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/detectrepeats_mcp:latest
claude mcp add detectrepeats -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/detectrepeats_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/detectrepeats_mcp.git
cd detectrepeats_mcp
docker build -t detectrepeats_mcp:latest .
claude mcp add detectrepeats -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` detectrepeats_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
The image bundles both the Python server env and the R/Bioconductor env with DECIPHER compiled in.

**Requirements:**
- Docker
- Claude Code installed
- Git (for Approach 2, to clone the repository)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'detectrepeats' in the output
```

In Claude Code, you can now use all 9 DetectRepeats tools:
- `detect_tandem_repeats` — Detect tandem (contiguous) repeats in a FASTA file (synchronous)
- `detect_interspersed_repeats` — Detect interspersed (dispersed) repeats in a DNA FASTA file (synchronous)
- `compare_repeat_accuracy_settings` — Compare DetectRepeats scoring/accuracy settings on the same input (synchronous)
- `submit_batch_repeat_detection` — Submit repeat detection across multiple FASTA files for background processing
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local setup with the Python and R/Bioconductor environments (alternative to Docker)
  - Verified use cases, example scripts, and demo data
  - MCP server tools and installation in Claude Code and Gemini CLI
  - Installed packages and directory structure
  - Known installation issues and notes on supported input types

---

## Usage Examples

Once registered, you can use the DetectRepeats tools directly in Claude Code. Here are some common workflows:

### Example 1: Tandem Repeat Detection

```
I have a DNA sequence in /path/to/huntingtin_cds.fasta. Can you use detect_tandem_repeats to find tandem repeats with a minimum score of 8, save the results to /path/to/results/tandem.json, and report the repeat positions, copy numbers, and scores?
```

### Example 2: Interspersed Repeat Detection

```
Use detect_interspersed_repeats on the chromosome sequence in /path/to/chr1.fasta to find dispersed repeats on either strand, and summarize the highest-scoring repeats.
```

### Example 3: Batch Processing

```
I have several FASTA files in /path/to/sequences/. Can you submit them all for tandem repeat detection using submit_batch_repeat_detection, track the job with get_job_status, and summarize the per-file results from get_job_result when it completes?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**Tandem detection on a large sequence seems to hang?**
- `DetectRepeats(type="tandem")` scales poorly with length: a ~9 kb gene finishes in under a second, but a ~230 kb chromosome can take several minutes. Use `submit_batch_repeat_detection` for chromosome-scale input.

**Interspersed detection fails on a protein sequence?**
- Only tandem detection supports protein input. Interspersed detection requires DNA/RNA sequences.

**Job stuck in "running" after a reconnect?**
- Job status is tracked by the running server process. If the server restarts mid-job (e.g. Claude Code reconnects), the job status is not updated. Keep the session open until batch jobs finish.

---

## License

Based on [DECIPHER](http://DECIPHER.codes) (R/Bioconductor) — GPL-3

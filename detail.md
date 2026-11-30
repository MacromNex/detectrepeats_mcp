# DetectRepeats MCP

MCP tool for structural repeat detection in biological sequences, built on
`DetectRepeats()` from **DECIPHER**, an R/Bioconductor package for
curating, analyzing, and manipulating biological sequences.

`DetectRepeats` identifies approximate copies of a sequence pattern that
likely arose from a duplication event and share a common ancestor:

- **Tandem repeats** — contiguous approximate copies (e.g. the CAG expansion
  in the human huntingtin gene).
- **Interspersed repeats** — dispersed approximate copies on the same or
  opposite strand, found via synteny.

It reports a background-corrected, empirically-informed significance score
for each repeat and exposes several parameters (`useEmpirical`,
`correctBackground`, `maxFailures`, `maxShifts`) that trade search
thoroughness for accuracy.

> **Note:** Unlike most MCPs in this repository, the underlying tool is
> **R code, not Python**. `DetectRepeats` lives in the DECIPHER R package
> (cloned into `repo/DECIPHER`), so this MCP uses an R environment
> (`./env_r`) to run the tool, alongside the usual Python environment
> (`./env`) for the MCP server layer. There is no Python port of DECIPHER.

## Table of Contents
- [Quick Start](#quick-start)
- [Examples](#verified-use-cases)
- [MCP Server](#mcp-server)
  - [Available Tools](#available-tools)
  - [Installing in Claude Code](#installing-in-claude-code)
  - [Installing in Gemini CLI](#installing-in-gemini-cli)
- [Installed Packages](#installed-packages)
- [Directory Structure](#directory-structure)
- [Troubleshooting](#troubleshooting)

## Quick Start

### Prerequisites

- Conda or Mamba (mamba recommended for faster installation)
- Python 3.10 (for the MCP server)
- R 4.3 (for DECIPHER/DetectRepeats) — installed via conda, not the system R
- A C compiler (installed via conda as `c-compiler`) to build DECIPHER's C sources

### Installation

The following commands were tested and verified to work:

```bash
cd detectrepeats_mcp

# Step 1: Main MCP environment (Python 3.10)
mamba create -p ./env python=3.10 pip -y
./env/bin/pip install loguru click pandas numpy tqdm biopython
./env/bin/pip install --force-reinstall --no-cache-dir fastmcp

# Step 2: R environment with Bioconductor runtime dependencies
mamba create -p ./env_r -c conda-forge -c bioconda \
    r-base=4.3 bioconductor-biostrings bioconductor-s4vectors bioconductor-iranges \
    bioconductor-xvector r-dbi r-rsqlite r-matrix -y

# Step 3: C compiler toolchain, needed to compile DECIPHER's src/*.c
mamba install -p ./env_r -c conda-forge c-compiler make -y

# Step 4: Clone DECIPHER source (R/Bioconductor) and build it.
# `mamba run` puts ./env_r/bin on PATH so the conda compiler wrapper is found.
mkdir -p repo
git clone --depth 1 https://git.bioconductor.org/packages/DECIPHER repo/DECIPHER
mamba run -p ./env_r R CMD INSTALL repo/DECIPHER
```

Or simply run:

```bash
bash quick_setup.sh
```

### Workaround needed

Two things are needed to build DECIPHER from source:

1. **A compiler.** `R CMD INSTALL repo/DECIPHER` fails with
   `x86_64-conda-linux-gnu-cc: command not found` because the bare
   `r-base`/Bioconductor environment does not include a compiler.
   Installing `c-compiler` and `make` from conda-forge into `./env_r`
   (Step 3 above) provides it.
2. **The R environment on `PATH`.** The conda compiler wrapper
   (`x86_64-conda-linux-gnu-cc`) lives in `./env_r/bin`. Calling
   `./env_r/bin/R CMD INSTALL ...` directly does **not** put `./env_r/bin`
   on `PATH`, so the build still fails. Use
   `mamba run -p ./env_r R CMD INSTALL ...` (as in Step 4) or activate the
   environment first.

The `repo/DECIPHER` source must be cloned before building (Step 4 above);
`bash quick_setup.sh` performs this clone as well.

3. **The `GenomeInfoDbData` data package.** The
   `bioconductor-genomeinfodbdata` conda package ships an empty placeholder and
   downloads the real data from bioconductor.org in its post-link script. On a
   slow or unstable connection that download can be interrupted, leaving
   `library(DECIPHER)` failing with `there is no package called
   'GenomeInfoDbData'`. Re-install the package (with the environment active)
   until the data package installs cleanly, and verify with
   `./env_r/bin/Rscript -e 'requireNamespace("GenomeInfoDbData")'`.

### Verifying the install

```bash
./env_r/bin/Rscript -e '
suppressMessages(library(DECIPHER))
fas <- system.file("extdata", "Human_huntingtin_cds.fas.gz", package="DECIPHER")
dna <- readDNAStringSet(fas)
print(DetectRepeats(dna, verbose=FALSE))
'
```

Expected output: one tandem repeat region (`Score` ≈ 50.2) in the
huntingtin CDS, corresponding to the CAG/glutamine repeat.

## Verified Use Cases

| Script | Description | Example Command |
|--------|-------------|-----------------|
| `examples/use_case_1_tandem_repeat_detection.py` | Detect tandem (contiguous) repeats in a DNA sequence | `./env/bin/python examples/use_case_1_tandem_repeat_detection.py --input examples/data/Human_huntingtin_cds.fas` |
| `examples/use_case_2_interspersed_repeat_detection.py` | Detect interspersed (dispersed) repeats via synteny | `./env/bin/python examples/use_case_2_interspersed_repeat_detection.py --input examples/data/yeast_chr1.fasta` |
| `examples/use_case_3_empirical_accuracy_tuning.py` | Compare `useEmpirical` / `correctBackground` / search-accuracy settings | `./env/bin/python examples/use_case_3_empirical_accuracy_tuning.py --input examples/data/Human_huntingtin_cds.fas` |

Each Python script is a thin CLI wrapper (argument parsing + subprocess
call) around a same-named R worker script in `scripts/`, which does the
actual `DetectRepeats()` call using `./env_r/bin/Rscript`.

### Demo Data

| File | Description | Used By |
|------|-------------|---------|
| `examples/data/Human_huntingtin_cds.fas` | Human huntingtin CDS; contains the canonical CAG/glutamine tandem repeat from DECIPHER's own `DetectRepeats` example | `detect_tandem_repeats`, `compare_repeat_accuracy_settings`, use case 1 & 3 |
| `examples/data/yeast_chr1.fasta` | Yeast chromosome 1 (230,208 bp), exported from DECIPHER's bundled `yeastSEQCHR1` dataset | `detect_interspersed_repeats`, use case 2 |

### Example 1: Tandem Repeat Detection

**Goal:** Find the CAG/glutamine repeat expansion in the human huntingtin gene CDS.

**Using Script:**
```bash
./env_r/bin/Rscript --version  # sanity check env_r is set up, then:
./env/bin/python examples/use_case_1_tandem_repeat_detection.py \
  --input examples/data/Human_huntingtin_cds.fas --output tandem_repeats.csv
```

**Using MCP (in Claude Code):**
```
Use detect_tandem_repeats with input_file @examples/data/Human_huntingtin_cds.fas
```

**Expected Output:** 1 tandem repeat region, positions 53–181, 14 copies, `Score ≈ 50.20`.

### Example 2: Interspersed Repeat Detection

**Goal:** Find dispersed (non-contiguous) repeat pairs on yeast chromosome 1 via synteny.

**Using Script:**
```bash
./env/bin/python examples/use_case_2_interspersed_repeat_detection.py \
  --input examples/data/yeast_chr1.fasta --output interspersed_repeats.csv
```

**Using MCP (in Claude Code):**
```
Use detect_interspersed_repeats with input_file @examples/data/yeast_chr1.fasta
```

**Expected Output:** 6 interspersed repeat pairs, scores ≈ 34.7–6604.5 (largest pair: 12,908–25,389 vs 206,649–219,315, `Score ≈ 6604.5`).

### Example 3: Empirical Scoring & Accuracy Tuning

**Goal:** Quantify how `useEmpirical` and `correctBackground` change the repeat score for the same input.

**Using Script:**
```bash
./env/bin/python examples/use_case_3_empirical_accuracy_tuning.py \
  --input examples/data/Human_huntingtin_cds.fas --output accuracy_comparison.csv
```

**Using MCP (in Claude Code):**
```
Use compare_repeat_accuracy_settings with input_file @examples/data/Human_huntingtin_cds.fas
```

**Expected Output:** a 4-row comparison table — `default_empirical_on` (Score 50.20), `empirical_off` (35.44), `no_background_correction` (24.94), `higher_accuracy_search` (49.50).

### Example 4: Batch Processing (multiple files, submit API)

**Goal:** Scan both demo files for tandem repeats in one background job.

**Using MCP (in Claude Code):**
```
Submit batch_repeat_detection for these files (tandem repeats):
- @examples/data/Human_huntingtin_cds.fas
- @examples/data/yeast_chr1.fasta

Then check the job status and get the result once completed.
```

**Expected Output:** one `job_id`; `get_job_result` returns per-file CSVs plus an aggregated summary (1 repeat found in the huntingtin file, 52 in the yeast chromosome).

> This MCP has no `configs/` directory — all tools take parameters
> (`input_file`, `min_score`, etc.) directly as arguments rather than
> through a config file.

## MCP Server

```bash
# With fastmcp CLI (FastMCP 4.x)
./env/bin/fastmcp run src/server.py              # launch the server (stdio)
./env/bin/fastmcp dev inspector src/server.py    # launch with MCP Inspector

# Or directly
./env/bin/python src/server.py
```

### Available Tools

**Sync (fast, < 10 min):**

| Tool | Description | Runtime |
|------|-------------|---------|
| `detect_tandem_repeats` | Detect tandem (contiguous) repeats in a FASTA file | seconds–~2 min |
| `detect_interspersed_repeats` | Detect interspersed (dispersed) repeats via synteny | seconds–~1 min |
| `compare_repeat_accuracy_settings` | Compare `useEmpirical`/`correctBackground`/accuracy settings | seconds |

**Submit (batch processing across multiple files):**

| Tool | Description |
|------|-------------|
| `submit_batch_repeat_detection` | Scan multiple FASTA files for tandem/interspersed repeats in one job |

**Job management:** `get_job_status`, `get_job_result`, `get_job_log`, `cancel_job`, `list_jobs`

See `reports/step6_mcp_tools.md` for full parameter details and examples.

### Installing in Claude Code

```bash
cd detectrepeats_mcp
claude mcp add DetectRepeats-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify
claude mcp list
```

### Installing in Gemini CLI

Add to `~/.gemini/settings.json` under `mcpServers`:

```json
{
  "mcpServers": {
    "DetectRepeats-MCP-Server": {
      "command": "/absolute/path/to/detectrepeats_mcp/env/bin/python",
      "args": ["/absolute/path/to/detectrepeats_mcp/src/server.py"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/detectrepeats_mcp"
      }
    }
  }
}
```

Verify with `gemini mcp list`.

See `reports/step7_integration.md` for the full integration test results and `tests/test_prompts.md` for manual test prompts.

## Installed Packages

Key packages installed in `./env` (Python 3.10):
- fastmcp (unpinned; 4.0.11 in the verified environment)
- loguru, click, pandas, numpy, tqdm, biopython

Key packages in `./env_r` (R 4.3.3):
- bioconductor-biostrings 2.70.1
- bioconductor-s4vectors, bioconductor-iranges, bioconductor-xvector
- bioconductor-genomeinfodb, bioconductor-genomeinfodbdata (biostrings dependency)
- r-dbi, r-rsqlite 2.4.3, r-matrix
- c-compiler / gcc 15.3.0 (build-time only)
- DECIPHER 3.9.4 (built from `repo/DECIPHER`)

## Directory Structure

```
./
├── README.md                 # This file
├── env/                       # Main conda environment (Python 3.10)
├── env_r/                     # R environment (R 4.3 + Bioconductor + DECIPHER)
├── scripts/                   # R worker scripts invoked by examples/*.py and src/server.py
│   ├── detect_tandem_repeats.R
│   ├── detect_interspersed_repeats.R
│   ├── detect_repeats_accuracy_tuning.R
│   └── batch_detect_repeats.py # Batch driver used by submit_batch_repeat_detection
├── src/                        # MCP server
│   ├── server.py
│   ├── utils.py                # Rscript subprocess + CSV parsing helper
│   └── jobs/manager.py         # Background job queue for submit_* tools
├── examples/                  # Use case scripts and demo data
│   ├── use_case_1_tandem_repeat_detection.py
│   ├── use_case_2_interspersed_repeat_detection.py
│   ├── use_case_3_empirical_accuracy_tuning.py
│   └── data/
│       ├── Human_huntingtin_cds.fas   # DECIPHER's own DetectRepeats example (tandem CAG repeat)
│       └── yeast_chr1.fasta           # Exported from DECIPHER's bundled yeastSEQCHR1 dataset
├── reports/
│   ├── step3_environment.md
│   └── step3_use_cases.md
└── repo/
    └── DECIPHER/               # Cloned DECIPHER source (git.bioconductor.org)
```

## Troubleshooting

### Known Issues
- **`x86_64-conda-linux-gnu-cc: command not found`** when running
  `R CMD INSTALL repo/DECIPHER`: the R/Bioconductor conda packages don't
  bundle a compiler. Fix: `mamba install -p ./env_r -c conda-forge c-compiler make -y`
  before installing DECIPHER.
- **`type="interspersed"` requires RSQLite**: already installed via
  `r-rsqlite` in `./env_r`; no extra step needed.

## Notes

- `DetectRepeats` accepts `AAStringSet`, `DNAStringSet`, or `RNAStringSet`
  input. Only `type="tandem"` is supported for protein sequences;
  `"interspersed"`/`"both"` require nucleotide input (uses `FindSynteny`).
- The MCP tools detect the molecule type from the residues instead of assuming
  DNA: nucleotide input (DNA, or RNA with `U` treated as `T`) is analysed as
  DNA, and protein input is accepted by `detect_tandem_repeats` and
  `compare_repeat_accuracy_settings` (tandem only). `detect_interspersed_repeats`
  requires nucleotide input and returns an error for protein sequences.
  Inputs that are neither valid nucleotide nor valid amino-acid sequences,
  empty FASTA files, and non-FASTA files all return a structured error rather
  than a silently truncated result.

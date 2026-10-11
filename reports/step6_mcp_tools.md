# Step 6: MCP Tools Documentation

## Server Information
- **Server Name**: DetectRepeats
- **Server Path**: `src/server.py`
- **Created Date**: 2026-09-27

## Design Note: R, not Python

`DetectRepeats()` is an R/Bioconductor function (DECIPHER package). There is
no importable Python `run_*()` function to wrap, unlike most MCPs in this
repository. Instead, `src/utils.py::run_r_detect_repeats()` shells out to the
R worker scripts in `scripts/*.R` via `./env_r/bin/Rscript` (the same
subprocess pattern already used by `examples/use_case_*.py` in Step 5) and
parses the resulting CSV into a list of dicts for a structured JSON response.

## Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get completed job results |
| `get_job_log` | View job execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

## Sync Tools (Fast Operations < 10 min)

| Tool | Description | Source Script | Est. Runtime |
|------|-------------|----------------|--------------|
| `detect_tandem_repeats` | Detect contiguous (tandem) repeats | `scripts/detect_tandem_repeats.R` | seconds (gene-scale) to ~2 min (chromosome-scale) |
| `detect_interspersed_repeats` | Detect dispersed (interspersed) repeats via synteny | `scripts/detect_interspersed_repeats.R` | seconds to ~1 min |
| `compare_repeat_accuracy_settings` | Compare `useEmpirical`/`correctBackground`/search-accuracy settings | `scripts/detect_repeats_accuracy_tuning.R` | seconds (4x tandem runtime) |

### Tool Details

#### detect_tandem_repeats
- **Description**: Detects contiguous approximate copies of a sequence pattern (e.g. the CAG/glutamine repeat in the human huntingtin gene).
- **Source Script**: `scripts/detect_tandem_repeats.R`
- **Verified**: 1 tandem repeat region found in `examples/data/Human_huntingtin_cds.fas`, positions 53–181, 14 copies, Score ≈ 50.20 (matches Step 5's verified result).

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|--------------|
| input_file | str | Yes | - | Input FASTA file |
| min_score | float | No | 8 | Minimum repeat score to report |
| output_file | str | No | temp file | Path to save the result CSV |

**Example:**
```
Use detect_tandem_repeats with input_file "examples/data/Human_huntingtin_cds.fas"
```

---

#### detect_interspersed_repeats
- **Description**: Detects dispersed approximate copies of a nucleotide sequence on the same or opposite strand.
- **Source Script**: `scripts/detect_interspersed_repeats.R`
- **Verified**: 6 interspersed repeat pairs found in `examples/data/yeast_chr1.fasta` (matches Step 5's verified result).

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|--------------|
| input_file | str | Yes | - | Input FASTA file (DNA) |
| min_score | float | No | 8 | Minimum repeat score to report |
| output_file | str | No | temp file | Path to save the result CSV |

**Example:**
```
Use detect_interspersed_repeats with input_file "examples/data/yeast_chr1.fasta"
```

---

#### compare_repeat_accuracy_settings
- **Description**: Runs tandem detection under 4 configurations to quantify how `useEmpirical`/`correctBackground`/`maxFailures`/`maxShifts` change the score.
- **Source Script**: `scripts/detect_repeats_accuracy_tuning.R`
- **Verified**: matches Step 5's comparison table (default 50.20, empirical off 35.44, no background correction 24.94, higher accuracy 49.50).

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|--------------|
| input_file | str | Yes | - | Input FASTA file |
| min_score | float | No | 8 | Minimum repeat score to report |
| output_file | str | No | temp file | Path to save the comparison CSV |

**Example:**
```
Use compare_repeat_accuracy_settings with input_file "examples/data/Human_huntingtin_cds.fas"
```

---

## Submit Tools (Batch Processing)

| Tool | Description | Source Script | Batch Support |
|------|-------------|----------------|----------------|
| `submit_batch_repeat_detection` | Scan multiple FASTA files for tandem or interspersed repeats | `scripts/batch_detect_repeats.py` | ✅ Yes |

### Tool Details

#### submit_batch_repeat_detection
- **Description**: Runs `detect_tandem_repeats.R` or `detect_interspersed_repeats.R` across a list of input files and aggregates results into one JSON summary. No single use case exceeds the 10-minute sync threshold on its own, but scanning many files (or chromosome-scale input, ~2 min each for tandem) benefits from background execution rather than blocking the caller.
- **Source Script**: `scripts/batch_detect_repeats.py` (new in Step 6; drives the existing R workers per file)
- **Supports Batch**: ✅ Yes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|--------------|
| input_files | List[str] | Yes | - | List of input FASTA file paths (at least one) |
| repeat_type | str | No | "tandem" | "tandem" or "interspersed" |
| min_score | float | No | 8 | Minimum repeat score to report |
| job_name | str | No | auto | Custom job name |

**Example:**
```
Submit batch_repeat_detection for ["examples/data/Human_huntingtin_cds.fas", "examples/data/yeast_chr1.fasta"]
```

**Verified**: submitted a 2-file batch job (tandem, both demo files); job completed with per-file CSVs and an aggregated `output.json` containing 1 repeat (huntingtin) and 52 repeats (yeast chr1) — each file's repeat count/scores matched running the underlying R script directly.

---

## Workflow Examples

### Quick Analysis (Sync)
```
Use detect_tandem_repeats with input_file "examples/data/Human_huntingtin_cds.fas"
→ Returns repeats immediately
```

### Batch Scan (Submit API)
```
1. Submit: submit_batch_repeat_detection with input_files [...]
   → Returns: job_id "abc123"

2. Check: get_job_status with job_id "abc123"
   → Returns: status "running"

3. Result: get_job_result with job_id "abc123"
   → Returns: aggregated per-file results when completed
```

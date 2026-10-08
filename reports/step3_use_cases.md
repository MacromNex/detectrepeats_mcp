# Step 3: Use Cases Report

## Scan Information
- **Scan Date**: 2026-09-27
- **Filter Applied**: structural repeat detection, empirical repeat information, repeat accuracy improvement
- **Language**: R (Bioconductor package DECIPHER; see `reports/step3_environment.md` for why this deviates from the Python-only template)
- **Environment Strategy**: dual, split by language (`./env` Python 3.10 server layer + `./env_r` R 4.3 runtime)

## Source Material Analyzed
- `repo/DECIPHER/man/DetectRepeats.Rd` — function signature, arguments, and the package's own worked examples (huntingtin CDS tandem repeat; yeast chromosome 1 interspersed repeats)
- `repo/DECIPHER/DESCRIPTION` — dependency list
- `repo/DECIPHER/vignettes/RepeatRepeat.Rnw` — referenced vignette (`vignette("RepeatRepeat", package="DECIPHER")`)
- `repo/DECIPHER/inst/extdata/` — bundled demo data

All three use cases below map directly onto the three requested filter
terms and onto `DetectRepeats`'s own documented parameters.

## Use Cases

### UC-001: Tandem Repeat Detection (structural repeat detection)
- **Description**: Detects contiguous approximate copies of a sequence pattern (tandem repeats) in a DNA sequence, e.g. the CAG/glutamine repeat expansion region of the human huntingtin gene.
- **Script Path**: `examples/use_case_1_tandem_repeat_detection.py` (wraps `scripts/detect_tandem_repeats.R`)
- **Complexity**: simple
- **Priority**: high
- **Environment**: `./env` (Python CLI) calling `./env_r` (R worker, via subprocess)
- **Source**: `man/DetectRepeats.Rd` worked example; `DetectRepeats(dna)` on `Human_huntingtin_cds.fas.gz`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file (FASTA) | DNA sequence(s) to scan | `--input`, `-i` |
| output | file (CSV) | Where to write results | `--output`, `-o` |
| min_score | float | Minimum repeat score to report (default 8) | `--min-score` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| result | file (CSV) | Index, sequence name, Begin/End position, number of tandem copies, Score |

**Example Usage:**
```bash
./env/bin/python examples/use_case_1_tandem_repeat_detection.py \
  --input examples/data/Human_huntingtin_cds.fas --output tandem_repeats.csv
```
**Verified result**: 1 tandem repeat region found, positions 53–181, 14 copies, Score ≈ 50.20 — matches the documented example exactly.

**Example Data**: `examples/data/Human_huntingtin_cds.fas`

---

### UC-002: Interspersed Repeat Detection (structural repeat detection)
- **Description**: Detects dispersed approximate copies of a nucleotide sequence on the same or opposite strand (interspersed repeats), identified via `FindSynteny` + `AlignSynteny` and scored with the same statistical framework as tandem repeats.
- **Script Path**: `examples/use_case_2_interspersed_repeat_detection.py` (wraps `scripts/detect_interspersed_repeats.R`)
- **Complexity**: medium
- **Priority**: high
- **Environment**: `./env` (Python CLI) calling `./env_r` (R worker, via subprocess)
- **Source**: `man/DetectRepeats.Rd` worked example; `DetectRepeats(chr1, type="interspersed")` on `data(yeastSEQCHR1)`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file (FASTA) | DNA sequence(s) to scan | `--input`, `-i` |
| output | file (CSV) | Where to write results | `--output`, `-o` |
| min_score | float | Minimum repeat score to report (default 8) | `--min-score` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| result | file (CSV) | index1/index2 (sequence pair), strand, score, start/end positions in each copy |

**Example Usage:**
```bash
./env/bin/python examples/use_case_2_interspersed_repeat_detection.py \
  --input examples/data/yeast_chr1.fasta --output interspersed_repeats.csv
```
**Verified result**: 6 interspersed repeat pairs found (scores ranging ≈ 34.7–6604.5), including a large same-strand pair (12,908–25,389 vs 206,649–219,315, score ≈ 6604.5).

**Example Data**: `examples/data/yeast_chr1.fasta` (exported from DECIPHER's bundled `yeastSEQCHR1` R dataset, since it ships as package data rather than a raw FASTA file)

---

### UC-003: Empirical Repeat Scoring & Accuracy Tuning (empirical repeat information + repeat accuracy improvement)
- **Description**: Runs `DetectRepeats` under four configurations to show how its accuracy/scoring knobs change results on the same input: (1) default (`useEmpirical=TRUE`, `correctBackground=TRUE`), (2) empirical signals off, (3) background correction off, (4) higher-accuracy search (`maxFailures=10`, `maxShifts=15`). Produces a side-by-side comparison table of repeat counts and scores.
- **Script Path**: `examples/use_case_3_empirical_accuracy_tuning.py` (wraps `scripts/detect_repeats_accuracy_tuning.R`)
- **Complexity**: medium
- **Priority**: high
- **Environment**: `./env` (Python CLI) calling `./env_r` (R worker, via subprocess)
- **Source**: `man/DetectRepeats.Rd` argument documentation for `useEmpirical`, `correctBackground`, `maxFailures`, `maxShifts`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file (FASTA) | DNA sequence(s) to scan | `--input`, `-i` |
| output | file (CSV) | Where to write the comparison table | `--output`, `-o` |
| min_score | float | Minimum repeat score to report (default 8) | `--min-score` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| result | file (CSV) | Config name, number of repeats found, max score, mean score, for each of the 4 configurations |

**Example Usage:**
```bash
./env/bin/python examples/use_case_3_empirical_accuracy_tuning.py \
  --input examples/data/Human_huntingtin_cds.fas --output accuracy_comparison.csv
```
**Verified result** (huntingtin CDS tandem repeat, same region as UC-001):
| Config | NumRepeatsFound | MaxScore |
|---|---|---|
| default_empirical_on | 1 | 50.20 |
| empirical_off | 1 | 35.44 |
| no_background_correction | 1 | 24.94 |
| higher_accuracy_search | 1 | 49.50 |

This quantifies exactly what `useEmpirical` and `correctBackground`
contribute to the score on real data (≈+15 and ≈+25 points respectively for
this repeat).

**Example Data**: `examples/data/Human_huntingtin_cds.fas`

---

## Summary

| Metric | Count |
|--------|-------|
| Total Found | 3 |
| Scripts Created | 3 |
| High Priority | 3 |
| Medium Priority | 0 |
| Low Priority | 0 |
| Demo Data Copied | ✅ |

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| `repo/DECIPHER/inst/extdata/Human_huntingtin_cds.fas.gz` | `examples/data/Human_huntingtin_cds.fas` | Human huntingtin CDS; contains the canonical CAG/glutamine tandem repeat used in DECIPHER's own `DetectRepeats` example |
| DECIPHER's bundled `data(yeastSEQCHR1)` R dataset | `examples/data/yeast_chr1.fasta` | Yeast chromosome 1 (230,208 bp), exported to FASTA; used in DECIPHER's own interspersed-repeat example |

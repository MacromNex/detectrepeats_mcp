#!/usr/bin/env python3
"""
Use Case 3: Empirical Repeat Information & Repeat Accuracy Improvement

Compares how DetectRepeats() scoring changes across configurations:
  - useEmpirical:      whether empirical signals (repeat count, periodicity,
                        composition) inform the score
  - correctBackground: whether the substitution matrix is corrected for
                        per-sequence background letter frequencies
  - maxFailures/maxShifts: higher values trade speed for search accuracy
                        when extending/aligning candidate repeats

This surfaces both the "empirical repeat information" and "repeat accuracy
improvement" use cases in a single comparison table.

This is a Python CLI wrapper around scripts/detect_repeats_accuracy_tuning.R,
run in the ./env_r environment (R + Bioconductor), since DetectRepeats is
an R/Bioconductor function (DECIPHER package), not a Python library.

Example:
    ./env/bin/python examples/use_case_3_empirical_accuracy_tuning.py \\
        --input examples/data/Human_huntingtin_cds.fas \\
        --output results_accuracy_comparison.csv
"""
import argparse
import subprocess
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
RSCRIPT_BIN = MCP_ROOT / "env_r" / "bin" / "Rscript"
R_WORKER = MCP_ROOT / "scripts" / "detect_repeats_accuracy_tuning.R"


def main():
    parser = argparse.ArgumentParser(
        description="Compare DetectRepeats scoring across useEmpirical/correctBackground/accuracy settings")
    parser.add_argument("--input", "-i", default=str(MCP_ROOT / "examples" / "data" / "Human_huntingtin_cds.fas"),
                         help="Input FASTA file (DNA sequences)")
    parser.add_argument("--output", "-o", default="accuracy_comparison.csv",
                         help="Output CSV file summarizing each configuration")
    parser.add_argument("--min-score", type=float, default=8,
                         help="Minimum repeat score to report (default: 8)")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    if not RSCRIPT_BIN.exists():
        print(f"Error: R environment not found at {RSCRIPT_BIN}. Run quick_setup.sh first.", file=sys.stderr)
        sys.exit(1)

    cmd = [str(RSCRIPT_BIN), str(R_WORKER), str(input_path), args.output, str(args.min_score)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        sys.exit(result.returncode)


if __name__ == "__main__":
    main()

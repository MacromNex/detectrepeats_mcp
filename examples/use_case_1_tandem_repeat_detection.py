#!/usr/bin/env python3
"""
Use Case 1: Structural Tandem Repeat Detection

Detects contiguous approximate copies of a nucleotide sequence pattern
(tandem repeats) using DECIPHER::DetectRepeats(type="tandem"). Tandem
repeats are a common structural repeat class (e.g. the CAG expansion in
the human huntingtin gene demonstrated below).

This is a Python CLI wrapper around scripts/detect_tandem_repeats.R,
since the underlying DetectRepeats tool is an R/Bioconductor function
(DECIPHER package), not a Python library. The R work runs in the
./env_r environment (R + Bioconductor), not the main ./env (Python/fastmcp).

Example:
    ./env/bin/python examples/use_case_1_tandem_repeat_detection.py \\
        --input examples/data/Human_huntingtin_cds.fas \\
        --output results_tandem.csv
"""
import argparse
import subprocess
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
RSCRIPT_BIN = MCP_ROOT / "env_r" / "bin" / "Rscript"
R_WORKER = MCP_ROOT / "scripts" / "detect_tandem_repeats.R"


def main():
    parser = argparse.ArgumentParser(description="Detect tandem repeats in a DNA FASTA file")
    parser.add_argument("--input", "-i", default=str(MCP_ROOT / "examples" / "data" / "Human_huntingtin_cds.fas"),
                         help="Input FASTA file (DNA sequences)")
    parser.add_argument("--output", "-o", default="tandem_repeats.csv",
                         help="Output CSV file with detected repeats")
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

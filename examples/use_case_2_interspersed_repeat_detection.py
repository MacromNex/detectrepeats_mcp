#!/usr/bin/env python3
"""
Use Case 2: Structural Interspersed Repeat Detection

Detects dispersed approximate copies of a nucleotide sequence (interspersed
repeats), on the same or opposite strand, using
DECIPHER::DetectRepeats(type="interspersed"). This complements tandem
repeat detection (use_case_1) to cover both structural repeat classes
DetectRepeats supports.

This is a Python CLI wrapper around scripts/detect_interspersed_repeats.R,
run in the ./env_r environment (R + Bioconductor), since DetectRepeats is
an R/Bioconductor function (DECIPHER package), not a Python library.

Example:
    ./env/bin/python examples/use_case_2_interspersed_repeat_detection.py \\
        --input examples/data/yeast_chr1.fasta \\
        --output results_interspersed.csv
"""
import argparse
import subprocess
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
RSCRIPT_BIN = MCP_ROOT / "env_r" / "bin" / "Rscript"
R_WORKER = MCP_ROOT / "scripts" / "detect_interspersed_repeats.R"


def main():
    parser = argparse.ArgumentParser(description="Detect interspersed repeats in a DNA FASTA file")
    parser.add_argument("--input", "-i", default=str(MCP_ROOT / "examples" / "data" / "yeast_chr1.fasta"),
                         help="Input FASTA file (DNA sequences)")
    parser.add_argument("--output", "-o", default="interspersed_repeats.csv",
                         help="Output CSV file with detected repeat pairs")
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

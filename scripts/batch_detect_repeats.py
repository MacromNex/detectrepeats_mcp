#!/usr/bin/env python3
"""Batch driver for DetectRepeats: scans multiple FASTA files for tandem or
interspersed repeats and writes an aggregated JSON summary.

Invoked by the MCP job manager (src/jobs/manager.py) as:
    ./env/bin/python scripts/batch_detect_repeats.py --inputs f1.fasta,f2.fasta --type tandem \\
        --min_score 8 --output <job_dir>/output.json
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
RSCRIPT_BIN = MCP_ROOT / "env_r" / "bin" / "Rscript"
R_SCRIPTS = {
    "tandem": MCP_ROOT / "scripts" / "detect_tandem_repeats.R",
    "interspersed": MCP_ROOT / "scripts" / "detect_interspersed_repeats.R",
}


def run_detect_repeats(input_fasta: Path, repeat_type: str, min_score: float, output_csv: Path) -> list:
    cmd = [str(RSCRIPT_BIN), str(R_SCRIPTS[repeat_type]), str(input_fasta), str(output_csv), str(min_score)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Rscript exited with code {result.returncode}")
    with open(output_csv, newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser(description="Batch DetectRepeats scan across multiple FASTA files")
    parser.add_argument("--inputs", required=True, help="Comma-separated list of input FASTA files")
    parser.add_argument("--type", default="tandem", choices=sorted(R_SCRIPTS), help="Repeat type to detect")
    parser.add_argument("--min_score", type=float, default=8, help="Minimum repeat score to report")
    parser.add_argument("--output", required=True, help="Path to write the aggregated JSON summary")
    args = parser.parse_args()

    if not RSCRIPT_BIN.exists():
        print(f"Error: R environment not found at {RSCRIPT_BIN}. Run quick_setup.sh first.", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    input_files = [p.strip() for p in args.inputs.split(",") if p.strip()]
    if not input_files:
        print("error: no input files provided (--inputs must list at least one FASTA path)", file=sys.stderr)
        sys.exit(2)

    batch_results = []
    for input_file in input_files:
        input_path = Path(input_file)
        csv_path = output_path.parent / f"{input_path.stem}_{args.type}.csv"
        try:
            repeats = run_detect_repeats(input_path, args.type, args.min_score, csv_path)
            batch_results.append({
                "input_file": str(input_path),
                "success": True,
                "num_repeats_found": len(repeats),
                "repeats": repeats,
                "output_csv": str(csv_path),
            })
        except Exception as e:
            batch_results.append({"input_file": str(input_path), "success": False, "error": str(e)})

    succeeded = sum(1 for r in batch_results if r["success"])
    failed = len(batch_results) - succeeded
    if failed == 0:
        overall = "ok"
    elif succeeded == 0:
        overall = "all_failed"
    else:
        overall = "partial_failure"

    with open(output_path, "w") as f:
        json.dump({
            "status": overall,
            "num_succeeded": succeeded,
            "num_failed": failed,
            "batch_results": batch_results,
            "total_files": len(batch_results),
        }, f, indent=2)

    print(f"Processed {len(batch_results)} file(s): {succeeded} succeeded, {failed} failed. Summary written to {output_path}")
    if succeeded == 0:
        # R17: an all-failed run must not exit 0, otherwise the job manager marks
        # the job COMPLETED and get_job_result reports success for a total failure.
        print(f"error: all {len(batch_results)} input file(s) failed", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

"""Shared helpers for DetectRepeats MCP tools.

DetectRepeats() is an R/Bioconductor function (DECIPHER package), so sync
tools shell out to the R worker scripts in scripts/ via ./env_r/bin/Rscript,
rather than importing a Python function directly.
"""

import csv
import subprocess
from pathlib import Path
from typing import Dict, List

MCP_ROOT = Path(__file__).parent.parent
RSCRIPT_BIN = MCP_ROOT / "env_r" / "bin" / "Rscript"
SCRIPTS_DIR = MCP_ROOT / "scripts"


def run_r_detect_repeats(
    r_script_name: str,
    input_fasta: str,
    output_csv: str,
    min_score: float
) -> List[Dict]:
    """Run a DetectRepeats R worker script and parse its CSV output.

    Args:
        r_script_name: Name of the worker script in scripts/ (e.g. "detect_tandem_repeats.R")
        input_fasta: Path to the input FASTA file
        output_csv: Path to write the result CSV
        min_score: Minimum repeat score to report

    Returns:
        List of result rows as dictionaries (parsed from the output CSV)
    """
    if not RSCRIPT_BIN.exists():
        raise FileNotFoundError(f"R environment not found at {RSCRIPT_BIN}. Run quick_setup.sh first.")

    input_path = Path(input_fasta)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    cmd = [str(RSCRIPT_BIN), str(SCRIPTS_DIR / r_script_name), str(input_path), str(output_csv), str(min_score)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Rscript exited with code {result.returncode}")

    with open(output_csv, newline="") as f:
        return list(csv.DictReader(f))

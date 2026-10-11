#!/usr/bin/env python3
"""Regression test for molecule-aware FASTA input handling (BUG-F).

Before the fix, all workers called readDNAStringSet(), which *silently drops*
residues outside the DNA alphabet: RNA was truncated and reported a bogus
repeat; protein was reduced to nothing and reported as success/0 repeats.

Contract (matches README "Notes"):
  - nucleotide input (DNA or RNA)  -> analysed as DNA (RNA U -> T)
  - protein input                  -> tandem/accuracy OK; interspersed ERRORS
  - non-FASTA / empty input        -> ERRORS

Run with the MCP's own Python environment:
    ./env/bin/python tests/test_input_molecule_handling.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
RSCRIPT = MCP_ROOT / "env_r" / "bin" / "Rscript"
TANDEM = MCP_ROOT / "scripts" / "detect_tandem_repeats.R"
INTERSPERSED = MCP_ROOT / "scripts" / "detect_interspersed_repeats.R"


def run(worker, fasta, min_score="8"):
    return subprocess.run([str(RSCRIPT), str(worker), str(fasta), str(fasta) + ".csv", min_score],
                          capture_output=True, text=True)


def main() -> int:
    results = {}
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        dna = d / "dna.fasta";    dna.write_text(">d1\n" + "ACGTACGTACGT" * 5 + "\n")
        rna = d / "rna.fasta";    rna.write_text(">r1\n" + "ACGUACGUACGU" * 5 + "\n")
        prot = d / "prot.fasta";  prot.write_text(">p1\n" + "GPPGPPGPMGPPGP" * 6 + "\n")
        bad = d / "bad.fasta";    bad.write_text("this is not a fasta file\n")
        empty = d / "empty.fasta"; empty.write_text("")

        cp = run(TANDEM, dna);     results["dna_tandem_ok"] = {"status": "passed" if cp.returncode == 0 else "failed", "rc": cp.returncode}
        cp = run(TANDEM, rna)
        rna_row = {}
        try:
            import csv as _csv
            rna_row = list(_csv.DictReader(open(str(rna) + ".csv")))[0]
        except Exception:
            pass
        results["rna_tandem_ok"] = {
            "status": "passed" if (cp.returncode == 0 and rna_row.get("End") == "60"
                                   and rna_row.get("NumCopies") == "15") else "failed",
            "rc": cp.returncode, "End": rna_row.get("End"), "NumCopies": rna_row.get("NumCopies")}
        cp = run(TANDEM, prot, "0"); results["protein_tandem_ok"] = {"status": "passed" if cp.returncode == 0 and "Found 1 tandem" in cp.stdout else "failed", "rc": cp.returncode, "out": cp.stdout.strip()[-60:]}
        cp = run(INTERSPERSED, prot); results["protein_interspersed_errors"] = {"status": "passed" if cp.returncode != 0 and "requires nucleotide input" in cp.stderr else "failed", "rc": cp.returncode}
        cp = run(TANDEM, bad);     results["non_fasta_errors"] = {"status": "passed" if cp.returncode != 0 else "failed", "rc": cp.returncode}
        cp = run(TANDEM, empty);   results["empty_errors"] = {"status": "passed" if cp.returncode != 0 and "no sequences" in cp.stderr else "failed", "rc": cp.returncode}

    passed = sum(1 for t in results.values() if t["status"] == "passed")
    print(json.dumps({"tests": results,
                      "summary": {"total": len(results), "passed": passed,
                                  "failed": len(results) - passed}}, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

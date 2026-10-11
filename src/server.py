"""MCP Server for DetectRepeats

Provides both synchronous and asynchronous (submit) APIs for structural
repeat detection, built on DECIPHER::DetectRepeats() (R/Bioconductor).
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List
import sys

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from utils import run_r_detect_repeats
from loguru import logger

# Create MCP server
mcp = FastMCP("DetectRepeats")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def detect_tandem_repeats(
    input_file: str,
    min_score: float = 8,
    output_file: Optional[str] = None
) -> dict:
    """
    Detect tandem (contiguous) repeats in a FASTA file (synchronous).

    Wraps DECIPHER::DetectRepeats(type="tandem"). Finds approximate contiguous
    copies of a sequence pattern, e.g. the CAG/glutamine repeat expansion in
    the human huntingtin gene. Typically completes in a few seconds.

    Args:
        input_file: Path to input FASTA file (DNA/RNA/protein sequences)
        min_score: Minimum repeat score to report (default: 8)
        output_file: Optional path to save the result CSV (default: temp file)

    Returns:
        Dictionary with the detected tandem repeats (Index, SequenceName,
        Begin, End, NumCopies, Score) and the output CSV path
    """
    import tempfile
    output_csv = output_file or str(Path(tempfile.mkdtemp(prefix="detectrepeats_")) / "tandem_repeats.csv")

    try:
        repeats = run_r_detect_repeats("detect_tandem_repeats.R", input_file, output_csv, min_score)
        return {
            "status": "success",
            "num_repeats_found": len(repeats),
            "repeats": repeats,
            "output_file": output_csv
        }
    except FileNotFoundError as e:
        return {"status": "error", "error": str(e)}
    except Exception as e:
        logger.error(f"Tandem repeat detection failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def detect_interspersed_repeats(
    input_file: str,
    min_score: float = 8,
    output_file: Optional[str] = None
) -> dict:
    """
    Detect interspersed (dispersed) repeats in a DNA FASTA file (synchronous).

    Wraps DECIPHER::DetectRepeats(type="interspersed"). Finds dispersed
    approximate copies of a nucleotide sequence on the same or opposite
    strand, via FindSynteny + AlignSynteny. Runtime scales with sequence
    length (seconds for genes, up to a minute or two for chromosome-scale input).

    Args:
        input_file: Path to input FASTA file (DNA sequences)
        min_score: Minimum repeat score to report (default: 8)
        output_file: Optional path to save the result CSV (default: temp file)

    Returns:
        Dictionary with the detected interspersed repeat pairs (sequence
        indices, strand, score, start/end positions in each copy) and the
        output CSV path
    """
    import tempfile
    output_csv = output_file or str(Path(tempfile.mkdtemp(prefix="detectrepeats_")) / "interspersed_repeats.csv")

    try:
        repeats = run_r_detect_repeats("detect_interspersed_repeats.R", input_file, output_csv, min_score)
        return {
            "status": "success",
            "num_repeats_found": len(repeats),
            "repeats": repeats,
            "output_file": output_csv
        }
    except FileNotFoundError as e:
        return {"status": "error", "error": str(e)}
    except Exception as e:
        logger.error(f"Interspersed repeat detection failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def compare_repeat_accuracy_settings(
    input_file: str,
    min_score: float = 8,
    output_file: Optional[str] = None
) -> dict:
    """
    Compare DetectRepeats scoring/accuracy settings on the same input (synchronous).

    Runs DECIPHER::DetectRepeats(type="tandem") under four configurations
    (default, useEmpirical off, correctBackground off, higher-accuracy search)
    to quantify how much each setting contributes to the repeat score.
    Typically completes in under a minute.

    Args:
        input_file: Path to input FASTA file (DNA/RNA/protein sequences)
        min_score: Minimum repeat score to report (default: 8)
        output_file: Optional path to save the result CSV (default: temp file)

    Returns:
        Dictionary with a comparison table (Config, NumRepeatsFound, MaxScore,
        MeanScore for each of the 4 configurations) and the output CSV path
    """
    import tempfile
    output_csv = output_file or str(Path(tempfile.mkdtemp(prefix="detectrepeats_")) / "accuracy_comparison.csv")

    try:
        comparison = run_r_detect_repeats("detect_repeats_accuracy_tuning.R", input_file, output_csv, min_score)
        return {
            "status": "success",
            "comparison": comparison,
            "output_file": output_csv
        }
    except FileNotFoundError as e:
        return {"status": "error", "error": str(e)}
    except Exception as e:
        logger.error(f"Accuracy comparison failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (batch processing across multiple files)
# ==============================================================================

@mcp.tool()
def submit_batch_repeat_detection(
    input_files: List[str],
    repeat_type: str = "tandem",
    min_score: float = 8,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit repeat detection across multiple FASTA files for background processing.

    Suitable for scanning many sequences or genomes in one job. Use
    get_job_status() to monitor progress and get_job_result() to retrieve
    the aggregated results.

    Args:
        input_files: List of input FASTA file paths to scan (at least one required;
            an empty list is rejected)
        repeat_type: Repeat type to detect: "tandem" or "interspersed" (default: "tandem")
        min_score: Minimum repeat score to report (default: 8)
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs
    """
    if not input_files or not [f for f in input_files if str(f).strip()]:
        return {
            "status": "error",
            "error": "input_files must contain at least one FASTA file path"
        }

    script_path = str(SCRIPTS_DIR / "batch_detect_repeats.py")

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "inputs": ",".join(str(f) for f in input_files),
            "type": repeat_type,
            "min_score": min_score
        },
        job_name=job_name or f"batch_{len(input_files)}_files"
    )

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()

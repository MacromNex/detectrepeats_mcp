# Step 3: Environment Setup Report

## Language Mismatch Discovered

The tool this MCP wraps, `DetectRepeats()`, is a function in **DECIPHER**,
an R/Bioconductor package (`repo/DECIPHER`, version 3.9.4 cloned from
git.bioconductor.org) — not a Python library. The standard Step 3 template
(single/dual **Python** conda environments, `pip install -r requirements.txt`,
etc.) does not apply directly. This report documents the adapted, R-aware
setup that was actually used.

## Python Version Detection

- **Detected language**: R (DECIPHER `DESCRIPTION`: `Depends: R (>= 3.5.0)`)
- **No `environment.yml` / `requirements.txt` / `setup.py` / `pyproject.toml`** in `repo/DECIPHER` (standard for an R/Bioconductor package — dependencies are declared in `DESCRIPTION`).
- **Strategy**: dual-environment setup, but split by **language** rather than Python version:
  - `./env` — Python 3.10, for the future MCP server layer (fastmcp, etc.)
  - `./env_r` — R 4.3, for actually running `DetectRepeats()`

## Main MCP Environment

- **Location**: `./env`
- **Python Version**: 3.10.21
- **Purpose**: MCP server & CLI wrapper scripts (subprocess calls into `./env_r`)

## R Runtime Environment

- **Location**: `./env_r`
- **R Version**: 4.3.3
- **Purpose**: Build and run DECIPHER (`DetectRepeats` and its dependencies)
- **Built from**: `repo/DECIPHER` source (exact cloned version, not a conda-packaged DECIPHER build)

## Dependencies Installed

### Main Environment (./env)
- fastmcp==4.0.10 (+ its `mcp` dependency)
- loguru
- click
- pandas
- numpy
- tqdm
- biopython

### R Environment (./env_r)
Bioconductor/CRAN runtime deps (installed via `mamba create -c conda-forge -c bioconda`):
- r-base=4.3 (4.3.3)
- bioconductor-biostrings 2.70.1 (declared `Depends` in DECIPHER's DESCRIPTION)
- bioconductor-s4vectors, bioconductor-iranges, bioconductor-xvector (declared `Imports`/`LinkingTo`)
- bioconductor-genomeinfodb, bioconductor-genomeinfodbdata (transitive dep of biostrings)
- r-dbi, r-rsqlite 2.4.3 (declared `Imports`/`Suggests`; required for `type="interspersed"`)
- r-matrix

Build-time only (not needed at runtime, but required to compile DECIPHER's `src/*.c`):
- c-compiler, make (conda-forge meta-package pulling in gcc 15.3.0 toolchain)

Then DECIPHER itself was compiled from the cloned source (`mamba run` puts
`./env_r/bin` on `PATH`, which is required to find the conda compiler wrapper):
```
mamba run -p ./env_r R CMD INSTALL repo/DECIPHER
```

## Activation Commands
```bash
# Main MCP environment
conda activate ./env    # or: mamba activate ./env

# R environment
conda activate ./env_r  # or: mamba activate ./env_r
```

## Verification Status
- [x] Main environment (`./env`) functional — `fastmcp`, `loguru`, `click`, `pandas`, `numpy`, `biopython` all import successfully
- [x] R environment (`./env_r`) functional — `library(DECIPHER)` loads without error
- [x] Core imports working
- [x] `DetectRepeats()` verified against the package's own documented example (Human huntingtin CDS → single tandem repeat, Score ≈ 50.2, matching the `?DetectRepeats` man page)
- [x] `DetectRepeats(type="interspersed")` verified against the package's own yeast chromosome 1 example (6 interspersed repeat pairs found)
- [ ] Issues encountered: see Workaround below (resolved)

## Workaround Required

`R CMD INSTALL repo/DECIPHER` initially failed:
```
sh: line 1: x86_64-conda-linux-gnu-cc: command not found
ERROR: compilation failed for package 'DECIPHER'
```
Cause: the `r-base` + Bioconductor conda packages do not include a C
compiler. Fix:
```bash
mamba install -p ./env_r -c conda-forge c-compiler make -y
```
The conda compiler wrapper (`x86_64-conda-linux-gnu-cc`) also lives in
`./env_r/bin`, so the build must run with that directory on `PATH`. Use
`mamba run -p ./env_r R CMD INSTALL repo/DECIPHER` (or activate `./env_r`
first); calling `./env_r/bin/R CMD INSTALL ...` directly still fails with
`x86_64-conda-linux-gnu-cc: command not found`. After installing the compiler
toolchain and running the build via `mamba run`, it completed successfully
(`* DONE (DECIPHER)`).

## Notes

- No dual-Python-version split was needed (there is no Python code in this
  repo to version-split); the "dual environment" here is Python-vs-R, not
  Python-3.9-vs-3.10.
- DECIPHER was built from the exact cloned source in `repo/DECIPHER`
  (version 3.9.4) rather than installed from a conda/Bioconductor binary
  channel, to guarantee the running version matches what was cloned in
  Step 2.

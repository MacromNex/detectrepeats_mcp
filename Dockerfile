FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Python env for the MCP server layer (/app/env)
RUN mamba create -y -p /app/env python=3.10 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==4.0.10 pandas==2.3.3 numpy==2.2.6 biopython loguru click tqdm

# R env (/app/env_r): tools shell out to /app/env_r/bin/Rscript
RUN mamba create -y -p /app/env_r -c conda-forge -c bioconda \
      r-base=4.3 bioconductor-biostrings bioconductor-s4vectors bioconductor-iranges \
      bioconductor-xvector r-dbi r-rsqlite r-matrix c-compiler make \
    && mamba clean -afy

# DECIPHER (DetectRepeats) from Bioconductor git, pinned to the tested commit
ARG DECIPHER_COMMIT=df8cf149b4cc95e187d83a26aaed97737da17fed
RUN git clone https://git.bioconductor.org/packages/DECIPHER /tmp/DECIPHER \
    && git -C /tmp/DECIPHER checkout ${DECIPHER_COMMIT} \
    && PATH=/app/env_r/bin:$PATH R CMD INSTALL /tmp/DECIPHER \
    && rm -rf /tmp/DECIPHER \
    && /app/env_r/bin/Rscript -e 'suppressMessages(library(DECIPHER)); cat("DECIPHER", as.character(packageVersion("DECIPHER")), "\n")'

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]

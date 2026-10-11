#!/usr/bin/env Rscript
# Runs DECIPHER::DetectRepeats(type="tandem") on a FASTA file and writes a CSV report.
# Usage: Rscript detect_tandem_repeats.R <input.fasta> <output.csv> <minScore>

suppressMessages(library(DECIPHER))

# Load the shared molecule-aware FASTA reader (lives next to this script).
.cmd_args <- commandArgs(trailingOnly = FALSE)
.self_file <- sub("^--file=", "", .cmd_args[grep("^--file=", .cmd_args)])
source(file.path(dirname(normalizePath(.self_file)), "read_sequences.R"))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript detect_tandem_repeats.R <input.fasta> <output.csv> [minScore=8]")
}
input_fasta <- args[1]
output_csv <- args[2]
min_score <- ifelse(length(args) >= 3, as.numeric(args[3]), 8)

seqs <- read_repeat_input(input_fasta, allow_protein = TRUE)
repeats <- DetectRepeats(seqs, type = "tandem", minScore = min_score, verbose = FALSE)

if (nrow(repeats) == 0) {
  write.csv(data.frame(Index=integer(), SequenceName=character(), Begin=integer(),
                        End=integer(), NumCopies=integer(), Score=numeric()),
            output_csv, row.names = FALSE)
  cat("No tandem repeats found above minScore =", min_score, "\n")
  quit(status = 0)
}

out <- data.frame(
  Index = repeats$Index,
  SequenceName = names(seqs)[repeats$Index],
  Begin = repeats$Begin,
  End = repeats$End,
  NumCopies = lengths(repeats[, "Left"]),
  Score = repeats$Score
)
write.csv(out, output_csv, row.names = FALSE)
cat("Found", nrow(out), "tandem repeat region(s). Written to", output_csv, "\n")

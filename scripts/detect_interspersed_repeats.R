#!/usr/bin/env Rscript
# Runs DECIPHER::DetectRepeats(type="interspersed") on a FASTA file and writes a CSV report.
# Usage: Rscript detect_interspersed_repeats.R <input.fasta> <output.csv> <minScore>

suppressMessages(library(DECIPHER))
suppressMessages(library(RSQLite))

# Load the shared molecule-aware FASTA reader (lives next to this script).
.cmd_args <- commandArgs(trailingOnly = FALSE)
.self_file <- sub("^--file=", "", .cmd_args[grep("^--file=", .cmd_args)])
source(file.path(dirname(normalizePath(.self_file)), "read_sequences.R"))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript detect_interspersed_repeats.R <input.fasta> <output.csv> [minScore=8]")
}
input_fasta <- args[1]
output_csv <- args[2]
min_score <- ifelse(length(args) >= 3, as.numeric(args[3]), 8)

seqs <- read_repeat_input(input_fasta, allow_protein = FALSE)
repeats <- DetectRepeats(seqs, type = "interspersed", minScore = min_score, verbose = FALSE)

write.csv(repeats, output_csv, row.names = FALSE)
cat("Found", nrow(repeats), "interspersed repeat pair(s). Written to", output_csv, "\n")

#!/usr/bin/env Rscript
# Runs DECIPHER::DetectRepeats(type="interspersed") on a FASTA file and writes a CSV report.
# Usage: Rscript detect_interspersed_repeats.R <input.fasta> <output.csv> <minScore>

suppressMessages(library(DECIPHER))
suppressMessages(library(RSQLite))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript detect_interspersed_repeats.R <input.fasta> <output.csv> [minScore=8]")
}
input_fasta <- args[1]
output_csv <- args[2]
min_score <- ifelse(length(args) >= 3, as.numeric(args[3]), 8)

dna <- readDNAStringSet(input_fasta)
repeats <- DetectRepeats(dna, type = "interspersed", minScore = min_score, verbose = FALSE)

write.csv(repeats, output_csv, row.names = FALSE)
cat("Found", nrow(repeats), "interspersed repeat pair(s). Written to", output_csv, "\n")

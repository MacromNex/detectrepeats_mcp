#!/usr/bin/env Rscript
# Compares DetectRepeats() scoring/accuracy settings (useEmpirical, correctBackground,
# maxFailures, maxShifts) on the same input and writes a CSV summarizing each configuration.
# Usage: Rscript detect_repeats_accuracy_tuning.R <input.fasta> <output.csv> <minScore>

suppressMessages(library(DECIPHER))

# Load the shared molecule-aware FASTA reader (lives next to this script).
.cmd_args <- commandArgs(trailingOnly = FALSE)
.self_file <- sub("^--file=", "", .cmd_args[grep("^--file=", .cmd_args)])
source(file.path(dirname(normalizePath(.self_file)), "read_sequences.R"))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) {
  stop("Usage: Rscript detect_repeats_accuracy_tuning.R <input.fasta> <output.csv> [minScore=8]")
}
input_fasta <- args[1]
output_csv <- args[2]
min_score <- ifelse(length(args) >= 3, as.numeric(args[3]), 8)

seqs <- read_repeat_input(input_fasta, allow_protein = TRUE)

configs <- list(
  list(name = "default_empirical_on",       useEmpirical = TRUE,  correctBackground = TRUE,  maxFailures = 3, maxShifts = 5),
  list(name = "empirical_off",              useEmpirical = FALSE, correctBackground = TRUE,  maxFailures = 3, maxShifts = 5),
  list(name = "no_background_correction",   useEmpirical = TRUE,  correctBackground = FALSE, maxFailures = 3, maxShifts = 5),
  list(name = "higher_accuracy_search",     useEmpirical = TRUE,  correctBackground = TRUE,  maxFailures = 10, maxShifts = 15)
)

rows <- list()
for (cfg in configs) {
  res <- DetectRepeats(
    seqs, type = "tandem", minScore = min_score,
    useEmpirical = cfg$useEmpirical, correctBackground = cfg$correctBackground,
    maxFailures = cfg$maxFailures, maxShifts = cfg$maxShifts, verbose = FALSE
  )
  rows[[cfg$name]] <- data.frame(
    Config = cfg$name,
    NumRepeatsFound = nrow(res),
    MaxScore = ifelse(nrow(res) > 0, max(res$Score), NA),
    MeanScore = ifelse(nrow(res) > 0, mean(res$Score), NA)
  )
}

out <- do.call(rbind, rows)
write.csv(out, output_csv, row.names = FALSE)
cat("Compared", length(configs), "configurations. Written to", output_csv, "\n")
print(out)

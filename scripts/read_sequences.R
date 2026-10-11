# Shared FASTA reader for the DetectRepeats R workers.
#
# Why this exists: readDNAStringSet() does NOT error on non-nucleotide input - it
# *silently drops* any residue outside the DNA alphabet (emitting only a warning)
# and still exits 0. That produced wrong answers, e.g. RNA ("...ACGU...") was
# truncated to "...ACG..." and reported a bogus tandem repeat, and protein input
# was reduced to an empty sequence and reported as "0 repeats" with success.
#
# This reader never drops residues. It inspects the residue alphabet and returns
# the appropriate XStringSet:
#   - nucleotide (DNA or RNA, incl. IUPAC ambiguity codes and gaps) -> DNAStringSet
#     (RNA "U" is converted to "T", which is equivalent for repeat detection)
#   - protein -> AAStringSet (only when allow_protein = TRUE, i.e. tandem detection)
#   - anything else -> stop() with a clear message
#
# Returns a named XStringSet. Errors on non-FASTA input or an empty FASTA.

.NUCLEOTIDE_CODES <- c("A","C","G","T","U","N","R","Y","S","W","K","M","B","D","H","V","-",".")
.AMINO_CODES <- c("A","R","N","D","C","Q","E","G","H","I","L","K","M","F","P","S","T","W","Y","V",
                  "B","Z","X","*","U","O","-",".")

read_repeat_input <- function(path, allow_protein) {
  raw <- as.character(readBStringSet(path))  # permissive; errors on non-FASTA input
  if (length(raw) == 0) {
    stop("input FASTA contains no sequences")
  }
  letters <- unique(strsplit(toupper(paste(raw, collapse = "")), "")[[1]])
  letters <- letters[nzchar(letters)]

  if (all(letters %in% .NUCLEOTIDE_CODES)) {
    seqs <- DNAStringSet(gsub("U", "T", toupper(raw)))
    names(seqs) <- names(raw)
    return(seqs)
  }
  if (all(letters %in% .AMINO_CODES)) {
    if (!isTRUE(allow_protein)) {
      stop("interspersed repeat detection requires nucleotide input; protein sequences are not supported for type=\"interspersed\"")
    }
    seqs <- AAStringSet(toupper(raw))
    names(seqs) <- names(raw)
    return(seqs)
  }
  stop(sprintf("input contains unsupported residue(s): %s",
               paste(setdiff(letters, .AMINO_CODES), collapse = ", ")))
}

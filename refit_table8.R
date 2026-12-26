# Reproduces the 17 printed coefficients of QE4PE Table 8 (arXiv 2503.03044v2, nb_model),
# then refits the same specification with each logged second counted once.
#   Rscript refit_table8.R slim.csv
#   Rscript refit_table8.R slim.csv OUT_FOLDER/segments_left.csv   (another rule, from other_rules.py)
# Needs glmmTMB. slim.csv is the 7,875 rows with has_issue == "False".
args <- commandArgs(trailingOnly = TRUE)
suppressPackageStartupMessages(library(glmmTMB))
paper <- c(
  intercept = 1.67, chars = 2.42, ratio = 1.59, ita = -0.34, social = 0.31,
  oracle = -0.79, sup = 0.02, unsup = -0.07, qe = 0.01,
  ita_oracle = 0.91, ita_sup = 1.18, ita_unsup = 0.48,
  social_oracle = -0.19, social_sup = -0.34, social_unsup = -0.22,
  ratio_oracle = -0.83, ratio_sup = -1.33
)
bin_time <- function(column) {
  breaks <- c(-Inf, seq(0, 600, by = 5), Inf)
  as.numeric(cut(column, breaks = breaks, labels = seq_along(breaks[-1]), right = TRUE, include.lowest = TRUE))
}
raw <- read.csv(args[[1]], stringsAsFactors = FALSE)
if (length(args) > 1) {
  other <- read.csv(args[[2]], stringsAsFactors = FALSE)
  raw$t_new <- other$new[match(raw$unit_id, other$unit)]
  stopifnot(!anyNA(raw$t_new))
}
frame_of <- function(time) {
  d <- raw
  chars <- d$mt_num_chars
  d$highlight_ratio <- (d$num_minor_highlighted_chars + d$num_major_highlighted_chars) / chars
  d$mt_num_chars <- (chars - min(chars)) / (max(chars) - min(chars))
  d$mt_xcomet_qe <- 100 - round(d$mt_xcomet_qe * 100)
  d$y <- bin_time(time)
  d$highlight_modality <- relevel(factor(d$highlight_modality), ref = "no_highlight")
  d$tgt_lang <- relevel(factor(d$tgt_lang), ref = "nld")
  d$social <- factor(ifelse(d$wmt_category == "biomedical", "biomedical", "social"),
                     levels = c("biomedical", "social"))
  d$mod_oracle <- as.numeric(d$highlight_modality == "oracle")
  d$mod_sup <- as.numeric(d$highlight_modality == "supervised")
  d$translator_main_id <- factor(d$translator_main_id)
  d$segment_id <- factor(d$segment_id)
  d$doc_edit_order <- factor(d$doc_edit_order)
  d
}
f <- y ~ mt_num_chars + highlight_ratio + tgt_lang + social + highlight_modality +
  mt_xcomet_qe + highlight_modality:tgt_lang + highlight_modality:social +
  I(highlight_ratio * mod_oracle) + I(highlight_ratio * mod_sup) +
  (1 | doc_edit_order) + (1 | translator_main_id) + (1 | segment_id)
show <- function(tag, time) {
  cat("\n== ", tag, " ==\n", sep = "")
  model <- glmmTMB(f, family = nbinom2(), data = frame_of(time))
  co <- summary(model)$coefficients$cond
  worst <- 0
  for (i in seq_len(nrow(co))) {
    est <- co[i, "Estimate"]
    cat(sprintf("  %-40s %8.3f  SE %6.3f  p=%.4g\n", rownames(co)[i], est, co[i, "Std. Error"], co[i, "Pr(>|z|)"]))
  }
  cat(sprintf("AIC %.1f   n %d\n", AIC(model), nrow(raw)))
}
show("released segment_edit_time_filtered", raw$segment_edit_time_filtered)
show("each second counted once (t_new)", raw$t_new)

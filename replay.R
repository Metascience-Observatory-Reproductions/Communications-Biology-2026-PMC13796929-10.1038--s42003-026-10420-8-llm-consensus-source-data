# The published Fig. 3b and Fig. 5c dots, regenerated in base R.
#
# Supplementary Data 1 holds NumPy draws for these two panels (replay.py). The dots printed in
# the article are the same recipes drawn with R's default generator after set.seed(42).
# This script writes r_figure_values.csv and compares each value with the dots measured from
# the article PDF (figure_points.csv, written by make_overlays.py), one to one, nearest first.
# Run: Rscript replay.R   (base R; R >= 3.6, default sample.kind)

# Fig. 3b: hallucination probability against consensus score
x <- c(seq(0.45, 0.60, length.out = 10), seq(0.60, 0.80, length.out = 15), seq(0.80, 0.95, length.out = 10))
set.seed(42)
y <- 0.45 * (1 - x) + rnorm(35, 0, 0.015)

# Fig. 5c: per noise level, 8 consensus-round values, then 8 consensus scores
level <- c(0, 10, 20, 30, 40, 50)
rounds_mean <- c(1.5, 2.0, 2.6, 3.2, 4.1, 4.8); rounds_sd <- c(0.10, 0.15, 0.20, 0.25, 0.30, 0.35)
score_mean <- c(0.95, 0.91, 0.86, 0.80, 0.72, 0.62); score_sd <- c(0.02, 0.03, 0.04, 0.05, 0.06, 0.07)
set.seed(42)
rounds <- c(); score <- c()
for (i in 1:6) {
  rounds <- c(rounds, rnorm(8, rounds_mean[i], rounds_sd[i]))
  score <- c(score, rnorm(8, score_mean[i], score_sd[i]))
}

vals <- rbind(
  data.frame(panel = "3b", group = sprintf("%.4f", x), x = x, value = y),
  data.frame(panel = "5c", group = paste0("noise ", rep(level, each = 8), "%"), x = rep(level, each = 8), value = rounds))
write.csv(transform(vals, value = sprintf("%.17g", value), x = sprintf("%.17g", x)), "r_figure_values.csv", row.names = FALSE)

pts <- read.csv("figure_points.csv", stringsAsFactors = FALSE)
pts <- pts[pts$kind == "dot", ]
match_panel <- function(gen, dots, tol) {        # one to one, each generated value takes its nearest free dot
  used <- rep(FALSE, length(dots)); d <- rep(NA_real_, length(gen))
  for (i in order(gen)) {
    free <- which(!used)
    if (length(free) == 0) break
    j <- free[which.min(abs(dots[free] - gen[i]))]
    if (abs(dots[j] - gen[i]) <= tol) { used[j] <- TRUE; d[i] <- dots[j] - gen[i] }
  }
  d
}
# Fig. 3b: pair by x first (the dot whose x is within 0.002), then compare y
p3 <- pts[pts$panel == "3b", ]
p3x <- 0.40 + (p3$x_pt - 334.59) * 0.60 / (456.35 - 334.59)      # ticks "40%" and "100%"
d3 <- rep(NA_real_, 35); used <- rep(FALSE, nrow(p3))
for (i in 1:35) {
  cand <- which(!used & abs(p3x - x[i]) <= 0.002)
  if (length(cand)) {
    j <- cand[which.min(abs(p3$value[cand] - y[i]))]
    if (abs(p3$value[j] - y[i]) <= 0.0005) { used[j] <- TRUE; d3[i] <- p3$value[j] - y[i] }
  }
}
# Fig. 5c: within each noise level
p5 <- pts[pts$panel == "5c", ]
d5 <- c()
for (i in 1:6) {
  dots <- p5$value[p5$group == paste0("noise ", level[i], "%")]
  d5 <- c(d5, match_panel(rounds[(8 * i - 7):(8 * i)], dots, 0.01))
}
out <- data.frame(panel = c(rep("Fig. 3b", 35), rep("Fig. 5c", 48)),
                  group = c(sprintf("x = %.4f", x), paste0("noise ", rep(level, each = 8), "%")),
                  generated = c(sprintf("%.17g", y), sprintf("%.17g", rounds)),
                  plotted_minus_generated = ifelse(is.na(c(d3, d5)), "", sprintf("%.2e", c(d3, d5))))
write.csv(out, "compare_figure_R.csv", row.names = FALSE)
n3 <- sum(!is.na(d3)); n5 <- sum(!is.na(d5))
cat(sprintf("Fig. 3b: %d of 35 values have a plotted dot (x within 0.002, y within 0.0005); largest |difference| %.1e\n",
            n3, max(abs(d3), na.rm = TRUE)))
cat(sprintf("Fig. 5c: %d of 48 rounds values have a plotted dot (within 0.01 rounds); largest |difference| %.1e; %d dots were measured\n",
            n5, max(abs(d5), na.rm = TRUE), nrow(p5)))
cat(sprintf("%d of %d plotted dots of Figs. 3b and 5c reproduced by R set.seed(42); rnorm()\n", n3 + n5, nrow(p3) + nrow(p5)))
quit(status = ifelse(n3 + n5 == nrow(p3) + nrow(p5), 0, 1))

# The spline basis of r/gam.R, built once from all training squares and written out for engine.py.
suppressMessages({library(mgcv); library(arrow)})
args <- commandArgs(trailingOnly = TRUE)
sq <- as.data.frame(read_parquet(file.path(args[1], "sq.parquet")))
grid <- as.data.frame(read_parquet(file.path(args[1], "gridsq.parquet")))
sm <- smoothCon(s(e, n, k = 100), data = sq, absorb.cons = TRUE)[[1]]
out <- function(m, name) write_parquet(as.data.frame(m), file.path(args[1], name))
out(sm$X, "X.parquet"); out(PredictMat(sm, grid), "Xgrid.parquet"); out(sm$S[[1]], "S.parquet")

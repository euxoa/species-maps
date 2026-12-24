# The mgcv engine. Reads and writes parquet in a run directory; called by species_maps.model.
#
#   Rscript r/gam.R effort <run dir> <linear|smooth>
#     effort_seen.parquet (component, n, e, count), squares.parquet (n, e)
#     -> effort_grid.parquet (component, n, e, expected)
#   Rscript r/gam.R occurrence <run dir> <min_squares> <cores>
#     train.parquet (fit, n, e, obs, effort), grid.parquet (fit, n, e, effort)
#     -> fields.parquet (fit, n, e, p), fits.parquet (one row of diagnostics per fit)

suppressMessages({library(mgcv); library(arrow)})

args <- commandArgs(trailingOnly = TRUE)
task <- args[1]
path <- function(name) file.path(args[2], paste0(name, ".parquet"))
read <- function(name) as.data.frame(read_parquet(path(name)))
bind <- function(l) do.call(rbind, l)

# Expected species count of a square, relative to the richest observed one. This is what the
# occurrence maps are predicted at: every square observed as well as its local diversity allows.
expected_count <- function(seen, squares, form) {
  m <- gam(form, data = seen, family = nb(link = "log"), method = "REML")
  eta <- as.numeric(predict(m, newdata = squares))
  max(seen$count) * exp(eta - max(eta))
}

# P(species recorded in a square) = smooth surface + k * log(effort). Constant effort drops out.
#
# Setting up the spline takes about as long as fitting, and depends only on the squares. So it is done
# once for all fits on the same squares, and just the response and the effort column are swapped.
set_up <- function(train, grid) {
  train$x <- log(train$effort)
  grid$x <- log(grid$effort)
  form <- if (diff(range(train$effort)) > 0) obs ~ s(e, n, k = 100) + x else obs ~ s(e, n, k = 100)
  G <- gam(form, family = binomial, method = "REML", data = train, fit = FALSE)
  # Any response will do here; only the prediction matrix is used.
  G$y <- G$mf$obs <- as.numeric(seq_len(nrow(train)) %% 2)
  list(G = G, X = predict(gam(G = G, method = "REML"), newdata = grid, type = "lpmatrix"))
}

fit_occurrence <- function(id, train, grid, base) {
  G <- base$G
  X <- base$X
  G$y <- G$mf$obs <- train$obs
  if ("x" %in% colnames(X)) {
    G$X[, "x"] <- G$mf$x <- log(train$effort)
    X[, "x"] <- log(grid$effort)
  }
  diag <- diagnostics(id, train, "ok")
  m <- tryCatch(gam(G = G, method = "REML"), error = function(err) err)
  if (inherits(m, "error") || !m$converged) {
    diag$status <- if (inherits(m, "error")) paste("error:", conditionMessage(m)) else "not converged"
    return(list(diag = diag))
  }
  diag$edf <- sum(m$edf)
  diag$c_effort <- unname(coef(m)["x"])
  diag$deviance <- m$deviance
  diag$null_deviance <- m$null.deviance
  list(diag = diag, field = data.frame(fit = id, n = grid$n, e = grid$e, p = plogis(drop(X %*% coef(m)))))
}

diagnostics <- function(id, train, status)
  data.frame(fit = id, status = status, n_obs = sum(train$obs > 0), n = nrow(train), edf = NA_real_,
             c_effort = NA_real_, deviance = NA_real_, null_deviance = NA_real_)

if (task == "effort") {
  form <- list(linear = count ~ n + e, smooth = count ~ s(e, n, k = 8))[[args[3]]]
  squares <- read("squares")
  out <- lapply(split(read("effort_seen"), ~ component), function(seen)
    data.frame(component = seen$component[1], squares, expected = expected_count(seen, squares, form)))
  write_parquet(bind(out), path("effort_grid"))
} else if (task == "occurrence") {
  by_fit <- function(d) split(d[order(d$n, d$e), ], ~ fit)
  train <- by_fit(read("train"))
  grid <- by_fit(read("grid"))
  cores <- as.integer(args[4])
  enough <- vapply(train, function(d) sum(d$obs > 0) >= as.integer(args[3]), logical(1))
  ids <- names(train)[enough]
  squares <- vapply(train[ids], function(d) paste(diff(range(d$effort)) > 0, paste(d$n, d$e, collapse = " ")), "")
  first <- ids[!duplicated(squares)]
  bases <- parallel::mclapply(first, function(id) set_up(train[[id]], grid[[id]]), mc.cores = cores)
  names(bases) <- squares[first]
  res <- parallel::mclapply(ids, function(id) fit_occurrence(id, train[[id]], grid[[id]], bases[[squares[[id]]]]),
                            mc.cores = cores, mc.preschedule = FALSE)
  bad <- vapply(res, function(r) !is.list(r), logical(1))
  if (any(bad)) stop("worker failed for: ", paste(ids[bad], collapse = ", "))
  write_parquet(bind(lapply(res, `[[`, "field")), path("fields"))
  few <- lapply(names(train)[!enough], function(id) diagnostics(id, train[[id]], "too few"))
  write_parquet(bind(c(lapply(res, `[[`, "diag"), few)), path("fits"))
} else stop("unknown task ", task)

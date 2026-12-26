"""Is the probability of a cycle right? check.py placebo | planted | effort

placebo  ++-- and +--+ in place of +-+-: how many species get a cycle that nature should not have, with the prior of the real one?
planted  [PART] finds of ordinary species of Lapland removed at random, a PART of them (0.7) in odd years east of 345 and in even years west of
         it: is the cycle found, in the right phase and strength, and how often is one found when nothing is removed?
effort   the likely species of Lapland again, without any effort in the model, with effort, and with the common part too
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import cycles
import numpy as np
from cycles import OUT, TAU
from rank import CLEAR, REGIONS, draws, lives, northern, weights

from species_maps.spacetime.data import DIR


def summary(run, r, z, B):
    """Median of the ratio by region (positive: even years), and the probability of a clear cycle, species x region."""
    (n, e), rng = z["ne"].T, np.random.default_rng(0)
    inside = np.array([f(n, e) for f in REGIONS.values()], float)
    out = []
    for k, a in enumerate(run["a"]):
        live = inside * lives(z, a)
        d = draws(run, k, r, rng, 2000) @ (live @ B / live.sum(1, keepdims=True)).T
        there = live.sum(1) / live.sum()
        clear = (np.abs(d) > np.log(CLEAR) / 2) & (there > 0.03)
        out.append([np.exp(2 * np.median(d, 0)), clear.mean(0), np.full(len(there), clear.any(1).mean())])
    return np.array(out)


def posterior(ev, w):
    r = np.exp(ev - ev.max((1, 2), keepdims=True)) * w
    return r / r.sum((1, 2), keepdims=True)


def job(args):
    a, seed, effort = args
    y = None
    if isinstance(effort, tuple):
        return cycles.one(a, None, effort)
    if seed is not None:
        y, r, ne = cycles.offsets(a)[2], cycles.W["r"], cycles.W["z"]["ne"][cycles.W["r"]["s"]]
        n, e, odd = ne[:, 0], ne[:, 1], (cycles.Y0 + r["y"]) % 2 == 1
        bad = (n >= 730) & np.where(e >= 345, odd, ~odd)
        y = y * ~(bad & (np.random.default_rng(1).random(len(y)) < seed))
    if effort is not None:
        cycles.W["common"] = cycles.W["kept"] if effort == "all" else None
        flat = effort == "none"
        old = cycles.offsets
        if flat:
            cycles.offsets = lambda a: (old(a)[0], 0 * old(a)[0] + np.median(old(a)[1]), old(a)[2])
        try:
            return cycles.one(a, y)
        finally:
            cycles.offsets = old
    return cycles.one(a, y)


def begin(*args):
    cycles.start(*args)
    cycles.W["kept"] = args[1]


def fits(jobs, real, without, workers=7):
    with ProcessPoolExecutor(
        workers, initializer=begin, initargs=(without, real["common"], "2", TAU)
    ) as pool:
        got = [(j, x) for j, x in zip(jobs, pool.map(job, jobs), strict=True) if x is not None]
    run = {k: np.array([x[i] for _, x in got]) for i, k in enumerate(("ev", "q", "cov"))}
    return run | {"a": np.array([j[0] for j, _ in got])}, [j for j, _ in got]


if __name__ == "__main__":
    what = sys.argv[1]
    z, B = dict(np.load(DIR / "fit_0.npz")), cycles.prepare()[5]
    real = dict(np.load(OUT / "2_2.npz"))
    north = northern(z, real["a"])
    w, r = weights(real["ev"], north)
    prior = {bool(k): w[north == k][0] for k in (True, False)}
    own = lambda run: np.array([prior[bool(k)] for k in northern(z, run["a"])])
    first = np.load(OUT / "1_2.npz")
    lr = first["ev"].max((1, 2)) - first["ev"][:, :, 0].max(1)
    without = first["species"][lr > 3].tolist()
    if what == "placebo":
        third = {
            k: real[k][np.isin(real["a"], np.arange(0, 10**5, 3))] for k in ("a", "ev", "q", "cov", "species")
        }
        runs = {"+-+- the cycle": third} | {
            f"{SIGNS} placebo": dict(np.load(OUT / f"2_{k}.npz"))
            for k, SIGNS in (("4a", "++--"), ("4b", "+--+"))
        }
        for name, run in runs.items():
            share = weights(run["ev"], northern(z, run["a"]))[0].mean(0).sum(0)
            s = summary(run, posterior(run["ev"], own(run)), z, B)
            p = s[:, 2, 0]
            print(
                f"{name:16s} {len(p)} species; P over 0.5: {(p > 0.5).sum()}, 0.8: {(p > 0.8).sum()}, 0.95: {(p > 0.95).sum()}; expected {p.sum():.1f}; own shares of tau",
                share.round(3),
            )
            print("   top:", ", ".join(f"{run['species'][k]} {p[k]:.2f}" for k in np.argsort(-p)[:8]))
            for i, g in enumerate(REGIONS):
                print(f"   {g:10s} P over 0.8: {(s[:, 1, i] > 0.8).sum()}")
    if what == "planted":
        part, seen = float(sys.argv[2]) if len(sys.argv) > 2 else 0.7, cycles.observations()
        live = np.array([lives(z, a) for a in real["a"]])
        there = live[:, z["ne"][:, 0] >= 730].sum(1) / live.sum(1)
        p0 = summary({k: real[k] for k in ("a", "ev", "q", "cov")}, r, z, B)[:, 2, 0]
        pick = np.flatnonzero((there > 0.1) & (z["group"][real["a"]] == 1) & (p0 < 0.1))
        pick = np.random.default_rng(0).permutation(pick)[:120]
        run, jobs = fits([(real["a"][k], part, None) for k in pick], real, without, 2)
        s = summary(run, posterior(run["ev"], own(run)), z, B)
        lapland = seen.filter((cycles.pl.col("n") >= 742) & (cycles.pl.col("year") >= cycles.Y0)).unique(
            ["species", "n", "e", "year"]
        )
        for i, g, east in ((6, "N Lapland W", False), (7, "N Lapland E", True)):
            c = lapland.filter((cycles.pl.col("e") >= 345) == east).group_by("species").len()
            c = dict(c.iter_rows())
            m = np.array([c.get(z["species"][j[0]], 0) for j in jobs])
            for lo, hi in ((10, 30), (30, 60), (60, 1000)):
                k = (m >= lo) & (m < hi)
                x = np.exp(np.abs(np.log(s[k, 0, i])))
                right = (s[k, 0, i] > 1) == east
                found = s[k, 1, i] > 0.8
                print(
                    f"  odds {1 / (1 - part):4.1f} planted, {g}, {lo}-{hi} finds before: {k.sum():3d} species, P over 0.8 in {found.mean():.2f}, right way {right[found].mean() if found.any() else np.nan:.2f}, median ratio of those {np.median(x[found]) if found.any() else np.nan:.1f}",
                    flush=True,
                )
    if what == "effort":
        s = summary({k: real[k] for k in ("a", "ev", "q", "cov")}, r, z, B)
        pick = np.flatnonzero((s[:, 1, 4:].max(1) > 0.5) & (real["finds"] < 6000))
        res = {}
        for how in ("none", "count", "all"):
            run, jobs = fits([(real["a"][k], None, how) for k in pick], real, without)
            res[how] = dict(
                zip([j[0] for j in jobs], summary(run, posterior(run["ev"], own(run)), z, B), strict=True)
            )
        print(
            "odds of a find in even years against odd ones: without effort / species count / and the common part"
        )
        both = []
        for j in pick:
            x = [res[h].get(real["a"][j]) for h in res]
            line = f"{real['species'][j]:26s}"
            for i, g in ((6, "W"), (7, "E")):
                line += (
                    f"   {g} "
                    + " / ".join("     -" if v is None else f"{v[0, i]:6.2f}" for v in x)
                    + f"  P {x[2][1, i]:.2f}"
                )
                if x[2][1, i] > 0.8:
                    both.append([np.nan if v is None else np.log(v[0, i]) for v in x])
            print(line)
        b = np.array(both)
        for k, h in ((0, "without effort"), (1, "with the count only")):
            ok = np.isfinite(b[:, k])
            print(
                f"{h}: other phase than with all in {(b[ok, k] * b[ok, 2] < 0).sum()} of {ok.sum()} clear cases, median change of log odds {np.median(np.abs(b[ok, k] - b[ok, 2])):.2f}"
            )
    if what == "tilt":
        # the cycle of each ordinary species with a wide prior: is there more of it than chance gives, and all one way?
        i0, j0 = 2, int(np.flatnonzero(TAU == 1.0)[0])
        (n, e), rng = z["ne"].T, np.random.default_rng(0)
        first = {g: B[f(n, e)].mean(0) for g, f in REGIONS.items()}
        sign = cycles.signs("2")
        for g, name in enumerate(("butterflies", "macros", "search", "micros")):
            c = (sign[:, None] * real["common"][g]).mean(0)
            print(
                f"{name:12s} shared by all, odds even/odd after the species count: "
                + "  ".join(f"{k} {np.exp(2 * b @ c):.2f}" for k, b in first.items())
            )
        p0 = summary({k: real[k] for k in ("a", "ev", "q", "cov")}, r, z, B)[:, 2, 0]
        for region, f in REGIONS.items():
            zs = []
            for k in np.flatnonzero((p0 < 0.5) & (z["group"][real["a"]] == 1)):
                live = f(n, e) * lives(z, real["a"][k])
                if live.sum() < 0.03 * lives(z, real["a"][k]).sum():
                    continue
                b = live @ B / live.sum()
                i = r[k].sum(1).argmax()
                C, m = real["cov"][k, i, j0], real["q"][k, i, j0]
                zs.append((b @ m, np.sqrt(b @ C @ b), b @ b * TAU[j0] ** 2))
            m, sd, prior = np.array(zs).T
            keep = sd**2 < 0.5 * prior  # the data say something
            m, sd = (
                m[keep] / (1 - sd[keep] ** 2 / prior[keep]),
                sd[keep] / np.sqrt(1 - sd[keep] ** 2 / prior[keep]),
            )
            print(
                f"{region:10s} {keep.sum():4d} ordinary macros: median odds even/odd {np.exp(2 * np.median(m)):.2f}; m/sd has mean {np.mean(m / sd):+.2f} and spread {np.std(m / sd):.2f} (1 by chance); spread of true log odds {2 * np.sqrt(max((m**2 - sd**2).mean(), 0)):.2f}"
            )
    if what == "halves":
        # the likely species again from 1991-2008 and from 2009-26 alone: same regions, same phase?
        s = summary({k: real[k] for k in ("a", "ev", "q", "cov")}, r, z, B)
        pick = np.flatnonzero(s[:, 2, 0] > 0.8)
        res = []
        for half in ((0, 18), (18, 36)):
            run, jobs = fits([(real["a"][k], None, half) for k in pick], real, without)
            res.append(dict(zip(run["a"], summary(run, posterior(run["ev"], own(run)), z, B), strict=True)))
        same = total = 0
        for k in pick:
            a = real["a"][k]
            if a not in res[0] or a not in res[1]:
                print(f"{real['species'][k]:26s} too few finds in one half")
                continue
            line = ""
            for i, g in enumerate(REGIONS):
                x, y = res[0][a][:, i], res[1][a][:, i]
                if s[k, 1, i] > 0.8 and max(x[1], y[1]) > 0.5:
                    both = min(x[1], y[1]) > 0.5
                    ok = (x[0] > 1) == (y[0] > 1)
                    total, same = total + both, same + (both and ok)
                    line += (
                        f"  {g} {x[0]:.2f}/{y[0]:.2f}"
                        + ("" if ok else " CHANGED" if both else "")
                        + ("" if both else " (one half unsure)")
                    )
            print(f"{real['species'][k]:26s}{line}")
        print(
            f"odds even/odd in the two halves; where both are clear, the same phase in {same} of {total} regions"
        )

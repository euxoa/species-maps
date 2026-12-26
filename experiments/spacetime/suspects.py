"""Lists for an expert: possible splits and changes of identification, and candidates for stable species. suspects.py RUN RUN2"""

import sys
import numpy as np, polars as pl
import gauge
from species_maps.paths import STATIC

zs = [gauge.load(f) for f in sys.argv[1:3]]
z = zs[0][0]
names, n = z["species"], z["sq"]
end = lambda x: x[-2:].mean(0) - x[:3].mean(0)
north = z["ne"][:, 0]
every = np.ones(len(north), bool)
E = np.array([end(gauge.trend(a, every)) for a, _, _ in zs])
e = E.mean(0)
ok = n >= 50
print(
    "late-early change, logit: sd over species %.2f, robust sd %.2f, mean %.2f; run-to-run sd %.2f"
    % (
        e[ok].std(),
        1.4826 * np.median(abs(e[ok] - np.median(e[ok]))),
        e[ok].mean(),
        (E[0] - E[1])[ok].std() / 2**0.5,
    )
)
s = np.mean([g[:, 0] for _, _, g in zs], 0)
for d in (-1, -0.5, 0.5, 1):
    print(
        f"  if effort per listed species really changed by {d:+.1f} doublings: share of species growing {100 * np.mean(e[ok] - d * np.log(2) * s[ok] > 0):.0f}%"
    )
grp = np.array(["night macros", "day fliers", "micros"])[z["Wa"].argmax(1)]
for g in np.unique(grp):
    m = ok & (grp == g)
    print(
        f"  {g:13s} n {m.sum():4d} median change {np.median(e[m]):+.2f}  growing {100 * np.mean(e[m] > 0):.0f}%"
    )
# pairs in a genus: one rises, one falls, and they live in the same squares
S = z["b"] + z["S"] @ z["A"].T
S = S - S.mean(0)
S /= S.std(0)
genus = np.array([x.split()[0] for x in names])
out = []
for g in np.unique(genus[n >= 30]):
    i = np.flatnonzero((genus == g) & (n >= 30))
    for a in i:
        for b in i:
            if e[a] > 0.7 and e[b] < -0.5:
                out.append((min(e[a], -e[b]) * max((S[:, a] * S[:, b]).mean(), 0), a, b))
print("\npossible splits: riser / faller, same genus, similar map")
for q, a, b in sorted(out, reverse=True)[:22]:
    print(f"  {names[a]:28s} {e[a]:+.1f} ({n[a]:4d} sq)   {names[b]:28s} {e[b]:+.1f} ({n[b]:4d} sq)")
# quiet everywhere and in every period, whatever the gauge
dev = np.zeros(len(names))
for a, P, G in zs:
    m = n >= 50
    X = gauge.trend(a, every)
    q = gauge.robust(G[m], X[:, m], np.ones(m.sum()))
    regs = [
        gauge.trend(a, (north >= lo) & (north < hi)) for lo, hi in (gauge.REG["south"], gauge.REG["middle"])
    ]
    for Y in [X, X - q @ G.T, *regs]:
        dev = np.maximum(dev, np.sqrt((Y**2).mean(0)))
print("\nquietest common species (300+ squares): largest rms change under all gauges, by group")
for g in np.unique(grp):
    i = np.flatnonzero((grp == g) & (n >= 300))
    i = i[np.argsort(dev[i])][:16]
    print(" ", g + ":", ", ".join(f"{names[k]} {dev[k]:.2f}" for k in i))

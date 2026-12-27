"""Ten exact tables for torusallreduce-lab. Run: python3 benchmarks/benchmark.py"""
import itertools, random, sys
from collections import Counter, defaultdict
from fractions import Fraction
sys.path.insert(0, ".")
from torusallreduce.model import *

def f(x, nd=4):
    return f"{float(x):.{nd}f}"

print("== 1. Paper reference arithmetic (abstract claims, not reproduced) ==")
print(" m   N  vol=2(N-1) rounds<=2m-1 avg_bound perfect_chunks=2m^2 staged_t=m-1 ratio<=1+1/t")
for m in (4, 6, 8, 10, 12):
    n = m * m
    print(f" {m:2d} {n:4d} {2*(n-1):6d} {2*m-1:8d} {f(averaging_bound(m))} {2*n:8d} {2*m*(m-1):8d} {f(1+Fraction(1,m-1))}")

print("\n== 2. Chunk count sweep, m=8, spread roots: ratio to averaging bound ==")
m = 8
for k in (1, 2, 4, 8, 16, 32, 64, 128, 256):
    roots = roots_spread(m, k)
    row = []
    for pol in ("xy", "mixed", "frac_xy_yx", "equal_parent"):
        row.append(f"{pol}={f(evaluate(m, roots, pol)['ratio'])}")
    print(f" K={k:4d} " + " ".join(row))

print("\n== 3. Torus size at K=N (one chunk rooted at every node) ==")
for m in (4, 6, 8, 10):
    roots = roots_spread(m, m * m)
    row = []
    for pol in ("xy", "mixed", "frac_xy_yx", "hfirst", "equal_parent"):
        ev = evaluate(m, roots, pol)
        row.append(f"{pol} obj={f(ev['objective'])} ratio={f(ev['ratio'])}")
    print(f" m={m} " + " | ".join(row))

print("\n== 4. Root placement, K=N/2, equal_parent ==")
for m in (4, 6, 8):
    k = m * m // 2
    rng = random.Random(7)
    rand_roots = [rng.choice(nodes(m)) for _ in range(k)]
    for name, roots in (("spread", roots_spread(m, k)),
                        ("clustered", roots_clustered(m, k)),
                        ("same", roots_same(m, k)),
                        ("random(seed7)", rand_roots)):
        ev = evaluate(m, roots, "equal_parent")
        print(f" m={m} K={k} {name:14s} obj={f(ev['objective'])} ratio={f(ev['ratio'])}")

print("\n== 5. Census: all XY/YX assignments, m=4, K=16 (float census, exact extremes) ==")
m, roots = 4, roots_spread(4, 16)
def chunk_vec(root, order):
    d = defaultdict(float)
    for v in nodes(m):
        if v == root: continue
        p = step_order(m, v, root, order); dep = depth(m, v, root)
        d[(m - dep, v, p)] += 1 / 16; d[(m + dep - 1, p, v)] += 1 / 16
    return d
xy = [chunk_vec(r, "XY") for r in roots]; yx = [chunk_vec(r, "YX") for r in roots]
keys = sorted(set().union(*[set(d) for d in xy + yx]))
base = [sum(yx[c].get(kk, 0.0) for c in range(16)) for kk in keys]
diff = [[xy[c].get(kk, 0.0) - yx[c].get(kk, 0.0) for kk in keys] for c in range(16)]
dist = Counter(); best = (1e9, None); worst = (0.0, None)
for mask in range(1 << 16):
    load = base[:]
    for c in range(16):
        if mask >> c & 1:
            dc = diff[c]
            for i in range(len(keys)): load[i] += dc[i]
    peaks = {}
    for kk, val in zip(keys, load):
        if val > peaks.get(kk[0], 0.0): peaks[kk[0]] = val
    obj = sum(peaks.values()); dist[round(obj, 6)] += 1
    if obj < best[0]: best = (obj, mask)
    if obj > worst[0]: worst = (obj, mask)
print(f" distinct objectives: {sorted(dist.items())}")
print(f" best mask={best[1]:016b} obj={best[0]} worst mask={worst[1]:016b} obj={worst[0]}")
print(f" alternating (mixed) obj={f(evaluate(4, roots, 'mixed')['objective'])}")

print("\n== 6. Census: all root subsets, m=4, K=8, equal_parent (float census) ==")
objs = []
for subset in itertools.combinations(nodes(4), 8):
    objs.append(float(evaluate(4, list(subset), "equal_parent")["objective"]))
objs.sort()
print(f" subsets={len(objs)} min={objs[0]:.4f} (x{objs.count(objs[0])}) "
      f"p25={objs[len(objs)//4]:.4f} median={objs[len(objs)//2]:.4f} max={objs[-1]:.4f}")
print(f" spread roots obj={f(evaluate(4, roots_spread(4,8), 'equal_parent')['objective'])}")

print("\n== 7. Staggering chunk starts (mixed, K=N): sum-of-peaks vs max peak ==")
for m in (4, 8):
    k = m * m; roots = roots_spread(m, k)
    for s in (0, 1, 2, 4, 8):
        ev = evaluate(m, roots, "mixed", offsets=[i % (s + 1) for i in range(k)])
        print(f" m={m} stagger<={s} rounds={ev['rounds']} obj={f(ev['objective'])} max_peak={f(ev['max_peak'])}")

print("\n== 8. Tolerance budget: min K (spread roots, equal_parent) with ratio<=1+eps ==")
for m in (4, 6, 8):
    vals = []
    for k in range(1, m * m + 1):
        vals.append((k, evaluate(m, roots_spread(m, k), "equal_parent")["ratio"]))
    out = []
    for eps in (Fraction(1, 2), Fraction(1, 4), Fraction(1, 10), Fraction(1, 20), Fraction(0)):
        ks = [k for k, r in vals if r <= 1 + eps]
        out.append(f"eps={float(eps):.2f}:K={min(ks) if ks else '-'}")
    print(f" m={m} " + " ".join(out))

print("\n== 9. Per-chunk header overhead: cost = objective + K*h (m=8, equal_parent) ==")
m = 8
obj_by_k = {k: evaluate(m, roots_spread(m, k), "equal_parent")["objective"]
            for k in (1, 2, 4, 8, 16, 32, 64, 128)}
for h in (Fraction(1, 1000), Fraction(1, 200), Fraction(1, 50), Fraction(1, 10)):
    costs = {k: obj + k * h for k, obj in obj_by_k.items()}
    bk = min(costs, key=costs.get)
    print(f" h={float(h):.3f} best K={bk} cost={f(costs[bk])} (K=64 cost={f(costs[64])}, K=32 cost={f(costs[32])})")

print("\n== 10. Link failures + odd tori (equal_parent, K=N) ==")
m = 8; roots = roots_spread(m, 64)
base_ev = evaluate(m, roots, "equal_parent")
print(f" m=8 no failure obj={f(base_ev['objective'])} vol={base_ev['volume']} rounds={base_ev['rounds']}")
one = frozenset({((0, 0), (1, 0))})
ev = evaluate(m, roots, "equal_parent", failed=one)
print(f" m=8 one directed link failed obj={f(ev['objective'])} ratio={f(ev['ratio'])} vol={ev['volume']} rounds={ev['rounds']}")
cut = frozenset({((3, y), (4, y)) for y in range(m)})
ev = evaluate(m, roots, "equal_parent", failed=cut)
print(f" m=8 column cut (8 links) obj={f(ev['objective'])} ratio={f(ev['ratio'])} vol={ev['volume']} rounds={ev['rounds']}")
rng = random.Random(11)
all_links = [(v, w) for v in nodes(m) for w in neighbours(m, v)]
rand_fail = frozenset(rng.sample(all_links, len(all_links) // 10))
try:
    ev = evaluate(m, roots, "equal_parent", failed=rand_fail)
    print(f" m=8 random 10% links failed obj={f(ev['objective'])} ratio={f(ev['ratio'])} vol={ev['volume']} rounds={ev['rounds']}")
except ValueError as e:
    print(f" m=8 random 10% links failed: {e}")
for m in (5, 7):
    ev = evaluate(m, roots_spread(m, m * m), "equal_parent")
    pc = Counter(len(parents(m, v, (0, 0))) for v in nodes(m) if v != (0, 0))
    print(f" odd m={m} K={m*m} obj={f(ev['objective'])} ratio={f(ev['ratio'])} rounds={ev['rounds']} parent_counts={dict(sorted(pc.items()))}")
for m in (4, 8):
    pc = Counter(len(parents(m, v, (0, 0))) for v in nodes(m) if v != (0, 0))
    print(f" even m={m} parent_counts={dict(sorted(pc.items()))}")

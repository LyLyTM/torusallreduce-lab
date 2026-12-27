"""Exact (Fraction) load model for chunked AllReduce on an m x m torus.

Self-formalised model inspired by arXiv:2612.38332 (abstract only).
Each of K chunks has size M/K (M=1) and a root.  A chunk is reduced
toward its root along shortest paths and broadcast back along the
reverse hops.  A node at distance d from the root sends its partial
in reduce round ``D-d`` and receives the result in broadcast round
``D+d-1``, where D is the torus diameter (m for even m).  Policies
differ in how a node chooses/splits among shortest-path parents.
The objective is the sum over rounds of the peak directed-link load;
the averaging bound is total byte-hops / number of directed links.
"""
from collections import defaultdict, deque
from functools import lru_cache
from fractions import Fraction

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def nodes(m):
    return [(x, y) for x in range(m) for y in range(m)]


def _axis_dist(a, b, m):
    d = (b - a) % m
    return min(d, m - d)


@lru_cache(maxsize=None)
def depth(m, v, root):
    return _axis_dist(v[0], root[0], m) + _axis_dist(v[1], root[1], m)


def diameter(m):
    return 2 * (m // 2)


def neighbours(m, v):
    return [((v[0] + dx) % m, (v[1] + dy) % m) for dx, dy in DIRS]


@lru_cache(maxsize=None)
def parents(m, v, root):
    """Neighbours of v one step closer to root (shortest-path parents)."""
    d = depth(m, v, root)
    return [w for w in neighbours(m, v) if depth(m, w, root) == d - 1]


def step_order(m, v, root, order):
    """One shortest step toward root, resolving the first axis first.

    Antipodal ties (distance m/2 on an axis) step in the + direction.
    """
    dims = (0, 1) if order == "XY" else (1, 0)
    for dim in dims:
        d = (root[dim] - v[dim]) % m
        if d == 0:
            continue
        s = 1 if d <= m - d else -1
        w = list(v)
        w[dim] = (v[dim] + s) % m
        return tuple(w)
    return None


def roots_spread(m, k):
    n = m * m
    if k <= n:
        idx = [i * n // k for i in range(k)]
    else:
        idx = [i % n for i in range(k)]
    return [(i // m, i % m) for i in idx]


def roots_clustered(m, k):
    return [((i // m) % m, i % m) for i in range(k)]


def roots_same(m, k):
    return [(0, 0)] * k


def averaging_bound(m):
    """Total minimum byte-hops 2(N-1) over 4N directed links (M=1)."""
    n = m * m
    return Fraction(2 * (n - 1), 4 * n)


def _distances_to_root(m, root, failed):
    """BFS distance from every node to root in the remaining digraph."""
    dist = {root: 0}
    q = deque([root])
    while q:
        w = q.popleft()
        for v in neighbours(m, w):
            if v in dist or (v, w) in failed:
                continue
            dist[v] = dist[w] + 1
            q.append(v)
    return dist


def schedule_loads(m, roots, policy="equal_parent", sizes=None,
                   offsets=None, failed=frozenset()):
    """Return dict {(round, src, dst): Fraction load}.

    Policies: 'xy' / 'yx' (dimension order), 'mixed' (alternate XY/YX
    by chunk index), 'frac_xy_yx' (each chunk split half XY, half YX),
    'equal_parent' (split equally among all shortest-path parents),
    'hfirst' (3/4 of the split to horizontal parents when both kinds
    exist).  ``failed`` removes directed links; routing then follows
    BFS shortest paths in the remaining digraph (equal_parent only).
    """
    k = len(roots)
    if sizes is None:
        sizes = [Fraction(1, k)] * k
    if offsets is None:
        offsets = [0] * k
    if sum(sizes) != 1:
        raise ValueError("chunk sizes must sum to 1")
    load = defaultdict(Fraction)
    big_d = diameter(m)
    for c, root in enumerate(roots):
        if failed:
            if policy != "equal_parent":
                raise ValueError("failed links need equal_parent routing")
            dist = _distances_to_root(m, root, failed)
            if len(dist) < m * m:
                raise ValueError("failed links disconnect the torus")
            dmax = max(dist.values())
        for v in nodes(m):
            if v == root:
                continue
            if failed:
                d = dist[v]
                ps = [w for w in neighbours(m, v)
                      if (v, w) not in failed and dist[w] == d - 1]
                shares = [(p, Fraction(1, len(ps))) for p in ps]
                r_round = offsets[c] + dmax - d
                b_round = offsets[c] + dmax + d - 1
            else:
                d = depth(m, v, root)
                r_round = offsets[c] + big_d - d
                b_round = offsets[c] + big_d + d - 1
                if policy in ("xy", "yx"):
                    shares = [(step_order(m, v, root, policy.upper()),
                               Fraction(1))]
                elif policy == "mixed":
                    order = "XY" if c % 2 == 0 else "YX"
                    shares = [(step_order(m, v, root, order), Fraction(1))]
                elif policy == "frac_xy_yx":
                    shares = [(step_order(m, v, root, "XY"), Fraction(1, 2)),
                              (step_order(m, v, root, "YX"), Fraction(1, 2))]
                elif policy == "equal_parent":
                    ps = parents(m, v, root)
                    shares = [(p, Fraction(1, len(ps))) for p in ps]
                elif policy == "hfirst":
                    ps = parents(m, v, root)
                    horiz = [p for p in ps if p[1] == v[1]]
                    vert = [p for p in ps if p[0] == v[0]]
                    shares = []
                    for p in ps:
                        if horiz and vert:
                            w = (Fraction(3, 4) / len(horiz) if p in horiz
                                 else Fraction(1, 4) / len(vert))
                        else:
                            w = Fraction(1, len(ps))
                        shares.append((p, w))
                else:
                    raise ValueError(f"unknown policy {policy!r}")
            for p, w in shares:
                sz = sizes[c] * w
                load[(r_round, v, p)] += sz
                load[(b_round, p, v)] += sz
    return dict(load)


def evaluate(m, roots, policy="equal_parent", **kw):
    """Objective summary: peaks per round, sum, ratio to averaging bound."""
    load = schedule_loads(m, roots, policy, **kw)
    peak_by_round = {}
    for (r, _, _), val in load.items():
        if val > peak_by_round.get(r, Fraction(0)):
            peak_by_round[r] = val
    rounds = sorted(peak_by_round)
    peaks = [peak_by_round[r] for r in rounds]
    volume = sum(load.values())
    avg = volume / (4 * m * m)
    total = sum(peaks)
    return {
        "load": load, "peaks": peaks, "rounds": len(rounds),
        "volume": volume, "avg": avg, "objective": total,
        "ratio": total / avg, "max_peak": max(peaks),
    }

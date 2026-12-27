import sys, unittest
from collections import Counter
from fractions import Fraction
sys.path.insert(0, ".")
from torusallreduce.model import *

class TestModel(unittest.TestCase):
    def test_volume_invariant_all_policies(self):
        for pol in ("xy", "yx", "mixed", "frac_xy_yx", "hfirst", "equal_parent"):
            ev = evaluate(6, roots_spread(6, 36), pol)
            self.assertEqual(ev["volume"], 70, pol)  # 2(N-1), N=36

    def test_equal_parent_perfect_at_k_equals_n(self):
        for m in (4, 6, 8, 5, 7):
            ev = evaluate(m, roots_spread(m, m * m), "equal_parent")
            self.assertEqual(ev["ratio"], 1, m)
            self.assertEqual(ev["objective"], averaging_bound(m), m)

    def test_xy_saturates_beyond_n_chunks(self):
        a = evaluate(8, roots_spread(8, 64), "xy")["objective"]
        b = evaluate(8, roots_spread(8, 128), "xy")["objective"]
        c = evaluate(8, roots_spread(8, 256), "xy")["objective"]
        self.assertEqual(a, b); self.assertEqual(b, c); self.assertEqual(a, 1)

    def test_policy_ordering_m8(self):
        roots = roots_spread(8, 64)
        objs = {p: evaluate(8, roots, p)["objective"]
                for p in ("xy", "mixed", "frac_xy_yx", "equal_parent")}
        self.assertGreater(objs["xy"], objs["mixed"])
        self.assertGreater(objs["mixed"], objs["frac_xy_yx"])
        self.assertGreater(objs["frac_xy_yx"], objs["equal_parent"])

    def test_root_placement_matters(self):
        spread = evaluate(8, roots_spread(8, 32), "equal_parent")["ratio"]
        clustered = evaluate(8, roots_clustered(8, 32), "equal_parent")["ratio"]
        same = evaluate(8, roots_same(8, 32), "equal_parent")["ratio"]
        self.assertLess(spread, clustered); self.assertLess(clustered, same)
        self.assertEqual(clustered, 2)

    def test_spread_subset_optimum_m4_k8(self):
        ev = evaluate(4, roots_spread(4, 8), "equal_parent")
        self.assertEqual(ev["objective"], Fraction(35, 48))

    def test_stagger_hurts_sum_of_peaks(self):
        roots = roots_spread(8, 64)
        base = evaluate(8, roots, "mixed")["objective"]
        stag = evaluate(8, roots, "mixed",
                        offsets=[i % 2 for i in range(64)])["objective"]
        self.assertGreater(stag, base)

    def test_link_failure_preserves_volume_raises_ratio(self):
        roots = roots_spread(8, 64)
        ev = evaluate(8, roots, "equal_parent",
                      failed=frozenset({((0, 0), (1, 0))}))
        self.assertEqual(ev["volume"], 126)
        self.assertGreater(ev["ratio"], 1)

    def test_parent_counts_even_vs_odd(self):
        pc = Counter(len(parents(8, v, (0, 0))) for v in nodes(8) if v != (0, 0))
        self.assertEqual(dict(pc), {1: 12, 2: 38, 3: 12, 4: 1})
        pc = Counter(len(parents(7, v, (0, 0))) for v in nodes(7) if v != (0, 0))
        self.assertEqual(dict(pc), {1: 12, 2: 36})

    def test_sizes_must_sum_to_one(self):
        with self.assertRaises(ValueError):
            schedule_loads(4, roots_spread(4, 4), sizes=[Fraction(1, 2)] * 4)

    def test_spread_roots_distinct(self):
        for k in (1, 7, 32, 64):
            self.assertEqual(len(set(roots_spread(8, k))), k)

    def test_averaging_bound(self):
        self.assertEqual(averaging_bound(8), Fraction(63, 128))

if __name__ == "__main__":
    unittest.main()

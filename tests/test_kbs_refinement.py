"""Finite checks for the histogram refinements of Section 3.6.

Signatures below come from all actual completions, not a threshold shortcut.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import heapify, heappop, heappush
from itertools import combinations_with_replacement, product
from unittest import TestCase

from experiments.decision_code import Code


@lru_cache(None)
def histograms(s, k):
    return tuple(tuple(row.count(i) for i in range(k))
                 for row in combinations_with_replacement(range(k), s))


def action(h, y, t):
    return next((j for j, (a, b) in enumerate(zip(h, y)) if a + b >= t), -1)


def minimum_length(weights):
    """Unnormalised cost. A zero-weight action still needs a codeword."""
    queue = list(weights)
    heapify(queue)
    length = 0
    while len(queue) > 1:
        weight = heappop(queue) + heappop(queue)
        length += weight
        heappush(queue, weight)
    return length


class TestRefinement(TestCase):

    def test_classes_by_exhaustive_completion(self):
        # Includes both smallest separating cases (7,4,4) and (11,5,6).
        for n in range(2, 12):
            for k in range(2, 6):
                for t in range(n // 2 + 1, n + 1):
                    code = Code(n, k, t)
                    largest = 0
                    for s in range(1, n):
                        signatures = defaultdict(set)
                        totals = Counter()
                        for h in histograms(s, k):
                            sig = tuple(action(h, y, t) for y in histograms(n - s, k))
                            signatures[sig].add(code.encode(h))
                            totals[sig] += 1
                        self.assertEqual(len(signatures), code.sizes(s)[0])
                        self.assertEqual(len(set.union(*signatures.values())), len(signatures))
                        for sig, ids in signatures.items():
                            self.assertEqual(len(ids), 1)
                            self.assertEqual(set(sig), set(code.options(s, next(iter(ids)))))
                            if totals[sig] > 1:
                                largest = max(largest, len(set(sig)))
                    self.assertEqual(largest <= 2, n - t <= 2 or k <= 3, (n,k,t))
                    self.assertEqual(largest <= 3, n - t <= 4 or k <= 4, (n,k,t))

    def test_three_action_merger(self):
        rows = list(product(range(1, 5), repeat=3))
        for a, b, c in product(rows, repeat=3):
            rows3 = (a, b, c)
            old = sum(map(minimum_length, rows3))
            new = minimum_length(map(sum, zip(*rows3)))
            masses = list(map(sum, rows3))
            self.assertLessEqual(new - old, sum(masses) - max(masses))

    def test_strict_four_action_example_with_full_support(self):
        # 999/1000 prescribed mass and 1/1000 independent uniform votes.
        n, k, t, s = 11, 5, 6, 7
        h, hp = (2,2,2,1,0), (2,2,2,0,1)
        code = Code(n, k, t)
        self.assertEqual(code.encode(h), code.encode(hp))
        outputs = {0,1,2,-1}
        for hist in (h, hp):
            self.assertEqual({action(hist, y, t) for y in histograms(n-s,k)}, outputs)
        for hist, winner in ((h,0), (h,1), (hp,2)):
            exterior = tuple((n-s)*int(j==winner) for j in range(k))
            self.assertEqual(action(hist, exterior, t), winner)
        # Lengths (1,2,3,3) for the four actions, including legal review.
        main_lower = 10 + minimum_length([7, 2, 1, 0])
        special = 9 + 2 + 7 + 2*2 + 1
        # All remaining histograms start with 11. Fixed replies can encode k+1 actions.
        remaining = len(histograms(s,k)) - 2
        worst = 2 + (remaining - 1).bit_length() + k.bit_length()
        self.assertEqual((main_lower, special, worst), (24, 23, 14))
        self.assertLess(999*special + 10*worst, 999*main_lower)

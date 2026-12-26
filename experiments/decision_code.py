"""Exact one-query decision codes for a fixed strict-majority threshold.

Each voter adds one vote to one of k categories. The complement can be any
histogram of the remaining size. Only the decision, not the exact counts,
must be preserved. No table of histograms, completions or messages is built.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import comb
from operator import index


def _integer(value):
    try:
        return index(value)
    except TypeError as exc:
        raise ValueError("integer required") from exc


def _simplex(d, lower, upper):
    """Count d nonnegative integers with total in [lower, upper]."""
    if upper < max(0, lower):
        return 0
    return comb(upper + d, d) - (comb(lower + d - 1, d) if lower > 0 else 0)


def _value_rank(values, lower, upper):
    rank = 0
    for d, x in zip(range(len(values), 0, -1), values):
        if x:
            rank += _simplex(d, lower, upper) - _simplex(d, lower - x, upper - x)
            lower -= x
            upper -= x
    return rank


def _value_unrank(d, lower, upper, rank):
    values = []
    while d:
        total = _simplex(d, lower, upper)
        # Count vectors whose next coordinate is strictly less than x by
        # shifting that coordinate down by x in the complementary set.
        left, right = 0, upper + 1
        while left + 1 < right:
            x = (left + right) // 2
            less = total - _simplex(d, lower - x, upper - x)
            if less <= rank:
                left = x
            else:
                right = x
        rank -= total - _simplex(d, lower - left, upper - left)
        values.append(left)
        lower -= left
        upper -= left
        d -= 1
    return tuple(values)


def _subset_rank(labels):
    """Colexicographic rank of an increasing sequence of zero-based labels."""
    return sum(comb(j, i) for i, j in enumerate(labels, 1))


def _subset_unrank(k, m, rank):
    if k == m:
        return tuple(range(k))
    labels = []
    for i in range(m, 0, -1):
        left, right = i - 1, k
        while left + 1 < right:
            j = (left + right) // 2
            if comb(j, i) <= rank:
                left = j
            else:
                right = j
        rank -= comb(left, i)
        labels.append(left)
        k = left
    return tuple(reversed(labels))


@dataclass(frozen=True, slots=True)
class _Block:
    m: int
    lower: int
    upper: int
    ways: int
    start: int
    stop: int


@dataclass(frozen=True, slots=True)
class Code:
    """Ranks and minimal alphabet sizes, conditioned on public subtree size.

    Ranks, like category IDs, start at zero. The review decision is -1.
    Use (size - 1).bit_length() for the fixed binary width of an alphabet.
    """

    n: int
    k: int
    t: int

    def __post_init__(self):
        for name in ("n", "k", "t"):
            object.__setattr__(self, name, _integer(getattr(self, name)))
        if self.n < 1 or self.k < 1 or not self.n < 2 * self.t <= 2 * self.n:
            raise ValueError("require n >= 1, k >= 1 and n/2 < t <= n")

    def _hist(self, hist):
        hist = tuple(map(_integer, hist))
        if len(hist) != self.k or min(hist) < 0 or sum(hist) > self.n:
            raise ValueError("invalid histogram")
        return hist

    def decide(self, hist):
        """Decision on a full histogram of n single votes."""
        hist = self._hist(hist)
        if sum(hist) != self.n:
            raise ValueError("decide requires a full histogram")
        return next((j for j, h in enumerate(hist) if h >= self.t), -1)

    @lru_cache(maxsize=2048)
    def _layout(self, s):
        if not 0 <= s <= self.n:
            raise ValueError("subtree size outside [0,n]")
        floor = max(0, self.t - (self.n - s))
        # Constant winners occupy IDs 0,...,k-1 when possible.
        offset = self.k if s >= self.t else 0
        review = int(self.k * (self.t - 1) >= self.n)
        max_options = int(offset > 0)
        blocks = []
        candidates = (self.k,) if floor == 0 else range(min(self.k, s // floor) + 1)
        for m in candidates:
            remaining = s - m * floor
            lower = max(0, remaining - (self.k - m) * max(0, floor - 1))
            # With two or more viable labels, h_j <= n-t < t automatically.
            upper = min(remaining, self.t - 1 - floor) if m == 1 else remaining
            ways = _simplex(m, lower, upper)
            if not ways:
                continue
            stop = offset + comb(self.k, m) * ways
            blocks.append(_Block(m, lower, upper, ways, offset, stop))
            offset = stop
            max_options = max(max_options, m + review)
        return floor, tuple(blocks), offset, max_options

    def sizes(self, s):
        """(A_s, B_s) for upward summaries and conditional downward decisions."""
        return self._layout(_integer(s))[2:]

    def widths(self, s):
        """Fixed-width payload bits, including zero for singleton alphabets."""
        a, b = self.sizes(s)
        return (a - 1).bit_length(), (b - 1).bit_length()

    def root_costs(self, edges):
        """Both-direction payload costs for each root of a labeled undirected tree."""
        neighbors = [set() for _ in range(self.n)]
        count = 0
        for i, j in edges:
            i, j = _integer(i), _integer(j)
            if not 0 <= i < self.n or not 0 <= j < self.n or i == j or j in neighbors[i]:
                raise ValueError("invalid undirected tree edge")
            neighbors[i].add(j)
            neighbors[j].add(i)
            count += 1
        if count != self.n - 1:
            raise ValueError("a tree has n-1 edges")
        order, parent = [0], [-1] * self.n
        parent[0] = 0
        for i in order:
            for j in neighbors[i]:
                if parent[j] == -1:
                    parent[j] = i
                    order.append(j)
        if len(order) != self.n:
            raise ValueError("tree must be connected")
        size, costs = [1] * self.n, [0] * self.n
        for i in reversed(order[1:]):
            size[parent[i]] += size[i]
            costs[0] += sum(self.widths(size[i]))
        for i in order[1:]:
            # Crossing i-parent[i] flips only that cut.
            costs[i] = (costs[parent[i]] - sum(self.widths(size[i]))
                        + sum(self.widths(self.n - size[i])))
        return tuple(costs)

    def encode(self, hist):
        """Encode the equivalence class under all completions of the given size."""
        hist = self._hist(hist)
        s = sum(hist)
        if s >= self.t:
            for j, h in enumerate(hist):
                if h >= self.t:
                    return j
        floor, blocks, _, _ = self._layout(s)
        labels = tuple(j for j, h in enumerate(hist) if h >= floor)
        block = next(row for row in blocks if row.m == len(labels))
        values = tuple(hist[j] - floor for j in labels)
        return (block.start + _subset_rank(labels) * block.ways
                + _value_rank(values, block.lower, block.upper))

    def _parse(self, s, rank):
        floor, blocks, size, _ = self._layout(s)
        if not 0 <= rank < size:
            raise ValueError("rank outside the alphabet for this subtree size")
        if s >= self.t and rank < self.k:
            return floor, None, (rank,), 0
        block = next(row for row in blocks if rank < row.stop)
        subset, value = divmod(rank - block.start, block.ways)
        return floor, block, _subset_unrank(self.k, block.m, subset), value

    def options(self, s, rank):
        """Sorted decisions compatible with this summary, including review iff possible."""
        _, block, labels, _ = self._parse(_integer(s), _integer(rank))
        if block is not None and self.k * (self.t - 1) >= self.n:
            return (-1,) + labels
        return labels

    def decode(self, s, rank):
        """Return a canonical feasible representative, not necessarily the original."""
        s, rank = _integer(s), _integer(rank)
        floor, block, labels, value = self._parse(s, rank)
        if block is None:
            return tuple(s if j == rank else 0 for j in range(self.k))
        extras = _value_unrank(block.m, block.lower, block.upper, value)
        hist = [-1] * self.k
        for j, x in zip(labels, extras):
            hist[j] = floor + x
        left = s - floor * block.m - sum(extras)
        for j, h in enumerate(hist):
            if h < 0:
                hist[j] = min(left, floor - 1)
                left -= hist[j]
        if left:
            raise ArithmeticError("inconsistent inactive count capacity")
        return tuple(hist)

    def merge(self, left_size, left_rank, right_size, right_rank):
        """Rank of the union of two disjoint subtrees, at size left_size+right_size."""
        left = self.decode(left_size, left_rank)
        right = self.decode(right_size, right_rank)
        return self.encode(tuple(x + y for x, y in zip(left, right)))

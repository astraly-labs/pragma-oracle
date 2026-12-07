"""Manipulation cost of the four SPEC §7 series on the real mainnet stake
distribution, for plausible pilot operator sets. Pools of up to 12 go through
the comparator's own manipulation_costs (exhaustive); larger ones use the
closed form, checked against it on the small pools."""

import json
import math
import random
import sys

from validator_comparator.manipulation import manipulation_costs
from validator_publisher.feed import STAKE_CAP, Selection, Series
from pragma_sdk.common.utils import str_to_felt

snap = json.load(open(sys.argv[1]))
OPS = [(int(o["staker"], 16), o["weight"]) for o in snap["operators"]]
W = dict(OPS)
LABELS = frozenset(str_to_felt(s) for s in ("BINANCE", "BITGET", "BITSTAMP", "BYBIT", "GATEIO", "HUOBI", "KUCOIN", "LBANK", "OKX"))
SERIES = [Series.PER_SOURCE, Series.OPERATOR_BASED, Series.STAKE_WEIGHTED, Series.CAPPED_STAKE_WEIGHTED]


def selection(ops, rng):
    # honest operators: every market, prices within 0.05% of 1e8
    markets = {o: {l: int(1e8 * (1 + rng.uniform(-5e-4, 5e-4))) for l in LABELS} for o in ops}
    return Selection(markets, {}, 0, 0)


def exact(ops, rng):
    costs = manipulation_costs(selection(ops, rng), frozenset(ops), LABELS, W, thresholds=(0.05,))
    return {c.series: (c.operators, c.stake_share) for c in costs}


def min_cover(weights, target):
    """Fewest items, then least real stake, whose (capped) weight reaches target."""
    best_n = None
    ranked = sorted(weights, key=lambda x: -x[1])
    acc = 0.0
    for i, (_, c) in enumerate(ranked):
        acc += c
        if acc >= target - 1e-15:
            best_n = i + 1
            break
    return best_n


def min_stake(items, target):
    """Least real weight sum among subsets whose capped weight reaches target
    (items: (real, capped)); exact by DP on capped weight in 1e-5 steps."""
    scale = 100_000
    need = math.ceil(target * scale - 1e-6)
    INF = float("inf")
    dp = [INF] * (need + 1)
    dp[0] = 0.0
    for real, capped in items:
        c = int(capped * scale)
        for j in range(need, -1, -1):
            if dp[j] == INF:
                continue
            k = min(need, j + c)
            if dp[j] + real < dp[k]:
                dp[k] = dp[j] + real
    return dp[need]


def closed(ops):
    n = len(ops)
    out = {}
    half_ops = math.ceil(n / 2)
    small = sorted(W[o] for o in ops)
    out[Series.OPERATOR_BASED] = (half_ops, sum(small[:half_ops]))
    out[Series.PER_SOURCE] = out[Series.OPERATOR_BASED]
    for series, cap in ((Series.STAKE_WEIGHTED, None), (Series.CAPPED_STAKE_WEIGHTED, STAKE_CAP)):
        items = [(W[o], W[o] if cap is None else min(W[o], cap)) for o in ops]
        total = sum(c for _, c in items)
        k = min_cover([(r, c) for r, c in items], total / 2)
        out[series] = (k, min_stake(items, total / 2))
    return out


def fmt(res, ops):
    total = sum(W[o] for o in ops)
    parts = []
    for s in SERIES:
        k, st = res[s]
        parts.append(f"{s.value}: {k}/{len(ops)} ops, {st*100:.2f}% of protocol ({st/total*100:.0f}% of the set)")
    return " | ".join(parts)


rng = random.Random(7)
ids = [o for o, _ in OPS]

# 1. cross-check closed form vs comparator on small pools
mismatch = 0
for trial in range(60):
    n = rng.choice([3, 4, 5, 6, 7, 8])
    ops = rng.sample(ids[:40], n) if trial % 2 else ids[:n]
    e, c = exact(ops, rng), closed(ops)
    for s in SERIES:
        if e[s][0] != c[s][0] or abs(e[s][1] - c[s][1]) > 1e-4:
            mismatch += 1
            print("MISMATCH", s, n, e[s], c[s], file=sys.stderr)
print(f"cross-check: {mismatch} mismatches over 60 pools x 4 series")

# 2. scenarios
print("\n## Top-N validators by staking power")
for n in (5, 7, 10, 12, 20, 50, len(ids)):
    ops = ids[:n]
    print(f"top {n} (set = {sum(W[o] for o in ops)*100:.1f}% of protocol): {fmt(closed(ops), ops)}")

print("\n## Mixed: top 3 + the next 7 below 1%")
small = [o for o in ids if W[o] < 0.01][:7]
ops = ids[:3] + small
print(fmt(closed(ops), ops))

print("\n## Random sets drawn uniformly among the 135 active validators (2000 draws)")
for n in (5, 10, 20):
    acc = {s: [] for s in SERIES}
    single = 0
    for _ in range(2000):
        ops = rng.sample(ids, n)
        res = closed(ops)
        for s in SERIES:
            acc[s].append(res[s])
        if res[Series.STAKE_WEIGHTED][0] == 1:
            single += 1
    line = []
    for s in SERIES:
        ks = sorted(k for k, _ in acc[s])
        line.append(f"{s.value}: ops p10/p50 {ks[len(ks)//10]}/{ks[len(ks)//2]}")
    print(f"n={n}: " + " | ".join(line) + f" | one operator alone moves stake_weighted in {single/20:.1f}% of draws")

print("\n## Stake-weighted with every active validator")
for cap in (None, 0.05, 0.03, 0.02, 0.01):
    items = [(w, w if cap is None else min(w, cap)) for _, w in OPS]
    total = sum(c for _, c in items)
    k = min_cover(items, total / 2)
    print(f"cap {cap}: capped total {total:.3f}, min operators {k}, min real stake {min_stake(items, total/2)*100:.1f}%")

# Manipulation cost on the real mainnet stake distribution, December 2026

Status: analysis input for the January–February 2027 recommendation (SPEC §7, §12). Updated 2026-12-09 with the recommendation for a permissioned set.
Data: mainnet staking contract, epoch 14937, block 19,146,787 (2026-12-07), 135 active validators. Snapshot and scripts in [analysis/](analysis/).

The Sepolia run could not say anything about the stake-weighted series: its stakes were invented. This note computes the manipulation cost of the four §7 series with the real staking power of mainnet validators, using the comparator's own code (`StakeSnapshot.weights`, `manipulation_costs`).

## Recommendation

Publishing stays permissioned: serve the operator-based median (§5.5, §11).

- Approved identities remove its one weakness, Sybil identities.
- It costs half of the approved operators, whatever their stake (5 of 10 on the top 10, against 3 for stake-weighted).
- It keeps the robustness of many sources: each operator's price is already the median of its own markets. The per-source series adds no independent voter and stays exposed to markets a single operator covers ([Sepolia run](SEPOLIA_RUN_2026-12.md), A1).
- Stake adds concentration, not security (finding 2).

Conditions: an odd number of operators (at least 5), admission on independence (one entity per operator, separate infrastructure), consumers read the operator-based median only, continuous comparison with the independent reference (§8). The stake-weighted series stays in shadow.

## Stake distribution

- 4 validators hold 50.7% of the weight, 10 hold 76.7%, 50 hold 98.9%. 6 are above the 5% cap, 89 below 0.1%.
- The BTC part (25% of the weight) rests on 421 BTC (about $20M) against $94M of STRK; one validator holds 43% of the staked BTC, and 264 BTC were pending unstake at the snapshot. The weights will move.
- Weight is mostly delegated. The 4 largest validators have 2.08M STRK of their own (about $111k at $0.053) out of 695M STRK. Nothing can be slashed for a wrong oracle price, so staking power measures how concentrated the trust is, not what an attack costs the attacker.

## Results

Operators needed to move each series by 5%, and the share of protocol staking power they hold.

**Top-N validators by staking power as the operator set**

- Top 5 (56% of protocol): per-source and operator-based 3 of 5; stake-weighted 2 of 5; capped 3 of 5.
- Top 10 (77%): per-source and operator-based 5 of 10 (20% of protocol); stake-weighted 3 of 10 (38%); capped 5 of 10 (26%).
- Top 20 (86%): per-source and operator-based 10 of 20 (10%); stake-weighted 4 of 20 (43%); capped 6 of 20 (28%).
- All 135: per-source and operator-based 68 of 135 (0.3% of protocol); stake-weighted 4 of 135 (50%); capped 7 of 135 (34%).

**A mixed set: the top 3 plus 7 validators below 1%**

- Per-source and operator-based: 5 of 10 (3.6% of protocol).
- Stake-weighted: 2 of 10 (26%). Capped: 3 of 10 (18%).

**Random sets drawn among the 135 validators (2,000 draws)**

- With 5, 10 or 20 operators, one operator alone controls the stake-weighted series in 85%, 70% and 53% of draws: a set of volunteers is rarely balanced, and one large validator outweighs the rest.
- The capped series is the same as the uncapped one whenever every operator of the set is below 5%, which is the usual case for small sets.

**The cap, with every active validator**

- No cap: 4 operators, 50% of real stake.
- 5%: 7 operators, 34%. 3%: 9 operators, 27%. 2%: 11 operators, 22%. 1%: 17 operators, 16%.

## Findings

1. **Operator-based and per-source cost half the operators, whatever their stake.** Their strength is the number and independence of the operators, so it only holds if identities are controlled. With self-service publishing an attacker adds identities at 20,000 STRK each (about $1.1k, the protocol minimum, §11): against all 135 validators, 68 identities suffice. With an even number of voters, half is enough (§12).
2. **Stake-weighted is Sybil-neutral but concentrated.** Splitting stake across identities adds no weight, which is what a permissionless integration needs (§12). But 4 entities control it on the full validator set, 2 or 3 on a pilot-size set, and one in most random small sets.
3. **The 5% cap trades concentration for stake cost.** It raises the operator count (4 → 7 on the full set) but lowers the real stake an attacker needs (50% → 34%), because the large honest validators lose influence too. And a capped validator gets its weight back by splitting into identities of 5% each (the largest one into 4), so the cap only holds with identity control: it brings back the gatekeeping that stake weighting was meant to remove.
4. **Requiring both majorities does not help.** With an open set the operator half is free (cheap identities), and those identities can force `WITHHELD`; with a permissioned set it is not needed.

## Limits

- One snapshot; the BTC weights in particular will change with the pending unstakes.
- Which validators would join is unknown, so the sets above are illustrations, not a forecast.
- Label filling (per-source series on markets few operators reach) depends on each operator's coverage, not on stake, and is not modelled here.
- Collusion is counted, not priced: operators controlling the same infrastructure, or one entity running several validators, are one attacker (§8).

## Reproduce

From pragma-sdk `validator-comparator/` (uses its locked environment):

```bash
uv run --frozen python <pragma-oracle>/docs/validator-publishing/analysis/snapshot.py mainnet_stake.json
uv run --frozen python <pragma-oracle>/docs/validator-publishing/analysis/own_stake.py mainnet_stake.json
uv run --frozen python <pragma-oracle>/docs/validator-publishing/analysis/analyze.py mainnet_stake.json
```

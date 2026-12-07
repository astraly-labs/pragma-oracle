# Multi-operator Sepolia run, December 2026

Status: scenarios done on 2026-12-07; nominal run continues on the validator VM until about 2026-12-10 14:00 UTC for the long-run statistics, then full cleanup.
Scope: DP-PRA-381, section C. Pilot contracts and rules: [SPEC.md](SPEC.md).

Every scenario played on 2026-12-07 matched the manipulation-cost prediction of §7. The four §7 series behave as specified; the findings below feed the January–February 2027 recommendation.

## 1. Setup

- **Network**: Sepolia. ValidatorRegistry `0x056f2c0121bbd89983de8e6a300966115c7b7692a1ba38546d6cc2036b92ab58`, pilot Oracle `0x0417c6079b630414c223b2567c3d786c2abe9fa189e11c8cb3455f602044f658`.
- **Operators**: four Pragma test operators, all `ACTIVE` in the registry, each signer funded with 450 STRK. No external operator in this run.
  - op1 `0x055787c06412baaf1358b986466e614d5e63ab7330590822f18add7492f5790d`, 1 STRK self-stake
  - op2 `0x0563554d270d525058043849f4f5c5ee9c131157a008c70203513c46aba2da19`, 2 STRK
  - op3 `0x03dbd470f2ac663ce7f536d0c948108482f94b5e4045d075bb2204710d58ab99`, 5 STRK
  - op4 `0x017c5ee0a82f549a23b55324307953f468446177c21807a6b554a7b42c38eeff`, 10 STRK (55% of the pilot stake)
- **Releases**: validator-publisher v0.1.4 (`sha256:a20bd22fc7e62376ba2b869534d2145e05ad2b7215acca139b022a7d72e0c264`, the four operators added to `pilot.json`) and validator-comparator v0.1.0 (`sha256:245fbf375a10e1a518d34872200ef492cd160ddaeec6fa69dbdeb70670104b6c`). Both public, amd64 and arm64, cosign-signed, provenance verified.
- **Hosting**: the Starknet validator VM, in a separate compose file (astraly-labs/pathfinder#7). Pathfinder, the attestation tool and their configuration untouched. Publishers capped at 0.25 CPU and 384 MiB each; at rest about 0% CPU and 140 MB each.
- **Comparator**: one sample per minute with the four series, the production Oracle median read from the VM's mainnet Pathfinder, and the independent reference.
- **Tooling**: `pragma-deployer/scripts/sepolia_pilot_e2e.py` (#161): per-operator stake, and an `attack` command where the bound signer publishes `median × factor` on every source the pair allows.
- **Measured cost**: about 1.2 STRK per publish transaction.

## 2. Nominal

- `feed-status` `VALID` on the 5 pairs with 4 voters. Markets retained: 9 BTC/USD, 10 ETH/USD, 8 STRK/USD, 9 USDC/USD, 6 USDT/USD.
- All four series within 0.2% of the independent reference on BTC, ETH, USDC and USDT, and within 0.7% on STRK/USD.
- Against the mainnet production Oracle: BTC/USD pilot at +0.19%.

## 3. Attacks

A compromised operator publishes 1.5 × the pilot median on every allowed source. Times are UTC.

**A1, op4 alone (1 voter of 4, 55% of the pilot stake), 14:28**

- Operator-based and per-source: unchanged, within 0.6% of the reference.
- Stake-weighted and capped: +50% on the 5 pairs.
- `feed-status`: honest price; op4's entries on labels the pair does not allow are excluded.
- Raw pilot Oracle median, USDT/USD: 0.9995 → 1.000999 (the highest honest value). op4 filled 5 labels no honest operator covers, so it held 5 of the 11 sources. One more label and it alone sets the on-chain median.

**A2, op1 + op2 (2 voters of 4, 3 of 18 STRK), 14:36**

- Operator-based and per-source: +24.6% to +25.5%. With 4 voters the median averages one honest and one malicious vote (§12, even number of voters).
- Stake-weighted and capped: unchanged (within 0.2%).
- `feed-status`: `VALID` at the manipulated price, for example BTC/USD 57,806 instead of about 46,400.
- Raw pilot Oracle median: +25% as well (BTC/USD 57,807, USDT/USD 1.2512).

**A3, op1 + op2 + op3 (3 voters of 4, 8 of 18 STRK = 44%), 14:38**

- Operator-based and per-source: +49.8% to +50.2%, +56% on STRK/USD.
- Stake-weighted and capped: unchanged (within 0.75%).
- `feed-status`: `VALID` at the manipulated price (BTC/USD 69,387).

**Recovery**: each restarted operator republished an honest price 2 to 3 minutes after restart, which replaced its extreme entry. At 14:44 all four series were back within 0.65% of the reference.

## 4. Revocation and outage

- **op1 revoked, 14:45**: its entries left every series within 9 s; feed `VALID` with 3 voters. Its client saw `NOT_BOUND` and sent no transaction.
- **op2 stopped, 14:45:28**: at 15:24:56, once its entries passed 40 min, 2 voters remained. The feed and the four series went `WITHHELD`; no price served.
- **Restored**: op1 declared its signer again, then was rebound; its client resumed on its own about 5 minutes after the bind, without a restart. op2 restarted. At 15:33 the feed was `VALID` with 4 voters.

## 5. Findings

1. **A majority of lying operators is not detectable.** `feed-status` serves the manipulated price as `VALID` (A2, A3). This is the risk §9 accepts, now shown on-chain. The only signal is the comparison with the independent reference (§7, §8 alerting).
2. **The raw pilot Oracle median is weaker than `feed-status`.** An operator alone can fill the labels honest operators do not reach and come within one label of setting the on-chain median (A1, USDT/USD). The `PAIR_SOURCES` filter protects the client read path only; a consumer reading the contract directly gets none of it. §9 already says no consumer reads it during the pilot; any integration without a new class must account for it.
3. **An even number of voters halves the attack cost.** 2 of 4 operators moved the operator-based and per-source series by 25% (A2). Confirms §12.
4. **Stake weighting resists a low-stake majority, not a large staker.** 3 of 4 operators at 44% of the stake moved nothing (A3); one operator at 55% moved it alone (A1).
5. **The 5% cap could not be tested.** It is relative to total protocol staking power, and the test stakes are about 1e-8 of it, so capped and stake-weighted are identical on Sepolia. To decide: whether the cap should be relative to the pilot operators.
6. **Operator UX**:
   - a revoked client logs `source not whitelisted`, one line per entry each cycle, instead of saying the operator is revoked;
   - rebinding a signer after a revocation needs `pragma-validator register` first; otherwise `bind_oracle_signer` fails with an opaque `Result::unwrap failed`.

## 6. Not covered yet

- **Long-run statistics** (deviation p50/p99, freshness, cost per day): from the nominal run until 2026-12-10, through `pragma-validator-compare report`.
- **Independence of installs**: the four operators share one VM, one IP and the same markets.
- **Signer rotation**: not replayed here; validated on Sepolia in November.
- **Mainnet**: the stake cap with real stakes, and the dedicated pilot multisig.

## 7. Cleanup after the run

- VM: remove the six run services, archive the comparator report, delete `sepolia-run/` and the compose file, restore the backed-up Prometheus configuration; revert astraly-labs/pathfinder#7.
- On-chain: exit, withdraw after the window, refund each operator to the Sepolia pilot admin.
- pragma-sdk: drop the four test operators from `pilot.json` in the next release.

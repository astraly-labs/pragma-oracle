"""Mainnet stake snapshot with the comparator's own reads (SPEC §7 weights)."""

import asyncio
import json
import sys

from starknet_py.hash.selector import get_selector_from_name

from validator_comparator.chain import ComparatorChain
from validator_publisher.chain import PilotChain

RPC = "https://mainnet.nodes.starknet.org/rpc/v0_10"
NEW_STAKER = get_selector_from_name("NewStaker")
FROM_BLOCK = 900_000  # staking v1 went live in Nov 2024


async def stakers(pilot: PilotChain) -> list[int]:
    found, token = [], None
    while True:
        chunk = await pilot.client.get_events(
            address=pilot.staking,
            keys=[[NEW_STAKER]],
            from_block_number=FROM_BLOCK,
            to_block_number="latest",
            continuation_token=token,
            chunk_size=1000,
        )
        for event in chunk.events:
            found.append(event.keys[1] if len(event.keys) > 1 else event.data[0])
        token = chunk.continuation_token
        if token is None:
            return list(dict.fromkeys(found))


async def main(out: str) -> None:
    pilot = PilotChain(RPC, "mainnet", registry=0, oracle=0)
    chain = ComparatorChain(pilot, RPC)
    candidates = await stakers(pilot)
    print(f"{len(candidates)} stakers ever registered", file=sys.stderr)
    infos = {s: await pilot.staker_info(s) for s in candidates}
    active = [s for s, i in infos.items() if i is not None and i.unstake_time is None]
    print(f"{len(active)} active (no unstake intent)", file=sys.stderr)
    snap = await chain.stake_snapshot(active)
    weights = snap.weights()
    json.dump(
        {
            "epoch": snap.epoch,
            "block": await pilot.client.get_block_number(),
            "total_strk": snap.total_strk,
            "total_btc": snap.total_btc,
            "operators": [
                {
                    "staker": hex(o),
                    "strk": s.strk,
                    "btc": s.btc,
                    "weight": weights[o],
                }
                for o, s in sorted(snap.operators.items(), key=lambda kv: -weights[kv[0]])
            ],
        },
        open(out, "w"),
        indent=1,
    )
    print(f"sum of weights {sum(weights.values()):.4f}", file=sys.stderr)


asyncio.run(main(sys.argv[1]))

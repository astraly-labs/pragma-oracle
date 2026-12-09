"""Adds each operator's own stake (amount_own) to the snapshot: the capital the
operator itself has at stake, as opposed to delegated stake."""

import asyncio
import json
import sys

from validator_publisher.chain import PilotChain

RPC = "https://mainnet.nodes.starknet.org/rpc/v0_10"


async def main(path: str) -> None:
    snap = json.load(open(path))
    pilot = PilotChain(RPC, "mainnet", registry=0, oracle=0)
    for op in snap["operators"]:
        info = await pilot.staker_info(int(op["staker"], 16))
        op["strk_own"] = info.amount_own if info else 0
    json.dump(snap, open(path, "w"), indent=1)


asyncio.run(main(sys.argv[1]))

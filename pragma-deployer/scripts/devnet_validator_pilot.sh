#!/bin/bash
# Deploys the validator pilot on a fresh starknet-devnet and runs its end-to-end
# checks, with an Oracle admin distinct from the deployer.
# Needs `scarb build` in validator-registry/ and pragma-oracle/ first.
# Used by .github/workflows/run_scripts.yml; runnable locally as-is.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("", 0)); print(s.getsockname()[1]); s.close()')

echo "Starting starknet-devnet on port $PORT"
starknet-devnet --host 127.0.0.1 --port "$PORT" --accounts 4 --seed 1 &
DEVNET_PID=$!
trap 'kill "$DEVNET_PID" 2>/dev/null || true' EXIT

until nc -z 127.0.0.1 "$PORT"; do sleep 0.1; done

ACCOUNTS=$(curl -s -X POST "http://127.0.0.1:$PORT/" -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"devnet_getPredeployedAccounts","params":{}}')
ADDRESS=$(echo "$ACCOUNTS" | python3 -c 'import sys, json; print(json.load(sys.stdin)["result"][0]["address"])')
PRIVATE_KEY=$(echo "$ACCOUNTS" | python3 -c 'import sys, json; print(json.load(sys.stdin)["result"][0]["private_key"])')
export PRIVATE_KEY

cd "$ROOT"
uv run pragma-deployer/scripts/deploy_validator_pilot.py --network devnet \
  --account "$ADDRESS" --rpc-url "http://127.0.0.1:$PORT/rpc" --force

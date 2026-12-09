#!/bin/bash
# run_demo.sh - checks Ganache is running, then runs taxi_demo.py and saves the
# output as test evidence.
# Usage (Git Bash, from the repo folder):
#   bash scripts/run_demo.sh                     # fresh deploy + all outputs
#   bash scripts/run_demo.sh <contract_address>  # test the copy deployed in Remix

OUT="scripts/demo_output.txt"
URL=""
for PORT in 7545 8545; do
    if curl -s -X POST -H "Content-Type: application/json" \
         --data '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}' \
         "http://127.0.0.1:$PORT" > /dev/null; then
        URL="http://127.0.0.1:$PORT"; break
    fi
done
if [ -z "$URL" ]; then
    echo "Ganache is not running on port 7545 or 8545. Open Ganache first."
    exit 1
fi
echo "Ganache found at $URL"

# Python 3.12 on Windows (web3.py has no ready-made build for newer versions yet),
# otherwise 'python', or 'python3' on Mac/Linux
if command -v py >/dev/null 2>&1 && py -3.12 --version >/dev/null 2>&1; then
    PY="py -3.12"
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    PY=python3
fi
echo "Using $($PY --version)"
echo

GANACHE_URL="$URL" $PY scripts/taxi_demo.py "$@" | tee "$OUT"
echo
echo "Output saved to $OUT ($(date))" | tee -a "$OUT"

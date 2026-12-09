# UrbanMove Taxi Services: blockchain taxi booking (CA2)

Shahzaib Hassan (2024669), Distributed Digital Transactions, CCT College Dublin

A smart contract that books a taxi ride, holds the passenger's fare in escrow and
releases it to a licensed driver when the ride is completed, or refunds the
passenger if the ride is cancelled.

## Files

| File | What it is |
|---|---|
| `UrbanMove_Taxi_Poster.pptx` | The poster (Q1, Q2, Q3) |
| `TaxiBooking.sol` | The Solidity smart contract |
| `scripts/TaxiBooking.json` | ABI and bytecode (solc 0.8.20, EVM shanghai) used by the Python script |
| `scripts/taxi_demo.py` | web3.py script that runs every output of the contract on Ganache |
| `scripts/run_demo.sh` | Shell script: checks Ganache, runs the demo, saves the output |
| `requirements.txt` | Python package needed (`web3`) |

## How the contract works

- **UrbanMove** (owner) registers drivers after checking their NTA SPSV licence.
- **Passenger** calls `bookRide()` and pays the exact fare into the contract.
- A **licensed driver** calls `acceptRide(id)`, then `completeRide(id)`; the fare is paid to the driver.
- The passenger can call `cancelRide(id)` before completion for a full refund.

States: `Requested -> Accepted -> Completed`, or `Requested / Accepted -> Cancelled`.

## Run it

Tools: Remix IDE, MetaMask, Ganache, Python 3.12, Git Bash.

1. Start Ganache (GUI on port 7545, or CLI `ganache` on 8545, chain ID 1337).
2. Remix: compile `TaxiBooking.sol` with compiler 0.8.20, EVM version `shanghai`.
3. Deploy with **Injected Provider - MetaMask** from Ganache account 0, fare `1000000000000000000` (1 ETH).
4. Install the Python package: `py -3.12 -m pip install -r requirements.txt`
5. Run every output against your deployed contract:

```bash
bash scripts/run_demo.sh <contract_address>
```

or without an address to deploy a fresh copy first. The output is saved to
`scripts/demo_output.txt`.

### Outputs tested

| # | Output |
|---|---|
| 3 | Passenger books and pays (fare held in escrow) |
| 4 | Licensed driver accepts the ride |
| 5 | Driver completes the ride and is paid |
| 6 | Passenger cancels and gets a full refund |
| 7 | Wrong caller rejected: `Only UrbanMove`, `Driver not licensed`, `Only the driver`, `Only the passenger` |
| 8 | Wrong fare / wrong state rejected: `Wrong fare`, `Ride not available`, `Cannot cancel now`, `Ride not accepted`, `Ride does not exist` |

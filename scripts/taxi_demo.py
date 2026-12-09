"""
taxi_demo.py - runs every possible output of the TaxiBooking contract on Ganache
with web3.py. Each OUTPUT block matches one screenshot on the poster.

Ganache must be running (keep its window open). From the repo folder:
    python scripts/taxi_demo.py                    # deploys a fresh copy, then tests it
    python scripts/taxi_demo.py <contract_address> # tests the copy you deployed in Remix + MetaMask

Ganache accounts used:  [0] UrbanMove (owner)  [1] Passenger  [2] Driver  [3] Stranger
"""
import json
import os
import sys
from pathlib import Path

from web3 import Web3
from web3.exceptions import ContractLogicError

URLS = [os.environ.get("GANACHE_URL", ""), "http://127.0.0.1:7545", "http://127.0.0.1:8545"]
ARTIFACT = json.loads(Path(__file__).with_name("TaxiBooking.json").read_text())
STATUS = ["Requested", "Accepted", "Completed", "Cancelled"]

w3 = None
for url in filter(None, URLS):
    candidate = Web3(Web3.HTTPProvider(url))
    if candidate.is_connected():
        w3 = candidate
        break
if w3 is None:
    raise SystemExit("Cannot reach Ganache on port 7545 or 8545 - open Ganache first.")

urbanmove, passenger, driver, stranger = w3.eth.accounts[:4]
passed = total = 0


def eth(wei):
    return f"{w3.from_wei(wei, 'ether'):.4f} ETH"


def bal(addr):
    return w3.eth.get_balance(addr)


def short(addr):
    return f"{addr[:6]}...{addr[-4:]}"


def send(fn, sender, value=0):
    receipt = w3.eth.wait_for_transaction_receipt(fn.transact({"from": sender, "value": value}))
    print(f"  tx {Web3.to_hex(receipt.transactionHash)[:18]}...  block {receipt.blockNumber}  gas {receipt.gasUsed}")
    return receipt


def check(name, ok):
    global passed, total
    total += 1
    passed += bool(ok)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")


def expect_revert(name, fn, sender, reason, value=0):
    """The contract must reject the call with this exact reason."""
    global passed, total
    total += 1
    try:
        fn.transact({"from": sender, "value": value})
        print(f"  [FAIL] {name} - was NOT rejected")
    except ContractLogicError as e:
        msg = str(e)
        ok = reason in msg
        passed += ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}  ->  reverted: \"{reason}\"")


def header(n, title):
    print(f"\n=== OUTPUT {n}: {title} " + "=" * max(0, 52 - len(title)))


# ---------- contract: use the Remix/MetaMask copy, or deploy a fresh one ----------
if len(sys.argv) > 1:
    address = Web3.to_checksum_address(sys.argv[1])
    if w3.eth.get_code(address) in (b"", b"\x00"):
        raise SystemExit(f"No contract at {address} - was Ganache restarted? Deploy again in Remix.")
    c = w3.eth.contract(address=address, abi=ARTIFACT["abi"])
    urbanmove = c.functions.owner().call()
    if urbanmove not in w3.eth.accounts:
        raise SystemExit("The owner of this contract is not a Ganache account - deploy it from Ganache account 0.")
    others = [a for a in w3.eth.accounts if a != urbanmove]
    passenger, driver, stranger = others[:3]
    print(f"Using the contract deployed in Remix: {address}")
else:
    factory = w3.eth.contract(abi=ARTIFACT["abi"], bytecode=ARTIFACT["bytecode"])
    r = w3.eth.wait_for_transaction_receipt(
        factory.constructor(w3.to_wei(1, "ether")).transact({"from": urbanmove}))
    c = w3.eth.contract(address=r.contractAddress, abi=ARTIFACT["abi"])
    print(f"Deployed TaxiBooking at {r.contractAddress}  (block {r.blockNumber})")

fare = c.functions.fare().call()
print(f"Network chain id {w3.eth.chain_id} | fare {eth(fare)}")
print(f"UrbanMove {short(urbanmove)} | Passenger {short(passenger)} | "
      f"Driver {short(driver)} | Stranger {short(stranger)}")

if not c.functions.licensedDriver(driver).call():
    print("\nUrbanMove registers the driver (NTA licence checked off-chain):")
    send(c.functions.registerDriver(driver), urbanmove)

# ---------- OUTPUT 3 ----------
header(3, "Passenger books and pays")
p_before = bal(passenger)
r = send(c.functions.bookRide(), passenger, fare)
ride1 = c.events.RideBooked().process_receipt(r)[0]["args"]["id"]
print(f"  RideBooked event: ride #{ride1}, fare {eth(fare)}")
print(f"  Passenger balance {eth(p_before)} -> {eth(bal(passenger))}")
print(f"  Held in escrow by the contract: {eth(c.functions.escrowBalance().call())}")
check("ride status is Requested", STATUS[c.functions.getRide(ride1).call()[3]] == "Requested")

# ---------- OUTPUT 4 ----------
header(4, "Licensed driver accepts the ride")
send(c.functions.acceptRide(ride1), driver)
p, d, f, s = c.functions.getRide(ride1).call()
print(f"  getRide({ride1}): passenger {short(p)}, driver {short(d)}, fare {eth(f)}, status {STATUS[s]}")
check("ride status is Accepted and driver saved", STATUS[s] == "Accepted" and d == driver)

# ---------- OUTPUT 5 ----------
header(5, "Driver completes the ride and is paid")
d_before = bal(driver)
send(c.functions.completeRide(ride1), driver)
d_after = bal(driver)
print(f"  Driver balance {eth(d_before)} -> {eth(d_after)}  (+fare, minus gas)")
print(f"  Escrow now: {eth(c.functions.escrowBalance().call())}")
check("ride status is Completed", STATUS[c.functions.getRide(ride1).call()[3]] == "Completed")
check("driver received the fare", d_after > d_before + fare * 99 // 100)

# ---------- OUTPUT 6 ----------
header(6, "Passenger cancels and gets a full refund")
r = send(c.functions.bookRide(), passenger, fare)
ride2 = c.events.RideBooked().process_receipt(r)[0]["args"]["id"]
print(f"  Ride #{ride2} booked, escrow {eth(c.functions.escrowBalance().call())}")
p_before = bal(passenger)
r = send(c.functions.cancelRide(ride2), passenger)
refund = c.events.RideCancelled().process_receipt(r)[0]["args"]["refund"]
print(f"  RideCancelled event: refund {eth(refund)}")
print(f"  Passenger balance {eth(p_before)} -> {eth(bal(passenger))}")
check("ride status is Cancelled", STATUS[c.functions.getRide(ride2).call()[3]] == "Cancelled")
check("full fare refunded, escrow empty", refund == fare and c.functions.escrowBalance().call() == 0)

# ---------- OUTPUT 7 ----------
header(7, "Wrong caller rejected")
r = send(c.functions.bookRide(), passenger, fare)
ride3 = c.events.RideBooked().process_receipt(r)[0]["args"]["id"]
expect_revert("stranger registers a driver", c.functions.registerDriver(stranger), stranger, "Only UrbanMove")
expect_revert("unlicensed stranger accepts", c.functions.acceptRide(ride3), stranger, "Driver not licensed")
send(c.functions.acceptRide(ride3), driver)
expect_revert("stranger completes the ride", c.functions.completeRide(ride3), stranger, "Only the driver")
expect_revert("stranger cancels the ride", c.functions.cancelRide(ride3), stranger, "Only the passenger")

# ---------- OUTPUT 8 ----------
header(8, "Wrong fare and wrong state rejected")
expect_revert("book with half the fare", c.functions.bookRide(), passenger, "Wrong fare", fare // 2)
expect_revert("book with double the fare", c.functions.bookRide(), passenger, "Wrong fare", fare * 2)
expect_revert("accept a ride already taken", c.functions.acceptRide(ride3), driver, "Ride not available")
expect_revert("cancel a completed ride", c.functions.cancelRide(ride1), passenger, "Cannot cancel now")
expect_revert("complete a ride twice", c.functions.completeRide(ride1), driver, "Ride not accepted")
expect_revert("accept a ride that does not exist", c.functions.acceptRide(999), driver, "Ride does not exist")
send(c.functions.cancelRide(ride3), passenger)   # tidy up: refund ride 3

print(f"\nRESULT: {passed}/{total} checks passed | rides booked: {c.functions.rideCount().call()} | "
      f"escrow: {eth(c.functions.escrowBalance().call())}")

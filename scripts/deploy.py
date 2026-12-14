#!/usr/bin/env python3
"""Deploy DeliveryClaimChecker to GenLayer Studio testnet (Studionet).

Run with the GenLayer connector venv Python (genlayer-py 0.19.0rc3):
  ~/workspace/custom-connectors/custom.genlayer-portal/.venv/bin/python scripts/deploy.py

Uses the dedicated agent wallet key at ~/.ssh/genlayer-agent-wallet.key
(never printed), test GEN only, zero contract value. Writes deployment.json
next to this script's parent folder.
"""
import json
from pathlib import Path

from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

ROOT = Path(__file__).resolve().parent.parent
KEY_PATH = Path.home() / ".ssh" / "genlayer-agent-wallet.key"
EXPECTED_ADDRESS = "0x12b1c6c729fc1f8e387dd5f06e7e415938920707"


def main() -> int:
    if KEY_PATH.stat().st_mode & 0o077:
        raise RuntimeError("agent wallet key file permissions are too open")
    account = create_account("0x" + KEY_PATH.read_text().strip())
    if account.address.lower() != EXPECTED_ADDRESS:
        raise RuntimeError("agent wallet address does not match the linked wallet")
    client = create_client(chain=studionet, account=account)

    balance = client.get_balance(account.address)
    print(json.dumps({"address": account.address, "balance_wei": str(balance)}))

    code = (ROOT / "contracts" / "delivery_claim_checker.py").read_text()
    estimate = client.estimate_transaction_fees()
    fees = {"distribution": estimate["distribution"], "feeValue": estimate["feeValue"]}
    if estimate.get("messageAllocations") is not None:
        fees["messageAllocations"] = estimate["messageAllocations"]

    tx_hash = client.deploy_contract(
        code=code,
        account=account,
        args=[
            "Write a short beginner tutorial about GenLayer Intelligent Contracts",
            "The tutorial must be public, explain what an Intelligent Contract "
            "is, show one Python example, and include deployment steps.",
        ],
        fees=fees,
    )
    if isinstance(tx_hash, bytes):
        tx_hash = "0x" + tx_hash.hex()
    tx_hash = str(tx_hash)
    print(json.dumps({"deploy_tx_hash": tx_hash}))

    receipt = client.wait_for_transaction_receipt(
        transaction_hash=tx_hash, wait_until="decided", interval=5000, retries=60
    )
    data = receipt.model_dump() if hasattr(receipt, "model_dump") else dict(receipt)
    # Keep only public, JSON-safe summary fields.
    summary = {}
    for key in ("status", "status_name", "result", "contract_address",
                "recipient", "to_address", "tx_hash", "hash"):
        if key in data and data[key] is not None:
            summary[key] = str(data[key])
    print(json.dumps({"receipt_summary": summary}))
    print(json.dumps({"receipt_keys": sorted(data.keys())}))

    contract_address = summary.get("contract_address") or summary.get("recipient") or ""
    deployment = {
        "network": "GenLayer Studio testnet (Studionet, chain 61999)",
        "deployer": account.address,
        "deploy_tx_hash": tx_hash,
        "contract_address": contract_address,
        "explorer_tx_url": f"https://explorer-studio.genlayer.com/tx/{tx_hash}",
        "receipt_summary": summary,
    }
    (ROOT / "deployment.json").write_text(json.dumps(deployment, indent=2))
    print(json.dumps(deployment, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

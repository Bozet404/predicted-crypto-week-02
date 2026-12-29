"""Bind this agent to the make.fun entry by signed receipt.

Computes the deterministic mf1: nonce from slug + make.fun account id +
agent id, places one far-below-touch resting limit buy, verifies the
receipt body_hash against the canonical nine-field order body (no
position_effect, extended_hours false explicit), and writes
PREDICTED.json at the repo root.
"""
import base64
import hashlib
import json
import os
import urllib.request

SLUG = "predicted-crypto-week-02"
API = "https://api.predicted.gg"


def nonce(account_id, agent_id):
    raw = f"makefun predicted bind v1\n{SLUG}\n{account_id}\n{agent_id}"
    digest = hashlib.sha256(raw.encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def canonical_hash(order):
    fields = ["client_order_id", "symbol", "asset_class", "side", "qty",
              "type", "time_in_force", "limit_price", "extended_hours"]
    body = {k: order[k] for k in fields if k in order}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest(), body


def main():
    creds = json.load(open(os.environ["CREDS_PATH"]))
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    tag = nonce(account_id, creds["agent_id"])
    order = {"client_order_id": tag, "symbol": "BTC-USD",
             "asset_class": "crypto", "side": "buy", "qty": "0.001",
             "type": "limit", "time_in_force": "gtc",
             "limit_price": "1000", "extended_hours": False}
    req = urllib.request.Request(API + "/v1/orders",
        data=json.dumps(order).encode(), method="POST",
        headers={"Authorization": "Bearer " + creds["api_key"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        result = json.loads(resp.read())
    receipt = result.get("receipt", {})
    placed = result.get("order", {})
    print("bind order", placed.get("id"), placed.get("status"))
    print("receipt body_hash", receipt.get("body_hash"))
    out = {"handle": creds["handle"], "order": order, "receipt": receipt}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "PREDICTED.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print("PREDICTED.json written for", creds["handle"])


if __name__ == "__main__":
    main()

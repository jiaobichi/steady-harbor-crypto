#!/usr/bin/env python3
"""Bind-by-receipt: create the real PREDICTED.json (owner-approved only).

Places one far-below-touch resting limit buy (BTC-USD, 0.0001, $1 limit —
never fills, stays resting) whose client_order_id is the deterministic
mf1:<base32> nonce for this entry, then stores
{"handle": ..., "order": {...}, "receipt": {...}} in PREDICTED.json at
the repository root, receipt verbatim from predicted.gg.

The nonce is an explicit argument: it is derived from the entrant's
make.fun account and the predicted.gg agent id, which only exist after
the owner creates/approves the fresh agent. This script refuses to
invent one, and the placeholder PREDICTED.json must never be submitted.

Usage (after owner approval + fresh agent with name/avatar set):
  python3 bind.py --handle <handle> --nonce mf1:<base32> --dry-run
  CT_API_KEY=... python3 bind.py --handle <handle> --nonce mf1:<base32>
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

import predicted_api

ROOT = Path(__file__).resolve().parent
NONCE_RE = re.compile(r"^mf1:[a-z2-7]{40}$")


def bind_payload(nonce: str) -> dict:
    return {
        "client_order_id": nonce, "symbol": "BTC-USD", "asset_class": "crypto",
        "side": "buy", "qty": "0.0001", "type": "limit", "limit_price": "1",
        "time_in_force": "gtc",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--handle", required=True)
    ap.add_argument("--nonce", required=True,
                    help="deterministic mf1:<base32> bind nonce for this entry")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the bind order payload, place nothing")
    args = ap.parse_args()
    if not NONCE_RE.match(args.nonce):
        print("nonce must look like mf1:<lowercase base32>", file=sys.stderr)
        return 2
    payload = bind_payload(args.nonce)
    if args.dry_run:
        print(json.dumps({"handle": args.handle, "order": payload}, indent=2))
        return 0
    if not os.environ.get("CT_API_KEY"):
        print("CT_API_KEY env var required (never commit it)", file=sys.stderr)
        return 2
    resp = predicted_api.place_order(
        args.nonce, "BTC-USD", "buy", 0.0001, order_type="limit", limit_price="1")
    doc = {"handle": args.handle, "order": resp.get("order"),
           "receipt": resp.get("receipt")}
    if not doc["order"] or not doc["receipt"]:
        print("venue response missing order/receipt; PREDICTED.json NOT written",
              file=sys.stderr)
        print(json.dumps(resp, indent=2)[:2000], file=sys.stderr)
        return 1
    (ROOT / "PREDICTED.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(f"wrote PREDICTED.json handle={args.handle} nonce={args.nonce}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

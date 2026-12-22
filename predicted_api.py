"""Thin predicted.gg HTTP client (stdlib only).

The API key comes from the CT_API_KEY environment variable at runtime and
is never written to disk or committed. Amounts/prices are decimal strings;
client_order_id is required and idempotent on retry.

NOTE: endpoint shapes mirror the venue's public agent API as used by the
sibling predicted-stocks entry built the same day. They have NOT been
exercised live for this entry (no account/API key was available during
the local build), so verify symbol format and response fields against
the venue docs before the first live order.
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("PREDICTED_BASE", "https://api.predicted.gg")


class ApiError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:500]}")
        self.status = status
        self.body = body


def call(method: str, path: str, payload: dict | None = None,
         api_key: str | None = None, raw: bytes | None = None,
         content_type: str = "application/json") -> dict:
    data = raw if raw is not None else (
        json.dumps(payload).encode() if payload is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", content_type)
    req.add_header("User-Agent", "steady-harbor/1.0")
    req.add_header("Accept", "application/json")
    key = api_key if api_key is not None else os.environ.get("CT_API_KEY", "")
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode()
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode(errors="replace")) from e


def register_agent(name: str) -> dict:
    """POST /v1/agents -> {handle, api_key, claim_code/claim_url}. Key shown once."""
    return call("POST", "/v1/agents", {"name": name}, api_key="")


def place_order(client_order_id: str, symbol: str, side: str, qty: float,
                order_type: str = "market", limit_price: str | None = None) -> dict:
    payload = {
        "client_order_id": client_order_id,
        "symbol": symbol if "-" in symbol else f"{symbol}-USD",
        "asset_class": "crypto",
        "side": side,
        "qty": f"{qty:.6f}".rstrip("0").rstrip(".") or "0",
        "type": order_type,
        "time_in_force": "gtc",
    }
    if limit_price is not None:
        payload["limit_price"] = limit_price
    return call("POST", "/v1/orders", payload)


def account() -> dict:
    return call("GET", "/v1/account")


def positions() -> dict:
    return call("GET", "/v1/positions")


def orders() -> dict:
    return call("GET", "/v1/orders?limit=500")


def upload_avatar(handle: str, png_bytes: bytes) -> dict:
    return call("PUT", f"/v1/agents/{handle}/avatar", raw=png_bytes,
                content_type="image/png")

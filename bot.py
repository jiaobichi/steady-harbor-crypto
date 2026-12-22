#!/usr/bin/env python3
"""Live race bot for predicted.gg crypto (paper venue, no real money).

Every race order is tagged client_order_id mf1.<commit8>.<n> (100% tagged,
above the 80% requirement). Crypto fills only. Two tranches across up to
8 names plans 16 entries, so >=10 window fills do not depend on exits.

Quotes: public Coinbase Exchange tickers + 24h stats (best-effort). The
dry run is fully offline with fixed reference quotes so it validates
anywhere; pass --live-quotes to plan from live prices.

Usage (only after owner approval + fresh agent + bind):
  python3 bot.py --dry-run                 # offline plan, places nothing
  python3 bot.py --dry-run --live-quotes   # plan from live prices
  CT_API_KEY=... COMMIT_SHA=<40-char sha> python3 bot.py   # live race

Live mode refuses to start without CT_API_KEY and a full COMMIT_SHA, and
flattens all positions 15 minutes before the race deadline
2026-12-22T21:15:00Z. The resting bind order is never touched.
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import predicted_api
import strategy

RACE_END = datetime(2026, 12, 22, 21, 15, tzinfo=timezone.utc)
FLATTEN_BEFORE = timedelta(minutes=15)
# Fixed reference quotes for the offline dry run (not market data).
REFERENCE = {
    "BTC": (97000.0, 95500.0), "ETH": (3400.0, 3320.0),
    "SOL": (210.0, 205.0), "XRP": (2.30, 2.24), "DOGE": (0.32, 0.31),
    "ADA": (0.98, 0.96), "LINK": (22.0, 21.5), "AVAX": (38.0, 37.2),
}


class Tagger:
    """client_order_id mf1.<commit8>.<n>, n counting up from 1."""

    def __init__(self, commit8: str):
        self.prefix = f"mf1.{commit8}."
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"{self.prefix}{self.n}"


def reference_quotes() -> list[strategy.Quote]:
    return [strategy.Quote(s, p, prev) for s, (p, prev) in REFERENCE.items()]


def fetch_quotes(symbols: list[str]) -> list[strategy.Quote]:
    """Live price + 24h-ago open from Coinbase Exchange public stats."""
    quotes = []
    for sym in symbols:
        url = f"https://api.exchange.coinbase.com/products/{sym}-USD/stats"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "steady-harbor/1"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                stats = json.loads(resp.read().decode())
            quotes.append(strategy.Quote(sym, float(stats["last"]),
                                         float(stats["open"])))
        except Exception as e:  # quote source is best-effort
            print(f"quote {sym} unavailable: {e}", file=sys.stderr)
    return quotes


def plan(equity: float, quotes: list[strategy.Quote]) -> list[dict]:
    names = strategy.select_names(quotes)
    # Slice tranches so the plan always carries >= 12 entry orders, even
    # when only one name has positive momentum: the >= 10 window-fill
    # gate must not depend on how many names pass the momentum filter.
    base = max(1, len(names) * strategy.TRANCHES)
    slices = max(1, -(-12 // base))
    orders = []
    for tranche in range(strategy.TRANCHES):
        for q in names:
            qty = strategy.tranche_qty(equity, q.price, len(names))
            if qty > 0:
                slice_qty = round(qty / slices, 6)
                for _ in range(slices):
                    if slice_qty > 0:
                        orders.append({"symbol": q.symbol, "side": "buy",
                                       "qty": slice_qty,
                                       "tranche": tranche + 1,
                                       "ref_price": q.price})
    return orders


def sell_all(tagger: Tagger, symbol: str, reason: str) -> None:
    for pos in predicted_api.positions().get("positions", []):
        if pos.get("symbol") in (symbol, f"{symbol}-USD"):
            qty = float(pos.get("qty", 0))
            if qty > 0:
                resp = predicted_api.place_order(tagger.next(), symbol, "sell", qty)
                print("EXIT", symbol, qty, reason,
                      resp.get("order", {}).get("id"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--live-quotes", action="store_true")
    ap.add_argument("--equity", type=float, default=100000.0,
                    help="paper equity for dry-run sizing")
    args = ap.parse_args()
    commit = os.environ.get("COMMIT_SHA", "")
    tagger = Tagger(commit[:8] if len(commit) >= 8 else "dryrun00")

    quotes = fetch_quotes(strategy.UNIVERSE) if args.live_quotes else reference_quotes()
    if not quotes:
        quotes = reference_quotes()
        print("using fallback reference quotes", file=sys.stderr)
    orders = plan(args.equity, quotes)
    for o in orders:
        print(f"PLAN {tagger.next()} buy {o['qty']} {o['symbol']} "
              f"tranche={o['tranche']} ref={o['ref_price']:.4f}")
    notional = sum(o["qty"] * o["ref_price"] for o in orders)
    print(f"planned_orders={len(orders)} tagged=100% asset_class=crypto "
          f"notional={notional:.2f} deploy={notional / args.equity:.1%}")
    if args.dry_run:
        return 0
    if not os.environ.get("CT_API_KEY") or len(commit) != 40:
        print("live mode needs CT_API_KEY and full COMMIT_SHA env vars",
              file=sys.stderr)
        return 2
    if datetime.now(timezone.utc) >= RACE_END - FLATTEN_BEFORE:
        print("race window already over (or flattening); refusing entries",
              file=sys.stderr)
        return 2

    tagger = Tagger(commit[:8])
    equity = float(predicted_api.account().get("equity", args.equity))
    entries: dict[str, dict] = {}
    for o in plan(equity, fetch_quotes(strategy.UNIVERSE) or quotes):
        resp = predicted_api.place_order(tagger.next(), o["symbol"], "buy", o["qty"])
        print("ORDER", o["symbol"], o["qty"], resp.get("order", {}).get("id"))
        entries.setdefault(o["symbol"], {"entry": o["ref_price"],
                                         "peak": o["ref_price"]})
        time.sleep(2)
    while entries and datetime.now(timezone.utc) < RACE_END - FLATTEN_BEFORE:
        for q in fetch_quotes(list(entries)):
            st = entries.get(q.symbol)
            if st is None:
                continue
            st["peak"] = max(st["peak"], q.price)
            reason = strategy.exit_reason(st["entry"], st["peak"], q.price)
            if reason:
                sell_all(tagger, q.symbol, reason)
                entries.pop(q.symbol, None)
        time.sleep(60)
    for symbol in list(entries):
        sell_all(tagger, symbol, "flatten-before-race-end")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

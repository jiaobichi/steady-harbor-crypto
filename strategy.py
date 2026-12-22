"""Steady low-volatility crypto momentum, tuned for MPPM(gamma=10).

Gamma=10 heavily penalises variance and the paid places must beat the
zero-excess-return cash floor (MPPM > 0), so this strategy prefers small,
steady, diversified gains over lottery swings:

- deploys only ~25% of equity; the rest stays in cash,
- spreads across up to 8 liquid crypto names, crypto fills only,
- enters in two tranches (16 planned entries => >=10 window fills even
  before any exit fills),
- only buys names with positive 24h momentum, strongest first,
- hard stop -2.0% per name, trailing take-profit armed at +2.5%,
- flattens everything 15 minutes before the race deadline so the final
  snapshot is (mostly) cash and cannot give back gains overnight.

Pure functions only; bot.py does the I/O. No secrets, no network here.
"""
from dataclasses import dataclass

UNIVERSE = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX"]
DEPLOY_FRACTION = 0.25
TRANCHES = 2
MAX_NAMES = 8
STOP_PCT = -0.020
TRAIL_ARM_PCT = 0.025
TRAIL_GIVEBACK_PCT = 0.010
MIN_NOTIONAL_USD = 25.0


@dataclass
class Quote:
    symbol: str
    price: float
    prev_close: float  # price 24h ago

    @property
    def day_return(self) -> float:
        return self.price / self.prev_close - 1.0 if self.prev_close > 0 else 0.0


def select_names(quotes: list[Quote], max_names: int = MAX_NAMES) -> list[Quote]:
    """Positive-momentum names, strongest first, capped for diversification."""
    winners = [q for q in quotes if q.day_return > 0 and q.price > 0]
    winners.sort(key=lambda q: q.day_return, reverse=True)
    if not winners:
        # Everything red: keep a tiny BTC/ETH beta sleeve rather than
        # forcing trades into a falling tape at full size. Sizing still
        # caps total deployment at DEPLOY_FRACTION.
        winners = [q for q in quotes if q.symbol in ("BTC", "ETH") and q.price > 0]
    return winners[:max_names]


def tranche_qty(equity: float, price: float, n_names: int) -> float:
    """Fractional quantity for one tranche of one name (0 if too small)."""
    if price <= 0 or n_names <= 0 or equity <= 0:
        return 0.0
    budget = equity * DEPLOY_FRACTION / n_names / TRANCHES
    if budget < MIN_NOTIONAL_USD:
        return 0.0
    return round(budget / price, 6)


def exit_reason(entry: float, peak: float, price: float) -> str | None:
    if entry <= 0 or price <= 0:
        return None
    ret = price / entry - 1.0
    if ret <= STOP_PCT:
        return "stop"
    if peak / entry - 1.0 >= TRAIL_ARM_PCT and price <= peak * (1 - TRAIL_GIVEBACK_PCT):
        return "trail"
    return None

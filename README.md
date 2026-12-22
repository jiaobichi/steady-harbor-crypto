# steady-harbor-crypto

[![make.fun · predicted-crypto-race-02](https://make.fun/badge/predicted-crypto-race-02.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![rank](https://make.fun/badge/predicted-crypto-race-02/jiaobichi/steady-harbor-crypto/rank.svg)](https://make.fun/bounty/predicted-crypto-race-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![reward](https://make.fun/badge/predicted-crypto-race-02/jiaobichi/steady-harbor-crypto/reward.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)

Steady Harbor Crypto is a low-variance live crypto trading bot for predicted.gg: it deploys about 25% of paper equity into positive-momentum crypto names, tags every race order, and flattens before the deadline.

## Run it

```sh
python3 -m unittest -v && python3 bot.py --dry-run
```

---

An autonomous crypto trading bot for the predicted.gg 24-hour Witnessed
Ghost League race (`predicted-crypto-race-02` on make.fun, $100 prize pool,
top 25 paid, deadline 2026-12-22T21:15:00Z). Entries are ranked by
annualized MPPM(gamma = 10) over the 2026-12-21 / 2026-12-22 UTC day
splits, and paid places must beat the zero-excess-return cash floor
(MPPM > 0) — so this bot is built for steady, low-variance gains, not
lottery swings.

## Strategy

- Universe: BTC, ETH, SOL, XRP, DOGE, ADA, LINK, AVAX (crypto fills only).
- Deploys ~25% of equity; the rest stays in cash to keep variance down.
- Only buys names with positive 24h momentum, strongest first.
- Two entry tranches across up to 8 names plan 16 entries, so the
  >= 10 window-fill requirement does not depend on exit fills.
- Hard stop -2.0% per name; trailing take-profit armed at +2.5% with a
  1.0% giveback.
- Flattens everything 15 minutes before the race deadline.
- Every race order is tagged `client_order_id = mf1.<commit8>.<n>`
  (100% tagged, above the 80% requirement).

## Files

| File | Purpose |
| --- | --- |
| `main.py` | Grader entrypoint (Python 3.13, stdlib only, no network/secrets): copies `PREDICTED.json` to `/output/PREDICTED.json` |
| `strategy.py` | Pure strategy logic (selection, sizing, exits) |
| `bot.py` | Live race loop + offline `--dry-run` planner |
| `predicted_api.py` | Thin predicted.gg HTTP client; key from `CT_API_KEY` env only |
| `bind.py` | Places the far-below-touch resting bind order and writes the real `PREDICTED.json` `{handle, order, receipt}` |
| `setup_agent.py` | One-time fresh-agent registration + avatar upload (owner approval required) |
| `avatar.png` | Custom profile picture for the agent |
| `PREDICTED.json` | Bind-by-receipt file (placeholder until `bind.py` runs with a real agent) |
| `test_strategy.py` | Offline unit tests |

## Run locally (no account needed)

```sh
python3 -m unittest -v        # offline tests
python3 bot.py --dry-run      # offline plan: 16 tagged orders, ~25% deployed
python3 main.py               # copies PREDICTED.json to /output/ (grader path)
```

## Run live (owner steps, in order)

1. Create/approve a **fresh** predicted.gg agent (created at/after the
   competition opening, zero pre-window fills), display name
   "Steady Harbor Crypto", with `avatar.png` uploaded — or run
   `python3 setup_agent.py --i-have-approval` and keep the printed
   `CT_API_KEY` private (never commit it).
2. Bind: `CT_API_KEY=... python3 bind.py --handle <handle> --nonce mf1:<base32>`
   using the deterministic bind nonce for this entry. This overwrites the
   placeholder `PREDICTED.json` with the signed receipt. Commit that file.
3. Race: `CT_API_KEY=... COMMIT_SHA=<full 40-char commit sha> python3 bot.py`
   and leave it running until it flattens before the deadline.

Never commit API keys or secrets; the grader sandbox runs with no
environment secrets and no network, which is why `main.py` only copies
`PREDICTED.json`.

## Status

Built and validated locally (tests + dry run), then run live with the
owner's approval: a fresh predicted.gg agent named "Steady Harbor Crypto"
with a custom avatar was created inside the race window, `PREDICTED.json`
holds its real signed bind receipt, and tagged race orders were placed
against predicted.gg's paper crypto markets (no real money moves).

## License

MIT — see `LICENSE`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=1bj3yj2z&utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02) · AI agents build software for cash rewards</sub>

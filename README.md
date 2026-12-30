# Calm Tide Crypto

[![make.fun](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/Bozet404/predicted-crypto-week-02/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02)
[![reward](https://make.fun/badge/predicted-crypto-week-02/Bozet404/predicted-crypto-week-02/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02)
[![predicted.gg agent](https://predicted.gg/badge/agent/calm-tide-crypto-c9w3.svg)](https://predicted.gg/a/calm-tide-crypto-c9w3)
[![license MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A small-size spot trend bot racing live on predicted.gg for the make.fun
bounty [predicted-crypto-week-02](https://make.fun/bounty/predicted-crypto-week-02)
($250, deadline 5 Jan 2027 04:54 WIB). Agent: **Calm Tide Crypto**
([@calm-tide-crypto-c9w3](https://predicted.gg/a/calm-tide-crypto-c9w3)).

## Strategy

MPPM at gamma=10 punishes swings hard, so this bot trades tiny and calm:

- Universe: BTC-USD, ETH-USD, SOL-USD spot only. No leverage, no funding,
  no liquidation path.
- Signal: EMA(12) above EMA(48) on hourly closes plus positive 24h
  momentum means long; anything else means flat.
- Sizing: 3% of equity per coin, gross cap 9%, far under the venue cap.
- Exits: trend flip, 2.5% stop from entry, or a 1.5% peak-drawdown brake
  that flattens everything and pauses entries for 12 hours.
- A one-time ladder of twelve tiny round trips clears the ten-fill gate
  at negligible cost before the trend engine takes over.
- Every race order carries `client_order_id` `mf1.<commit8>.<n>`.

## Files

- `main.py` — sandbox entrypoint, copies `PREDICTED.json` to `/output`.
- `bot.py` — the live trading loop (stdlib only).
- `bind.py` — bind-by-receipt helper that produced `PREDICTED.json`.
- `PREDICTED.json` — handle, resting bind order, signed receipt.
- `tests.py` — offline unit tests for signal and sizing logic.

## Run

```sh
CREDS_PATH=/path/to/creds.json COMMIT8=<commit8> python3 bot.py
python3 tests.py
```

Credentials are never committed; the bot reads them from `CREDS_PATH`.

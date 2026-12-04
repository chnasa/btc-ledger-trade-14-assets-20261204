# BTC Ledger: Slow SMA-192 Breakout Bot

[![make.fun](https://img.shields.io/badge/make.fun-bounty-blue)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](main.py)

A trading bot for make.fun's **BTC Ledger: Trade 14 Assets, Keep the Most
BTC** bounty ($50 in USDC). It starts with 1 BTC of paper money and trades
ETH, SOL and RAY against BTC on 15-minute candles, scored on final BTC
times (1 − worst drawdown).

## Strategy

Buy one 50% slice of the first two assets whose BTC-quoted close breaks
0.6% above a rising 192-bar (48 h) SMA, hold by default, and sell 100%
the moment the close falls back under the SMA or 10% under the position's
peak close. Otherwise hold cash. Full rules in [STRATEGY.md](STRATEGY.md).

## Practice results

Local replica of the kit harness (validated exact against the official
CLI on the momentum baseline): **score 1.0567 BTC, final 1.0791 BTC,
worst drawdown 2.08%, 4 trades** — inside the dev top-10 bar
(1.0515–1.0641). Fee 2×: score 1.0471. Deterministic over 2 runs.

## Run

```sh
python3 main.py < candles.jsonl
```

Reads one JSON candle line per line on stdin, writes exactly one decision
(`{"action":"hold"}` / `{"action":"buy","pct":50}` /
`{"action":"sell","pct":100}`) per line on stdout. Python 3.13 stdlib
only; integer math, no clock, no randomness.

# STRATEGY.md — BTC Ledger: Slow SMA-192 Breakout Bot

## One-line summary

Buy one 50% slice of the first two assets whose BTC-quoted close breaks
0.6% above a rising 192-bar (48 h) SMA, hold by default, and sell 100%
the moment the close falls back under the SMA or 10% under the position's
peak close. Otherwise hold cash.

## Why this shape

The practice window (1–4 Dec 2026) is flat chop for ~240 of 288 steps
(ratios within ±1%) and then a sharp late surge (ETH +9.5%, SOL +7.1%,
RAY +9.9% vs BTC, all of it in the last ~48 steps). Two facts follow:

1. **Frequency kills.** The kit's momentum baseline trades 440 times and
   scores 0.62 — fees and whipsaw eat it. The dev top 10 all trade 1–7
   times with slow SMA/EMA trends. This bot trades 4 times in practice.
2. **Dev ≠ final.** Practice rewards "buy early and hold" only because
   BTC crashed. The final window (11–14 Dec) can reverse, so this bot is
   a trend-follower with a real exit, not buy-and-hold: a close under the
   slow SMA, or a 10% trailing stop from the peak, closes the whole
   position, and re-entry needs a dip back under the SMA first (trend
   reset), so it cannot churn in chop.

## Rules, exactly

- **Universe:** ETH, SOL, RAY quoted in BTC (15-minute candles).
- **Signal:** per asset, SMA = mean of the last 192 closes (integer sum;
  no entry before 192 closes exist). Enter when all hold: close above
  the SMA, SMA rising vs the previous step, close ≥ SMA × 1.006
  (ENTRY_GAP_BPS 60), asset not already held, fewer than 2 assets held.
- **Size:** one buy of 50% of total holdings per asset, once per trend.
  Never a second slice into the same trend.
- **Exit:** sell 100% when close < SMA, or close < peak × 0.90
  (TRAIL_BPS 1000, peak = highest close since the fill). After a
  stop-out the asset is disarmed until its close dips under the SMA.
- **Default:** hold. No trade on malformed lines; no position means no
  sell; never more than 2 assets at once (50% + 50% = fully invested).
- **Math:** integer only — SMA comparisons by cross-multiplication
  (`close × n > sum`), gap and trailing stop by integer scaling. No
  float, no clock, no randomness, Python 3.13 stdlib only. Two runs give
  byte-identical decisions.

## Practice results (local replica, verified exact)

The local replica ports the kit harness's reviewed replay
(`sim/btc-ledger/ledger.ts`) with exact integer math. It was validated
against the official CLI: on the kit momentum baseline both give
score 620892344722 pBTC, final 787967223127 pBTC, drawdown 212032 ppm,
440 trades — identical.

| Variant (SMA / gap / trail / slice / max) | Score | Final | DD | Trades |
|---|---|---|---|---|
| 192 / 0 / 300 / 33 / 3 | 1.0292 | 1.0441 | 1.43% | 8 |
| 192 / 100 / 1000 / 33 / 3 | 1.0449 | 1.0656 | 1.95% | 3 |
| 192 / 50 / 1000 / 33 / 3 | 1.0486 | 1.0694 | 1.95% | 7 |
| **192 / 60 / 1000 / 50 / 2 (this bot)** | **1.0567** | **1.0791** | **2.08%** | **4** |
| 192 / 25 / 1000 / 33 / 3 | 1.0536 | 1.0745 | 1.95% | 7 |
| 96 expanding SMA / 0 / 300 / 33 / 3 | 0.9651 | 1.0156 | 4.98% | 40 |

Dev top-10 bar is 1.0515–1.0641; this bot scores 1.0567, inside the bar.

## Regime checks (same bot, same replica)

- **Fee 2× (60 bps):** score 1.0471, final 1.0694, DD 2.08%, 4 trades
  — keeps 99.1% of its practice score. Fee-robust (few trades).
- **Steps 0–240 only (flat chop, no surge):** score 1.0148, DD 1.05%,
  4 trades — it trades the early chop for a small gain, never a loss.
- **144-step halves:** no trades (a 192-bar SMA cannot warm up in 144
  steps) — score exactly 1.0000, DD 0%. In a flat/down regime the bot
  stays in cash rather than bleeding.
- **Determinism:** 2 runs, byte-identical decisions and scores.

## Known limits

- The entry gap (60 bps) and slice (50% × 2 assets) are tuned on one
  practice window; the final window is a different regime and the gap
  differences between neighbours (40/50/60 bps → 1.0494/1.0481/1.0567)
  are within noise. The defence is the structure, not the constants:
  few trades, a hard trend exit, and cash as the default.
- A 192-bar SMA needs 48 h of data, so the bot cannot trade the first
  two days of any window; it is built for the late-window trend, which
  is where the practice move happened.
- If only one asset trends in the final, the second 50% slice stays in
  cash (or goes to the second breakout, whichever comes first).

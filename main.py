# BTC Ledger bot: slow trend-follower on BTC-quoted ratios, one asset at a time.
#
# Idea (winner-bank trading.md, pola #1/#2/#3): selective dip/trend entries,
# very few trades, tiny drawdown, fee-robust slicing, and never trust the dev
# window alone. Per asset it buys ONE slice when the close breaks above a
# long slow SMA that is itself rising, then holds by default and exits 100%
# the moment the trend breaks (close under the SMA) or a trailing stop from
# the position's peak close is hit. It never buys twice into the same trend
# and never re-enters after a stop-out until the close has dipped back under
# the SMA (trend reset), so a choppy final window cannot churn it the way
# the momentum baseline churns (440 trades, score 0.62).
#
# Protocol (btc-ledger/v1): one JSON candle line in, exactly one decision
# line out, prices as decimal integer strings in pBTC per whole unit.
# All money math is integer (cross-multiplication against SMA sums and the
# trailing-stop peak); no float, no clock, no randomness, stdlib only, so
# two runs give byte-identical decisions.
#
# Parameters (tuned by local sweep, see STRATEGY.md): SMA_LEN 192 bars
# (48 h), TRAIL_BPS 1000 (10% crash guard; exits in practice were all
# SMA-crosses), SLICE_PCT 50, MAX_ASSETS 2, ENTRY_GAP_BPS 60 (0.6% above
# the SMA, so flat chop cannot trigger an entry).

import json
import sys

STEP_MS = 15 * 60_000
SMA_LEN = 192
TRAIL_BPS = 1000
SLICE_PCT = 50
MAX_ASSETS = 2
ENTRY_GAP_BPS = 60
HOLD = {"action": "hold"}

# Per-asset state: closes (last SMA_LEN), running sum, previous SMA sum,
# held, pending (side, t), peak close while held, armed (may enter).
views = {}


def new_view():
    return {"closes": [], "total": 0, "prev_total": None, "held": False,
            "pending": None, "peak": 0, "armed": True}


def held_count():
    n = 0
    for v in views.values():
        if v["held"] or (v["pending"] is not None and v["pending"][0] == "buy"):
            n += 1
    return n


def decide(line):
    """One decision for one candle line. Malformed lines answer hold."""
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    v = views.setdefault(asset, new_view())
    # A pending order filled at this candle's open only on the very next step.
    pending = v["pending"]
    if pending is not None:
        if t == pending[1] + STEP_MS:
            v["held"] = pending[0] == "buy"
            if v["held"]:
                v["peak"] = int(close)
        v["pending"] = None
    k = int(close)
    # Update the slow SMA (sum of the last SMA_LEN closes).
    v["closes"].append(k)
    v["total"] += k
    if len(v["closes"]) > SMA_LEN:
        v["total"] -= v["closes"].pop(0)
    n = len(v["closes"])
    if n < SMA_LEN:
        return HOLD
    total = v["total"]
    prev = v["prev_total"]
    v["prev_total"] = total
    # Above the SMA? (k > total / n  <=>  k * n > total) and SMA rising?
    above = k * n > total
    rising = prev is not None and total > prev
    # Trend reset: a close under the SMA re-arms entry after a stop-out.
    if not above:
        v["armed"] = True
    if v["held"]:
        if k > v["peak"]:
            v["peak"] = k
        # Exit 100%: trend broken (close under SMA) or trailing stop hit.
        if (not above) or (k * 10000 < v["peak"] * (10000 - TRAIL_BPS)):
            v["pending"] = ("sell", t)
            v["armed"] = False
            return {"action": "sell", "pct": 100}
        return HOLD
    if v["pending"] is not None:
        return HOLD
    # Enter one slice: above a rising slow SMA by the entry gap, armed,
    # room for another asset.
    gap_ok = k * n * 10000 >= total * (10000 + ENTRY_GAP_BPS)
    if above and rising and gap_ok and v["armed"] and held_count() < MAX_ASSETS:
        v["pending"] = ("buy", t)
        return {"action": "buy", "pct": SLICE_PCT}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input, then exit."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()

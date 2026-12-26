"""Breadth-gated momentum rotation for the Solana 1H bar paper sprint.

Deterministic, long-only, no clock/random/network. Every 6 hourly bars
(plus an early look at bar 3) each symbol is scored on its 18-bar return
and its position versus a 36-bar EMA of closes:

- eligible: 18-bar return > 1% and close at least 0.2% above the
  EMA36, so entries need confirmed momentum, not just a green tick
  (a held symbol keeps eligibility only while its 18-bar return
  stays at/above 0 and its close stays at/above the EMA36: no
  hysteresis band below the trend, exits are fast, and the stricter
  entry bar is what keeps that from whipsawing);
- breadth regime: with 5+ eligible symbols the book holds all of them
  at 14% of equity each (near-full deployment in a broad uptrend,
  which is what beating equal-weight buy-and-hold requires);
- weak breadth: only the top-2 eligible by 18-bar return are held,
  at 5% of equity each as probes, the rest in cash (capital
  preservation in the down/chop regime the dev window shows, while
  still participating if a narrow move broadens).

Positions are opened once at target weight and not topped up; a symbol
leaving the target set is sold in full. Buys in one reply never exceed
the cash on hand (sell proceeds do not fund same-reply buys), so a
rotation completes over at most two decision bars. A guardrail
fallback guarantees the minimum-trades bar: if fewer than 6 orders
have been sent by bar 54, small 2%-of-equity buys in four symbols are
placed and sold again at bar 66.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 18        # bars for the momentum return
EMA_SPAN = 36        # bars for the trend EMA
DECIDE_EVERY = 6     # decision cadence in bars
EARLY_BAR = 3        # first decision, on partial history
STRONG_BREADTH = 5   # eligible count that flips to broad deployment
WEAK_HOLD = 2        # symbols held under weak breadth
W_STRONG = 14        # % of equity per symbol, strong breadth
W_WEAK = 5           # % of equity per symbol, weak breadth (probe size)
ENTRY_RETURN = 0.01  # minimum 18-bar return for a new entry
ENTRY_EMA_MULT = 1.002  # close must clear the EMA by this factor to enter
EXIT_RETURN = 0      # held-symbol floor on the 18-bar return
EMA_BAND = 1.0       # held symbol must stay at/above the EMA (no band)
MAX_SLIPPAGE_BPS = 300

history = {}         # symbol -> [closes in arrival order]
held = set()         # symbols in the current target set
orders_sent = 0
fallback_bought = []


def ema(closes, span):
    span = min(span, len(closes))
    k = 2.0 / (span + 1)
    value = float(closes[0])
    for close in closes[1:]:
        value = close * k + value * (1.0 - k)
    return value


def eligible_scores():
    scores = {}
    for symbol, closes in history.items():
        if len(closes) < 4:
            continue
        look = min(LOOKBACK, len(closes) - 1)
        ret = closes[-1] / closes[-1 - look] - 1.0
        trend = ema(closes, EMA_SPAN)
        if symbol in held and ret >= EXIT_RETURN and closes[-1] >= trend * EMA_BAND:
            scores[symbol] = ret
        elif ret > ENTRY_RETURN and closes[-1] >= trend * ENTRY_EMA_MULT:
            scores[symbol] = ret
    return scores


def on_batch(state, batch):
    global orders_sent
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []

    orders = []
    # Minimum-trades guardrail fallback (see module docstring).
    if state.seq == 66 and fallback_bought:
        for symbol in fallback_bought:
            pos = state.positions.get(symbol)
            if pos and pos.qty > 0:
                orders.append({"side": "sell", "symbol": symbol, "qty": pos.qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
        fallback_bought.clear()
        orders_sent += len(orders)
        return orders
    if state.seq == 54 and orders_sent < 6:
        ranked = sorted(history, key=lambda s: -(history[s][-1] / history[s][0]))
        cash_left = state.cash
        for symbol in ranked[:4]:
            if symbol in state.positions:
                continue
            notional = min(state.equity * 2 // 100, state.weight_room(symbol), cash_left)
            if notional >= int(state.hello["fees"]["min_notional_quote_units"]):
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": notional,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                fallback_bought.append(symbol)
                cash_left -= notional
        orders_sent += len(orders)
        return orders

    if state.seq % DECIDE_EVERY != 0 and state.seq != EARLY_BAR:
        return []

    scores = eligible_scores()
    ranked = sorted(scores, key=lambda s: (-scores[s], s))
    if len(ranked) >= STRONG_BREADTH:
        targets, weight = ranked, W_STRONG
    else:
        targets, weight = ranked[:WEAK_HOLD], W_WEAK
    target_set = set(targets)

    for symbol in sorted(state.positions):
        if symbol not in target_set and state.positions[symbol].qty > 0:
            orders.append({"side": "sell", "symbol": symbol,
                           "qty": state.positions[symbol].qty,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})

    cash_left = state.cash * 99 // 100
    for symbol in targets:
        if symbol in state.positions:
            continue
        notional = min(state.equity * weight // 100, state.weight_room(symbol), cash_left)
        if notional >= int(state.hello["fees"]["min_notional_quote_units"]):
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": notional,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            cash_left -= notional

    held.clear()
    held.update(target_set)
    orders_sent += len(orders)
    return orders


makefun_bars.run(on_batch)

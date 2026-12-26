# Breadth-Gated Momentum Rotation — Solana 1H Bar Paper Sprint

[![make.fun](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)
[![rank](https://make.fun/badge/rank/anjayammar74-ship-it/makefun-sol1h-205.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)
[![reward](https://make.fun/badge/reward/anjayammar74-ship-it/makefun-sol1h-205.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)

Deterministic long-only paper-trading bot for make.fun's `solana-bars-1h`
template (7 symbols, hourly bars, ranked by net PnL against the
buy-and-hold house baseline).

## Strategy

Every 6 bars (plus an early look at bar 3) each symbol is scored on its
18-bar return versus a 36-bar EMA of closes. A symbol is eligible when
its 18-bar return is positive and its close is at/above the EMA36; a
held symbol keeps eligibility inside a hysteresis band (return above
-1%, close within 0.5% under the EMA) to cut whipsaw exits.

- **Strong breadth (5+ eligible):** hold all eligible symbols at 14% of
  equity each — near-full deployment, which beating equal-weight
  buy-and-hold in a broad uptrend requires.
- **Weak breadth:** hold only the top-2 eligible at 15% each, rest in
  cash — capital preservation in down/chop regimes.

Positions open once at target weight (no top-ups); leaving the target
set sells in full. Same-reply buys never exceed cash on hand. A
guardrail fallback places small round-trips late in the window if the
minimum-trades bar is at risk.

## Layout

- `main.py` — entrypoint (Python 3.13, standard library only)
- `vendor/makefun_bars.py` — the kit's `agent-fun/bars-replay/v1` shim

## License

MIT — see `LICENSE`.

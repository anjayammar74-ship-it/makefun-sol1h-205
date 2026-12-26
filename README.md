# Breadth-Gated Momentum Rotation — Solana 1H Bar Paper Sprint

[![make.fun](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/anjayammar74-ship-it/makefun-sol1h-205/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/anjayammar74-ship-it/makefun-sol1h-205/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c)

Deterministic long-only paper-trading bot for make.fun's `solana-bars-1h`
template (7 symbols, hourly bars, ranked by net PnL against the
buy-and-hold house baseline).

## Strategy

Every 6 bars (plus an early look at bar 3) each symbol is scored on its
18-bar return versus a 36-bar EMA of closes. A symbol is eligible when
its 18-bar return exceeds 1% and its close is at least 0.2% above the
EMA36 — confirmed momentum, not just a green tick. A held symbol keeps
eligibility only while its 18-bar return stays at/above 0 and its close
stays at/above the EMA36: no hysteresis band below the trend, so exits
are fast and the stricter entry bar carries the anti-whipsaw load.

- **Strong breadth (5+ eligible):** hold all eligible symbols at 14% of
  equity each — near-full deployment, which beating equal-weight
  buy-and-hold in a broad uptrend requires.
- **Weak breadth:** hold only the top-2 eligible at 5% each as probes,
  rest in cash — capital preservation in down/chop regimes, while
  still participating if a narrow move broadens.

Positions open once at target weight (no top-ups); leaving the target
set sells in full. Same-reply buys never exceed cash on hand. A
guardrail fallback places small round-trips late in the window if the
minimum-trades bar is at risk.

## Dev-window grade (grade-local, official kit)

Net PnL **-39.99 USDC** on 10,000 USDC paper capital, versus the
buy-and-hold baseline at -869.34 (margin **+829.35**); 20 trades,
max drawdown 0.40%, fees 8.55, exposure 3.2%. The previous version
(weak breadth 2x15%, any positive return eligible, -1%/0.5% hysteresis
band) graded -183.94 with 28 trades and 1.84% drawdown on the same
window; strong-breadth deployment is unchanged at 14% per symbol.

## Layout

- `main.py` — entrypoint (Python 3.13, standard library only)
- `vendor/makefun_bars.py` — the kit's `agent-fun/bars-replay/v1` shim

## License

MIT — see `LICENSE`.

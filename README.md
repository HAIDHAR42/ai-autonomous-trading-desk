# AI Autonomous Trading Desk

A Multi-Agent AI Trading Desk for Crypto and Forex.

## Project Vision

Build an integrated AI trading system where multiple specialized agents work together to analyze markets, evaluate risk, manage trades, and monitor performance.

## Supported Markets

- Cryptocurrency
- Forex
- XAUUSD (Gold)

## Account Modes

- Demo Trading: Enabled for initial testing.
- Real Trading: Designed into the architecture but disabled by default.
- Separate credentials, balances, trade histories, and execution routes.

## AI Agent Architecture

1. Strategy Agent — Market analysis and trade signals.
2. News Agent — Financial news and market sentiment.
3. Risk Agent — Position sizing and risk management.
4. Orders Agent — Trade order management.
5. Monitoring Agent — Performance tracking and alerts.

## Research and Backtesting

- VectorBT
- Historical market data
- Strategy testing
- Out-of-sample validation
- Paper trading

## System Architecture

- Central AI Orchestrator
- Crypto Market Engine
- Forex Market Engine
- Demo and Real Account Adapters
- Unified Trading Dashboard
- Risk Management Layer

## Safety Rules

- Demo mode is the initial operating mode.
- Real trading is disabled by default.
- Real execution requires explicit authorization.
- API keys and passwords must never be committed.
- Demo and Real accounts must remain isolated.
- Risk limits must be enforced before order execution.

## Development Roadmap

1. Project architecture and documentation.
2. Core AI orchestration.
3. Market data connections.
4. Specialized AI agents.
5. VectorBT research and backtesting.
6. Demo trading engine.
7. Dashboard and monitoring.
8. Real execution adapter with safety controls.

## Dashboard (initial monitoring version)

Install dependencies and start the Streamlit dashboard:

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```

The initial dashboard is monitoring-only. It restores the DEMO paper ledger from a local JSON state file under `.data/` and excludes REAL account data. The `.data/` directory is git-ignored. Local persistence depends on the host providing durable disk storage; temporary hosting filesystems can still lose state after redeploys. The dashboard does not fetch live prices or place orders.

## Important

This project is under development. No profitability or trading performance is guaranteed.

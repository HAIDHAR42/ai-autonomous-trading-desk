# AI Autonomous Trading Desk — System Architecture

## 1. System Overview

A multi-agent AI trading platform for Cryptocurrency and Forex.

The system uses a central orchestrator to coordinate specialized AI agents, market data services, risk controls, execution adapters, and a unified dashboard.

## 2. Central AI Brain

The Central AI Orchestrator coordinates the entire system.

Responsibilities:
- Receive market data and analysis from agents.
- Coordinate agent communication.
- Evaluate trading decisions.
- Enforce risk approval before execution.
- Support interchangeable AI providers such as OpenAI and Claude.
- Record decisions and explanations.

## 3. Specialized AI Agents

### Strategy Agent
- Analyze market structure and trends.
- Generate BUY, SELL, or HOLD signals.
- Identify entry, stop-loss, and take-profit levels.
- Use configurable technical strategies.

### News Agent
- Monitor financial news.
- Analyze economic calendars.
- Evaluate market sentiment.
- Provide relevant news context.

### Risk Agent
- Calculate position sizes.
- Enforce daily loss limits.
- Check exposure and open positions.
- Approve or reject proposed trades.

### Orders Agent
- Receive approved trade instructions.
- Route orders through the selected account adapter.
- Support Demo and Real execution interfaces.
- Record order status and execution details.

### Monitoring Agent
- Monitor open positions.
- Track profit and loss.
- Detect execution errors.
- Generate alerts and performance reports.

## 4. Market Engines

### Cryptocurrency Engine
- Support selected cryptocurrency exchanges.
- Process market prices and trading data.
- Support spot and derivatives through separate adapters.

### Forex Engine
- Support selected Forex brokers.
- Process currency pairs and XAUUSD.
- Handle broker-specific symbols and trading rules.

## 5. Account Architecture

### Demo Mode
- Initial operating mode.
- Uses simulated or broker-provided demo accounts.
- Stores separate balances and trade histories.

### Real Mode
- Designed into the architecture.
- Disabled by default.
- Requires explicit user authorization.
- Uses separate credentials and execution adapters.
- Must pass risk checks before every order.

Demo and Real environments must never share execution credentials or balances.

## 6. Research and Backtesting

- VectorBT integration.
- Historical market data.
- Strategy backtesting.
- Transaction fees and spread modelling.
- Slippage and funding-cost modelling where applicable.
- Out-of-sample validation.
- Paper trading and forward testing.

## 7. Data and Integration Layer

- Market data providers.
- Exchange API adapters.
- Broker API adapters.
- AI provider interfaces.
- News and economic calendar services.
- Persistent database and trade logs.

All external integrations must use secure configuration and error handling.

## 8. Unified Dashboard

The dashboard will display:

- Crypto and Forex markets.
- Demo and Real account status.
- Account balances.
- Open positions.
- Trade history.
- Profit and loss.
- Risk exposure.
- Agent activity.
- System alerts.

## 9. Safety and Security

- Real trading disabled by default.
- Explicit authorization required for Real execution.
- Risk approval required before order routing.
- Separate Demo and Real credentials.
- API keys must never be committed to GitHub.
- Public repository must contain no secrets.
- All trading decisions and executions must be logged.
- Emergency stop mechanism required.

## 10. Development Principles

- Modular architecture.
- Independent market adapters.
- Replaceable AI providers.
- Testable agent interfaces.
- Reliable data validation.
- Demo-first development.
- No assumption of guaranteed profitability.

## 11. High-Level Workflow

Market Data
    -> Strategy Agent
    -> News Agent
    -> Central AI Orchestrator
    -> Risk Agent
    -> Orders Agent
    -> Demo or Authorized Real Adapter
    -> Monitoring Agent
    -> Dashboard and Trade Logs

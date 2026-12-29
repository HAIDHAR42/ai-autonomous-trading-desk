# AI Autonomous Trading Desk — System Architecture

## 1. Project Overview

A multi-agent autonomous trading platform for Cryptocurrency and Forex.

The platform coordinates seven specialized agents through a Central AI Brain.

It supports Demo and Real account architectures, independent market engines, research tools, execution adapters, and a unified dashboard.

## 2. Central AI Brain

The Central AI Orchestrator coordinates all agents and system services.

Responsibilities:
- Coordinate communication between agents.
- Collect and evaluate market analysis.
- Manage the trading decision workflow.
- Enforce risk approval before execution.
- Support interchangeable AI providers such as OpenAI and Claude.
- Record decisions and agent activity.

## 3. Seven-Agent Architecture

### 1. Prices Agent
- Collect live and historical market prices.
- Process candles, order books, and market volume.
- Support Crypto and Forex data sources.
- Validate incoming market data.

### 2. Research Agent
- Analyze market conditions and financial news.
- Study economic calendars and market sentiment.
- Perform technical and quantitative research.
- Use VectorBT for strategy research and backtesting.
- Provide research findings to the Signals Agent.

### 3. Signals Agent
- Generate BUY, SELL, or HOLD signals.
- Analyze market structure and indicators.
- Identify entry, stop-loss, and take-profit levels.
- Send proposed trades for risk evaluation.

### 4. Sizing Agent
- Calculate position sizes.
- Evaluate account balance and exposure.
- Enforce daily loss and risk limits.
- Approve or reject proposed trades.
- Prevent orders that exceed configured risk limits.

### 5. Orders Agent
- Receive approved trade instructions.
- Validate order parameters.
- Route orders through the selected account adapter.
- Handle order status and execution responses.
- Keep Demo and Real routing separate.

### 6. Trade Agent
- Manage active trades and open positions.
- Monitor stop-loss and take-profit conditions.
- Track trade lifecycle and execution status.
- Support trade management in Crypto and Forex.

### 7. Reports Agent
- Generate trading performance reports.
- Track realized and unrealized P&L.
- Analyze win rate, drawdown, and risk metrics.
- Report agent activity and system errors.
- Provide information to the unified dashboard.

## 4. Market Engines

### Crypto Engine
- Support selected cryptocurrency exchanges.
- Support market data and order execution adapters.
- Allow spot and derivatives through separate interfaces.
- Support exchange-specific rules and symbols.

### Forex Engine
- Support selected Forex brokers.
- Process currency pairs and XAUUSD.
- Handle broker-specific symbols and contract rules.
- Support broker Demo and Real adapters.

## 5. Account Modes

### Demo Mode
- Initial operating mode.
- Support simulated or broker-provided Demo accounts.
- Maintain separate balances and trade histories.
- Test strategies and execution workflows.

### Real Mode
- Designed into the architecture.
- Disabled by default.
- Requires explicit user authorization.
- Uses separate credentials and execution adapters.
- Requires risk approval before every order.

Demo and Real environments must remain completely isolated.

## 6. Research and Quantitative Tools

- VectorBT for strategy research and backtesting.
- TA-Lib for technical indicators.
- Riskfolio-Lib for portfolio risk research.
- QuantStats for performance analytics.
- Historical data and out-of-sample validation.
- Fees, spread, slippage, and funding-cost modelling.

## 7. Integration Layer

- Central AI provider interface.
- Exchange API adapters.
- Broker API adapters.
- Market data services.
- News and economic calendar services.
- Database and persistent trade logs.
- Agent communication and orchestration services.

Potential integrations will be evaluated and tested before adoption.

## 8. Unified Trading Dashboard

The dashboard will display:

- Crypto and Forex markets.
- Demo and Real account status.
- Account balances.
- Open positions and orders.
- Trade history.
- Realized and unrealized P&L.
- Risk exposure and drawdown.
- Seven-agent activity.
- System alerts and reports.

## 9. Safety and Security

- Demo-first development.
- Real trading disabled by default.
- Explicit authorization required for Real execution.
- Risk approval required before order routing.
- Separate Demo and Real credentials.
- Never commit API keys or passwords.
- Public repository must contain no secrets.
- Log all trading decisions and executions.
- Provide an emergency stop mechanism.

## 10. Development Principles

- Modular and testable architecture.
- Independent Crypto and Forex engines.
- Replaceable AI providers.
- Independent agent interfaces.
- Reliable market data validation.
- Secure API integrations.
- Demo-first testing.
- No guaranteed profitability claims.

## 11. Trading Workflow

1. Prices Agent collects market data.
2. Research Agent analyzes market conditions.
3. Signals Agent proposes a trading signal.
4. Sizing Agent evaluates and approves risk.
5. Orders Agent routes the approved order.
6. Trade Agent manages the active position.
7. Reports Agent records and reports performance.

The Central AI Brain coordinates the entire workflow.

## 12. Development Roadmap

1. Finalize system architecture.
2. Build Central AI Orchestrator.
3. Build the seven agent interfaces.
4. Integrate Crypto and Forex market data.
5. Integrate research and backtesting tools.
6. Build Demo execution adapters.
7. Build trade management and reporting.
8. Develop the unified dashboard.
9. Test safety and reliability.
10. Implement Real execution adapters with authorization controls.

## Important

This project is under development.

All trading systems must be tested before deployment. No profitability or trading performance is guaranteed.

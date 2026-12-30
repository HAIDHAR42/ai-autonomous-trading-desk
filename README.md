# AI Autonomous Trading Desk

A multi-agent AI Trading Desk for Crypto, Forex, and Gold market research, monitoring, risk checks, and DEMO paper trading.

## Supported Markets

- Cryptocurrency
- Forex
- XAUUSD (Gold) — provider symbol availability must be verified before relying on its quote.

## Account and Safety Mode

- The dashboard currently operates in DEMO / paper-trading mode.
- Real order execution is disabled and is not available through the dashboard.
- Do not add exchange trading credentials to this app.
- Never commit API keys or passwords to the repository.

## AI Agent Architecture

- Prices Agent — validates and stores provider quotes.
- Research Agent — stores market research.
- Signals Agent — records BUY, SELL, or HOLD analysis.
- Sizing Agent — applies position-size and risk checks.
- Orders Agent — validates and prepares approved DEMO paper-order requests; it does not execute them.
- Trade Agent — provides a separate DEMO trade simulator and stop-loss / take-profit lifecycle tools.
- Reports Agent — summarizes the canonical Execution Agent paper ledger.
- AI Brain — coordinates all seven specialist agents.
- Execution Agent — canonical DEMO paper ledger only; REAL execution is disabled.

The dashboard shares one instance of each specialist agent with the AI Brain.
Orders Agent requests are preparation records only. They do not change the
Execution Agent balance or positions. Trade Agent's standalone simulator is
displayed separately so the dashboard does not create duplicate positions.

## Market Data

The dashboard uses the Tiingo adapter in `market_data.py`. It requests quotes only when the user presses **Refresh live prices from Tiingo**. The current dashboard requests BTCUSD, ETHUSD, EURUSD, GBPUSD, USDJPY, and XAUUSD.

Set the `TIINGO_API_KEY` secret in the dashboard hosting platform. A GitHub Actions repository secret is not automatically passed to Streamlit Community Cloud.

A successful CI test uses mocked provider responses; it does not prove that a real Tiingo API request or every requested ticker is supported. Verify live quote timestamps, returned symbols, and provider errors in the deployed dashboard before using prices for decisions.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```

For local secrets, create `.streamlit/secrets.toml` (this file is git-ignored) with:

```toml
TIINGO_API_KEY = "your_tiingo_api_key"
```

## Deploy on Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud with the GitHub account that can access this repository.
2. Choose **Create app** and select repository `HAIDHAR42/ai-autonomous-trading-desk`.
3. Select branch `main`.
4. Set the app entry point to `dashboard.py`.
5. In the app's **Advanced settings / Secrets**, add the following TOML secret, replacing the placeholder with your Tiingo key:

   ```toml
   TIINGO_API_KEY = "your_tiingo_api_key"
   ```

6. Deploy the app, then press **Refresh live prices from Tiingo** and check which symbols return valid quotes.

Do not paste the API key into chat or commit it to GitHub. The deployed app needs its own Streamlit secret even if a similarly named GitHub Actions secret already exists.

## DEMO State Persistence

The DEMO paper ledger supports durable Supabase storage through the existing
`public.paper_trading_state` table. The app uses the fixed row ID `demo` and
stores the complete DEMO-only ledger in the table's `payload` JSONB column.
REAL balances and REAL orders are never included.

Add these two values to the Streamlit app's **Settings → Secrets** (not to the
GitHub repository and not to chat):

```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "YOUR_SUPABASE_SERVICE_ROLE_KEY"
```

Use the Supabase project URL and the service-role key from the Supabase project
API settings. Keep the service-role key private: it bypasses Row Level Security
and must only be stored in the server-side Streamlit Secrets. The app also
accepts the same names as server environment variables.

When both secrets are present, the dashboard restores the DEMO state from
Supabase and upserts it after paper-ledger changes and AI analysis. A local
`.data/` JSON copy remains as a recovery fallback if Supabase is temporarily
unavailable. If the dashboard reports that Supabase is unavailable, do not
assume a recent change is durably saved until the connection is restored.

## Tests

GitHub Actions runs the automated unit and integration tests. Tiingo integration tests use mocked responses and therefore validate application handling, not live provider connectivity.

## Research and Backtesting Roadmap

- Historical market data
- VectorBT strategy research
- Backtesting and out-of-sample validation
- Durable paper-trading storage
- Further dashboard monitoring and reporting

## Disclaimer

This project is under development. It does not guarantee profitability and must not be used as evidence that any strategy is profitable.

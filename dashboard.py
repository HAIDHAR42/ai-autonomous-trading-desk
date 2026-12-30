"""
Read-only monitoring dashboard for the AI Autonomous Trading Desk.

The dashboard shares the same seven agent instances with the AI Brain.
Tiingo quotes are fetched only after an explicit refresh click.
"""

from decimal import Decimal
import os

import streamlit as st

from core.ai_brain import AIBrain
from execution_agent import ExecutionAgent
from state_store import PaperStateStore
from agents.reports_agent import ReportsAgent
from agents.prices_agent import PricesAgent
from agents.research_agent import ResearchAgent
from agents.signals_agent import SignalsAgent
from agents.sizing_agent import SizingAgent
from orders_agent import OrdersAgent
from trade_agent import TradeAgent
from market_data import MarketDataProvider
from tiingo_history import TiingoHistoryProvider
from autonomous_runner import AutonomousRunner


st.set_page_config(
    page_title="AI Autonomous Trading Desk",
    page_icon="📊",
    layout="wide",
)

if "paper_state_store" not in st.session_state:
    st.session_state.paper_state_store = PaperStateStore()

if "execution_agent" not in st.session_state:
    st.session_state.execution_agent = ExecutionAgent(
        demo_balance=Decimal("10000")
    )
    st.session_state.paper_state_restored = (
        st.session_state.paper_state_store.load(
            st.session_state.execution_agent
        )
    )

# Create each specialist once and pass those exact instances to the Brain.
agent_defaults = {
    "prices_agent": PricesAgent,
    "research_agent": ResearchAgent,
    "signals_agent": SignalsAgent,
    "sizing_agent": SizingAgent,
    "orders_agent": OrdersAgent,
    "trade_agent": TradeAgent,
    "reports_agent": ReportsAgent,
}
for key, factory in agent_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = factory()

if "market_data_provider" not in st.session_state:
    api_key = os.getenv("TIINGO_API_KEY")
    try:
        api_key = api_key or st.secrets.get("TIINGO_API_KEY")
    except Exception:
        pass
    st.session_state.market_data_provider = MarketDataProvider(api_key=api_key)

if "ai_brain" not in st.session_state:
    st.session_state.ai_brain = AIBrain(
        prices_agent=st.session_state.prices_agent,
        research_agent=st.session_state.research_agent,
        signals_agent=st.session_state.signals_agent,
        sizing_agent=st.session_state.sizing_agent,
        orders_agent=st.session_state.orders_agent,
        trade_agent=st.session_state.trade_agent,
        reports_agent=st.session_state.reports_agent,
        execution_agent=st.session_state.execution_agent,
    )

# Restore AI decision history and prepared DEMO requests after agent creation.
if "extended_paper_state_restored" not in st.session_state:
    st.session_state.extended_paper_state_restored = (
        st.session_state.paper_state_store.load(
            st.session_state.execution_agent,
            ai_brain=st.session_state.ai_brain,
            orders_agent=st.session_state.orders_agent,
        )
    )

if "tiingo_history_provider" not in st.session_state:
    st.session_state.tiingo_history_provider = TiingoHistoryProvider(
        api_key=st.session_state.market_data_provider.api_key
    )

if "autonomous_runner" not in st.session_state:
    st.session_state.autonomous_runner = AutonomousRunner(
        brain=st.session_state.ai_brain,
        history_provider=st.session_state.tiingo_history_provider,
        market_data_provider=st.session_state.market_data_provider,
    )

execution_agent = st.session_state.execution_agent
execution_agent.state_store = st.session_state.paper_state_store
ai_brain = st.session_state.ai_brain
reports_agent = st.session_state.reports_agent
prices_agent = st.session_state.prices_agent
market_data_provider = st.session_state.market_data_provider

st.title("AI Autonomous Trading Desk")
st.caption("Unified monitoring dashboard · DEMO / paper trading only")

if st.session_state.paper_state_restored:
    if st.session_state.paper_state_store.remote_enabled:
        st.success("Previous DEMO paper-trading state restored from Supabase.")
    else:
        st.success("Previous DEMO paper-trading state restored from local storage.")
else:
    st.info("No saved DEMO state found. A fresh paper account is active.")

if st.session_state.paper_state_store.remote_enabled:
    if st.session_state.paper_state_store.remote_error:
        st.warning(
            "Supabase persistence is configured but currently unavailable. "
            "The app is using its local recovery copy. Check the Supabase URL, "
            "service-role secret, table access, and network connection. "
            + st.session_state.paper_state_store.remote_error
        )
    else:
        st.success(
            "Durable DEMO storage · Supabase connected. "
            "Only DEMO balances, positions, orders, and AI history are stored."
        )
else:
    st.warning(
        "Supabase durable storage is not configured. DEMO state currently uses "
        "local storage and may be lost after a redeploy. Add SUPABASE_URL and "
        "SUPABASE_SERVICE_ROLE_KEY to this Streamlit app's Secrets. "
        "Do not put the service-role key in GitHub or share it in chat."
    )

status = ai_brain.get_status()
balance = execution_agent.get_balance("DEMO")
positions = execution_agent.get_positions("DEMO")
orders = execution_agent.get_orders("DEMO")
realized_pnl = execution_agent.realized_pnl["DEMO"]
report = reports_agent.generate_report(execution_agent, "DEMO")

col1, col2, col3, col4 = st.columns(4)
col1.metric("DEMO balance", f"${balance:,.2f}")
col2.metric("Estimated equity", f"${Decimal(report['equity']):,.2f}")
col3.metric("Open positions", len(positions))
col4.metric("Realized P&L", f"${realized_pnl:,.2f}")
st.caption("Equity excludes unrealized P&L until current market prices are available.")

st.subheader("Live market prices · Tiingo")
provider_status = market_data_provider.get_status()
if provider_status["configured"]:
    st.success("Tiingo API key detected. Press refresh to request current quotes.")
else:
    st.warning(
        "Tiingo API key is not available to this dashboard runtime. "
        "Add TIINGO_API_KEY to the app hosting secrets/environment; "
        "a GitHub Actions secret is not automatically shared with the app."
    )

st.subheader("Autonomous strategy · DEMO only")
st.caption(
    "Fetches Tiingo H1 and M15 candles, creates a technical signal, and sends "
    "it through AI Brain risk checks. It prepares paper-order requests only; "
    "it does not execute orders."
)
auto_col1, auto_col2 = st.columns(2)
with auto_col1:
    autonomous_symbol = st.selectbox(
        "Autonomous scan symbol",
        ["BTCUSD", "ETHUSD", "EURUSD", "GBPUSD", "USDJPY", "XAUUSD"],
        key="autonomous_scan_symbol",
    )
with auto_col2:
    autonomous_market = st.selectbox(
        "Autonomous scan market",
        ["CRYPTO", "FOREX"],
        key="autonomous_scan_market",
    )
if st.button(
    "Run autonomous DEMO analysis",
    disabled=not provider_status["configured"],
    use_container_width=True,
):
    try:
        result = st.session_state.autonomous_runner.run_symbol(
            autonomous_symbol, autonomous_market
        )
        st.session_state.last_autonomous_result = result
        st.session_state.paper_state_store.save(
            execution_agent,
            ai_brain=ai_brain,
            orders_agent=st.session_state.orders_agent,
        )
        st.success("Autonomous technical analysis completed.")
    except Exception as exc:
        st.session_state.last_autonomous_error = str(exc)
        st.error(f"Autonomous analysis could not be completed: {exc}")

if "last_autonomous_result" in st.session_state:
    st.markdown("**Latest autonomous result**")
    st.json(st.session_state.last_autonomous_result)

    # Render strategy diagnostics separately for easy review.
    strategy_result = st.session_state.last_autonomous_result.get("strategy", {})
    strategy_diagnostics = strategy_result.get("diagnostics", {})
    if strategy_diagnostics:
        st.markdown("**Market Structure diagnostics**")
        structure_fields = [
            ("Swing high pattern", "swing_high_pattern"),
            ("Swing low pattern", "swing_low_pattern"),
            ("Structure bias", "structure_bias"),
            ("Last confirmed swing high", "last_confirmed_swing_high"),
            ("Last confirmed swing low", "last_confirmed_swing_low"),
            ("Bullish BOS", "bullish_bos"),
            ("Bearish BOS", "bearish_bos"),
            ("Bullish liquidity sweep", "bullish_liquidity_sweep"),
            ("Bearish liquidity sweep", "bearish_liquidity_sweep"),
            ("Confirmed swing highs", "confirmed_swing_highs"),
            ("Confirmed swing lows", "confirmed_swing_lows"),
        ]
        st.dataframe(
            [
                {
                    "Market Structure metric": label,
                    "Result": strategy_diagnostics.get(key, "Not returned by strategy"),
                }
                for label, key in structure_fields
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.warning(
            "Strategy diagnostics were not returned. Check that the deployed "
            "app is running the latest autonomous strategy code."
        )

    if st.session_state.last_autonomous_result["brain_decision"].get("order_request"):
        st.info(
            "Risk-approved DEMO paper-order request prepared for review. "
            "No order was executed."
        )
if "last_autonomous_error" in st.session_state:
    st.warning(st.session_state.last_autonomous_error)

if st.button("Refresh live prices from Tiingo", disabled=not provider_status["configured"]):
    requested_symbols = [
        ("BTCUSD", "CRYPTO"),
        ("ETHUSD", "CRYPTO"),
        ("EURUSD", "FOREX"),
        ("GBPUSD", "FOREX"),
        ("USDJPY", "FOREX"),
        ("XAUUSD", "FOREX"),
    ]
    successful = []
    failures = []
    for symbol, market in requested_symbols:
        try:
            quote = (
                market_data_provider.get_crypto_price(symbol)
                if market == "CRYPTO"
                else market_data_provider.get_forex_price(symbol)
            )
            price = prices_agent.process_price(
                symbol=quote["symbol"],
                market=quote["market"],
                bid=quote.get("bid"),
                ask=quote.get("ask"),
                source=quote["source"],
                timestamp=quote["timestamp"],
                last_price=quote.get("last_price"),
                price_type=quote.get("price_type", "BID_ASK"),
            )
            successful.append(price)
        except Exception as exc:
            failures.append(f"{symbol}: {exc}")
    st.session_state.last_price_refresh = successful
    st.session_state.last_price_errors = failures

if "last_price_refresh" in st.session_state:
    if st.session_state.last_price_refresh:
        st.dataframe(
            [
                {
                    "Symbol": p.symbol,
                    "Market": p.market,
                    "Price type": p.price_type,
                    "Bid": str(p.bid) if p.bid is not None else "—",
                    "Ask": str(p.ask) if p.ask is not None else "—",
                    "Last price": str(p.last_price) if p.last_price is not None else "—",
                    "Spread": str(p.spread) if p.spread is not None else "—",
                    "Quote time (UTC)": p.timestamp.isoformat(),
                    "Source": p.source,
                }
                for p in st.session_state.last_price_refresh
            ],
            use_container_width=True,
            hide_index=True,
        )
    if st.session_state.last_price_errors:
        st.warning("Some symbols could not be fetched: " + "; ".join(
            st.session_state.last_price_errors
        ))
    if not st.session_state.last_price_refresh and st.session_state.last_price_errors:
        st.error("Tiingo did not return a valid quote for the requested symbols.")

st.subheader("Run a DEMO market analysis")
st.caption(
    "This version requires an operator-provided research view and signal. "
    "It validates them through the seven-agent workflow; it does not invent "
    "signals or claim autonomous technical/news analysis."
)

with st.form("demo_market_analysis_form"):
    analysis_col1, analysis_col2 = st.columns(2)
    with analysis_col1:
        analysis_symbol = st.text_input(
            "Symbol", value="BTCUSD", max_chars=20
        ).strip().upper()
        analysis_market = st.selectbox(
            "Market", ["CRYPTO", "FOREX"]
        )
        research_trend = st.selectbox(
            "Research trend",
            ["UNKNOWN", "BULLISH", "BEARISH", "SIDEWAYS"],
        )
        research_sentiment = st.selectbox(
            "Research sentiment",
            ["UNKNOWN", "POSITIVE", "NEGATIVE", "NEUTRAL"],
        )
    with analysis_col2:
        proposed_action = st.selectbox(
            "Proposed signal", ["HOLD", "BUY", "SELL"]
        )
        signal_confidence = st.slider(
            "Signal confidence (%)", min_value=0, max_value=100, value=70
        )
        stop_loss_text = st.text_input(
            "Stop-loss price (required for BUY/SELL)", value=""
        )
        take_profit_text = st.text_input(
            "Take-profit price (optional)", value=""
        )
    signal_reason = st.text_input(
        "Reason for the proposed signal",
        value="Operator-reviewed DEMO setup",
    )
    run_analysis = st.form_submit_button(
        "Fetch quote and run seven-agent DEMO analysis",
        disabled=not provider_status["configured"],
        use_container_width=True,
    )

if run_analysis:
    try:
        if not analysis_symbol:
            raise ValueError("Enter a market symbol.")
        quote = (
            market_data_provider.get_crypto_price(analysis_symbol)
            if analysis_market == "CRYPTO"
            else market_data_provider.get_forex_price(analysis_symbol)
        )

        # Some provider responses may omit top-of-book fields on an individual
        # request even though the explicit refresh already validated a quote.
        # Reuse only a matching symbol/market quote from this app session.
        bid = quote.get("bid")
        ask = quote.get("ask")
        last_price = quote.get("last_price")
        price_type = quote.get("price_type", "BID_ASK")
        if analysis_market == "FOREX" and (bid is None or ask is None):
            cached_quotes = st.session_state.get("last_price_refresh", [])
            cached_match = next(
                (
                    item for item in reversed(cached_quotes)
                    if item.symbol == analysis_symbol
                    and item.market == analysis_market
                    and item.price_type == "BID_ASK"
                    and item.bid is not None
                    and item.ask is not None
                ),
                None,
            )
            if cached_match is not None:
                bid = cached_match.bid
                ask = cached_match.ask
                price_type = "BID_ASK"

        if price_type == "BID_ASK" and (bid is None or ask is None):
            raise ValueError(
                f"Tiingo did not provide both bid and ask for {analysis_symbol}. "
                "Press Refresh live prices from Tiingo and try again."
            )

        price = prices_agent.process_price(
            symbol=quote["symbol"],
            market=quote["market"],
            bid=bid,
            ask=ask,
            source=quote["source"],
            timestamp=quote["timestamp"],
            last_price=last_price,
            price_type=price_type,
        )
        entry_price = price.reference_price

        stop_loss = (
            Decimal(stop_loss_text.strip())
            if stop_loss_text.strip()
            else None
        )
        take_profit = (
            Decimal(take_profit_text.strip())
            if take_profit_text.strip()
            else None
        )

        st.session_state.research_agent.analyze(
            symbol=analysis_symbol,
            market=analysis_market,
            trend=research_trend,
            sentiment=research_sentiment,
            findings=[
                "Research trend and sentiment were supplied by the operator.",
                "A fresh Tiingo quote was validated before analysis.",
            ],
        )
        st.session_state.signals_agent.generate_signal(
            symbol=analysis_symbol,
            market=analysis_market,
            action=proposed_action,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            confidence=signal_confidence,
            reason=signal_reason,
        )
        decision = ai_brain.analyze_market(
            analysis_symbol, analysis_market, account_mode="DEMO"
        )
        st.session_state.last_analysis_result = decision
        st.session_state.paper_state_store.save(
            execution_agent,
            ai_brain=ai_brain,
            orders_agent=st.session_state.orders_agent,
        )
        st.success("Seven-agent DEMO analysis completed.")
        st.json(decision)
        if decision.get("order_request"):
            st.info(
                "A paper-order request was prepared for review only. "
                "No order was executed."
            )
        elif decision.get("decision") == "HOLD":
            st.warning(
                "No paper order was prepared. Review the HOLD reasons below."
            )
    except Exception as exc:
        st.error(f"Analysis could not be completed: {exc}")

st.subheader("System status")
left, right = st.columns(2)
with left:
    st.markdown("**AI Brain**")
    st.write("Status: Ready for analysis")
    st.write(f"Decisions recorded: {status['total_decisions']}")
    st.write(f"Paper-order requests prepared: {status['total_order_requests']}")
    st.write(f"Order execution enabled: {status['execution_enabled']}")

with right:
    st.markdown("**Safety controls**")
    st.write("Account mode: DEMO")
    st.write("Real trading: Disabled")
    st.write("Real execution: Not available")

st.subheader("Seven-agent status")
st.dataframe(
    ai_brain.get_agent_statuses(),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Prepared paper-order requests")
requests = st.session_state.orders_agent.get_requests()
if requests:
    st.dataframe(
        [
            {
                "Order ID": request.order_id,
                "Symbol": request.symbol,
                "Market": request.market,
                "Side": request.side,
                "Quantity": str(request.quantity),
                "Reference price": str(request.reference_price),
                "Stop-loss": str(request.stop_loss) if request.stop_loss is not None else "—",
                "Take-profit": str(request.take_profit) if request.take_profit is not None else "—",
                "Status": request.status,
            }
            for request in reversed(requests)
        ],
        use_container_width=True,
        hide_index=True,
    )

    pending_requests = [
        request for request in reversed(requests)
        if request.status == "READY_FOR_DEMO_REVIEW"
    ]
    st.markdown("**Pending DEMO request review**")
    if pending_requests:
        for request in pending_requests:
            with st.expander(
                f"{request.symbol} · {request.side} · {request.order_id[:8]}",
                expanded=True,
            ):
                st.write(f"Quantity: {request.quantity}")
                st.write(f"Reference price: {request.reference_price}")
                st.write(
                    f"Stop-loss: {request.stop_loss if request.stop_loss is not None else '—'}"
                )
                st.write(
                    f"Take-profit: {request.take_profit if request.take_profit is not None else '—'}"
                )
                st.caption(
                    "This is a prepared paper request only. It has not been "
                    "executed; real trading is disabled."
                )
                if st.button(
                    "Cancel this DEMO request",
                    key=f"cancel_demo_request_{request.order_id}",
                    type="secondary",
                ):
                    if st.session_state.orders_agent.cancel_request(request.order_id):
                        st.session_state.paper_state_store.save(
                            execution_agent,
                            ai_brain=ai_brain,
                            orders_agent=st.session_state.orders_agent,
                        )
                        st.success("DEMO request cancelled.")
                        st.rerun()
                    else:
                        st.warning("This request is no longer pending.")
    else:
        st.info("There are no pending DEMO requests.")
else:
    st.info("No paper-order requests have been prepared.")

st.subheader("Trade Agent status")
trade_status = st.session_state.trade_agent.get_status()
st.write(
    f"DEMO open trades: {trade_status['demo_open_trades']} · "
    f"DEMO closed trades: {trade_status['demo_closed_trades']} · "
    "REAL trading: Disabled"
)
st.caption(
    "Trade Agent's standalone simulator is monitored separately from the "
    "Execution Agent's canonical DEMO ledger; no duplicate positions are created."
)

st.subheader("Open DEMO positions")
if positions:
    st.dataframe(
        [
            {
                "Symbol": position.symbol,
                "Market": position.market,
                "Side": position.side,
                "Quantity": str(position.quantity),
                "Average entry": str(position.average_entry),
                "Reserved collateral": str(position.reserved_collateral),
            }
            for position in positions
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No open DEMO positions in this app session.")

st.subheader("Performance summary")
perf1, perf2, perf3, perf4 = st.columns(4)
perf1.metric("Closed orders", report["closed_orders"])
perf2.metric("Winning orders", report["winning_orders"])
perf3.metric("Losing orders", report["losing_orders"])
perf4.metric("Win rate", (
    f"{report['winning_orders'] / report['closed_orders'] * 100:.1f}%"
    if report["closed_orders"] else "—"
))

st.subheader("Paper order history")
if orders:
    st.dataframe(
        [
            {
                "Time (UTC)": order.timestamp.isoformat(),
                "Symbol": order.symbol,
                "Market": order.market,
                "Side": order.side,
                "Action": order.action,
                "Quantity": str(order.quantity),
                "Price": str(order.price),
                "Status": order.status,
                "Realized P&L": str(order.realized_pnl),
            }
            for order in reversed(orders)
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No paper orders have been recorded in this app session.")

st.subheader("Latest AI decision")
latest_decision = ai_brain.get_latest_decision()
if latest_decision:
    st.json(latest_decision)
else:
    st.info("No AI market analysis has been submitted in this session.")

st.caption(
    "Live quotes are fetched only when you press refresh. They are displayed "
    "as provider quotes and are not used to place real orders."
)

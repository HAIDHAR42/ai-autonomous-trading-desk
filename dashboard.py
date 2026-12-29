"""
Initial read-only dashboard for the AI Autonomous Trading Desk.

This interface displays the DEMO engine, AI Brain, and reporting metrics.
It does not fetch prices, generate signals, or place orders.
"""

from decimal import Decimal

import streamlit as st

from core.ai_brain import AIBrain
from execution_agent import ExecutionAgent
from state_store import PaperStateStore
from agents.reports_agent import ReportsAgent


st.set_page_config(
    page_title="AI Autonomous Trading Desk",
    page_icon="📊",
    layout="wide",
)

# Restore the DEMO ledger from local disk when the app session starts.
if "paper_state_store" not in st.session_state:
    st.session_state.paper_state_store = PaperStateStore()

# Keep one in-process instance while the Streamlit session is active.
if "execution_agent" not in st.session_state:
    st.session_state.execution_agent = ExecutionAgent(
        demo_balance=Decimal("10000")
    )
    st.session_state.paper_state_restored = (
        st.session_state.paper_state_store.load(
            st.session_state.execution_agent
        )
    )

if "reports_agent" not in st.session_state:
    st.session_state.reports_agent = ReportsAgent()

if "ai_brain" not in st.session_state:
    st.session_state.ai_brain = AIBrain(
        execution_agent=st.session_state.execution_agent
    )

execution_agent = st.session_state.execution_agent
execution_agent.state_store = st.session_state.paper_state_store
ai_brain = st.session_state.ai_brain
reports_agent = st.session_state.reports_agent

st.title("AI Autonomous Trading Desk")
st.caption("Unified monitoring dashboard · DEMO / paper trading only")

if st.session_state.paper_state_restored:
    st.success("Previous DEMO paper-trading state restored from local storage.")
else:
    st.info("No saved DEMO state found. A fresh paper account is active.")

st.warning(
    "DEMO state is saved locally on this machine. If the hosting platform "
    "uses temporary storage, data may still be lost when the app is redeployed. "
    "No real orders are sent."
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

st.subheader("System status")
left, right = st.columns(2)

with left:
    st.markdown("**AI Brain**")
    st.write("Status: Ready for analysis")
    st.write(f"Decisions recorded: {status['total_decisions']}")
    st.write(f"Order execution enabled: {status['execution_enabled']}")

with right:
    st.markdown("**Safety controls**")
    st.write("Account mode: DEMO")
    st.write("Real trading: Disabled")
    st.write("Real execution: Not available")

st.subheader("Agent status")
agent_names = [
    status["prices_agent"],
    status["research_agent"],
    status["signals_agent"],
    status["sizing_agent"],
    status["reports_agent"],
]
st.dataframe(
    [{"Agent": name, "Role status": "Loaded"} for name in agent_names],
    use_container_width=True,
    hide_index=True,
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
    "Dashboard is monitoring-only. Market-data integration and "
    "controlled analysis workflows are separate development steps."
)

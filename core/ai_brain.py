"""
Central AI Brain
Coordinates the seven specialized agents of the AI Autonomous Trading Desk.

The Brain performs analysis and risk checks, then prepares a DEMO paper-order
request. It never submits orders to the execution ledger or a live broker.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from agents.prices_agent import PricesAgent
from agents.research_agent import ResearchAgent
from agents.signals_agent import SignalsAgent
from agents.sizing_agent import SizingAgent
from orders_agent import OrdersAgent
from agents.reports_agent import ReportsAgent
from trade_agent import TradeAgent


class AIBrain:
    def __init__(
        self,
        prices_agent: Optional[PricesAgent] = None,
        research_agent: Optional[ResearchAgent] = None,
        signals_agent: Optional[SignalsAgent] = None,
        sizing_agent: Optional[SizingAgent] = None,
        reports_agent: Optional[ReportsAgent] = None,
        orders_agent: Optional[OrdersAgent] = None,
        trade_agent: Optional[TradeAgent] = None,
        execution_agent=None,
    ):
        self.name = "Central AI Brain"
        self.prices_agent = prices_agent or PricesAgent()
        self.research_agent = research_agent or ResearchAgent()
        self.signals_agent = signals_agent or SignalsAgent()
        self.sizing_agent = sizing_agent or SizingAgent()
        self.orders_agent = orders_agent or OrdersAgent()
        self.trade_agent = trade_agent or TradeAgent()
        self.reports_agent = reports_agent or ReportsAgent()
        self.execution_agent = execution_agent

        self.decisions = []
        self.execution_enabled = False
        self.real_trading_enabled = False

    def analyze_market(
        self,
        symbol: str,
        market: str,
        account_mode: str = "DEMO",
    ) -> dict:
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        mode = account_mode.strip().upper()

        if not symbol:
            raise ValueError("Symbol is required.")
        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Unsupported market.")
        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL.")

        result = {
            "brain": self.name,
            "symbol": symbol,
            "market": market,
            "account_mode": mode,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "decision": "HOLD",
            "approved": False,
            "execution_enabled": False,
            "real_trading_enabled": False,
            "order_request": None,
            "reasons": [],
        }

        if mode == "REAL":
            result["reasons"].append(
                "REAL trading is unavailable in this version."
            )
            self.decisions.append(result)
            return result

        price = self.prices_agent.get_price(symbol, market)
        research = self.research_agent.get_report(symbol, market)
        signal = self.signals_agent.get_signal(symbol, market)

        if price is None:
            result["reasons"].append("Market price is not available.")
        if research is None:
            result["reasons"].append("Research report is not available.")
        if signal is None:
            result["reasons"].append("Trading signal is not available.")

        if result["reasons"]:
            self.decisions.append(result)
            return result

        if price.market != market or signal.market != market:
            result["reasons"].append("Market information does not match.")
            self.decisions.append(result)
            return result
        if research.market.upper() != market:
            result["reasons"].append("Research market does not match.")
            self.decisions.append(result)
            return result
        if signal.action == "HOLD":
            result["reasons"].append("Signals Agent recommends HOLD.")
            self.decisions.append(result)
            return result
        if signal.action not in ("BUY", "SELL"):
            result["reasons"].append("Unsupported signal action.")
            self.decisions.append(result)
            return result
        if signal.confidence <= 0:
            result["reasons"].append("Signal confidence is not sufficient.")
            self.decisions.append(result)
            return result

        balance = Decimal("10000")
        if self.execution_agent is not None:
            balance = self.execution_agent.get_balance("DEMO")
            self.sizing_agent.open_positions = len(
                self.execution_agent.get_positions("DEMO")
            )

        risk = self.sizing_agent.evaluate_trade(
            symbol=symbol,
            market=market,
            action=signal.action,
            account_mode="DEMO",
            account_balance=balance,
            entry_price=signal.entry_price,
            stop_loss=signal.stop_loss,
        )

        result.update({
            "decision": signal.action,
            "confidence": signal.confidence,
            "entry_price": str(signal.entry_price),
            "stop_loss": (
                str(signal.stop_loss) if signal.stop_loss is not None else None
            ),
            "take_profit": (
                str(signal.take_profit)
                if signal.take_profit is not None else None
            ),
            "market_bid": str(price.bid) if price.bid is not None else None,
            "market_ask": str(price.ask) if price.ask is not None else None,
            "market_last_price": (
                str(price.last_price) if price.last_price is not None else None
            ),
            "market_price_type": price.price_type,
            "research_trend": research.trend,
            "research_sentiment": research.sentiment,
            "risk_approved": risk.approved,
            "position_size": str(risk.position_size),
            "risk_amount": str(risk.risk_amount),
            "approved": risk.approved,
            "reasons": [signal.reason, risk.reason],
        })

        # Orders Agent validates and prepares a paper request only.
        # It does not call ExecutionAgent and cannot place live orders.
        if risk.approved:
            try:
                request = self.orders_agent.prepare_order(result)
                result["order_request"] = {
                    "order_id": request.order_id,
                    "symbol": request.symbol,
                    "market": request.market,
                    "side": request.side,
                    "quantity": str(request.quantity),
                    "reference_price": str(request.reference_price),
                    "status": request.status,
                }
            except (TypeError, ValueError, PermissionError) as exc:
                result["approved"] = False
                result["reasons"].append(
                    f"Orders Agent rejected the paper-order request: {exc}"
                )

        # Analytical approval and request preparation never execute an order.
        result["execution_enabled"] = False
        self.decisions.append(result)
        return result

    def get_decisions(self) -> list:
        return list(self.decisions)

    def get_latest_decision(self):
        return self.decisions[-1] if self.decisions else None

    def get_agent_statuses(self) -> list[dict]:
        """Return the seven specialist agents in stable dashboard order."""
        return [
            {"agent": self.prices_agent.name, "status": "Loaded"},
            {"agent": self.research_agent.name, "status": "Loaded"},
            {"agent": self.signals_agent.name, "status": "Loaded"},
            {"agent": self.sizing_agent.name, "status": "Loaded"},
            {
                "agent": self.orders_agent.name,
                "status": "Loaded · prepares paper requests only",
            },
            {
                "agent": self.trade_agent.name,
                "status": "Loaded · DEMO trade manager; no live trading",
            },
            {"agent": self.reports_agent.name, "status": "Loaded"},
        ]

    def get_status(self) -> dict:
        return {
            "brain": self.name,
            "version": "0.2.0",
            "prices_agent": self.prices_agent.name,
            "research_agent": self.research_agent.name,
            "signals_agent": self.signals_agent.name,
            "sizing_agent": self.sizing_agent.name,
            "orders_agent": self.orders_agent.name,
            "trade_agent": self.trade_agent.name,
            "reports_agent": self.reports_agent.name,
            "execution_enabled": self.execution_enabled,
            "real_trading_enabled": self.real_trading_enabled,
            "total_decisions": len(self.decisions),
            "total_order_requests": len(self.orders_agent.get_requests()),
        }

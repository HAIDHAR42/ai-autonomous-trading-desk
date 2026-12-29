
"""
Orders Agent
Validates and prepares approved trade decisions as paper-order requests.

This agent does not execute orders and never sends live broker orders.
The Execution Agent is a separate component.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional
from uuid import uuid4


def to_decimal(value) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Order values must be valid numbers.")

    if not result.is_finite():
        raise ValueError("Order values must be finite.")

    return result


@dataclass
class OrderRequest:
    order_id: str
    symbol: str
    market: str
    side: str
    quantity: Decimal
    order_type: str
    reference_price: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    account_mode: str
    status: str
    created_at: datetime
    source: str = "CENTRAL_AI_BRAIN"
    message: str = ""


class OrdersAgent:

    def __init__(self):
        self.name = "Orders Agent"
        self.requests: list[OrderRequest] = []
        self._decision_keys: set[str] = set()

    def prepare_order(self, decision: dict) -> OrderRequest:

        if not isinstance(decision, dict):
            raise TypeError("Decision must be a dictionary.")

        required = (
            "symbol",
            "market",
            "decision",
            "approved",
            "risk_approved",
            "account_mode",
            "entry_price",
            "position_size",
        )

        missing = [
            key for key in required
            if key not in decision
        ]

        if missing:
            raise ValueError(
                "Decision is missing required fields: "
                + ", ".join(missing)
            )

        if not isinstance(decision["symbol"], str):
            raise ValueError("Symbol must be a string.")

        if not isinstance(decision["market"], str):
            raise ValueError("Market must be a string.")

        if not isinstance(decision["decision"], str):
            raise ValueError("Decision must be a string.")

        if not isinstance(decision["account_mode"], str):
            raise ValueError("Account mode must be a string.")

        symbol = decision["symbol"].strip().upper()
        market = decision["market"].strip().upper()
        action = decision["decision"].strip().upper()
        mode = decision["account_mode"].strip().upper()

        if not symbol:
            raise ValueError("Symbol is required.")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX.")

        if action not in ("BUY", "SELL"):
            raise ValueError(
                "Only BUY or SELL decisions can become orders."
            )

        if mode != "DEMO":
            raise PermissionError(
                "Orders Agent currently accepts DEMO only."
            )

        if decision["approved"] is not True:
            raise PermissionError(
                "Central AI Brain has not approved this trade."
            )

        if decision["risk_approved"] is not True:
            raise PermissionError(
                "Sizing Agent risk approval is required."
            )

        if decision.get("execution_enabled") is True:
            raise PermissionError(
                "This version only prepares orders; "
                "it does not execute them."
            )

        quantity = to_decimal(decision["position_size"])
        price = to_decimal(decision["entry_price"])

        stop_loss = (
            to_decimal(decision["stop_loss"])
            if decision.get("stop_loss") is not None
            else None
        )

        take_profit = (
            to_decimal(decision["take_profit"])
            if decision.get("take_profit") is not None
            else None
        )

        if quantity <= 0:
            raise ValueError("Quantity must be positive.")

        if price <= 0:
            raise ValueError("Reference price must be positive.")

        if stop_loss is None:
            raise ValueError(
                "A stop-loss is required before preparing an order."
            )

        if action == "BUY":

            if stop_loss >= price:
                raise ValueError(
                    "BUY stop-loss must be below reference price."
                )

            if take_profit is not None and take_profit <= price:
                raise ValueError(
                    "BUY take-profit must be above reference price."
                )

            side = "LONG"

        else:

            if stop_loss <= price:
                raise ValueError(
                    "SELL stop-loss must be above reference price."
                )

            if take_profit is not None and take_profit >= price:
                raise ValueError(
                    "SELL take-profit must be below reference price."
                )

            side = "SHORT"

        decision_key = str(
            decision.get("decision_id")
            or "|".join((
                symbol,
                market,
                action,
                str(decision.get("timestamp", "")),
                str(price),
                str(quantity),
            ))
        )

        if decision_key in self._decision_keys:
            raise ValueError(
                "This decision has already been converted to an order."
            )

        request = OrderRequest(
            order_id=str(uuid4()),
            symbol=symbol,
            market=market,
            side=side,
            quantity=quantity,
            order_type="MARKET_PAPER",
            reference_price=price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            account_mode="DEMO",
            status="READY_FOR_DEMO_REVIEW",
            created_at=datetime.now(timezone.utc),
            message=(
                "Validated paper-order request; not executed."
            ),
        )

        self.requests.append(request)
        self._decision_keys.add(decision_key)

        return request

    def cancel_request(self, order_id: str) -> bool:

        for request in self.requests:

            if request.order_id == order_id:

                if request.status != "READY_FOR_DEMO_REVIEW":
                    return False

                request.status = "CANCELLED"
                request.message = (
                    "Paper-order request cancelled."
                )

                return True

        return False

    def get_requests(
        self,
        status: Optional[str] = None
    ) -> list[OrderRequest]:

        if status is None:
            return list(self.requests)

        if not isinstance(status, str):
            raise ValueError("Status must be a string.")

        wanted = status.strip().upper()

        return [
            request
            for request in self.requests
            if request.status.upper() == wanted
        ]

    def get_latest_request(self) -> Optional[OrderRequest]:

        if not self.requests:
            return None

        return self.requests[-1]

    def get_status(self) -> dict:

        return {
            "agent": self.name,
            "total_requests": len(self.requests),
            "ready_for_demo_review": sum(
                item.status == "READY_FOR_DEMO_REVIEW"
                for item in self.requests
            ),
            "cancelled": sum(
                item.status == "CANCELLED"
                for item in self.requests
            ),
            "execution_enabled": False,
            "real_orders_enabled": False,
        }
        

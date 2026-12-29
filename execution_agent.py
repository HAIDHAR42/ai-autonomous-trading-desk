
"""
Execution Agent
Multi-market execution engine for Crypto and Forex.

Supports:
- DEMO paper trading
- REAL execution through an approved broker adapter
- Separate account balances and order histories
- Explicit Real trading authorization

REAL trading is disabled by default.
No live broker connection is included yet.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Protocol
from uuid import uuid4


def to_decimal(value) -> Decimal:
    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Value must be finite")

    return result


@dataclass
class Position:
    symbol: str
    market: str
    quantity: Decimal
    average_entry: Decimal


@dataclass
class Order:
    order_id: str
    symbol: str
    market: str
    action: str
    quantity: Decimal
    price: Decimal
    account_mode: str
    status: str
    timestamp: datetime
    message: str = ""


class BrokerAdapter(Protocol):
    """Interface for an approved live broker or exchange."""

    def place_order(
        self,
        symbol: str,
        market: str,
        action: str,
        quantity: Decimal,
    ) -> dict:
        ...


class ExecutionAgent:

    def __init__(
        self,
        demo_balance: Decimal = Decimal("10000"),
        real_balance: Decimal = Decimal("0"),
        broker_adapter: Optional[BrokerAdapter] = None,
    ):

        self.name = "Execution Agent"

        self.balances = {
            "DEMO": to_decimal(demo_balance),
            "REAL": to_decimal(real_balance),
        }

        if self.balances["DEMO"] < 0:
            raise ValueError("Demo balance cannot be negative")

        if self.balances["REAL"] < 0:
            raise ValueError("Real balance cannot be negative")

        self.positions = {
            "DEMO": {},
            "REAL": {},
        }

        self.orders = {
            "DEMO": [],
            "REAL": [],
        }

        self.broker_adapter = broker_adapter

        # Real trading is OFF until explicitly authorized.
        self.real_trading_enabled = False

    def enable_real_trading(self, confirmed: bool) -> None:
        if confirmed is not True:
            raise PermissionError(
                "Explicit confirmation is required."
            )

        if self.broker_adapter is None:
            raise RuntimeError(
                "A verified broker adapter must be configured first."
            )

        self.real_trading_enabled = True

    def disable_real_trading(self) -> None:
        self.real_trading_enabled = False

    def execute_order(
        self,
        symbol: str,
        market: str,
        action: str,
        quantity: Decimal,
        price: Decimal,
        account_mode: str = "DEMO",
    ) -> Order:

        mode = account_mode.strip().upper()
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        action = action.strip().upper()

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL")

        if not symbol:
            raise ValueError("Symbol is required")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX")

        if action not in ("BUY", "SELL"):
            raise ValueError("Action must be BUY or SELL")

        qty = to_decimal(quantity)
        execution_price = to_decimal(price)

        if qty <= 0 or execution_price <= 0:
            raise ValueError("Quantity and price must be positive")

        # REAL execution requires explicit authorization.
        if mode == "REAL":
            if not self.real_trading_enabled:
                raise PermissionError(
                    "REAL trading is disabled. Enable it explicitly."
                )

            if self.broker_adapter is None:
                raise RuntimeError("No broker adapter configured.")

            result = self.broker_adapter.place_order(
                symbol=symbol,
                market=market,
                action=action,
                quantity=qty,
            )

            if not isinstance(result, dict):
                raise RuntimeError("Invalid broker response.")

            if result.get("success") is not True:
                raise RuntimeError(
                    str(result.get("message", "Broker rejected order"))
                )

            order = Order(
                order_id=str(result.get("order_id", uuid4())),
                symbol=symbol,
                market=market,
                action=action,
                quantity=qty,
                price=execution_price,
                account_mode="REAL",
                status="SUBMITTED",
                timestamp=datetime.now(timezone.utc),
                message="Submitted to configured broker.",
            )

            self.orders["REAL"].append(order)
            return order

        # DEMO paper execution only.
        return self._execute_demo(
            symbol,
            market,
            action,
            qty,
            execution_price,
        )

    def _execute_demo(
        self,
        symbol: str,
        market: str,
        action: str,
        quantity: Decimal,
        price: Decimal,
    ) -> Order:

        balance = self.balances["DEMO"]
        positions = self.positions["DEMO"]
        position = positions.get(symbol)

        if action == "BUY":
            cost = quantity * price

            if cost > balance:
                raise ValueError("Insufficient DEMO balance.")

            if position is None:
                positions[symbol] = Position(
                    symbol=symbol,
                    market=market,
                    quantity=quantity,
                    average_entry=price,
                )
            else:
                total_quantity = position.quantity + quantity
                total_cost = (
                    position.quantity * position.average_entry
                    + cost
                )

                position.quantity = total_quantity
                position.average_entry = total_cost / total_quantity

            self.balances["DEMO"] -= cost

        elif action == "SELL":
            if position is None or position.quantity < quantity:
                raise ValueError("Insufficient DEMO position to sell.")

            self.balances["DEMO"] += quantity * price
            position.quantity -= quantity

            if position.quantity == 0:
                del positions[symbol]

        order = Order(
            order_id=str(uuid4()),
            symbol=symbol,
            market=market,
            action=action,
            quantity=quantity,
            price=price,
            account_mode="DEMO",
            status="PAPER_FILLED",
            timestamp=datetime.now(timezone.utc),
            message="Demo paper order completed.",
        )

        self.orders["DEMO"].append(order)
        return order

    def get_balance(self, account_mode: str = "DEMO") -> Decimal:
        mode = account_mode.strip().upper()

        if mode not in self.balances:
            raise ValueError("Unknown account mode")

        return self.balances[mode]

    def get_positions(self, account_mode: str = "DEMO") -> list[Position]:
        mode = account_mode.strip().upper()

        if mode not in self.positions:
            raise ValueError("Unknown account mode")

        return list(self.positions[mode].values())

    def get_orders(self, account_mode: str = "DEMO") -> list[Order]:
        mode = account_mode.strip().upper()

        if mode not in self.orders:
            raise ValueError("Unknown account mode")

        return list(self.orders[mode])

    def get_status(self) -> dict:
        return {
            "agent": self.name,
            "demo_enabled": True,
            "real_enabled": self.real_trading_enabled,
            "real_adapter_configured": (
                self.broker_adapter is not None
            ),
            "demo_balance": str(self.balances["DEMO"]),
            "real_balance": str(self.balances["REAL"]),
            "demo_positions": len(self.positions["DEMO"]),
            "real_positions": len(self.positions["REAL"]),
            "demo_orders": len(self.orders["DEMO"]),
            "real_orders": len(self.orders["REAL"]),
        }
        

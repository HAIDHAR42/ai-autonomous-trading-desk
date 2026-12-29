
"""
Execution Agent
Crypto and Forex execution with isolated Demo and Real accounts.

Demo: Local paper execution.
Real: Broker adapter interface, disabled by default.
No live broker adapter is included in this version.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Protocol
from uuid import uuid4


def decimal_value(value) -> Decimal:
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Value must be finite")
    return result


@dataclass
class Position:
    symbol: str
    market: str
    side: str
    quantity: Decimal
    average_entry: Decimal


@dataclass
class Order:
    order_id: str
    symbol: str
    market: str
    side: str
    action: str
    quantity: Decimal
    price: Decimal
    account_mode: str
    status: str
    timestamp: datetime
    message: str = ""


class BrokerAdapter(Protocol):
    def place_order(
        self,
        symbol: str,
        market: str,
        side: str,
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
            "DEMO": decimal_value(demo_balance),
            "REAL": decimal_value(real_balance),
        }

        if any(balance < 0 for balance in self.balances.values()):
            raise ValueError("Account balances cannot be negative")

        self.positions = {
            "DEMO": {},
            "REAL": {},
        }

        self.orders = {
            "DEMO": [],
            "REAL": [],
        }

        self.broker_adapter = broker_adapter
        self.real_trading_enabled = False

    def enable_real_trading(self, confirmed: bool) -> None:
        if confirmed is not True:
            raise PermissionError("Explicit confirmation required")

        if self.broker_adapter is None:
            raise RuntimeError("No verified broker adapter configured")

        self.real_trading_enabled = True

    def disable_real_trading(self) -> None:
        self.real_trading_enabled = False

    def execute_order(
        self,
        symbol: str,
        market: str,
        side: str,
        action: str,
        quantity: Decimal,
        price: Decimal,
        account_mode: str = "DEMO",
    ) -> Order:

        mode = account_mode.strip().upper()
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        side = side.strip().upper()
        action = action.strip().upper()

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Unsupported market")

        if side not in ("LONG", "SHORT"):
            raise ValueError("Side must be LONG or SHORT")

        if action not in ("OPEN", "CLOSE"):
            raise ValueError("Action must be OPEN or CLOSE")

        if not symbol:
            raise ValueError("Symbol is required")

        qty = decimal_value(quantity)
        execution_price = decimal_value(price)

        if qty <= 0 or execution_price <= 0:
            raise ValueError("Quantity and price must be positive")

        if mode == "REAL":
            if not self.real_trading_enabled:
                raise PermissionError("REAL trading is disabled")

            if self.broker_adapter is None:
                raise RuntimeError("Broker adapter unavailable")

            raise NotImplementedError(
                "Live broker execution is not implemented or verified yet"
            )

        return self._execute_demo(
            symbol, market, side, action, qty, execution_price
        )

    def _execute_demo(
        self,
        symbol: str,
        market: str,
        side: str,
        action: str,
        quantity: Decimal,
        price: Decimal,
    ) -> Order:

        key = (market, symbol, side)
        positions = self.positions["DEMO"]
        position = positions.get(key)

        if action == "OPEN":
            cost = quantity * price

            if cost > self.balances["DEMO"]:
                raise ValueError("Insufficient DEMO balance")

            if position is None:
                positions[key] = Position(
                    symbol=symbol,
                    market=market,
                    side=side,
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

        else:
            if position is None or position.quantity < quantity:
                raise ValueError("Insufficient DEMO position to close")

            proceeds = quantity * price
            original_cost = quantity * position.average_entry

            if side == "LONG":
                self.balances["DEMO"] += proceeds
            else:
                self.balances["DEMO"] += original_cost + (
                    original_cost - proceeds
                )

            position.quantity -= quantity

            if position.quantity == 0:
                del positions[key]

        order = Order(
            order_id=str(uuid4()),
            symbol=symbol,
            market=market,
            side=side,
            action=action,
            quantity=quantity,
            price=price,
            account_mode="DEMO",
            status="PAPER_FILLED",
            timestamp=datetime.now(timezone.utc),
            message="Demo paper execution completed",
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
            "real_adapter_configured": self.broker_adapter is not None,
            "demo_balance": str(self.balances["DEMO"]),
            "real_balance": str(self.balances["REAL"]),
            "demo_positions": len(self.positions["DEMO"]),
            "real_positions": len(self.positions["REAL"]),
            "demo_orders": len(self.orders["DEMO"]),
            "real_orders": len(self.orders["REAL"]),
        }
        

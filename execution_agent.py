
"""
Execution Agent
Multi-market paper execution engine for Crypto and Forex.

DEMO:
- Supports LONG and SHORT positions.
- Keeps separate balances, positions and order history.
- Calculates realized and unrealized P&L.
- Reserves notional collateral for open positions.

REAL:
- Disabled by default.
- No live orders are sent in this version.
- Broker integration must be implemented and verified separately.

IMPORTANT:
This is a simplified paper-trading ledger.
It does not simulate broker-specific leverage, margin,
contract sizes, swaps, commissions, or Forex lot rules.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from uuid import uuid4


def to_decimal(value) -> Decimal:
    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Value must be finite.")

    return result


@dataclass
class Position:
    symbol: str
    market: str
    side: str
    quantity: Decimal
    average_entry: Decimal
    reserved_collateral: Decimal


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
    realized_pnl: Decimal = Decimal("0")
    message: str = ""


class ExecutionAgent:

    def __init__(
        self,
        demo_balance: Decimal = Decimal("10000"),
        real_balance: Decimal = Decimal("0"),
    ):
        self.name = "Execution Agent"

        self.balances = {
            "DEMO": to_decimal(demo_balance),
            "REAL": to_decimal(real_balance),
        }

        if any(value < 0 for value in self.balances.values()):
            raise ValueError("Balances cannot be negative.")

        self.positions = {
            "DEMO": {},
            "REAL": {},
        }

        self.orders = {
            "DEMO": [],
            "REAL": [],
        }

        self.realized_pnl = {
            "DEMO": Decimal("0"),
            "REAL": Decimal("0"),
        }

        self.real_trading_enabled = False
        # Optional local DEMO persistence hook, assigned by the dashboard.
        self.state_store = None

    def enable_real_trading(self, confirmed: bool) -> None:
        if confirmed is not True:
            raise PermissionError("Explicit confirmation required.")

        raise RuntimeError(
            "REAL execution is not implemented in this version."
        )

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

        if not all(isinstance(value, str) for value in (
            symbol, market, side, action, account_mode
        )):
            raise ValueError("Text parameters must be strings.")

        mode = account_mode.strip().upper()
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        side = side.strip().upper()
        action = action.strip().upper()

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL.")

        if mode == "REAL":
            raise PermissionError(
                "REAL execution is unavailable. DEMO only."
            )

        if not symbol:
            raise ValueError("Symbol is required.")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX.")

        if side not in ("LONG", "SHORT"):
            raise ValueError("Side must be LONG or SHORT.")

        if action not in ("OPEN", "CLOSE"):
            raise ValueError("Action must be OPEN or CLOSE.")

        qty = to_decimal(quantity)
        execution_price = to_decimal(price)

        if qty <= 0 or execution_price <= 0:
            raise ValueError("Quantity and price must be positive.")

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

        positions = self.positions["DEMO"]
        key = (market, symbol, side)
        position = positions.get(key)

        realized = Decimal("0")

        if action == "OPEN":

            collateral = quantity * price

            if collateral > self.balances["DEMO"]:
                raise ValueError("Insufficient DEMO balance.")

            if position is None:
                position = Position(
                    symbol=symbol,
                    market=market,
                    side=side,
                    quantity=quantity,
                    average_entry=price,
                    reserved_collateral=collateral,
                )
                positions[key] = position

            else:
                old_cost = position.quantity * position.average_entry
                new_cost = quantity * price
                total_quantity = position.quantity + quantity

                position.average_entry = (
                    old_cost + new_cost
                ) / total_quantity

                position.quantity = total_quantity
                position.reserved_collateral += collateral

            self.balances["DEMO"] -= collateral

        else:
            if position is None or position.quantity < quantity:
                raise ValueError("Insufficient position to close.")

            collateral_returned = (
                position.reserved_collateral
                * quantity / position.quantity
            )

            if side == "LONG":
                realized = quantity * (price - position.average_entry)
            else:
                realized = quantity * (position.average_entry - price)

            self.balances["DEMO"] += collateral_returned + realized
            self.realized_pnl["DEMO"] += realized

            position.quantity -= quantity
            position.reserved_collateral -= collateral_returned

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
            realized_pnl=realized,
            message="DEMO paper order completed.",
        )

        self.orders["DEMO"].append(order)

        if self.state_store is not None:
            self.state_store.save(self)

        return order

    def get_balance(self, account_mode: str = "DEMO") -> Decimal:
        mode = account_mode.strip().upper()

        if mode not in self.balances:
            raise ValueError("Unknown account mode.")

        return self.balances[mode]

    def get_positions(self, account_mode: str = "DEMO") -> list:
        mode = account_mode.strip().upper()

        if mode not in self.positions:
            raise ValueError("Unknown account mode.")

        return list(self.positions[mode].values())

    def get_orders(self, account_mode: str = "DEMO") -> list:
        mode = account_mode.strip().upper()

        if mode not in self.orders:
            raise ValueError("Unknown account mode.")

        return list(self.orders[mode])

    def get_unrealized_pnl(self, symbol: str, market: str, side: str,
                           current_price: Decimal) -> Decimal:
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        side = side.strip().upper()
        price = to_decimal(current_price)

        if price <= 0:
            raise ValueError("Current price must be positive.")

        key = (market, symbol, side)
        position = self.positions["DEMO"].get(key)

        if position is None:
            return Decimal("0")

        if side == "LONG":
            return position.quantity * (price - position.average_entry)

        return position.quantity * (position.average_entry - price)

    def get_status(self) -> dict:
        return {
            "agent": self.name,
            "demo_enabled": True,
            "real_enabled": False,
            "real_execution_implemented": False,
            "demo_balance": str(self.balances["DEMO"]),
            "real_balance": str(self.balances["REAL"]),
            "demo_realized_pnl": str(self.realized_pnl["DEMO"]),
            "real_realized_pnl": str(self.realized_pnl["REAL"]),
            "demo_positions": len(self.positions["DEMO"]),
            "real_positions": len(self.positions["REAL"]),
            "demo_orders": len(self.orders["DEMO"]),
            "real_orders": len(self.orders["REAL"]),
        }
        

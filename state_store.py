"""
Local persistence for the DEMO paper-trading ledger.

Only DEMO balances, positions, and paper orders are stored.
REAL account state is deliberately excluded.
Writes use a temporary file and atomic replace to reduce partial-write risk.
"""

import json
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from execution_agent import ExecutionAgent, Order, Position


class PaperStateStore:
    VERSION = 1

    def __init__(self, path=".data/paper_trading_state.json"):
        self.path = Path(path)

    def save(self, execution_agent: ExecutionAgent) -> None:
        positions = [
            {
                "symbol": p.symbol,
                "market": p.market,
                "side": p.side,
                "quantity": str(p.quantity),
                "average_entry": str(p.average_entry),
                "reserved_collateral": str(p.reserved_collateral),
            }
            for p in execution_agent.get_positions("DEMO")
        ]

        orders = [
            {
                "order_id": o.order_id,
                "symbol": o.symbol,
                "market": o.market,
                "side": o.side,
                "action": o.action,
                "quantity": str(o.quantity),
                "price": str(o.price),
                "account_mode": "DEMO",
                "status": o.status,
                "timestamp": o.timestamp.isoformat(),
                "realized_pnl": str(o.realized_pnl),
                "message": o.message,
            }
            for o in execution_agent.get_orders("DEMO")
        ]

        payload = {
            "version": self.VERSION,
            "account_mode": "DEMO",
            "balance": str(execution_agent.get_balance("DEMO")),
            "realized_pnl": str(execution_agent.realized_pnl["DEMO"]),
            "positions": positions,
            "orders": orders,
        }

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")

        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def load(self, execution_agent: ExecutionAgent) -> bool:
        if not self.path.exists():
            return False

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if payload.get("version") != self.VERSION:
            raise ValueError("Unsupported paper state file version.")
        if payload.get("account_mode") != "DEMO":
            raise ValueError("Only DEMO paper state can be restored.")

        balance = Decimal(payload["balance"])
        realized_pnl = Decimal(payload["realized_pnl"])
        if not balance.is_finite() or balance < 0:
            raise ValueError("Invalid saved DEMO balance.")
        if not realized_pnl.is_finite():
            raise ValueError("Invalid saved realized P&L.")

        restored_positions = {}
        for item in payload.get("positions", []):
            position = Position(
                symbol=item["symbol"],
                market=item["market"],
                side=item["side"],
                quantity=Decimal(item["quantity"]),
                average_entry=Decimal(item["average_entry"]),
                reserved_collateral=Decimal(item["reserved_collateral"]),
            )
            if (
                position.market not in ("CRYPTO", "FOREX")
                or position.side not in ("LONG", "SHORT")
                or position.quantity <= 0
                or position.average_entry <= 0
                or position.reserved_collateral < 0
                or not all(v.is_finite() for v in (
                    position.quantity,
                    position.average_entry,
                    position.reserved_collateral,
                ))
            ):
                raise ValueError("Invalid saved DEMO position.")
            key = (position.market, position.symbol, position.side)
            if key in restored_positions:
                raise ValueError("Duplicate saved DEMO position.")
            restored_positions[key] = position

        restored_orders = []
        for item in payload.get("orders", []):
            if item.get("account_mode") != "DEMO":
                raise ValueError("Non-DEMO order found in paper state.")
            order = Order(
                order_id=item["order_id"],
                symbol=item["symbol"],
                market=item["market"],
                side=item["side"],
                action=item["action"],
                quantity=Decimal(item["quantity"]),
                price=Decimal(item["price"]),
                account_mode="DEMO",
                status=item["status"],
                timestamp=datetime.fromisoformat(item["timestamp"]),
                realized_pnl=Decimal(item["realized_pnl"]),
                message=item.get("message", ""),
            )
            if (
                order.market not in ("CRYPTO", "FOREX")
                or order.side not in ("LONG", "SHORT")
                or order.action not in ("OPEN", "CLOSE")
                or order.quantity <= 0
                or order.price <= 0
                or not all(v.is_finite() for v in (
                    order.quantity, order.price, order.realized_pnl
                ))
            ):
                raise ValueError("Invalid saved DEMO order.")
            restored_orders.append(order)

        # Apply state only after the complete file has passed validation.
        execution_agent.balances["DEMO"] = balance
        execution_agent.realized_pnl["DEMO"] = realized_pnl
        execution_agent.positions["DEMO"] = restored_positions
        execution_agent.orders["DEMO"] = restored_orders
        execution_agent.real_trading_enabled = False
        return True

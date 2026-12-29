
"""
Reports Agent
Creates account reports for the AI Autonomous Trading Desk.

Supports:
- Separate DEMO and REAL account reports.
- Balance and equity summaries.
- Open positions and order history.
- Realized and unrealized P&L.
- Win/loss statistics from closed paper orders.

This version is reporting only.
It does not place or modify orders.
"""

from datetime import datetime, timezone
from decimal import Decimal


def to_decimal(value) -> Decimal:
    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Value must be finite.")

    return result


class ReportsAgent:

    def __init__(self):
        self.name = "Reports Agent"
        self.report_history = []

    def generate_report(
        self,
        execution_agent,
        account_mode="DEMO",
        market_prices=None,
    ) -> dict:

        mode = account_mode.strip().upper()

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL.")

        prices = market_prices or {}

        balance = to_decimal(
            execution_agent.get_balance(mode)
        )

        positions = execution_agent.get_positions(mode)
        orders = execution_agent.get_orders(mode)

        realized_pnl = to_decimal(
            execution_agent.realized_pnl[mode]
        )

        position_reports = []
        total_collateral = Decimal("0")
        unrealized_pnl = Decimal("0")

        for position in positions:
            collateral = to_decimal(
                position.reserved_collateral
            )

            total_collateral += collateral

            current_price = prices.get(position.symbol)

            if current_price is None:
                position_unrealized = None
            else:
                current_price = to_decimal(current_price)

                if current_price <= 0:
                    raise ValueError(
                        "Market prices must be positive."
                    )

                if position.side == "LONG":
                    position_unrealized = (
                        position.quantity
                        * (current_price - position.average_entry)
                    )
                elif position.side == "SHORT":
                    position_unrealized = (
                        position.quantity
                        * (position.average_entry - current_price)
                    )
                else:
                    raise ValueError("Unknown position side.")

                unrealized_pnl += position_unrealized

            position_reports.append({
                "symbol": position.symbol,
                "market": position.market,
                "side": position.side,
                "quantity": str(position.quantity),
                "average_entry": str(position.average_entry),
                "reserved_collateral": str(collateral),
                "current_price": (
                    str(current_price)
                    if current_price is not None
                    else None
                ),
                "unrealized_pnl": (
                    str(position_unrealized)
                    if position_unrealized is not None
                    else None
                ),
            })

        closed_orders = [
            order for order in orders
            if order.action == "CLOSE"
        ]

        winning_orders = [
            order for order in closed_orders
            if to_decimal(order.realized_pnl) > 0
        ]

        losing_orders = [
            order for order in closed_orders
            if to_decimal(order.realized_pnl) < 0
        ]

        breakeven_orders = [
            order for order in closed_orders
            if to_decimal(order.realized_pnl) == 0
        ]

        equity = balance + total_collateral

        if all(
            item["unrealized_pnl"] is not None
            for item in position_reports
        ):
            equity += unrealized_pnl
            unrealized_complete = True
        else:
            unrealized_complete = False

        report = {
            "agent": self.name,
            "account_mode": mode,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "balance": str(balance),
            "reserved_collateral": str(total_collateral),
            "equity": str(equity),
            "realized_pnl": str(realized_pnl),
            "unrealized_pnl": (
                str(unrealized_pnl)
                if unrealized_complete
                else None
            ),
            "unrealized_pnl_complete": unrealized_complete,
            "open_positions": len(positions),
            "total_orders": len(orders),
            "closed_orders": len(closed_orders),
            "winning_orders": len(winning_orders),
            "losing_orders": len(losing_orders),
            "breakeven_orders": len(breakeven_orders),
            "positions": position_reports,
            "orders": [
                {
                    "order_id": order.order_id,
                    "symbol": order.symbol,
                    "market": order.market,
                    "side": order.side,
                    "action": order.action,
                    "quantity": str(order.quantity),
                    "price": str(order.price),
                    "status": order.status,
                    "realized_pnl": str(order.realized_pnl),
                    "timestamp": order.timestamp.isoformat(),
                }
                for order in orders
            ],
        }

        self.report_history.append(report)

        return report

    def get_report_history(self) -> list:
        return list(self.report_history)

    def get_latest_report(self):
        if not self.report_history:
            return None

        return self.report_history[-1]
        

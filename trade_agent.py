
"""
Trade Agent
Manages simulated DEMO positions for Crypto and Forex.

Features:
- Separate DEMO and REAL records.
- Tracks LONG and SHORT positions.
- Stop Loss and Take Profit monitoring.
- Partial and full position closing.
- Realized and unrealized P&L.
- No broker orders or live execution.

Important:
This is a basic price-unit simulator. It does not model
broker-specific lots, leverage, margin, swaps, or fees.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from uuid import uuid4


def to_decimal(value) -> Decimal:
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Value must be finite")
    return result


@dataclass
class Trade:
    trade_id: str
    symbol: str
    market: str
    side: str
    account_mode: str
    quantity: Decimal
    entry_price: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    opened_at: datetime
    status: str = "OPEN"
    realized_pnl: Decimal = Decimal("0")
    closed_at: Optional[datetime] = None


class TradeAgent:
    def __init__(self):
        self.name = "Trade Agent"
        self.trades = {
            "DEMO": [],
            "REAL": [],
        }
        self.realized_pnl = {
            "DEMO": Decimal("0"),
            "REAL": Decimal("0"),
        }
        self.real_trading_enabled = False

    def open_trade(
        self,
        symbol: str,
        market: str,
        side: str,
        quantity,
        entry_price,
        stop_loss=None,
        take_profit=None,
        account_mode: str = "DEMO",
    ) -> Trade:

        symbol = symbol.strip().upper()
        market = market.strip().upper()
        side = side.strip().upper()
        mode = account_mode.strip().upper()

        if not symbol:
            raise ValueError("Symbol is required")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX")

        if side not in ("LONG", "SHORT"):
            raise ValueError("Side must be LONG or SHORT")

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Account mode must be DEMO or REAL")

        if mode == "REAL":
            raise PermissionError(
                "REAL trade management is disabled in this version"
            )

        qty = to_decimal(quantity)
        entry = to_decimal(entry_price)

        sl = None if stop_loss is None else to_decimal(stop_loss)
        tp = None if take_profit is None else to_decimal(take_profit)

        if qty <= 0 or entry <= 0:
            raise ValueError("Quantity and entry must be positive")

        if side == "LONG":
            if sl is not None and sl >= entry:
                raise ValueError("LONG stop loss must be below entry")
            if tp is not None and tp <= entry:
                raise ValueError("LONG take profit must be above entry")
        else:
            if sl is not None and sl <= entry:
                raise ValueError("SHORT stop loss must be above entry")
            if tp is not None and tp >= entry:
                raise ValueError("SHORT take profit must be below entry")

        trade = Trade(
            trade_id=str(uuid4()),
            symbol=symbol,
            market=market,
            side=side,
            account_mode=mode,
            quantity=qty,
            entry_price=entry,
            stop_loss=sl,
            take_profit=tp,
            opened_at=datetime.now(timezone.utc),
        )

        self.trades[mode].append(trade)
        return trade

    def calculate_pnl(self, trade: Trade, current_price) -> Decimal:
        price = to_decimal(current_price)

        if price <= 0:
            raise ValueError("Current price must be positive")

        difference = price - trade.entry_price

        if trade.side == "SHORT":
            difference = -difference

        return difference * trade.quantity

    def close_trade(
        self,
        trade_id: str,
        current_price,
        quantity=None,
        account_mode: str = "DEMO",
        reason: str = "MANUAL",
    ) -> dict:

        mode = account_mode.strip().upper()

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Unknown account mode")

        if mode == "REAL":
            raise PermissionError("REAL trade closing is disabled")

        trade = self._find_open_trade(trade_id, mode)

        price = to_decimal(current_price)
        close_qty = (
            trade.quantity if quantity is None
            else to_decimal(quantity)
        )

        if price <= 0:
            raise ValueError("Closing price must be positive")

        if close_qty <= 0 or close_qty > trade.quantity:
            raise ValueError("Invalid closing quantity")

        pnl = self.calculate_pnl(
            Trade(
                trade_id=trade.trade_id,
                symbol=trade.symbol,
                market=trade.market,
                side=trade.side,
                account_mode=trade.account_mode,
                quantity=close_qty,
                entry_price=trade.entry_price,
                stop_loss=trade.stop_loss,
                take_profit=trade.take_profit,
                opened_at=trade.opened_at,
            ),
            price,
        )

        trade.quantity -= close_qty
        trade.realized_pnl += pnl
        self.realized_pnl[mode] += pnl

        fully_closed = trade.quantity == 0

        if fully_closed:
            trade.status = "CLOSED"
            trade.closed_at = datetime.now(timezone.utc)

        return {
            "trade_id": trade.trade_id,
            "symbol": trade.symbol,
            "account_mode": mode,
            "closed_quantity": str(close_qty),
            "remaining_quantity": str(trade.quantity),
            "realized_pnl": str(pnl),
            "reason": reason,
            "status": trade.status,
        }

        def update_market_price(
        self,
        symbol: str,
        market: str,
        current_price,
        account_mode: str = "DEMO",
    ) -> list:

        mode = account_mode.strip().upper()
        symbol = symbol.strip().upper()
        market = market.strip().upper()
        price = to_decimal(current_price)

        if mode not in ("DEMO", "REAL"):
            raise ValueError("Unknown account mode")

        if mode == "REAL":
            raise PermissionError("REAL monitoring is disabled")

        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Unknown market")

        if price <= 0:
            raise ValueError("Price must be positive")

        results = []

        for trade in list(self.trades[mode]):
            if (
                trade.symbol != symbol
                or trade.market != market
                or trade.status != "OPEN"
            ):
                continue

            reason = None

            if trade.side == "LONG":
                if trade.stop_loss is not None and price <= trade.stop_loss:
                    reason = "STOP_LOSS"
                elif trade.take_profit is not None and price >= trade.take_profit:
                    reason = "TAKE_PROFIT"
            else:
                if trade.stop_loss is not None and price >= trade.stop_loss:
                    reason = "STOP_LOSS"
                elif trade.take_profit is not None and price <= trade.take_profit:
                    reason = "TAKE_PROFIT"

            if reason:
                results.append(
                    self.close_trade(
                        trade_id=trade.trade_id,
                        current_price=price,
                        account_mode=mode,
                        reason=reason,
                    )
                )

        return results

    def _find_open_trade(self, trade_id: str, mode: str) -> Trade:
        for trade in self.trades[mode]:
            if trade.trade_id == trade_id and trade.status == "OPEN":
                return trade

        raise ValueError("Open trade not found")

    def get_open_trades(self, account_mode: str = "DEMO") -> list:
        mode = account_mode.strip().upper()

        if mode not in self.trades:
            raise ValueError("Unknown account mode")

        return [
            trade for trade in self.trades[mode]
            if trade.status == "OPEN"
        ]

    def get_closed_trades(self, account_mode: str = "DEMO") -> list:
        mode = account_mode.strip().upper()

        if mode not in self.trades:
            raise ValueError("Unknown account mode")

        return [
            trade for trade in self.trades[mode]
            if trade.status == "CLOSED"
        ]

    def get_report(
        self,
        market_prices: dict,
        account_mode: str = "DEMO",
    ) -> dict:

        mode = account_mode.strip().upper()

        if mode not in self.trades:
            raise ValueError("Unknown account mode")

        unrealized = Decimal("0")
        open_count = 0

        for trade in self.get_open_trades(mode):
            if trade.symbol in market_prices:
                unrealized += self.calculate_pnl(
                    trade, market_prices[trade.symbol]
                )
            open_count += 1

        realized = self.realized_pnl[mode]

        return {
            "agent": self.name,
            "account_mode": mode,
            "open_trades": open_count,
            "closed_trades": len(self.get_closed_trades(mode)),
            "realized_pnl": str(realized),
            "unrealized_pnl": str(unrealized),
            "total_pnl": str(realized + unrealized),
        }

    def get_status(self) -> dict:
        return {
            "agent": self.name,
            "demo_open_trades": len(self.get_open_trades("DEMO")),
            "demo_closed_trades": len(self.get_closed_trades("DEMO")),
            "real_open_trades": 0,
            "real_trading_enabled": self.real_trading_enabled,
        }
        

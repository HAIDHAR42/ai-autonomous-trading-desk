"""
Sizing Agent
Controls position sizing and trading risk for Crypto and Forex.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class RiskDecision:
    approved: bool
    symbol: str
    market: str
    action: str
    account_mode: str
    account_balance: Decimal
    risk_amount: Decimal
    position_size: Decimal
    stop_loss: Optional[Decimal]
    reason: str


class SizingAgent:
    def __init__(
        self,
        risk_per_trade_pct: Decimal = Decimal("0.5"),
        daily_loss_limit_pct: Decimal = Decimal("3.0"),
        max_open_positions: int = 2,
        max_position_pct: Decimal = Decimal("20"),
    ):
        self.name = "Sizing Agent"
        self.risk_per_trade_pct = Decimal(str(risk_per_trade_pct))
        self.daily_loss_limit_pct = Decimal(str(daily_loss_limit_pct))
        self.max_open_positions = max_open_positions
        self.max_position_pct = Decimal(str(max_position_pct))

        self.daily_loss = Decimal("0")
        self.open_positions = 0

    def evaluate_trade(
        self,
        symbol: str,
        market: str,
        action: str,
        account_mode: str,
        account_balance: Decimal,
        entry_price: Decimal,
        stop_loss: Optional[Decimal],
    ) -> RiskDecision:

        balance = Decimal(str(account_balance))
        entry = Decimal(str(entry_price))
        sl = Decimal(str(stop_loss)) if stop_loss is not None else None

        symbol = symbol.strip().upper()
        market = market.strip().upper()
        action = action.strip().upper()
        mode = account_mode.strip().upper()

        def reject(reason: str) -> RiskDecision:
            return RiskDecision(
                False, symbol, market, action, mode,
                balance, Decimal("0"), Decimal("0"), sl, reason
            )

        if market not in ("CRYPTO", "FOREX"):
            return reject("Unsupported market")

        if action not in ("BUY", "SELL"):
            return reject("Only BUY and SELL can open positions")

        if mode not in ("DEMO", "REAL"):
            return reject("Invalid account mode")

        if mode == "REAL":
            return reject("Real trading is locked pending explicit authorization")

        if not symbol:
            return reject("Symbol is required")

        if not balance.is_finite() or balance <= 0:
            return reject("Account balance must be positive and finite")

        if not entry.is_finite() or entry <= 0:
            return reject("Entry price must be positive and finite")

        if sl is None or not sl.is_finite() or sl <= 0:
            return reject("A valid stop-loss is required")

        if action == "BUY" and sl >= entry:
            return reject("BUY stop-loss must be below entry")

        if action == "SELL" and sl <= entry:
            return reject("SELL stop-loss must be above entry")

        if not self.risk_per_trade_pct.is_finite() or not (
            Decimal("0") < self.risk_per_trade_pct <= Decimal("100")
        ):
            return reject("Invalid risk percentage")

        if not self.daily_loss_limit_pct.is_finite() or not (
            Decimal("0") < self.daily_loss_limit_pct <= Decimal("100")
        ):
            return reject("Invalid daily loss limit")

        if not self.max_position_pct.is_finite() or not (
            Decimal("0") < self.max_position_pct <= Decimal("100")
        ):
            return reject("Invalid maximum position percentage")

        if self.max_open_positions <= 0:
            return reject("Maximum open positions must be positive")

        if self.open_positions >= self.max_open_positions:
            return reject("Maximum open positions reached")

        daily_limit = (
            balance * self.daily_loss_limit_pct / Decimal("100")
        )

        if self.daily_loss >= daily_limit:
            return reject("Daily loss limit reached")

        risk_amount = (
            balance * self.risk_per_trade_pct / Decimal("100")
        )

        remaining_daily_risk = daily_limit - self.daily_loss
        risk_amount = min(risk_amount, remaining_daily_risk)

        stop_distance = abs(entry - sl)

        if stop_distance <= 0:
            return reject("Stop-loss distance must be positive")

        position_size = risk_amount / stop_distance

        max_position_value = (
            balance * self.max_position_pct / Decimal("100")
        )

        max_size = max_position_value / entry
        position_size = min(position_size, max_size)

        if position_size <= 0:
            return reject("Calculated position size is zero")

        actual_risk = position_size * stop_distance

        return RiskDecision(
            approved=True,
            symbol=symbol,
            market=market,
            action=action,
            account_mode=mode,
            account_balance=balance,
            risk_amount=actual_risk,
            position_size=position_size,
            stop_loss=sl,
            reason="Trade approved by Demo risk controls",
        )

    def record_daily_loss(self, amount: Decimal) -> None:
        loss = Decimal(str(amount))

        if not loss.is_finite() or loss < 0:
            raise ValueError("Loss must be a non-negative finite amount")

        self.daily_loss += loss

    def record_position_closed(self) -> None:
        if self.open_positions > 0:
            self.open_positions -= 1

    def record_position_opened(self) -> None:
        if self.open_positions >= self.max_open_positions:
            raise ValueError("Maximum open positions reached")

        self.open_positions += 1

    def reset_daily_loss(self) -> None:
        self.daily_loss = Decimal("0")

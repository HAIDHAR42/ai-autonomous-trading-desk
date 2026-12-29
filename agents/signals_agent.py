"""
Signals Agent
Generates BUY, SELL, or HOLD trading signals
for Cryptocurrency and Forex markets.
"""

from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional


@dataclass
class TradingSignal:
    symbol: str
    market: str
    action: str
    entry_price: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    confidence: float
    reason: str
    timestamp: datetime

    def validate(self) -> bool:
        if self.market not in ("CRYPTO", "FOREX"):
            raise ValueError("Unsupported market")

        if self.action not in ("BUY", "SELL", "HOLD"):
            raise ValueError("Invalid trading action")

        if not self.symbol.strip():
            raise ValueError("Symbol is required")

        if not 0 <= self.confidence <= 100:
            raise ValueError("Confidence must be between 0 and 100")

        if not self.entry_price.is_finite() or self.entry_price <= 0:
            raise ValueError("Entry price must be positive and finite")

        if self.stop_loss is not None:
            if not self.stop_loss.is_finite() or self.stop_loss <= 0:
                raise ValueError("Stop-loss must be positive and finite")

        if self.take_profit is not None:
            if not self.take_profit.is_finite() or self.take_profit <= 0:
                raise ValueError("Take-profit must be positive and finite")

        if self.action == "BUY":
            if self.stop_loss is not None:
                if self.stop_loss >= self.entry_price:
                    raise ValueError("BUY stop-loss must be below entry")

            if self.take_profit is not None:
                if self.take_profit <= self.entry_price:
                    raise ValueError("BUY take-profit must be above entry")

        elif self.action == "SELL":
            if self.stop_loss is not None:
                if self.stop_loss <= self.entry_price:
                    raise ValueError("SELL stop-loss must be above entry")

            if self.take_profit is not None:
                if self.take_profit >= self.entry_price:
                    raise ValueError("SELL take-profit must be below entry")

        return True


class SignalsAgent:

    def __init__(self):
        self.name = "Signals Agent"
        self.signals: dict[str, TradingSignal] = {}

    def generate_signal(
        self,
        symbol: str,
        market: str,
        action: str,
        entry_price: Decimal,
        stop_loss: Optional[Decimal] = None,
        take_profit: Optional[Decimal] = None,
        confidence: float = 0,
        reason: str = "",
    ) -> TradingSignal:

        signal = TradingSignal(
            symbol=symbol.strip().upper(),
            market=market.strip().upper(),
            action=action.strip().upper(),
            entry_price=Decimal(str(entry_price)),
            stop_loss=(
                Decimal(str(stop_loss))
                if stop_loss is not None
                else None
            ),
            take_profit=(
                Decimal(str(take_profit))
                if take_profit is not None
                else None
            ),
            confidence=float(confidence),
            reason=reason,
            timestamp=datetime.now(timezone.utc),
        )

        signal.validate()

        key = f"{signal.market}:{signal.symbol}"
        self.signals[key] = signal

        return signal

    def get_signal(
        self,
        symbol: str,
        market: str,
    ) -> Optional[TradingSignal]:

        key = f"{market.strip().upper()}:{symbol.strip().upper()}"
        return self.signals.get(key)
        
        
    

        

    def get_all_signals(self) -> list[TradingSignal]:

        return list(self.signals.values())

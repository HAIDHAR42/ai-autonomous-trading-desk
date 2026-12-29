
"""
Prices Agent
Collects and validates market prices for Crypto and Forex.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional


@dataclass
class MarketPrice:
    symbol: str
    market: str
    bid: Decimal
    ask: Decimal
    timestamp: datetime
    source: str

    def validate(self) -> bool:
        if self.market not in ("CRYPTO", "FOREX"):
            raise ValueError("Unsupported market")

        if not self.symbol or not self.symbol.strip():
            raise ValueError("Symbol is required")

        if not self.source or not self.source.strip():
            raise ValueError("Price source is required")

        if not self.bid.is_finite() or not self.ask.is_finite():
            raise ValueError("Prices must be finite")

        if self.bid <= 0 or self.ask <= 0:
            raise ValueError("Prices must be positive")

        if self.ask < self.bid:
            raise ValueError("Ask cannot be lower than bid")

        if not isinstance(self.timestamp, datetime):
            raise ValueError("Invalid timestamp")

        if self.timestamp.tzinfo is None:
            raise ValueError("Timestamp must include timezone")

        return True

    @property
    def spread(self) -> Decimal:
        return self.ask - self.bid


class PricesAgent:

    def __init__(self):
        self.name = "Prices Agent"
        self.latest_prices = {}

    def process_price(
        self,
        symbol: str,
        market: str,
        bid: Decimal,
        ask: Decimal,
        source: str,
        timestamp: Optional[datetime] = None,
    ) -> MarketPrice:

        if not isinstance(symbol, str):
            raise ValueError("Symbol must be a string")

        if not isinstance(market, str):
            raise ValueError("Market must be a string")

        if not isinstance(source, str):
            raise ValueError("Source must be a string")

        try:
            bid_value = Decimal(str(bid))
            ask_value = Decimal(str(ask))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid price format")

        price = MarketPrice(
            symbol=symbol.strip().upper(),
            market=market.strip().upper(),
            bid=bid_value,
            ask=ask_value,
            timestamp=timestamp or datetime.now(timezone.utc),
            source=source.strip(),
        )

        price.validate()

        self.latest_prices[
            f"{price.market}:{price.symbol}"
        ] = price

        return price

    def get_price(self, symbol: str, market=None):
        symbol = symbol.strip().upper()

        if market:
            key = f"{market.strip().upper()}:{symbol}"
            return self.latest_prices.get(key)

        matches = [
            price for price in self.latest_prices.values()
            if price.symbol == symbol
        ]

        return matches[-1] if matches else None

    def get_all_prices(self):
        return dict(self.latest_prices)
        

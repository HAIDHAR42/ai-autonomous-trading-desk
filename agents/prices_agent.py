"""
Prices Agent
Collects and validates market prices for Crypto and Forex.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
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

        if self.bid <= 0 or self.ask <= 0:
            raise ValueError("Prices must be positive")

        if self.ask < self.bid:
            raise ValueError("Ask cannot be lower than bid")

        if not self.symbol.strip():
            raise ValueError("Symbol is required")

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

        price = MarketPrice(
            symbol=symbol.upper(),
            market=market.upper(),
            bid=Decimal(str(bid)),
            ask=Decimal(str(ask)),
            timestamp=timestamp or datetime.now(timezone.utc),
            source=source,
        )

        price.validate()

        self.latest_prices[price.symbol] = price

        return price

    def get_price(self, symbol: str):
        return self.latest_prices.get(symbol.upper())

    def get_all_prices(self):
        return dict(self.latest_prices)

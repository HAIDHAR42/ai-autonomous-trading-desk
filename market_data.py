"""
Tiingo market-data adapter.

Fetches and normalizes Crypto and Forex top-of-book quotes.
No credentials are stored in source code; provide TIINGO_API_KEY via
the environment or the hosting platform's secret manager.
"""

import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import requests


class MarketDataProvider:
    def __init__(self, api_key=None, session=None):
        self.name = "Tiingo Market Data Provider"
        self.api_key = api_key or os.getenv("TIINGO_API_KEY")
        self.base_url = "https://api.tiingo.com"
        self.session = session or requests.Session()

        if self.api_key:
            self.session.headers.update({
                "Authorization": f"Token {self.api_key}"
            })

    def validate_price(self, price):
        try:
            value = Decimal(str(price))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Invalid market price")

        if not value.is_finite() or value <= 0:
            raise ValueError("Invalid market price")
        return value

    @staticmethod
    def _parse_timestamp(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Tiingo quote timestamp is missing")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Tiingo quote timestamp is invalid")
        if parsed.tzinfo is None:
            raise ValueError("Tiingo quote timestamp must include timezone")
        return parsed.astimezone(timezone.utc)

    def _request_quote(self, url, params=None):
        if not self.api_key:
            raise ValueError("TIINGO_API_KEY is missing")

        response = self.session.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list) or not data:
            raise ValueError("No Tiingo market data returned")
        if not isinstance(data[0], dict):
            raise ValueError("Unexpected Tiingo market data format")
        quote = data[0].get("topOfBookData", data[0])
        if isinstance(quote, list):
            if not quote or not isinstance(quote[0], dict):
                raise ValueError("Unexpected Tiingo quote data format")
            quote = quote[0]
        if not isinstance(quote, dict):
            shape = (
                f"top-level keys={sorted(data[0].keys())}; "
                f"topOfBookData type={type(quote).__name__}"
            )
            raise ValueError(f"Unexpected Tiingo quote data format ({shape})")
        return quote

    def _normalize_quote(self, data, symbol, market):
        bid = self.validate_price(data.get("bidPrice"))
        ask = self.validate_price(data.get("askPrice"))
        if ask < bid:
            raise ValueError("Tiingo ask price cannot be lower than bid")

        return {
            "symbol": symbol.strip().upper(),
            "market": market,
            "bid": bid,
            "ask": ask,
            "timestamp": self._parse_timestamp(data.get("quoteTimestamp")),
            "source": self.name,
        }

    def get_crypto_price(self, ticker):
        if not isinstance(ticker, str) or not ticker.strip():
            raise ValueError("Crypto ticker is required")
        normalized = ticker.strip().lower()
        data = self._request_quote(
            f"{self.base_url}/tiingo/crypto/prices",
            params={"tickers": normalized},
        )
        price_data = data.get("priceData")
        if isinstance(price_data, list):
            price_data = price_data[-1] if price_data else None
        if not isinstance(price_data, dict):
            raise ValueError("Tiingo Crypto prices response has no priceData")
        last_price = self.validate_price(price_data.get("close"))
        timestamp = self._parse_timestamp(price_data.get("date"))
        return {
            "symbol": normalized.upper(),
            "market": "CRYPTO",
            "bid": None,
            "ask": None,
            "last_price": last_price,
            "price_type": "LAST_PRICE",
            "timestamp": timestamp,
            "source": self.name,
        }

    def get_forex_price(self, ticker):
        if not isinstance(ticker, str) or not ticker.strip():
            raise ValueError("Forex ticker is required")
        normalized = ticker.strip().lower()
        data = self._request_quote(
            f"{self.base_url}/tiingo/fx/{normalized}/top"
        )
        return self._normalize_quote(data, normalized, "FOREX")

    def get_status(self):
        return {
            "provider": self.name,
            "configured": bool(self.api_key),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

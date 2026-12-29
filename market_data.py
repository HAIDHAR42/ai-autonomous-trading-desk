
"""
Market Data Provider
Fetches and validates Crypto and Forex market data.
"""

import os
import requests
from decimal import Decimal
from datetime import datetime, timezone


class MarketDataProvider:

    def __init__(self, api_key=None):
        self.name = "Tiingo Market Data Provider"
        self.api_key = api_key or os.getenv("TIINGO_API_KEY")

        self.base_url = "https://api.tiingo.com"

        self.session = requests.Session()

        if self.api_key:
            self.session.headers.update({
                "Authorization": f"Token {self.api_key}"
            })

    def validate_price(self, price):
        value = Decimal(str(price))

        if not value.is_finite() or value <= 0:
            raise ValueError("Invalid market price")

        return value

    def get_crypto_price(self, ticker):

        if not self.api_key:
            raise ValueError("TIINGO_API_KEY is missing")

        url = f"{self.base_url}/tiingo/crypto/prices"

        response = self.session.get(
            url,
            params={"tickers": ticker},
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if not data:
            raise ValueError("No crypto market data returned")

        return data

    def get_forex_price(self, ticker):

        if not self.api_key:
            raise ValueError("TIINGO_API_KEY is missing")

        ticker = ticker.strip().lower()

        if not ticker:
            raise ValueError("Forex ticker is required")

        url = f"{self.base_url}/tiingo/fx/{ticker}/top"

        response = self.session.get(
            url,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if not data:
            raise ValueError("No forex market data returned")

        return data

    def get_status(self):

        return {
            "provider": self.name,
            "configured": bool(self.api_key),
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        }
        

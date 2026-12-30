"""
Tiingo historical OHLC adapter for the autonomous strategy engine.

Uses the existing TIINGO_API_KEY secret and public REST endpoints.
No credentials are stored in this module.
"""

import os
from datetime import date, timedelta
import requests


class TiingoHistoryProvider:
    def __init__(self, api_key=None, session=None):
        self.api_key = api_key or os.getenv("TIINGO_API_KEY")
        self.session = session or requests.Session()
        if self.api_key:
            self.session.headers.update({
                "Authorization": f"Token {self.api_key}"
            })
        self.base_url = "https://api.tiingo.com"

    @staticmethod
    def _extract_rows(payload, market):
        if market == "FOREX":
            rows = payload
        else:
            rows = payload
            if isinstance(payload, dict):
                rows = payload.get("priceData")
            elif isinstance(payload, list) and payload and isinstance(payload[0], dict):
                rows = payload[0].get("priceData", payload)
            if isinstance(rows, dict):
                rows = [rows]
        if not isinstance(rows, list):
            raise ValueError("Unexpected Tiingo historical response format.")
        return rows

    def get_candles(
        self,
        symbol,
        market,
        resample_freq="15min",
        start_date=None,
        end_date=None,
    ):
        if not self.api_key:
            raise ValueError("TIINGO_API_KEY is missing.")
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("A market symbol is required.")
        market = str(market).strip().upper()
        if market not in ("CRYPTO", "FOREX"):
            raise ValueError("Market must be CRYPTO or FOREX.")
        allowed = {"1min", "5min", "15min", "30min", "1hour", "4hour", "1day"}
        if resample_freq not in allowed:
            raise ValueError("Unsupported candle interval.")
        end = end_date or date.today().isoformat()
        start = start_date or (date.today() - timedelta(days=30)).isoformat()
        if start > end:
            raise ValueError("start_date must not be after end_date.")

        ticker = symbol.strip().lower()
        if market == "CRYPTO":
            url = f"{self.base_url}/tiingo/crypto/prices"
            params = {
                "tickers": ticker,
                "startDate": start,
                "endDate": end,
                "resampleFreq": resample_freq,
            }
        else:
            url = f"{self.base_url}/tiingo/fx/{ticker}/prices"
            params = {
                "startDate": start,
                "endDate": end,
                "resampleFreq": resample_freq,
            }

        response = self.session.get(url, params=params, timeout=20)
        response.raise_for_status()
        rows = self._extract_rows(response.json(), market)
        normalized = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            candle = {
                "date": row.get("date"),
                "open": row.get("open"),
                "high": row.get("high"),
                "low": row.get("low"),
                "close": row.get("close"),
                "volume": row.get("volume", 0),
            }
            if candle["date"] is None or any(
                candle[key] is None for key in ("open", "high", "low", "close")
            ):
                continue
            normalized.append(candle)
        if not normalized:
            raise ValueError(f"Tiingo returned no valid OHLC candles for {symbol}.")
        normalized.sort(key=lambda item: item["date"])
        return normalized

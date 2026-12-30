import os
import sys
from pathlib import Path

# Make the repository root importable when this script is run from scripts/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from market_data import MarketDataProvider


def main():
    if not os.getenv("TIINGO_API_KEY"):
        raise SystemExit("FAIL: TIINGO_API_KEY secret is missing")

    provider = MarketDataProvider()
    checks = (("FOREX", "EURUSD"), ("CRYPTO", "BTCUSD"))
    failures = []
    for market, symbol in checks:
        try:
            quote = (
                provider.get_forex_price(symbol)
                if market == "FOREX"
                else provider.get_crypto_price(symbol)
            )
            print(
                f"PASS {market} {symbol}: "
                f"type={quote.get('price_type', 'BID_ASK')} "
                f"bid={quote.get('bid')} ask={quote.get('ask')} "
                f"last={quote.get('last_price')} "
                f"timestamp={quote['timestamp'].isoformat()}"
            )
        except Exception as exc:
            # Do not print request headers, URLs with credentials, or secrets.
            message = str(exc)
            if "401" in message or "403" in message:
                message = "Tiingo rejected the request (HTTP authentication/permission error)."
            failures.append(f"{market} {symbol}: {message}")

    if failures:
        for failure in failures:
            print(f"FAIL {failure}")
        raise SystemExit(1)
    print("SUCCESS: Tiingo live Forex and Crypto quote checks passed.")


if __name__ == "__main__":
    main()

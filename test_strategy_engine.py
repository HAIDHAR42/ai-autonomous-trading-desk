import unittest
from decimal import Decimal

from strategy_engine import AutonomousStrategy, atr, ema, normalize_candles, rsi


def rows_from_closes(closes, spread="1"):
    rows = []
    for index, value in enumerate(closes):
        close = Decimal(str(value))
        width = Decimal(spread)
        rows.append({
            "date": f"2026-01-{(index // 24) + 1:02d}T{index % 24:02d}:00:00Z",
            "open": str(close),
            "high": str(close + width),
            "low": str(close - width),
            "close": str(close),
            "volume": "100",
        })
    return rows


class TestStrategyEngine(unittest.TestCase):
    def test_ema_calculation(self):
        result = ema([Decimal("1"), Decimal("2"), Decimal("3")], 2)
        self.assertEqual(result[0], Decimal("1.5"))
        self.assertEqual(result[-1], Decimal("2.5"))

    def test_rsi_returns_value_for_sufficient_data(self):
        values = [Decimal(str(x)) for x in range(1, 20)]
        self.assertEqual(rsi(values, 14), Decimal("100"))

    def test_atr_is_positive(self):
        candles = normalize_candles(rows_from_closes(range(100, 120)))
        self.assertGreater(atr(candles, 14), Decimal("0"))

    def test_insufficient_history_returns_hold(self):
        engine = AutonomousStrategy()
        result = engine.analyze(rows_from_closes(range(100, 150)),
                                rows_from_closes(range(100, 130)))
        self.assertEqual(result.action, "HOLD")
        self.assertIn("Insufficient candles", result.reason)

    def test_candle_validation_rejects_inconsistent_high(self):
        with self.assertRaises(ValueError):
            normalize_candles([{
                "date": "2026-01-01", "open": "10", "high": "9",
                "low": "8", "close": "10", "volume": "1"
            }])

    def test_signal_levels_are_directionally_valid(self):
        # Unit-level directional assertions for a valid strategy result shape.
        result = AutonomousStrategy().analyze(
            rows_from_closes(range(100, 330)),
            rows_from_closes(range(100, 330)),
        )
        self.assertIn(result.action, ("BUY", "SELL", "HOLD"))
        if result.action == "BUY":
            self.assertLess(result.stop_loss, result.entry_price)
            self.assertGreater(result.take_profit, result.entry_price)
        elif result.action == "SELL":
            self.assertGreater(result.stop_loss, result.entry_price)
            self.assertLess(result.take_profit, result.entry_price)


if __name__ == "__main__":
    unittest.main()

import unittest
from decimal import Decimal

from strategy_engine import AutonomousStrategy, atr, ema, market_structure, normalize_candles, rsi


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

    def test_market_structure_detects_higher_highs_higher_lows_and_bos(self):
        highs = [11, 12, 15, 13, 12, 14, 17, 15, 14, 16, 19, 18]
        lows =  [9, 10, 11, 9, 8, 10, 12, 11, 10, 12, 14, 13]
        closes = [10, 11, 14, 10, 9, 13, 16, 12, 11, 15, 18, 18]
        rows = []
        for i, (high, low, close) in enumerate(zip(highs, lows, closes)):
            rows.append({"date": f"2026-02-{i+1:02d}", "open": str(close),
                         "high": str(high), "low": str(low),
                         "close": str(close), "volume": "10"})
        result = market_structure(normalize_candles(rows))
        self.assertEqual(result["swing_high_pattern"], "HH")
        self.assertEqual(result["swing_low_pattern"], "HL")
        self.assertEqual(result["structure_bias"], "BULLISH")
        self.assertTrue(result["bullish_bos"])
        self.assertFalse(result["bearish_bos"])

    def test_market_structure_reports_bullish_liquidity_sweep(self):
        highs = [11, 12, 15, 13, 12, 14, 17, 15, 14, 16, 17, 16]
        lows =  [9, 10, 11, 9, 8, 10, 12, 11, 10, 12, 14, 9]
        closes = [10, 11, 14, 10, 9, 13, 16, 12, 11, 15, 16, 11]
        rows = []
        for i, (high, low, close) in enumerate(zip(highs, lows, closes)):
            rows.append({"date": f"2026-03-{i+1:02d}", "open": str(close),
                         "high": str(high), "low": str(low),
                         "close": str(close), "volume": "10"})
        result = market_structure(normalize_candles(rows))
        self.assertTrue(result["bullish_liquidity_sweep"])
        self.assertFalse(result["bearish_liquidity_sweep"])

if __name__ == "__main__":
    unittest.main()

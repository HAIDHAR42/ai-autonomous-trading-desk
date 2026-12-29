
import unittest
from decimal import Decimal

from trade_agent import TradeAgent


class TestTradeAgent(unittest.TestCase):

    def setUp(self):
        self.agent = TradeAgent()

    def test_open_long_trade(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG", "2", "100"
        )

        self.assertEqual(trade.status, "OPEN")
        self.assertEqual(trade.quantity, Decimal("2"))

    def test_open_short_trade(self):
        trade = self.agent.open_trade(
            "EURUSD", "FOREX", "SHORT", "1", "1.10"
        )

        self.assertEqual(trade.side, "SHORT")
        self.assertEqual(trade.status, "OPEN")

    def test_long_profit(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG", "2", "100"
        )

        pnl = self.agent.calculate_pnl(trade, "110")
        self.assertEqual(pnl, Decimal("20"))

    def test_short_profit(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "SHORT", "2", "100"
        )

        pnl = self.agent.calculate_pnl(trade, "90")
        self.assertEqual(pnl, Decimal("20"))

    def test_partial_close(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG", "2", "100"
        )

        result = self.agent.close_trade(
            trade.trade_id, "110", quantity="1"
        )

        self.assertEqual(
            result["remaining_quantity"], "1"
        )
        self.assertEqual(result["realized_pnl"], "10")
        self.assertEqual(trade.status, "OPEN")

    def test_full_close(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG", "2", "100"
        )

        result = self.agent.close_trade(
            trade.trade_id, "110"
        )

        self.assertEqual(result["realized_pnl"], "20")
        self.assertEqual(trade.status, "CLOSED")

    def test_stop_loss_closes_long(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG",
            "1", "100", stop_loss="95"
        )

        results = self.agent.update_market_price(
            "BTCUSD", "CRYPTO", "94"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["reason"], "STOP_LOSS")
        self.assertEqual(trade.status, "CLOSED")

    def test_take_profit_closes_short(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "SHORT",
            "1", "100", take_profit="90"
        )

        results = self.agent.update_market_price(
            "BTCUSD", "CRYPTO", "89"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["reason"], "TAKE_PROFIT")
        self.assertEqual(trade.status, "CLOSED")

    def test_real_trades_are_blocked(self):
        with self.assertRaises(PermissionError):
            self.agent.open_trade(
                "BTCUSD", "CRYPTO", "LONG",
                "1", "100", account_mode="REAL"
            )

    def test_invalid_stop_loss_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.open_trade(
                "BTCUSD", "CRYPTO", "LONG",
                "1", "100", stop_loss="105"
            )

    def test_demo_and_real_records_are_separate(self):
        trade = self.agent.open_trade(
            "BTCUSD", "CRYPTO", "LONG", "1", "100"
        )

        self.assertEqual(trade.account_mode, "DEMO")
        self.assertEqual(
            len(self.agent.get_open_trades("DEMO")), 1
        )
        self.assertEqual(
            len(self.agent.get_open_trades("REAL")), 0
        )


if __name__ == "__main__":
    unittest.main()
    

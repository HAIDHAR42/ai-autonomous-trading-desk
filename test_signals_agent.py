import unittest

from agents.signals_agent import SignalsAgent


class TestSignalsAgent(unittest.TestCase):

    def setUp(self):
        self.agent = SignalsAgent()

    def test_generate_and_retrieve_signal(self):
        signal = self.agent.generate_signal(
            "BTCUSD", "CRYPTO", "BUY", "100",
            stop_loss="95", take_profit="110",
            confidence=80, reason="Test signal",
        )
        self.assertEqual(signal.symbol, "BTCUSD")
        self.assertIs(self.agent.get_signal("BTCUSD", "CRYPTO"), signal)

    def test_same_symbol_is_separated_by_market(self):
        crypto = self.agent.generate_signal(
            "BTCUSD", "CRYPTO", "BUY", "100",
            stop_loss="95", take_profit="110", confidence=80,
        )
        forex = self.agent.generate_signal(
            "BTCUSD", "FOREX", "SELL", "100",
            stop_loss="105", take_profit="90", confidence=75,
        )
        self.assertIs(self.agent.get_signal("BTCUSD", "CRYPTO"), crypto)
        self.assertIs(self.agent.get_signal("BTCUSD", "FOREX"), forex)

    def test_invalid_buy_stop_loss_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.generate_signal(
                "BTCUSD", "CRYPTO", "BUY", "100",
                stop_loss="105", confidence=80,
            )

    def test_invalid_confidence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.generate_signal(
                "BTCUSD", "CRYPTO", "BUY", "100", confidence=101,
            )

    def test_get_all_signals(self):
        self.agent.generate_signal(
            "BTCUSD", "CRYPTO", "HOLD", "100", confidence=50,
        )
        self.assertEqual(len(self.agent.get_all_signals()), 1)


if __name__ == "__main__":
    unittest.main()

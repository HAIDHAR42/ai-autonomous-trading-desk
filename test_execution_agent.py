
import unittest
from decimal import Decimal

from execution_agent import ExecutionAgent


class TestExecutionAgent(unittest.TestCase):

    def setUp(self):
        self.agent = ExecutionAgent(demo_balance=Decimal("10000"))

    def test_long_profit(self):
        self.agent.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "OPEN", "2", "100"
        )
        order = self.agent.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "CLOSE", "2", "110"
        )

        self.assertEqual(order.realized_pnl, Decimal("20"))
        self.assertEqual(self.agent.get_balance(), Decimal("10020"))
        self.assertEqual(len(self.agent.get_positions()), 0)

    def test_short_profit(self):
        self.agent.execute_order(
            "EURUSD", "FOREX", "SHORT", "OPEN", "2", "100"
        )
        order = self.agent.execute_order(
            "EURUSD", "FOREX", "SHORT", "CLOSE", "2", "90"
        )

        self.assertEqual(order.realized_pnl, Decimal("20"))
        self.assertEqual(self.agent.get_balance(), Decimal("10020"))

    def test_short_loss(self):
        self.agent.execute_order(
            "EURUSD", "FOREX", "SHORT", "OPEN", "2", "100"
        )
        order = self.agent.execute_order(
            "EURUSD", "FOREX", "SHORT", "CLOSE", "2", "110"
        )

        self.assertEqual(order.realized_pnl, Decimal("-20"))
        self.assertEqual(self.agent.get_balance(), Decimal("9980"))

    def test_partial_close(self):
        self.agent.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "OPEN", "2", "100"
        )
        self.agent.execute_order(
            "BTCUSD", "CRYPTO", "LONG", "CLOSE", "1", "110"
        )

        positions = self.agent.get_positions()
        self.assertEqual(len(positions), 1)
        self.assertEqual(positions[0].quantity, Decimal("1"))
        self.assertEqual(
            positions[0].reserved_collateral, Decimal("100")
        )

    def test_real_orders_are_blocked(self):
        with self.assertRaises(PermissionError):
            self.agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "1", "100",
                account_mode="REAL"
            )

        self.assertEqual(len(self.agent.get_orders("REAL")), 0)

    def test_insufficient_balance_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "200", "100"
            )


if __name__ == "__main__":
    unittest.main()
    

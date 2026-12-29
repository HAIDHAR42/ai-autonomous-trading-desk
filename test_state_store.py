import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from execution_agent import ExecutionAgent
from state_store import PaperStateStore


class TestPaperStateStore(unittest.TestCase):
    def test_round_trip_restores_demo_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(Path(folder) / "paper.json")
            original = ExecutionAgent(Decimal("10000"))
            original.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "0.5", "200"
            )
            original.execute_order(
                "ETHUSD", "CRYPTO", "SHORT", "OPEN", "1", "100"
            )
            store.save(original)

            restored = ExecutionAgent(Decimal("1"))
            self.assertTrue(store.load(restored))
            self.assertEqual(
                restored.get_balance("DEMO"),
                original.get_balance("DEMO"),
            )
            self.assertEqual(len(restored.get_positions("DEMO")), 2)
            self.assertEqual(len(restored.get_orders("DEMO")), 2)
            self.assertEqual(
                restored.get_positions("DEMO")[0].quantity,
                Decimal("0.5"),
            )

    def test_execution_agent_auto_saves_when_store_is_attached(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(Path(folder) / "paper.json")
            agent = ExecutionAgent(Decimal("10000"))
            agent.state_store = store
            agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "1", "100"
            )

            restored = ExecutionAgent(Decimal("1"))
            self.assertTrue(store.load(restored))
            self.assertEqual(len(restored.get_orders("DEMO")), 1)
            self.assertEqual(len(restored.get_positions("DEMO")), 1)

    def test_missing_file_returns_false(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(Path(folder) / "missing.json")
            self.assertFalse(store.load(ExecutionAgent()))

    def test_invalid_file_does_not_mutate_agent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "paper.json"
            path.write_text(json.dumps({
                "version": 1,
                "account_mode": "REAL",
                "balance": "999999",
                "realized_pnl": "0",
                "positions": [],
                "orders": [],
            }), encoding="utf-8")

            agent = ExecutionAgent(Decimal("10000"))
            store = PaperStateStore(path)
            with self.assertRaises(ValueError):
                store.load(agent)
            self.assertEqual(agent.get_balance("DEMO"), Decimal("10000"))

    def test_real_account_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(Path(folder) / "paper.json")
            agent = ExecutionAgent(Decimal("10000"), Decimal("77"))
            agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "1", "100"
            )
            store.save(agent)

            restored = ExecutionAgent(Decimal("1"), Decimal("77"))
            store.load(restored)
            self.assertEqual(restored.get_balance("REAL"), Decimal("77"))
            self.assertEqual(restored.get_orders("REAL"), [])

    def test_corrupt_json_raises_without_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "paper.json"
            path.write_text("{broken", encoding="utf-8")
            agent = ExecutionAgent(Decimal("10000"))
            with self.assertRaises(json.JSONDecodeError):
                PaperStateStore(path).load(agent)
            self.assertEqual(agent.get_balance("DEMO"), Decimal("10000"))


if __name__ == "__main__":
    unittest.main()

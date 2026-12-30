import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from execution_agent import ExecutionAgent
from state_store import PaperStateStore
from orders_agent import OrdersAgent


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
            brain = type("Brain", (), {})()
            brain.decisions = [{"symbol": "BTCUSD", "decision": "BUY"}]
            brain.get_decisions = lambda: brain.decisions
            requests = OrdersAgent()
            requests.prepare_order({
                "symbol": "BTCUSD",
                "market": "CRYPTO",
                "decision": "BUY",
                "approved": True,
                "risk_approved": True,
                "account_mode": "DEMO",
                "entry_price": "100",
                "position_size": "1",
                "stop_loss": "95",
                "take_profit": "110",
                "timestamp": "2026-12-30T12:00:00+00:00",
            })
            store.save(agent, ai_brain=brain, orders_agent=requests)
            agent.state_store = store
            agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "1", "100"
            )

            restored = ExecutionAgent(Decimal("1"))
            restored_brain = type("Brain", (), {"decisions": []})()
            restored_brain.get_decisions = lambda: restored_brain.decisions
            restored_requests = OrdersAgent()
            self.assertTrue(store.load(
                restored,
                ai_brain=restored_brain,
                orders_agent=restored_requests,
            ))
            self.assertEqual(len(restored.get_orders("DEMO")), 1)
            self.assertEqual(len(restored.get_positions("DEMO")), 1)
            self.assertEqual(len(restored_brain.decisions), 1)
            self.assertEqual(len(restored_requests.get_requests()), 1)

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

    def test_round_trip_restores_ai_decisions_and_prepared_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(Path(folder) / "paper.json")
            original = ExecutionAgent(Decimal("10000"))
            brain = type("Brain", (), {})()
            brain.decisions = [{
                "symbol": "BTCUSD",
                "market": "CRYPTO",
                "decision": "BUY",
                "timestamp": "2026-12-30T12:00:00+00:00",
                "entry_price": "100",
                "position_size": "0.5",
                "approved": True,
            }]
            brain.get_decisions = lambda: brain.decisions
            requests = OrdersAgent()
            requests.prepare_order({
                "symbol": "BTCUSD",
                "market": "CRYPTO",
                "decision": "BUY",
                "approved": True,
                "risk_approved": True,
                "account_mode": "DEMO",
                "entry_price": "100",
                "position_size": "0.5",
                "stop_loss": "95",
                "take_profit": "110",
                "timestamp": "2026-12-30T12:00:00+00:00",
            })
            store.save(original, ai_brain=brain, orders_agent=requests)

            restored = ExecutionAgent(Decimal("1"))
            restored_brain = type("Brain", (), {"decisions": []})()
            restored_brain.get_decisions = lambda: restored_brain.decisions
            restored_requests = OrdersAgent()
            self.assertTrue(store.load(
                restored,
                ai_brain=restored_brain,
                orders_agent=restored_requests,
            ))
            self.assertEqual(len(restored_brain.decisions), 1)
            self.assertEqual(restored_brain.decisions[0]["symbol"], "BTCUSD")
            self.assertEqual(len(restored_requests.get_requests()), 1)
            self.assertEqual(
                restored_requests.get_latest_request().status,
                "READY_FOR_DEMO_REVIEW",
            )
            self.assertFalse(restored.real_trading_enabled)

    def test_non_demo_request_is_rejected_on_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "paper.json"
            path.write_text(json.dumps({
                "version": 1,
                "account_mode": "DEMO",
                "balance": "10000",
                "realized_pnl": "0",
                "positions": [],
                "orders": [],
                "order_requests": [{
                    "order_id": "bad",
                    "symbol": "BTCUSD",
                    "market": "CRYPTO",
                    "side": "LONG",
                    "quantity": "1",
                    "order_type": "MARKET_PAPER",
                    "reference_price": "100",
                    "stop_loss": "95",
                    "take_profit": "110",
                    "account_mode": "REAL",
                    "status": "READY_FOR_DEMO_REVIEW",
                    "created_at": "2026-12-30T12:00:00+00:00",
                }],
            }), encoding="utf-8")
            agent = ExecutionAgent(Decimal("10000"))
            with self.assertRaises(ValueError):
                PaperStateStore(path).load(agent)
            self.assertEqual(agent.get_balance("DEMO"), Decimal("10000"))


if __name__ == "__main__":
    unittest.main()

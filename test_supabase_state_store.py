import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock, patch

from execution_agent import ExecutionAgent
from state_store import PaperStateStore


class TestSupabasePaperStateStore(unittest.TestCase):
    def test_save_upserts_only_demo_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PaperStateStore(
                Path(folder) / "paper.json",
                supabase_url="https://example.supabase.co",
                supabase_service_role_key="test-service-role",
            )
            agent = ExecutionAgent(Decimal("10000"))
            agent.execute_order(
                "BTCUSD", "CRYPTO", "LONG", "OPEN", "0.1", "50000"
            )

            response = Mock()
            response.raise_for_status = Mock()
            with patch("state_store.requests.post", return_value=response) as post:
                store.save(agent)

            self.assertEqual(post.call_count, 1)
            args, kwargs = post.call_args
            self.assertEqual(
                args[0],
                "https://example.supabase.co/rest/v1/paper_trading_state",
            )
            self.assertEqual(kwargs["json"]["id"], "demo")
            self.assertEqual(kwargs["json"]["payload"]["account_mode"], "DEMO")
            self.assertEqual(len(kwargs["json"]["payload"]["positions"]), 1)
            self.assertEqual(
                kwargs["headers"]["Authorization"],
                "Bearer test-service-role",
            )
            self.assertIsNone(store.remote_error)

    def test_load_prefers_remote_demo_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            local = PaperStateStore(Path(folder) / "paper.json")
            original = ExecutionAgent(Decimal("10000"))
            original.execute_order(
                "ETHUSD", "CRYPTO", "SHORT", "OPEN", "0.2", "2000"
            )
            local.save(original)
            payload = json.loads(
                (Path(folder) / "paper.json").read_text(encoding="utf-8")
            )

            remote = PaperStateStore(
                Path(folder) / "remote-copy.json",
                supabase_url="https://example.supabase.co",
                supabase_service_role_key="test-service-role",
            )
            get_response = Mock()
            get_response.json.return_value = [{"payload": payload}]
            get_response.raise_for_status = Mock()
            post_response = Mock()
            post_response.raise_for_status = Mock()

            restored = ExecutionAgent(Decimal("1"))
            with patch("state_store.requests.get", return_value=get_response):
                with patch("state_store.requests.post", return_value=post_response):
                    self.assertTrue(remote.load(restored))

            self.assertEqual(
                restored.get_balance("DEMO"),
                original.get_balance("DEMO"),
            )
            self.assertEqual(len(restored.get_positions("DEMO")), 1)
            self.assertEqual(restored.get_positions("DEMO")[0].symbol, "ETHUSD")
            self.assertFalse(restored.real_trading_enabled)

    def test_remote_storage_requires_both_secrets(self):
        store = PaperStateStore(
            supabase_url="https://example.supabase.co",
            supabase_service_role_key="",
        )
        self.assertFalse(store.remote_enabled)


if __name__ == "__main__":
    unittest.main()

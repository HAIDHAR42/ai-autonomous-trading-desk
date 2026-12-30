"""
Local persistence for the DEMO paper-trading ledger.

Only DEMO balances, positions, and paper orders are stored.
REAL account state is deliberately excluded.
Writes use a temporary file and atomic replace to reduce partial-write risk.
"""

import json
import os

import requests
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from execution_agent import ExecutionAgent, Order, Position
from orders_agent import OrderRequest


class PaperStateStore:
    VERSION = 1

    def __init__(
        self,
        path=".data/paper_trading_state.json",
        supabase_url=None,
        supabase_service_role_key=None,
    ):
        self.path = Path(path)
        self.supabase_url = (supabase_url or os.getenv("SUPABASE_URL", "")).rstrip("/")
        self.supabase_service_role_key = (
            supabase_service_role_key
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
        )
        # Streamlit Community Cloud secrets are not guaranteed to be exported
        # as environment variables, so read them server-side as a fallback.
        try:
            import streamlit as st
            self.supabase_url = (
                self.supabase_url or str(st.secrets.get("SUPABASE_URL", "")).strip()
            ).rstrip("/")
            self.supabase_service_role_key = (
                self.supabase_service_role_key
                or str(st.secrets.get("SUPABASE_SERVICE_ROLE_KEY", "")).strip()
            )
        except Exception:
            pass
        self.remote_enabled = bool(
            self.supabase_url and self.supabase_service_role_key
        )
        self.remote_error = None
        self.remote_last_success = None

    def _remote_headers(self):
        return {
            "apikey": self.supabase_service_role_key,
            "Authorization": f"Bearer {self.supabase_service_role_key}",
            "Content-Type": "application/json",
        }

    def _load_remote_payload(self):
        if not self.remote_enabled:
            return None
        response = requests.get(
            f"{self.supabase_url}/rest/v1/paper_trading_state",
            params={"id": "eq.demo", "select": "payload"},
            headers=self._remote_headers(),
            timeout=12,
        )
        response.raise_for_status()
        rows = response.json()
        if not rows:
            self.remote_error = None
            return None
        payload = rows[0].get("payload")
        if not isinstance(payload, dict):
            raise ValueError("Supabase returned an invalid DEMO state payload.")
        self.remote_error = None
        self.remote_last_success = "load"
        return payload

    def _save_remote_payload(self, payload):
        if not self.remote_enabled:
            return
        response = requests.post(
            f"{self.supabase_url}/rest/v1/paper_trading_state",
            params={"on_conflict": "id"},
            headers={
                **self._remote_headers(),
                "Prefer": "resolution=merge-duplicates,return=minimal",
            },
            json={"id": "demo", "payload": payload},
            timeout=12,
        )
        response.raise_for_status()
        self.remote_error = None
        self.remote_last_success = "save"

    def save(
        self,
        execution_agent: ExecutionAgent,
        ai_brain=None,
        orders_agent=None,
    ) -> None:
        positions = [
            {
                "symbol": p.symbol,
                "market": p.market,
                "side": p.side,
                "quantity": str(p.quantity),
                "average_entry": str(p.average_entry),
                "reserved_collateral": str(p.reserved_collateral),
            }
            for p in execution_agent.get_positions("DEMO")
        ]

        orders = [
            {
                "order_id": o.order_id,
                "symbol": o.symbol,
                "market": o.market,
                "side": o.side,
                "action": o.action,
                "quantity": str(o.quantity),
                "price": str(o.price),
                "account_mode": "DEMO",
                "status": o.status,
                "timestamp": o.timestamp.isoformat(),
                "realized_pnl": str(o.realized_pnl),
                "message": o.message,
            }
            for o in execution_agent.get_orders("DEMO")
        ]

        # Ledger-only autosaves must preserve extended dashboard history.
        previous = {}
        if (ai_brain is None or orders_agent is None) and self.path.exists():
            try:
                with self.path.open("r", encoding="utf-8") as handle:
                    candidate = json.load(handle)
                if candidate.get("version") == self.VERSION and candidate.get("account_mode") == "DEMO":
                    previous = candidate
            except (OSError, json.JSONDecodeError, AttributeError):
                previous = {}

        payload = {
            "version": self.VERSION,
            "account_mode": "DEMO",
            "balance": str(execution_agent.get_balance("DEMO")),
            "realized_pnl": str(execution_agent.realized_pnl["DEMO"]),
            "positions": positions,
            "orders": orders,
            "ai_decisions": ai_brain.get_decisions() if ai_brain is not None else previous.get("ai_decisions", []),
            "order_requests": ([
                {
                    "order_id": r.order_id,
                    "symbol": r.symbol,
                    "market": r.market,
                    "side": r.side,
                    "quantity": str(r.quantity),
                    "order_type": r.order_type,
                    "reference_price": str(r.reference_price),
                    "stop_loss": str(r.stop_loss) if r.stop_loss is not None else None,
                    "take_profit": str(r.take_profit) if r.take_profit is not None else None,
                    "account_mode": "DEMO",
                    "status": r.status,
                    "created_at": r.created_at.isoformat(),
                    "source": r.source,
                    "message": r.message,
                }
                for r in orders_agent.get_requests()
                ] if orders_agent is not None else previous.get("order_requests", [])
            ),
        }

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")

        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, default=str)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary.exists():
                temporary.unlink()

        # Keep a durable Supabase copy in addition to the local recovery copy.
        # Only the DEMO payload above is uploaded; REAL balances are excluded.
        if self.remote_enabled:
            try:
                self._save_remote_payload(payload)
            except Exception as exc:
                self.remote_error = f"{type(exc).__name__}: {exc}"

    def load(
        self,
        execution_agent: ExecutionAgent,
        ai_brain=None,
        orders_agent=None,
    ) -> bool:
        payload = None
        if self.remote_enabled:
            try:
                payload = self._load_remote_payload()
            except Exception as exc:
                self.remote_error = f"{type(exc).__name__}: {exc}"

        # Supabase is authoritative when configured and a row exists.
        # A local copy remains a recovery fallback if the remote is unavailable.
        if payload is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, default=str)
        elif not self.path.exists():
            return False

        if payload is None:
            with self.path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)

        if payload.get("version") != self.VERSION:
            raise ValueError("Unsupported paper state file version.")
        if payload.get("account_mode") != "DEMO":
            raise ValueError("Only DEMO paper state can be restored.")

        balance = Decimal(payload["balance"])
        realized_pnl = Decimal(payload["realized_pnl"])
        if not balance.is_finite() or balance < 0:
            raise ValueError("Invalid saved DEMO balance.")
        if not realized_pnl.is_finite():
            raise ValueError("Invalid saved realized P&L.")

        restored_positions = {}
        for item in payload.get("positions", []):
            position = Position(
                symbol=item["symbol"],
                market=item["market"],
                side=item["side"],
                quantity=Decimal(item["quantity"]),
                average_entry=Decimal(item["average_entry"]),
                reserved_collateral=Decimal(item["reserved_collateral"]),
            )
            if (
                position.market not in ("CRYPTO", "FOREX")
                or position.side not in ("LONG", "SHORT")
                or position.quantity <= 0
                or position.average_entry <= 0
                or position.reserved_collateral < 0
                or not all(v.is_finite() for v in (
                    position.quantity,
                    position.average_entry,
                    position.reserved_collateral,
                ))
            ):
                raise ValueError("Invalid saved DEMO position.")
            key = (position.market, position.symbol, position.side)
            if key in restored_positions:
                raise ValueError("Duplicate saved DEMO position.")
            restored_positions[key] = position

        restored_orders = []
        for item in payload.get("orders", []):
            if item.get("account_mode") != "DEMO":
                raise ValueError("Non-DEMO order found in paper state.")
            order = Order(
                order_id=item["order_id"],
                symbol=item["symbol"],
                market=item["market"],
                side=item["side"],
                action=item["action"],
                quantity=Decimal(item["quantity"]),
                price=Decimal(item["price"]),
                account_mode="DEMO",
                status=item["status"],
                timestamp=datetime.fromisoformat(item["timestamp"]),
                realized_pnl=Decimal(item["realized_pnl"]),
                message=item.get("message", ""),
            )
            if (
                order.market not in ("CRYPTO", "FOREX")
                or order.side not in ("LONG", "SHORT")
                or order.action not in ("OPEN", "CLOSE")
                or order.quantity <= 0
                or order.price <= 0
                or not all(v.is_finite() for v in (
                    order.quantity, order.price, order.realized_pnl
                ))
            ):
                raise ValueError("Invalid saved DEMO order.")
            restored_orders.append(order)

        restored_requests = []
        for item in payload.get("order_requests", []):
            if item.get("account_mode") != "DEMO":
                raise ValueError("Non-DEMO request found in paper state.")
            request = OrderRequest(
                order_id=item["order_id"],
                symbol=item["symbol"],
                market=item["market"],
                side=item["side"],
                quantity=Decimal(item["quantity"]),
                order_type=item["order_type"],
                reference_price=Decimal(item["reference_price"]),
                stop_loss=Decimal(item["stop_loss"]) if item.get("stop_loss") is not None else None,
                take_profit=Decimal(item["take_profit"]) if item.get("take_profit") is not None else None,
                account_mode="DEMO",
                status=item["status"],
                created_at=datetime.fromisoformat(item["created_at"]),
                source=item.get("source", "CENTRAL_AI_BRAIN"),
                message=item.get("message", ""),
            )
            if (
                request.market not in ("CRYPTO", "FOREX")
                or request.side not in ("LONG", "SHORT")
                or request.quantity <= 0
                or request.reference_price <= 0
                or not request.quantity.is_finite()
                or not request.reference_price.is_finite()
                or request.status not in ("READY_FOR_DEMO_REVIEW", "CANCELLED")
            ):
                raise ValueError("Invalid saved DEMO order request.")
            restored_requests.append(request)

        restored_decisions = payload.get("ai_decisions", [])
        if not isinstance(restored_decisions, list) or not all(
            isinstance(item, dict) for item in restored_decisions
        ):
            raise ValueError("Invalid saved AI decision history.")

        # Apply state only after the complete file has passed validation.
        execution_agent.balances["DEMO"] = balance
        execution_agent.realized_pnl["DEMO"] = realized_pnl
        execution_agent.positions["DEMO"] = restored_positions
        execution_agent.orders["DEMO"] = restored_orders
        execution_agent.real_trading_enabled = False
        if ai_brain is not None:
            ai_brain.decisions = restored_decisions
        if orders_agent is not None:
            orders_agent.requests = restored_requests
            orders_agent._decision_keys = {
                "|".join((
                    str(item.get("symbol", "")),
                    str(item.get("market", "")),
                    str(item.get("decision", "")),
                    str(item.get("timestamp", "")),
                    str(item.get("entry_price", "")),
                    str(item.get("position_size", "")),
                ))
                for item in restored_decisions
                if item.get("decision") in ("BUY", "SELL")
            }

        # Migrate a valid local-only state to Supabase on first configured run,
        # and refresh the local recovery copy from the validated remote payload.
        if self.remote_enabled:
            try:
                self._save_remote_payload(payload)
            except Exception as exc:
                self.remote_error = f"{type(exc).__name__}: {exc}"
        return True

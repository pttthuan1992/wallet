import unittest
from dataclasses import replace
from decimal import Decimal
from unittest.mock import patch

import httpx
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from errors.exceptions import register_exception_handlers
from models.wallet_models import Transfer, Wallet
from repository.database import get_db
from routers.demo_wallet_chat import router, selections, token_hash


class LocalDatabase:
    """Run the actual SQL against isolated SQLite data without another dependency."""

    def __init__(self, session):
        self.session = session

    async def get(self, model, key):
        return self.session.get(model, key)

    async def execute(self, statement):
        return self.session.execute(statement)


class DemoWalletChatTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        setting = patch.dict("os.environ", {"ADMIN_DEMO_MODE": "true"})
        setting.start()
        self.addCleanup(setting.stop)
        provider = patch("chatbot.AsyncOpenAI")
        self.provider = provider.start()
        self.addCleanup(provider.stop)
        selections.clear()
        self.addCleanup(selections.clear)
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Wallet.__table__.create(engine)
        Transfer.__table__.create(engine)
        self.db = Session(engine)
        self.addCleanup(self.db.close)
        self.db.add_all([
            Wallet(id=1, user_id="100000000001", balance=Decimal("1250.35")),
            Wallet(id=2, user_id="100000000002", balance=Decimal("999.99")),
            Wallet(id=3, user_id="100000000003", balance=Decimal("0")),
            Transfer(
                transfer_id="incoming", from_wallet_id=2, to_wallet_id=1,
                amount=Decimal("100.25"), status="completed",
            ),
            Transfer(
                transfer_id="outgoing", from_wallet_id=1, to_wallet_id=2,
                amount=Decimal("20.10"), status="completed",
            ),
            Transfer(
                transfer_id="pending", from_wallet_id=1, to_wallet_id=2,
                amount=Decimal("500"), status="pending",
            ),
            Transfer(
                transfer_id="unrelated", from_wallet_id=2, to_wallet_id=3,
                amount=Decimal("50"), status="completed",
            ),
        ])
        self.db.commit()
        app = FastAPI()
        app.include_router(router)
        register_exception_handlers(app)

        async def local_db():
            yield LocalDatabase(self.db)

        app.dependency_overrides[get_db] = local_db
        self.app = app
        self.http = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1234)),
            base_url="http://localhost",
        )
        self.addAsyncCleanup(self.http.aclose)

    async def select(self, user_id="100000000001", wallet_id=1):
        response = await self.http.post(
            "/demo/wallet-chat/selection",
            json={"user_id": user_id, "wallet_id": wallet_id},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["cache-control"], "no-store")
        return response.json()["token"]

    async def query(self, token, action):
        return await self.http.post(
            "/demo/wallet-chat/query",
            json={"action": action},
            headers={"Authorization": f"Bearer {token}"},
        )

    async def test_each_selection_gets_a_different_scoped_token(self):
        first = await self.select()
        second = await self.select("100000000002", 2)
        third = await self.select()
        self.assertEqual(len({first, second, third}), 3)
        self.assertNotIn(first, selections)
        balance = await self.query(first, "balance")
        self.assertEqual(balance.json()["balance"], "1250.35")
        self.assertEqual(balance.json()["source"], "local_database")
        self.assertEqual(balance.headers["cache-control"], "no-store")
        other = await self.query(second, "balance")
        self.assertEqual(other.json()["balance"], "999.99")
        self.provider.assert_not_called()

    async def test_summary_filters_wallet_and_completed_status(self):
        token = await self.select()
        response = await self.query(token, "transfers")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {
            "source": "local_database",
            "wallet_id": 1,
            "currency": "VND",
            "transfer_count": 2,
            "incoming": "100.25",
            "outgoing": "20.10",
            "net": "80.15",
        })
        self.db.query(Transfer).delete()
        self.db.commit()
        empty = await self.query(token, "transfers")
        self.assertEqual(empty.json()["transfer_count"], 0)
        self.assertEqual(Decimal(empty.json()["net"]), Decimal("0"))
        self.provider.assert_not_called()

    async def test_rejects_wallet_override_and_mismatched_selection(self):
        mismatch = await self.http.post(
            "/demo/wallet-chat/selection",
            json={"user_id": "100000000001", "wallet_id": 2},
        )
        self.assertEqual(mismatch.status_code, 404)
        token = await self.select()
        override = await self.http.post(
            "/demo/wallet-chat/query",
            json={"action": "balance", "wallet_id": 2},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(override.status_code, 422)
        self.db.get(Wallet, 1).user_id = "100000000002"
        self.db.commit()
        changed_owner = await self.query(token, "balance")
        self.assertEqual(changed_owner.status_code, 404)

    async def test_expired_unknown_and_revoked_tokens_fail(self):
        missing = await self.http.post(
            "/demo/wallet-chat/query", json={"action": "balance"},
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual((await self.query("unknown", "balance")).status_code, 401)
        token = await self.select()
        key = token_hash(f"Bearer {token}")
        selections[key] = replace(selections[key], expires_at=0)
        self.assertEqual((await self.query(token, "balance")).status_code, 401)
        self.assertNotIn(key, selections)
        token = await self.select()
        revoked = await self.http.delete(
            "/demo/wallet-chat/selection",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(revoked.status_code, 204)
        self.assertEqual((await self.query(token, "balance")).status_code, 401)

    async def test_requires_explicit_mode_and_local_request(self):
        with patch.dict("os.environ", {"ADMIN_DEMO_MODE": "false"}):
            disabled = await self.http.post(
                "/demo/wallet-chat/selection",
                json={"user_id": "100000000001", "wallet_id": 1},
            )
        self.assertEqual(disabled.status_code, 403)
        for headers in (
            {"Origin": "https://evil.example"},
            {"Origin": "null"},
            {"Host": "evil.example"},
            {"Origin": "http://["},
        ):
            response = await self.http.post(
                "/demo/wallet-chat/selection",
                json={"user_id": "100000000001", "wallet_id": 1},
                headers=headers,
            )
            self.assertEqual(response.status_code, 403)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app, client=("192.0.2.1", 1234)),
            base_url="http://localhost",
        ) as remote:
            response = await remote.post(
                "/demo/wallet-chat/selection",
                json={"user_id": "100000000001", "wallet_id": 1},
            )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()

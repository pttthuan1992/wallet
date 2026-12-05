import asyncio
import os
import unittest
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from errors.exceptions import register_exception_handlers
from models.user_models import Base, User
from models.wallet_models import Transfer, TransferAttempt, Wallet
from repository.database import get_db
from routers.transfers import router


@unittest.skipUnless(os.getenv("REVIEW_TEST_DATABASE_URL"), "isolated PostgreSQL test database not configured")
class TransferReviewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        url = os.environ["REVIEW_TEST_DATABASE_URL"]
        self.schema = "review_test_" + uuid4().hex
        self.admin_engine = create_async_engine(url)
        async with self.admin_engine.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{self.schema}"'))
        self.engine = create_async_engine(url, connect_args={"server_settings": {"search_path": self.schema}})
        async with self.engine.begin() as conn:
            await conn.execute(text("CREATE SEQUENCE user_id_seq START 100000000000"))
            await conn.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        async with self.sessions.begin() as session:
            session.add_all([User(id="1", name="One"), User(id="2", name="Two")])
            await session.flush()
            session.add_all([
                Wallet(id=1, user_id="1", balance=Decimal("2000000000")),
                Wallet(id=2, user_id="2", balance=Decimal("0")),
            ])
        self.patcher = patch("services.transfer_service.async_session", self.sessions)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        async def db_override():
            async with self.sessions() as session:
                yield session

        app = FastAPI()
        register_exception_handlers(app)
        app.include_router(router)
        app.dependency_overrides[get_db] = db_override
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        await self.engine.dispose()
        async with self.admin_engine.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))
        await self.admin_engine.dispose()

    async def balances(self):
        async with self.sessions() as session:
            wallets = (await session.execute(select(Wallet).order_by(Wallet.id))).scalars().all()
            return [wallet.balance for wallet in wallets]

    async def send(self, transfer_id, amount=1):
        return await self.client.post("/transfer", json={
            "from_wallet_id": 1, "to_wallet_id": 2, "amount": amount, "transfer_id": transfer_id,
        })

    async def test_invalid_requests_count_and_approval_moves_money_once(self):
        for _ in range(4):
            response = await self.client.post("/transfer", json={"from_wallet_id": "1", "amount": "invalid"})
            self.assertEqual(response.status_code, 422)
        response = await self.send("frequency")
        self.assertEqual(response.json()["status"], "pending_review")
        self.assertEqual(await self.balances(), [Decimal("2000000000"), Decimal("0")])
        pending = await self.client.get("/transfers/pending")
        self.assertEqual(len(pending.json()), 1)
        self.assertIn("5 outgoing attempts", pending.json()[0]["review_reason"])
        approved = await self.client.post("/transfers/frequency/review", json={"action": "approve"})
        self.assertEqual(approved.json()["status"], "completed")
        self.assertEqual(await self.balances(), [Decimal("1999999999"), Decimal("1")])
        repeated = await self.client.post("/transfers/frequency/review", json={"action": "approve"})
        self.assertEqual(repeated.status_code, 409)

    async def test_large_transfer_can_be_rejected(self):
        response = await self.send("large", 1000000000)
        self.assertEqual(response.json()["status"], "pending_review")
        rejected = await self.client.post("/transfers/large/review", json={"action": "reject"})
        self.assertEqual(rejected.json()["status"], "rejected")
        self.assertEqual(await self.balances(), [Decimal("2000000000"), Decimal("0")])

    async def test_concurrent_attempts_and_idempotent_replay(self):
        responses = await asyncio.gather(*(self.send(f"concurrent-{i}") for i in range(10)))
        self.assertTrue(all(response.status_code == 200 for response in responses))
        statuses = [response.json()["status"] for response in responses]
        self.assertEqual(statuses.count("completed"), 4)
        self.assertEqual(statuses.count("pending_review"), 6)
        replay = await self.send("concurrent-0")
        self.assertEqual(replay.status_code, 200)
        async with self.sessions() as session:
            attempts = (await session.execute(select(TransferAttempt))).scalars().all()
            transfers = (await session.execute(select(Transfer))).scalars().all()
            self.assertEqual(len(attempts), 11)
            self.assertEqual(len(transfers), 10)
        self.assertEqual(await self.balances(), [Decimal("1999999996"), Decimal("4")])

    async def test_approval_rechecks_balance(self):
        await self.send("held", 1000000000)
        async with self.sessions.begin() as session:
            wallet = await session.get(Wallet, 1)
            wallet.balance = Decimal("0")
        response = await self.client.post("/transfers/held/review", json={"action": "approve"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual((await self.client.get("/transfers/pending")).json()[0]["transfer_id"], "held")
        self.assertEqual(await self.balances(), [Decimal("0"), Decimal("0")])

    async def test_concurrent_review_cannot_spend_the_same_balance_twice(self):
        await self.send("held-1", 1000000000)
        await self.send("held-2", 1000000000)
        async with self.sessions.begin() as session:
            wallet = await session.get(Wallet, 1)
            wallet.balance = Decimal("1000000000")
        responses = await asyncio.gather(*(
            self.client.post(f"/transfers/{transfer_id}/review", json={"action": "approve"})
            for transfer_id in ("held-1", "held-2")
        ))
        self.assertEqual(sorted(response.status_code for response in responses), [200, 400])
        self.assertEqual(await self.balances(), [Decimal("0"), Decimal("1000000000")])

    async def test_replay_returns_original_details_without_second_transfer(self):
        first = await self.send("same-id", 1)
        second = await self.send("same-id", 2)
        self.assertEqual(first.json()["amount"], second.json()["amount"])
        self.assertEqual(await self.balances(), [Decimal("1999999999"), Decimal("1")])

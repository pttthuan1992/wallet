import asyncio
import os
import time
import unittest
from decimal import Decimal
from datetime import datetime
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
from routers.chat import router as chat_router
from routers.demo_wallet_chat import Selection, selections, token_hash, require_admin_demo
from models.assistant_models import DraftArguments, FraudArguments, MonthlyArguments, SearchArguments
from services.assistant_service import fraud_explanation, monthly_activity, prepare_draft, search_transfers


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
        app.include_router(chat_router)
        app.dependency_overrides[get_db] = db_override
        app.dependency_overrides[require_admin_demo] = lambda: None
        token = uuid4().hex
        key = token_hash(f"Bearer {token}")
        selections[key] = Selection(user_id="1", wallet_id=1, expires_at=time.monotonic() + 900)
        self.addCleanup(selections.pop, key, None)
        self.client = AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test",
            headers={"Authorization": f"Bearer {token}"},
        )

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

    async def seed_assistant_transfers(self):
        async with self.sessions.begin() as session:
            session.add(User(id="3", name="Two"))
            await session.flush()
            session.add(Wallet(id=3, user_id="3", balance=Decimal("0")))
            await session.flush()
            session.add_all([
                Transfer(transfer_id="november", from_wallet_id=1, to_wallet_id=2, amount=100,
                         status="completed", created_at=datetime(2026, 11, 30, 23, 59, 59), note="Bill", category="Bills"),
                Transfer(transfer_id="dec-out", from_wallet_id=1, to_wallet_id=2, amount=200,
                         status="completed", created_at=datetime(2026, 12, 1)),
                Transfer(transfer_id="dec-in", from_wallet_id=2, to_wallet_id=1, amount=50,
                         status="completed", created_at=datetime(2026, 12, 31, 23, 59, 59)),
                Transfer(transfer_id="hidden", from_wallet_id=2, to_wallet_id=3, amount=999,
                         status="completed", created_at=datetime(2026, 12, 1)),
                Transfer(transfer_id="flagged", from_wallet_id=1, to_wallet_id=2, amount=1000000000,
                         status="pending_review", review_reason="Amount >= 1,000,000,000 VND", created_at=datetime(2026, 12, 15)),
                Transfer(transfer_id="rejected", from_wallet_id=1, to_wallet_id=2, amount=300,
                         status="rejected", created_at=datetime(2026, 12, 3)),
            ])

    async def test_assistant_search_and_monthly_report_are_scoped_and_date_filtered(self):
        await self.seed_assistant_transfers()
        async with self.sessions() as session:
            result = await search_transfers(session, 1, SearchArguments(
                start_date="2026-12-01", end_date="2026-12-31", min_amount=50, max_amount=500,
                status="completed", recipient="Two",
            ))
            self.assertEqual({row.transfer_id for row in result.transfers}, {"dec-in", "dec-out"})
            no_match = await search_transfers(session, 1, SearchArguments(recipient="' OR 1=1 --"))
            self.assertEqual(no_match.transfers, [])
            monthly = await monthly_activity(session, 1, MonthlyArguments(month="2026-12"))
            self.assertEqual(monthly.current.transfer_count, 2)
            self.assertEqual(Decimal(monthly.current.incoming), Decimal("50"))
            self.assertEqual(Decimal(monthly.current.outgoing), Decimal("200"))
            self.assertEqual(Decimal(monthly.current.net), Decimal("-150"))
            self.assertEqual(monthly.previous.transfer_count, 1)

    async def test_drafts_do_not_move_money_and_fraud_explanations_do_not_cross_wallets(self):
        await self.seed_assistant_transfers()
        before = await self.balances()
        async with self.sessions() as session:
            ambiguous = await prepare_draft(session, 1, DraftArguments(recipient="Two", amount=1000))
            self.assertEqual(len(ambiguous.recipients), 2)
            exact = await prepare_draft(session, 1, DraftArguments(recipient="2", amount=1000, note="Lunch"))
            self.assertEqual([recipient.wallet_id for recipient in exact.recipients], [2])
            self.assertEqual(exact.note, "Lunch")
            explanation = await fraud_explanation(session, 1, FraudArguments(transfer_id="flagged"))
            self.assertIn("Funds have not moved", explanation.text)
            hidden = await fraud_explanation(session, 1, FraudArguments(transfer_id="hidden"))
            self.assertIsNone(hidden.transfer)
        self.assertEqual(await self.balances(), before)

    async def test_notes_categories_and_selected_wallet_category_correction(self):
        await self.seed_assistant_transfers()
        result = await self.client.post("/transfer", json={
            "from_wallet_id": 1, "to_wallet_id": 2, "amount": 1000, "transfer_id": "metadata",
            "note": "User reviewed description", "category": "Family",
        })
        self.assertEqual(result.status_code, 200)
        before = await self.balances()
        updated = await self.client.patch("/assistant/transfers/metadata/category", json={"category": "Reimbursement"})
        self.assertEqual(updated.status_code, 200)
        hidden = await self.client.patch("/assistant/transfers/hidden/category", json={"category": "Bills"})
        self.assertEqual(hidden.status_code, 404)
        history = (await self.client.get("/transfers/1")).json()
        saved = next(row for row in history if row["transfer_id"] == "metadata")
        self.assertEqual(saved["note"], "User reviewed description")
        self.assertEqual(saved["category"], "Reimbursement")
        self.assertEqual(await self.balances(), before)

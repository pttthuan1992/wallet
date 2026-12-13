import unittest
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from errors.exceptions import InsufficientBalance
from models.wallet_models import Transfer, TransferRequest, Wallet
from services.transfer_service import transfer_funds_service


def request(amount, transfer_id=None):
    return TransferRequest(from_wallet_id=1, to_wallet_id=2, amount=Decimal(amount), transfer_id=transfer_id)


class TransferFundsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.wallets = {1: Wallet(id=1, user_id="1", balance=Decimal("100")),
                        2: Wallet(id=2, user_id="2", balance=Decimal("0"))}
        self.session = AsyncMock()
        self.session.add = MagicMock()
        self.session.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        self.session.execute.return_value.scalars.return_value = list(self.wallets.values())
        factory = MagicMock()
        factory.return_value.__aenter__.return_value = self.session
        self.factory = factory
        self.producer = MagicMock(publish_message=AsyncMock(return_value=True))
        for p in (patch("services.transfer_service.async_session", factory),
                  patch("services.transfer_service.get_producer", AsyncMock(return_value=self.producer))):
            p.start()
            self.addCleanup(p.stop)

    async def test_saves_history_row_in_one_session_and_returns_it(self):
        result = await transfer_funds_service(request("30"))

        saved = self.session.add.call_args.args[0]
        self.assertIs(result, saved)
        self.assertIsInstance(saved, Transfer)
        self.assertEqual((saved.amount, saved.status), (Decimal("30"), "completed"))
        self.assertEqual(self.factory.call_count, 1)
        self.assertEqual((self.wallets[1].balance, self.wallets[2].balance), (Decimal("70"), Decimal("30")))
        self.producer.publish_message.assert_not_awaited()

    async def test_benchmark_bypasses_fraud_but_not_balance_checks(self):
        self.wallets[1].balance = Decimal("2000000000")
        await transfer_funds_service(request("1000000000"), attempts=5, check_fraud=False)
        self.assertEqual(self.session.add.call_args.args[0].status, "completed")
        with self.assertRaises(InsufficientBalance):
            await transfer_funds_service(request("1000000001"), attempts=5, check_fraud=False)

    async def test_known_error_raises_without_saving_or_dlq(self):
        with self.assertRaises(InsufficientBalance):
            await transfer_funds_service(request("100.01"))

        self.session.add.assert_not_called()
        self.session.commit.assert_not_awaited()
        self.producer.publish_message.assert_not_awaited()

    async def test_rejects_non_positive_amount(self):
        with self.assertRaises(HTTPException) as context:
            await transfer_funds_service(request("0.00"))

        self.assertEqual(context.exception.status_code, 400)

    async def test_commit_failure_goes_to_dlq_and_hides_db_error(self):
        self.session.commit.side_effect = ConnectionError("password=secret db down")

        with self.assertLogs("services.transfer_service", "ERROR") as logs:
            with self.assertRaises(HTTPException) as context:
                await transfer_funds_service(request("30"))

        queue, body = self.producer.publish_message.await_args.args
        self.assertEqual(queue, "transfers.dlq")
        self.assertEqual((body["from_wallet_id"], body["to_wallet_id"], body["amount"]), (1, 2, "30"))
        self.assertEqual(context.exception.status_code, 500)
        self.assertIn(body["transfer_id"], context.exception.detail)
        self.assertIn("queued for retry", context.exception.detail)
        self.assertNotIn("secret", context.exception.detail)
        self.assertIn("secret", "\n".join(logs.output))
        self.session.rollback.assert_awaited_once()

    async def test_reports_not_saved_when_dlq_publish_fails(self):
        self.session.commit.side_effect = RuntimeError("boom")
        self.producer.publish_message.return_value = False

        with self.assertLogs("services.transfer_service", "ERROR"):
            with self.assertRaises(HTTPException) as context:
                await transfer_funds_service(request("30"))

        self.assertIn("not saved", context.exception.detail)

    async def test_uses_client_transfer_id(self):
        self.assertEqual((await transfer_funds_service(request("30", "client-1"))).transfer_id, "client-1")

    async def test_existing_transfer_id_is_not_applied_again(self):
        existing = self.session.execute.return_value.scalar_one_or_none.return_value = MagicMock()

        self.assertIs(await transfer_funds_service(request("30", "client-1")), existing)
        self.session.add.assert_not_called()
        self.assertEqual(self.wallets[1].balance, Decimal("100"))

    async def test_concurrent_duplicate_returns_id_without_dlq(self):
        self.session.commit.side_effect = IntegrityError(
            "INSERT", {}, Exception('duplicate key value violates unique constraint "ix_transfers_transfer_id"')
        )

        self.assertIs(await transfer_funds_service(request("30", "client-1")),
                      self.session.execute.return_value.scalar_one.return_value)
        self.session.rollback.assert_awaited_once()
        self.producer.publish_message.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

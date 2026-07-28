import unittest
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from models.wallet_models import TransferRequest
from services.transfer_service import publish_transfer


class PublishTransferTests(unittest.IsolatedAsyncioTestCase):
    async def test_publishes_transfer_event(self):
        producer = AsyncMock()
        producer.publish_transfer_event.return_value = True
        transfer = TransferRequest(
            from_wallet_id=1,
            to_wallet_id=2,
            amount=Decimal("12.34"),
        )

        with patch(
            "services.transfer_service.get_producer",
            AsyncMock(return_value=producer),
        ):
            await publish_transfer(transfer)

        producer.publish_transfer_event.assert_awaited_once()
        kwargs = producer.publish_transfer_event.await_args.kwargs
        self.assertEqual(kwargs["from_wallet_id"], 1)
        self.assertEqual(kwargs["to_wallet_id"], 2)
        self.assertEqual(kwargs["amount"], 12.34)
        self.assertEqual(kwargs["status"], "pending")
        self.assertTrue(kwargs["transfer_id"])

    async def test_raises_for_same_wallet(self):
        transfer = TransferRequest(
            from_wallet_id=1,
            to_wallet_id=1,
            amount=Decimal("12.34"),
        )

        with self.assertRaises(HTTPException) as context:
            await publish_transfer(transfer)

        self.assertEqual(context.exception.status_code, 400)

    async def test_raises_for_non_positive_amount(self):
        transfer = TransferRequest(
            from_wallet_id=1,
            to_wallet_id=2,
            amount=Decimal("0.00"),
        )

        with self.assertRaises(HTTPException) as context:
            await publish_transfer(transfer)

        self.assertEqual(context.exception.status_code, 400)

    async def test_raises_when_queue_publish_fails(self):
        producer = AsyncMock()
        producer.publish_transfer_event.return_value = False
        transfer = TransferRequest(
            from_wallet_id=1,
            to_wallet_id=2,
            amount=Decimal("12.34"),
        )

        with patch(
            "services.transfer_service.get_producer",
            AsyncMock(return_value=producer),
        ):
            with self.assertRaises(HTTPException) as context:
                await publish_transfer(transfer)

        self.assertEqual(context.exception.status_code, 502)


if __name__ == "__main__":
    unittest.main()

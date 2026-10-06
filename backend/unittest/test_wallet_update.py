import unittest
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from models.wallet_models import WalletUpdate
from services.wallet_service import publish_create_wallet, publish_update_wallet


class PublishCreateWalletTests(unittest.IsolatedAsyncioTestCase):
    async def test_publishes_without_wallet_id(self):
        producer = AsyncMock()
        producer.publish_wallet_event.return_value = True

        with patch("services.wallet_service.get_existing_user_by_id", AsyncMock(return_value=object())), patch(
            "services.wallet_service.get_producer", AsyncMock(return_value=producer)
        ):
            await publish_create_wallet(user_id="100000000000", balance=Decimal("5"))

        producer.publish_wallet_event.assert_awaited_once_with(
            event_type="created",
            wallet_id=None,
            wallet_data={"user_id": "100000000000", "balance": 5.0},
        )

    async def test_raises_when_user_missing(self):
        with patch("services.wallet_service.get_existing_user_by_id", AsyncMock(return_value=None)):
            with self.assertRaises(HTTPException) as context:
                await publish_create_wallet(user_id="999999999999", balance=Decimal("5"))

        self.assertEqual(context.exception.status_code, 404)


class PublishUpdateWalletTests(unittest.IsolatedAsyncioTestCase):
    async def test_publishes_wallet_update_event(self):
        wallet = WalletUpdate(id=1, balance=Decimal("12.34"))
        producer = AsyncMock()
        producer.publish_wallet_event.return_value = True

        with patch(
            "services.wallet_service.get_existing_wallet_by_id",
            AsyncMock(return_value=object()),
        ):
            with patch(
                "services.wallet_service.get_producer",
                AsyncMock(return_value=producer),
            ):
                await publish_update_wallet(wallet)

        producer.publish_wallet_event.assert_awaited_once_with(
            event_type="updated",
            wallet_id=1,
            wallet_data={"balance": 12.34},
        )

    async def test_raises_when_wallet_is_missing(self):
        wallet = WalletUpdate(id=99, balance=Decimal("12.34"))

        with patch(
            "services.wallet_service.get_existing_wallet_by_id",
            AsyncMock(return_value=None),
        ):
            with self.assertRaises(HTTPException) as context:
                await publish_update_wallet(wallet)

        self.assertEqual(context.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()

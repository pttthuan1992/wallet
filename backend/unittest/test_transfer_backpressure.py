import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

import routers.transfers as transfers
from errors.exceptions import register_exception_handlers
from repository.database import get_db


class TransferBackpressureTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app = app = FastAPI()
        register_exception_handlers(app)
        app.include_router(transfers.router)
        app.dependency_overrides[get_db] = lambda: None
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addCleanup(setattr, transfers, "transfers_in_flight", 0)

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_rejects_with_503_when_full_without_touching_the_database(self):
        transfers.transfers_in_flight = transfers.MAX_TRANSFERS_IN_FLIGHT
        with patch("routers.transfers.record_transfer_attempt", AsyncMock()) as attempt:
            response = await self.client.post("/transfer", json={"from_wallet_id": 1})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers["retry-after"], "1")
        attempt.assert_not_awaited()

    async def test_releases_the_slot_after_a_failed_request(self):
        response = await self.client.post("/transfer", content=b"not json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(transfers.transfers_in_flight, 0)

    async def test_rejects_skip_fraud_from_non_loopback_client(self):
        transport = ASGITransport(app=self.app, client=("10.0.0.1", 1))
        async with AsyncClient(transport=transport, base_url="http://test") as remote:
            response = await remote.post("/transfer", json={}, headers={"X-Skip-Fraud": "1"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()

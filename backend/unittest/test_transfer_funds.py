import unittest
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from models.wallet_models import Transfer, Wallet
from services.transfer_service import transfer_funds_service


class TransferFundsTests(unittest.IsolatedAsyncioTestCase):
    async def test_saves_history_row_with_balances(self):
        wallets = {1: Wallet(id=1, user_id="1", balance=Decimal("100")),
                   2: Wallet(id=2, user_id="2", balance=Decimal("0"))}
        session = AsyncMock()
        session.add = MagicMock()
        session.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        session.get.side_effect = lambda model, wid: wallets[wid]
        factory = MagicMock()
        factory.return_value.__aenter__.return_value = session

        with patch("services.transfer_service.async_session", factory):
            ok = await transfer_funds_service(1, 2, Decimal("30"), "t1")

        self.assertTrue(ok)
        saved = session.add.call_args.args[0]
        self.assertIsInstance(saved, Transfer)
        self.assertEqual((saved.transfer_id, saved.amount, saved.status), ("t1", Decimal("30"), "completed"))
        self.assertEqual((wallets[1].balance, wallets[2].balance), (Decimal("70"), Decimal("30")))


if __name__ == "__main__":
    unittest.main()

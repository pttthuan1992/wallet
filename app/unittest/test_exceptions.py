import unittest

from app.errors.exceptions import InvalidTransfer, UserAlreadyExists, UserNotFound, WalletNotFound


class ExceptionDefaultsTests(unittest.TestCase):
    def test_user_exception_defaults(self):
        exc = UserNotFound(7)
        self.assertEqual(exc.status_code, 404)
        self.assertEqual(exc.detail, "User with ID 7 not found!")

    def test_user_exception_allows_custom_message(self):
        exc = UserAlreadyExists("alice", "Custom user error")
        self.assertEqual(exc.status_code, 409)
        self.assertEqual(exc.detail, "Custom user error")

    def test_wallet_exception_without_id_uses_generic_message(self):
        exc = WalletNotFound()
        self.assertEqual(exc.status_code, 404)
        self.assertEqual(exc.detail, "Wallet not found!")

    def test_transfer_exception_allows_default_or_custom_message(self):
        default_exc = InvalidTransfer()
        custom_exc = InvalidTransfer("Transfer is frozen")
        self.assertEqual(default_exc.status_code, 400)
        self.assertEqual(default_exc.detail, "Invalid transfer request")
        self.assertEqual(custom_exc.detail, "Transfer is frozen")


if __name__ == "__main__":
    unittest.main()

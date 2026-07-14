import unittest

from exception_handlers import message_from_detail


class MessageFromDetailTests(unittest.TestCase):
    def test_returns_validation_message(self):
        self.assertEqual(
            message_from_detail([{"msg": "String should have at least 3 characters"}]),
            "String should have at least 3 characters",
        )
        self.assertEqual(message_from_detail("User not found"), "User not found")


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from models.user_models import UserRequest
from services.user_service import (
    publish_create_user,
    publish_delete_users,
    publish_update_user,
)


class PublishUserTests(unittest.IsolatedAsyncioTestCase):
    async def test_publish_create_user_happy_case(self):
        producer = AsyncMock()
        producer.publish_user_event.return_value = True

        with patch(
            "services.user_service.get_existing_user_by_name",
            AsyncMock(return_value=None),
        ):
            with patch(
                "services.user_service.get_producer",
                AsyncMock(return_value=producer),
            ):
                await publish_create_user("alice")

        producer.publish_user_event.assert_awaited_once_with(
            event_type="created",
            user_id=None,
            user_data={"username": "alice"},
        )

    async def test_publish_create_user_raises_for_existing_user(self):
        with patch(
            "services.user_service.get_existing_user_by_name",
            AsyncMock(return_value=object()),
        ):
            with self.assertRaises(HTTPException) as context:
                await publish_create_user("alice")

        self.assertEqual(context.exception.status_code, 409)

    async def test_publish_update_user_happy_case(self):
        producer = AsyncMock()
        producer.publish_user_event.return_value = True
        user = UserRequest(id="100000000001", name="alice")

        with patch(
            "services.user_service.get_existing_user_by_id",
            AsyncMock(return_value=object()),
        ):
            with patch(
                "services.user_service.get_existing_user_by_name",
                AsyncMock(return_value=None),
            ):
                with patch(
                    "services.user_service.get_producer",
                    AsyncMock(return_value=producer),
                ):
                    await publish_update_user(user)

        producer.publish_user_event.assert_awaited_once_with(
            event_type="updated",
            user_id="100000000001",
            user_data={"username": "alice"},
        )

    async def test_publish_update_user_raises_when_user_not_found(self):
        user = UserRequest(id="100000000099", name="alice")
        with patch(
            "services.user_service.get_existing_user_by_id",
            AsyncMock(return_value=None),
        ):
            with self.assertRaises(HTTPException) as context:
                await publish_update_user(user)

        self.assertEqual(context.exception.status_code, 404)

    async def test_publish_update_user_raises_when_name_exists(self):
        user = UserRequest(id="100000000001", name="alice")
        with patch(
            "services.user_service.get_existing_user_by_id",
            AsyncMock(return_value=object()),
        ):
            with patch(
                "services.user_service.get_existing_user_by_name",
                AsyncMock(return_value=object()),
            ):
                with self.assertRaises(HTTPException) as context:
                    await publish_update_user(user)

        self.assertEqual(context.exception.status_code, 409)

    async def test_publish_delete_users_edge_empty_list(self):
        producer = AsyncMock()
        with patch(
            "services.user_service.get_producer",
            AsyncMock(return_value=producer),
        ):
            await publish_delete_users([])

        producer.publish_user_event.assert_not_called()

    async def test_publish_delete_users_raises_on_queue_failure(self):
        producer = AsyncMock()
        producer.publish_user_event.side_effect = [True, False]
        with patch(
            "services.user_service.get_producer",
            AsyncMock(return_value=producer),
        ):
            with self.assertRaises(HTTPException) as context:
                await publish_delete_users([1, 2])

        self.assertEqual(context.exception.status_code, 502)


if __name__ == "__main__":
    unittest.main()

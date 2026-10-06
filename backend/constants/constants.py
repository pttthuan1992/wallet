"""Shared string constants for application errors and messages."""

# User errors
USER_NOT_FOUND = "User not found!"
USER_NOT_FOUND_WITH_ID = "User with ID {user_id} not found!"
USER_ALREADY_EXISTS = "User already exists!"
USER_ALREADY_EXISTS_WITH_NAME = "User {username} already exists!"

# Wallet errors
WALLET_NOT_FOUND = "Wallet not found!"
WALLET_NOT_FOUND_WITH_ID = "Wallet with ID {wallet_id} not found!"

# Transfer errors
TRANSFER_AMOUNT_MUST_BE_POSITIVE = "Transfer amount must be positive"
INVALID_TRANSFER_REQUEST = "Invalid transfer request"
SAME_WALLET_TRANSFER = "Cannot transfer to the same wallet"
INSUFFICIENT_BALANCE = "Insufficient balance"

# Queue errors
FAILED_TO_QUEUE_EVENT = "Failed to queue event"
FAILED_TO_QUEUE_CREATE_USER_EVENT = "Failed to queue create-user event"
FAILED_TO_QUEUE_UPDATE_EVENT_FOR_USER = "Failed to queue update event for user {user_id}"
FAILED_TO_QUEUE_DELETE_EVENT_FOR_USER = "Failed to queue delete event for user {user_id}"
FAILED_TO_QUEUE_CREATE_WALLET_EVENT = "Failed to queue create wallet event for user {user_id}"
FAILED_TO_QUEUE_UPDATE_EVENT_FOR_WALLET = "Failed to queue update event for wallet {wallet_id}"
FAILED_TO_QUEUE_DELETE_EVENT_FOR_WALLET = "Failed to queue delete event for wallet {wallet_id}"
FAILED_TO_QUEUE_TRANSFER_EVENT = "Failed to queue transfer event"

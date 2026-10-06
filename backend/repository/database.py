# database.py
import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker,
                                    create_async_engine)

DATABASE_URL_ASYNC = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:W%40llet2026@localhost:5432/wallet")


engine_async = create_async_engine(
    DATABASE_URL_ASYNC,
    echo=False,
)

async_session = async_sessionmaker(engine_async, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

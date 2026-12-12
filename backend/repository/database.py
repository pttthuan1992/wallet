# database.py
import os
from pathlib import Path
from typing import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker,
                                    create_async_engine)

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL_ASYNC = os.getenv("DATABASE_URL") or URL.create(
    "postgresql+asyncpg",
    username="postgres",
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", "5433")),
    database="wallet",
)


engine_async = create_async_engine(
    DATABASE_URL_ASYNC,
    echo=False,
)

async_session = async_sessionmaker(engine_async, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

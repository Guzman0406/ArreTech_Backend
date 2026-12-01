import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import engine


@pytest.fixture
async def db():
    async with engine.connect() as connection:
        async with connection.begin() as transaction:
            session = AsyncSession(
                bind=connection,
                join_transaction_mode="create_savepoint",
                expire_on_commit=False,
            )
            try:
                yield session
            finally:
                await session.close()
                await transaction.rollback()
    await engine.dispose()
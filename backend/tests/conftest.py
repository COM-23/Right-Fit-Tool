import pytest_asyncio
from app.core.database import engine, Base
import app.models  # noqa: F401


@pytest_asyncio.fixture(scope="function", autouse=True)
async def initialize_test_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

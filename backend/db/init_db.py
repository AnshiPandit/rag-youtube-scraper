from backend.db.database import engine, Base
from backend.db import models  # import so SQLAlchemy registers the models
import asyncio

async def init():
    async with engine.begin() as conn:
        # Enable pgvector extension first — must exist before Vector columns work
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        # Create all tables defined in models.py
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully.")

if __name__ == "__main__":
    from sqlalchemy import text
    asyncio.run(init())
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
# the "+asyncpg" part tells SQLAlchemy to use the async driver
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set — add it to .env")

engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",  # set SQL_ECHO=true to log every query
    pool_size=5,     # keep 5 connections open at all times
    max_overflow=10  # allow up to 10 extra connections under heavy load
)

# This is a factory — calling SessionLocal() gives you one DB session
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

# Base class that all your database models will inherit from
class Base(DeclarativeBase):
    pass

# Dependency — FastAPI will call this to give each request its own DB session
async def get_db():
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
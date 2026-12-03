from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from arq import create_pool
from arq.connections import RedisSettings
from backend.api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # runs once when the server starts: open a connection pool to Redis
    app.state.redis = await create_pool(RedisSettings())
    yield
    # runs once when the server stops
    await app.state.redis.close()


app = FastAPI(title="RAG YouTube Scraper", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
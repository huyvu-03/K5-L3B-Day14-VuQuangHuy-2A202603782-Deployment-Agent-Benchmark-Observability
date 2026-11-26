"""Production AI agent with a Redis-backed request policy."""
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from redis import RedisError

from utils.mock_llm import ask as llm_ask

from .auth import verify_api_key
from .config import settings
from .cost_guard import check_budget, record_cost
from .rate_limiter import check_rate_limit
from .redis_client import r, redis_healthy

logger = logging.getLogger("day14.agent")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())
logger.propagate = False


def log(event: str, **fields) -> None:
    logger.info(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "event": event, **fields}))


@asynccontextmanager
async def lifespan(app: FastAPI):
    log("startup", environment=settings.environment)
    try:
        yield
    finally:
        r.close()
        log("shutdown")


app = FastAPI(title="Production AI Agent", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


@app.middleware("http")
async def log_request(request: Request, call_next):
    started = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        log("request", path=request.url.path, status=status, ms=round((perf_counter() - started) * 1000, 1))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    if not redis_healthy():
        raise HTTPException(status_code=503, detail="Redis unavailable")
    return {"status": "ready"}


@app.post("/ask")
def ask(body: AskRequest, api_key: str = Depends(verify_api_key)):
    try:
        check_rate_limit(api_key)
        budget_key = check_budget()
        answer = llm_ask(body.question)
        record_cost(len(body.question.split()) * 2, len(answer.split()) * 2, budget_key)
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="Redis unavailable") from exc
    return {"question": body.question, "answer": answer}

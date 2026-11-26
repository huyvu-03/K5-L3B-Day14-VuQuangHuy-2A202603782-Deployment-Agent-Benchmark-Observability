"""Track the agent's daily mock LLM spending in Redis."""
from datetime import datetime, timezone

from fastapi import HTTPException

from .config import settings
from .redis_client import r

PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def check_budget() -> str:
    """Check spending and return the UTC day key for recording this request."""
    key = f"day14:budget:{datetime.now(timezone.utc).date().isoformat()}"
    if float(r.get(key) or 0) >= settings.daily_budget_usd:
        raise HTTPException(status_code=402, detail="Daily budget exceeded")
    return key


def record_cost(input_tokens: int, output_tokens: int, budget_key: str) -> float:
    cost = (input_tokens * PRICE_INPUT_PER_1K + output_tokens * PRICE_OUTPUT_PER_1K) / 1000
    with r.pipeline() as transaction:
        transaction.incrbyfloat(budget_key, cost)
        transaction.expire(budget_key, 172800)
        transaction.execute()
    return cost

from datetime import datetime, timezone
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, Field, field_validator

MAX_AMOUNT_CENTS = 100_000_000_000

app = FastAPI(title="Account statement")


class Transaction(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    posted_at: AwareDatetime
    amount_cents: int = Field(strict=True, ge=-MAX_AMOUNT_CENTS, le=MAX_AMOUNT_CENTS)
    description: str = Field(default="", max_length=140)

    @field_validator("posted_at")
    @classmethod
    def normalize_to_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @field_validator("amount_cents")
    @classmethod
    def reject_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("amount_cents must not be zero")
        return value


class StatementLine(Transaction):
    balance_cents: int


class Statement(BaseModel):
    account_id: str
    lines: list[StatementLine]
    next_cursor: str | None


# Exercise storage: one in-memory ledger per account, keyed by transaction id.
ledgers: dict[str, dict[str, Transaction]] = {}


def encode_cursor(last: Transaction) -> str:
    return last.posted_at.isoformat().replace("+00:00", "Z")


def decode_cursor(cursor: str) -> datetime:
    try:
        position = datetime.fromisoformat(cursor)
    except ValueError:
        position = None
    if position is None or position.tzinfo is None:
        raise HTTPException(status_code=400, detail="Invalid cursor")
    return position


@app.post("/accounts/{account_id}/transactions", status_code=201)
def post_transaction(account_id: str, transaction: Transaction) -> Transaction:
    ledger = ledgers.setdefault(account_id, {})
    if transaction.id in ledger:
        raise HTTPException(status_code=409, detail="Transaction already posted")
    ledger[transaction.id] = transaction
    return transaction


@app.get("/accounts/{account_id}/statement")
def read_statement(
    account_id: str,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: str | None = None,
) -> Statement:
    remaining = sorted(
        ledgers.get(account_id, {}).values(),
        key=lambda transaction: (transaction.posted_at, transaction.id),
    )

    balance = 0
    if cursor is not None:
        position = decode_cursor(cursor)
        # Carry the balance forward so a page does not depend on earlier responses.
        balance = sum(t.amount_cents for t in remaining if t.posted_at <= position)
        remaining = [t for t in remaining if t.posted_at > position]

    page = remaining[:limit]
    lines = []
    for transaction in page:
        balance += transaction.amount_cents
        lines.append(StatementLine(**transaction.model_dump(), balance_cents=balance))

    has_more = len(remaining) > len(page)
    return Statement(
        account_id=account_id,
        lines=lines,
        next_cursor=encode_cursor(page[-1]) if has_more else None,
    )

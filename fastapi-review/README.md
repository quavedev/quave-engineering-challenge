# Python backend review — account statement

The banking team wants a paginated statement for a customer account. A coding agent produced the FastAPI service in `app.py` and the tests in `test_app.py`. Review that proposed change against the product contract below.

## Product contract

### Posting a transaction

`POST /accounts/{account_id}/transactions` records one ledger entry and answers `201` with the stored entry.

- `id`: 1–64 characters from `A–Z a–z 0–9 _ -`, unique within the account. Posting an id that the account already has answers `409` and changes nothing.
- `posted_at`: ISO 8601 timestamp with an explicit UTC offset or `Z`. It is stored and returned as the same instant in UTC.
- `amount_cents`: non-zero integer; positive for credits, negative for debits, at most 100,000,000,000 in absolute value.
- `description`: optional text of up to 140 characters, default empty.

Transactions can arrive in any order, and upstream systems often post several entries with the same `posted_at`.

### Reading the statement

`GET /accounts/{account_id}/statement` answers `200` with:

```json
{
  "account_id": "acct-1",
  "lines": [
    {"id": "salary", "posted_at": "2025-03-01T08:00:00Z", "amount_cents": 500000, "description": "", "balance_cents": 500000}
  ],
  "next_cursor": null
}
```

- Statement order is oldest `posted_at` first; entries at the same instant are ordered by `id` (plain string comparison).
- Every account opens at zero. `balance_cents` is the account balance right after that line: the sum of `amount_cents` of that line and every line before it in statement order, whichever page they are on.
- `limit` (1–200, default 50) is the maximum number of lines in a response. Values outside that range answer `422`.
- `next_cursor` is `null` when the statement has no further lines. Otherwise it is an opaque string that the client sends back as `cursor` to get the lines that follow. Clients must not interpret it, so its format is yours to choose. A cursor the service cannot understand answers `400`.
- A client that starts without a cursor and keeps following `next_cursor` until it is `null`, while no new transactions are posted, receives every transaction of the account exactly once, in statement order, with correct balances. The `limit` may differ between requests.
- An account with no transactions has an empty statement.

Storage is an in-memory dictionary to keep the exercise small. Persistence, authentication and concurrent writers are out of scope.

## Getting started

From this directory, using Python 3.12 and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --frozen
uv run --frozen pytest -q
```

To try the API locally, run `uv run --frozen uvicorn app:app` and open `http://127.0.0.1:8000/docs`.

## Your assignment

Use your preferred coding agent to review the proposed change, and check what it tells you before you rely on it.

1. Find and reproduce what you consider the most important correctness problem with respect to the contract.
2. Make a focused fix and add deterministic regression tests. Keep the HTTP routes and response shape; the service must stay importable as `app.app`.
3. Add `REVIEW.md` to this directory covering the impact, your evidence, the decisions you made, how you verified the agent's suggestions, and anything you left unfinished.
4. Record a walkthrough in English of up to 10 minutes.

Allow around 60 minutes after setup. Submit your patch and video privately, following the instructions in the PR.

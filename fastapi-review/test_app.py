from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


@pytest.fixture
def account():
    return f"acct-{uuid4().hex}"


def post(account, id, posted_at, amount_cents, **extra):
    body = {"id": id, "posted_at": posted_at, "amount_cents": amount_cents, **extra}
    return client.post(f"/accounts/{account}/transactions", json=body)


def statement(account, **params):
    response = client.get(f"/accounts/{account}/statement", params=params)
    assert response.status_code == 200
    return response.json()


def test_statement_is_ordered_with_a_running_balance(account):
    assert post(account, "rent", "2025-03-03T09:00:00Z", -120_000, description="Rent").status_code == 201
    assert post(account, "salary", "2025-03-01T08:00:00Z", 500_000).status_code == 201
    assert post(account, "coffee", "2025-03-02T07:15:00-03:00", -450).status_code == 201

    assert statement(account) == {
        "account_id": account,
        "lines": [
            {"id": "salary", "posted_at": "2025-03-01T08:00:00Z", "amount_cents": 500_000, "description": "", "balance_cents": 500_000},
            {"id": "coffee", "posted_at": "2025-03-02T10:15:00Z", "amount_cents": -450, "description": "", "balance_cents": 499_550},
            {"id": "rent", "posted_at": "2025-03-03T09:00:00Z", "amount_cents": -120_000, "description": "Rent", "balance_cents": 379_550},
        ],
        "next_cursor": None,
    }


def test_account_without_transactions_has_an_empty_statement(account):
    assert statement(account) == {"account_id": account, "lines": [], "next_cursor": None}


def test_pages_continue_the_running_balance(account):
    for day in range(1, 6):
        post(account, f"tx-{day}", f"2025-04-0{day}T12:00:00Z", day * 100)

    first = statement(account, limit=2)
    second = statement(account, limit=2, cursor=first["next_cursor"])
    third = statement(account, limit=2, cursor=second["next_cursor"])

    assert [(line["id"], line["balance_cents"]) for line in first["lines"]] == [("tx-1", 100), ("tx-2", 300)]
    assert [(line["id"], line["balance_cents"]) for line in second["lines"]] == [("tx-3", 600), ("tx-4", 1000)]
    assert [(line["id"], line["balance_cents"]) for line in third["lines"]] == [("tx-5", 1500)]
    assert third["next_cursor"] is None


def test_last_full_page_has_no_cursor(account):
    post(account, "a", "2025-04-01T12:00:00Z", 100)
    post(account, "b", "2025-04-02T12:00:00Z", 100)

    assert statement(account, limit=2)["next_cursor"] is None


def test_accounts_are_isolated(account):
    other = f"{account}-other"
    post(account, "a", "2025-04-01T12:00:00Z", 100)
    post(other, "a", "2025-04-01T12:00:00Z", 999)

    assert [line["balance_cents"] for line in statement(account)["lines"]] == [100]


def test_duplicate_transaction_id_is_rejected(account):
    assert post(account, "a", "2025-04-01T12:00:00Z", 100).status_code == 201
    assert post(account, "a", "2025-04-02T12:00:00Z", 200).status_code == 409
    assert [line["amount_cents"] for line in statement(account)["lines"]] == [100]


@pytest.mark.parametrize(
    "body",
    [
        {"id": "a", "posted_at": "2025-04-01T12:00:00", "amount_cents": 100},
        {"id": "a", "posted_at": "2025-04-01T12:00:00Z", "amount_cents": 0},
        {"id": "a", "posted_at": "2025-04-01T12:00:00Z", "amount_cents": 1.5},
        {"id": "not valid", "posted_at": "2025-04-01T12:00:00Z", "amount_cents": 100},
    ],
)
def test_invalid_transactions_are_rejected(account, body):
    assert client.post(f"/accounts/{account}/transactions", json=body).status_code == 422


@pytest.mark.parametrize("limit", [0, 201])
def test_limit_is_bounded(account, limit):
    assert client.get(f"/accounts/{account}/statement", params={"limit": limit}).status_code == 422


def test_malformed_cursor_is_rejected(account):
    assert client.get(f"/accounts/{account}/statement", params={"cursor": "nonsense"}).status_code == 400

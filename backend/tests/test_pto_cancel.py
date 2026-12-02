"""Tests for DELETE /api/v1/pto/requests/{request_id} (employee cancellation)."""

from datetime import date
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.main import app
from app.models import PTOBalance, PTORequest, User


@pytest.fixture()
def org(db_session: Session) -> dict[str, User | PTORequest]:
    manager = User(
        name="Alice Manager",
        email="alice@example.com",
        password_hash="x",
        role="manager",
    )
    db_session.add(manager)
    db_session.flush()

    bob = User(
        name="Bob Employee",
        email="bob@example.com",
        password_hash="x",
        role="employee",
        manager_id=manager.employee_id,
    )
    carol = User(
        name="Carol Employee",
        email="carol@example.com",
        password_hash="x",
        role="employee",
        manager_id=manager.employee_id,
    )
    db_session.add_all([bob, carol])
    db_session.flush()

    db_session.add_all(
        [
            PTOBalance(
                employee_id=bob.employee_id,
                total_hours=120,
                used_hours=40,
                pending_hours=16,
            ),
            PTOBalance(
                employee_id=carol.employee_id,
                total_hours=120,
                used_hours=0,
                pending_hours=24,
            ),
        ]
    )

    bob_pending = PTORequest(
        employee_id=bob.employee_id,
        start_date=date(2026, 12, 7),
        end_date=date(2026, 12, 8),
        hours=16,
        reason="Personal days",
        status="pending",
        rule_flags=[],
    )
    bob_approved = PTORequest(
        employee_id=bob.employee_id,
        start_date=date(2026, 10, 12),
        end_date=date(2026, 10, 16),
        hours=40,
        reason="Fall break",
        status="approved",
        rule_flags=[],
        reviewed_by=manager.employee_id,
    )
    bob_denied = PTORequest(
        employee_id=bob.employee_id,
        start_date=date(2026, 12, 21),
        end_date=date(2026, 12, 22),
        hours=16,
        reason="Holiday travel",
        status="denied",
        rule_flags=[],
        reviewed_by=manager.employee_id,
    )
    carol_pending = PTORequest(
        employee_id=carol.employee_id,
        start_date=date(2026, 12, 14),
        end_date=date(2026, 12, 16),
        hours=24,
        reason="Winter trip",
        status="pending",
        rule_flags=[],
    )
    db_session.add_all([bob_pending, bob_approved, bob_denied, carol_pending])
    db_session.commit()

    return {
        "manager": manager,
        "bob": bob,
        "carol": carol,
        "bob_pending": bob_pending,
        "bob_approved": bob_approved,
        "bob_denied": bob_denied,
        "carol_pending": carol_pending,
    }


@pytest.fixture()
def client_as(db_session: Session):
    def _make_client(user: User) -> TestClient:
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[get_current_user] = lambda: user
        return TestClient(app)

    yield _make_client
    app.dependency_overrides.clear()


def test_employee_cancels_own_pending_request_returns_hours(
    client_as, db_session: Session, org
):
    bob = org["bob"]
    req = org["bob_pending"]

    response = client_as(bob).delete(f"/api/v1/pto/requests/{req.request_id}")

    assert response.status_code == 204
    assert response.content == b""

    db_session.expire_all()
    assert db_session.get(PTORequest, req.request_id) is None

    # Bob had total=120, used=40, pending=16 -> pending drops to 0, available rises to 80
    balance = db_session.get(PTOBalance, bob.employee_id)
    assert balance.used_hours == 40
    assert balance.pending_hours == 0
    assert balance.available_hours == 80


def test_employee_cannot_cancel_another_employees_request_returns_403(
    client_as, db_session: Session, org
):
    bob = org["bob"]
    carol = org["carol"]
    carol_req = org["carol_pending"]

    response = client_as(bob).delete(f"/api/v1/pto/requests/{carol_req.request_id}")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"

    db_session.expire_all()
    assert db_session.get(PTORequest, carol_req.request_id) is not None
    assert db_session.get(PTOBalance, carol.employee_id).pending_hours == 24


def test_manager_cannot_cancel_employees_request_returns_403(
    client_as, db_session: Session, org
):
    manager = org["manager"]
    bob_req = org["bob_pending"]

    response = client_as(manager).delete(f"/api/v1/pto/requests/{bob_req.request_id}")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"

    db_session.expire_all()
    assert db_session.get(PTORequest, bob_req.request_id) is not None


@pytest.mark.parametrize("request_key", ["bob_approved", "bob_denied"])
def test_cannot_cancel_already_decided_request_returns_409(
    client_as, db_session: Session, org, request_key: str
):
    bob = org["bob"]
    decided_req = org[request_key]

    response = client_as(bob).delete(f"/api/v1/pto/requests/{decided_req.request_id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_DECIDED"

    db_session.expire_all()
    assert db_session.get(PTORequest, decided_req.request_id) is not None
    balance = db_session.get(PTOBalance, bob.employee_id)
    assert balance.used_hours == 40
    assert balance.pending_hours == 16


def test_cancel_nonexistent_request_returns_404(client_as, org):
    response = client_as(org["bob"]).delete("/api/v1/pto/requests/99999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "REQUEST_NOT_FOUND"


def test_cancel_requires_login_returns_401(db_session: Session, org):
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        req = org["bob_pending"]
        response = TestClient(app).delete(f"/api/v1/pto/requests/{req.request_id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
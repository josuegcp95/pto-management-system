"""Tests for the annual PTO reset and 40-hour carryover (scripts/annual_reset.py)."""

from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.models import PTOBalance, User
from scripts.annual_reset import reset_balances

JAN_1_2027 = date(2027, 1, 1)


def make_balance(
    db: Session, email: str, total: int, used: int, pending: int = 0, year: int = 2026
) -> PTOBalance:
    user = User(name=email, email=email, password_hash="x", role="employee")
    db.add(user)
    db.flush()
    balance = PTOBalance(
        employee_id=user.employee_id,
        total_hours=total,
        used_hours=used,
        pending_hours=pending,
        balance_year=year,
    )
    db.add(balance)
    db.commit()
    return balance


@pytest.mark.parametrize(
    ("used", "expected_carryover", "expected_expired"),
    [
        (100, 20, 0),   # 20 unused: all of it carries over
        (80, 40, 0),    # exactly 40 unused: all of it carries over
        (40, 40, 40),   # 80 unused: 40 carry over, 40 expire
        (120, 0, 0),    # nothing left
    ],
)
def test_carryover_is_capped_at_40_hours(
    db_session: Session, used: int, expected_carryover: int, expected_expired: int
):
    balance = make_balance(db_session, "bob@example.com", total=120, used=used)

    [result] = reset_balances(db_session, 2027, today=JAN_1_2027)

    assert result.carryover_hours == expected_carryover
    assert result.expired_hours == expected_expired
    assert balance.total_hours == 120 + expected_carryover
    assert balance.used_hours == 0
    assert balance.balance_year == 2027


def test_pending_hours_stay_pending(db_session: Session):
    balance = make_balance(db_session, "bob@example.com", total=120, used=40, pending=24)

    reset_balances(db_session, 2027, today=JAN_1_2027)

    # 80 unused -> 40 carry over; the 24 pending hours are still reserved.
    assert balance.total_hours == 160
    assert balance.pending_hours == 24
    assert balance.available_hours == 136


def test_running_twice_does_not_double_apply(db_session: Session):
    balance = make_balance(db_session, "bob@example.com", total=120, used=40)

    first = reset_balances(db_session, 2027, today=JAN_1_2027)
    db_session.commit()
    second = reset_balances(db_session, 2027, today=JAN_1_2027)

    assert len(first) == 1
    assert second == []
    assert balance.total_hours == 160


def test_balances_already_on_new_year_are_skipped(db_session: Session):
    old = make_balance(db_session, "bob@example.com", total=120, used=40, year=2026)
    current = make_balance(db_session, "carol@example.com", total=140, used=10, year=2027)

    results = reset_balances(db_session, 2027, today=JAN_1_2027)

    assert [r.employee_id for r in results] == [old.employee_id]
    assert current.total_hours == 140
    assert current.used_hours == 10


def test_cannot_start_a_future_year(db_session: Session):
    make_balance(db_session, "bob@example.com", total=120, used=40)

    with pytest.raises(ValueError, match="before it begins"):
        reset_balances(db_session, 2027, today=date(2026, 12, 31))


def test_dry_run_can_be_rolled_back(db_session: Session):
    balance = make_balance(db_session, "bob@example.com", total=120, used=40)

    reset_balances(db_session, 2027, today=JAN_1_2027)
    db_session.rollback()
    db_session.refresh(balance)

    assert balance.total_hours == 120
    assert balance.used_hours == 40
    assert balance.balance_year == 2026


def test_new_balances_default_to_the_current_year(db_session: Session):
    user = User(name="Dana", email="dana@example.com", password_hash="x", role="employee")
    db_session.add(user)
    db_session.flush()
    balance = PTOBalance(employee_id=user.employee_id, total_hours=120)
    db_session.add(balance)
    db_session.commit()

    assert balance.balance_year == date.today().year

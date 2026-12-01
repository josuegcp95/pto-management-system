"""Start a new PTO year: reset balances and apply the 40-hour carryover.

Policy (pto_policy.md):
- Section 2: every employee receives 120 hours on January 1.
- Section 8: up to 40 unused hours carry over; anything above 40 expires.

Unused hours are hours not yet approved (total - used). Pending requests stay
pending and are charged against the new balance when approved, as Section 2
says hours are deducted at the moment of approval.

Safe to run more than once: balances already on the new year are skipped.

Run from backend/ on January 1 (for example in the Render Shell):
    python -m scripts.annual_reset --dry-run    # preview, changes nothing
    python -m scripts.annual_reset              # apply for the current year
"""

import argparse
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session_local
from app.models import PTOBalance

ANNUAL_ALLOWANCE_HOURS = 120
MAX_CARRYOVER_HOURS = 40


@dataclass(frozen=True)
class ResetResult:
    employee_id: int
    unused_hours: int
    carryover_hours: int
    expired_hours: int
    new_total_hours: int


def reset_balances(db: Session, new_year: int, today: date | None = None) -> list[ResetResult]:
    """Move every balance that is behind new_year onto new_year.

    The caller decides whether to commit, so a dry run can roll back.
    """
    today = today or date.today()
    if new_year > today.year:
        raise ValueError(f"Can't start PTO year {new_year} before it begins (today is {today}).")

    balances = db.scalars(
        select(PTOBalance)
        .where(PTOBalance.balance_year < new_year)
        .order_by(PTOBalance.employee_id)
        .with_for_update()
    ).all()

    results = []
    for balance in balances:
        unused = max(0, balance.total_hours - balance.used_hours)
        carryover = min(unused, MAX_CARRYOVER_HOURS)

        balance.total_hours = ANNUAL_ALLOWANCE_HOURS + carryover
        balance.used_hours = 0
        balance.balance_year = new_year
        # pending_hours stays as is: those requests are still waiting for a decision.

        results.append(
            ResetResult(
                employee_id=balance.employee_id,
                unused_hours=unused,
                carryover_hours=carryover,
                expired_hours=unused - carryover,
                new_total_hours=balance.total_hours,
            )
        )

    db.flush()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Start a new PTO year with 40-hour carryover.")
    parser.add_argument("--year", type=int, default=date.today().year, help="New PTO year (default: this year)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change without saving")
    args = parser.parse_args()

    SessionLocal = get_session_local()
    with SessionLocal() as db:
        try:
            results = reset_balances(db, args.year)
        except ValueError as exc:
            parser.error(str(exc))

        if not results:
            print(f"Nothing to do: every balance is already on {args.year}.")
            return

        for r in results:
            print(
                f"- employee {r.employee_id}: unused={r.unused_hours}h, "
                f"carried over={r.carryover_hours}h, expired={r.expired_hours}h, "
                f"new total={r.new_total_hours}h"
            )

        if args.dry_run:
            db.rollback()
            print(f"\nDry run: {len(results)} balance(s) would move to {args.year}. Nothing was saved.")
        else:
            db.commit()
            print(f"\nDone: {len(results)} balance(s) moved to {args.year}.")


if __name__ == "__main__":
    main()

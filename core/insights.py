"""Smart insights: plain-language conclusions drawn from the family data.

Every number here is computed from the database - nothing is typed by hand.
The interface only formats the sentences, so the same logic can feed a weekly
e-mail digest later. Keys map to translations in core/i18n.py.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from .validators import add_months, month_bounds

UNUSUAL_FACTOR = 3.0  # a single expense this many times above the median
SAVINGS_TARGET = 0.20  # the 20% target used by the insight text


def _median(values: list[int]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2


def _elapsed_days(start: date, end: date, today: date) -> int:
    """How many days of the month have passed (full month for past months)."""
    if end < today:
        return (end - start).days + 1
    if start > today:
        return 0
    return (min(today, end) - start).days + 1


def build_insights(
    svc: Any,
    family_id: int,
    year: int,
    month: int,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Return up to four insights as {key, params} dictionaries."""
    today = today or date.today()
    summary = svc.month_summary(family_id, year, month)
    income = summary["income_cents"]
    expense = summary["expense_cents"]
    prev_year, prev_month = add_months(year, month, -1)
    prev_expense = summary["prev_expense_cents"]

    insights: list[dict[str, Any]] = []
    money = svc.format

    # 1. Month over month.
    if prev_expense > 0 and expense > 0:
        diff = expense - prev_expense
        percent = round(abs(diff) / prev_expense * 100)
        key = "insight.mom_up" if diff > 0 else "insight.mom_down"
        insights.append(
            {
                "key": key,
                "params": {
                    "percent": percent,
                    "prev": f"{prev_month:02d}.{prev_year}",
                    "diff": money(abs(diff)),
                },
            }
        )

    # 2. The category that takes the most.
    breakdown = [row for row in svc.category_breakdown(family_id, year, month) if row["kind"] == "expense"]
    if breakdown and expense > 0:
        top = max(breakdown, key=lambda row: row["total_cents"])
        insights.append(
            {
                "key": "insight.top_category",
                "params": {
                    "category": top["name"],
                    "amount": money(top["total_cents"]),
                    "share": round(top["total_cents"] / expense * 100),
                },
            }
        )

    # 3. A single expense far above the usual level.
    start, end = month_bounds(year, month)
    rows = svc.list_transactions(family_id, start=start, end=end, kind="expense", limit=1000)
    amounts = [row["amount_cents"] for row in rows]
    if len(amounts) >= 4:
        median = _median(amounts)
        largest = max(rows, key=lambda row: row["amount_cents"])
        if median > 0 and largest["amount_cents"] >= median * UNUSUAL_FACTOR:
            insights.append(
                {
                    "key": "insight.unusual",
                    "params": {
                        "amount": money(largest["amount_cents"]),
                        "category": largest["category"],
                        "times": round(largest["amount_cents"] / median, 1),
                    },
                }
            )

    # 4. Forecast to the end of the month against the total of the limits.
    limits = sum(row["limit_cents"] or 0 for row in svc.budget_status(family_id, year, month))
    elapsed = _elapsed_days(start, end, today)
    days_in_month = (end - start).days + 1
    if elapsed > 0 and expense > 0 and limits > 0:
        forecast = int(expense / elapsed * days_in_month)
        key = "insight.forecast_over" if forecast > limits else "insight.forecast_ok"
        insights.append(
            {
                "key": key,
                "params": {"forecast": money(forecast), "limits": money(limits)},
            }
        )

    # 5. Savings rate against the 20% target.
    if income > 0:
        rate = (income - expense) / income
        insights.append(
            {
                "key": "insight.savings_good" if rate >= SAVINGS_TARGET else "insight.savings_low",
                "params": {"rate": round(rate * 100)},
            }
        )

    if not insights:
        insights.append({"key": "insight.no_data", "params": {}})
    return insights[:4]

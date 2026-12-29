"""Pay-As-You-Go pricing and affordability rules (pure functions, no UI)."""
import math
from mock_data import RATE_CARD, SURGE_MULTIPLIER, TIME_SLICE_HOURS

def hourly_rate(company, skill, urgent=False):
    """Rate card price x tier surge. An urgent request also pays the rush surge (no stacking)."""
    mult = max(company.get("surge", 1.0), SURGE_MULTIPLIER if urgent else 1.0)
    return RATE_CARD[skill] * mult

def quote(company, skill, hours, urgent=False):
    rate = hourly_rate(company, skill, urgent)
    return {"rate": rate, "hours": hours, "amount": rate * hours}

def billable_hours(used, booked, slice_hours=TIME_SLICE_HOURS):
    """Usage is metered per started time slice and never exceeds the booking."""
    if used <= 0:
        return 0
    return min(booked, math.ceil(used / slice_hours) * slice_hours)

def topup_needed(company, amount):
    """0 = wallet already covers it; None = cannot be covered; else the auto top-up to add."""
    short = amount - company["wallet"]
    if short <= 0:
        return 0
    if not company.get("auto_topup"):
        return None
    step = company["topup_amount"]
    add = math.ceil(short / step) * step
    if company.get("topped_up", 0) + add > company.get("topup_limit", 0):
        return None
    return add

def can_afford(company, amount):
    if company["billing"] == "Post-paid":
        exposure = company.get("postpaid_held", 0) + company.get("invoice_due", 0) + amount
        limit = company.get("credit_limit", 0)
        if exposure > limit:
            return False, f"Credit limit exceeded: exposure PKR {exposure:,.0f} > limit PKR {limit:,.0f}."
        return True, "Within credit limit."
    if topup_needed(company, amount) is None:
        return False, "Insufficient wallet balance."
    return True, "Funds available."

def usage_statement(companies):
    rows = []
    for c in companies:
        for u in c.get("usage", []):
            rows.append({"Company": c["name"], **u})
    return rows

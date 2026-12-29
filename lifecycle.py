"""Booking lifecycle: Pending -> Approved (running) -> Completed / Cancelled, with PAYG metering."""
import threading
from billing import billable_hours
from mock_data import TIME_SLICE_HOURS

_settle_lock = threading.Lock()

def settle_booking(company, request, allocations, skills, ledger, action, actual_hours=None):
    """action: 'complete' or 'cancel'. Safe against double settlement.

    PAYG rule: the client pays rate x billed hours, where billed hours are the started
    2-hour slices actually used. 'complete' bills actual_hours (default: the full booking);
    'cancel' bills only the slices already consumed (request['hours_used']). The unused part
    of the reservation is refunded (prepaid) or released from the credit hold (post-paid).
    """
    with _settle_lock:
        status = request["status"]
        if action == "cancel" and status != "Approved":
            if status in ("Completed", "Cancelled"):
                return False, f"Request is already {status.lower()}."
            request["status"] = "Cancelled"
            ledger.append({"event": "CANCEL REQUEST", "action": request["request_id"], "status": "Cancelled (no charge)"})
            return True, "Unapproved request cancelled. No charge."
        if status != "Approved":
            return False, "Only an approved booking can be completed."
        amount = request["estimated_cost"]
        key = "postpaid_held" if company["billing"] == "Post-paid" else "escrow"
        if company.get(key, 0) < amount:
            return False, "Billing record is smaller than the booking amount."
        row, col = int(request["process"][1:]), skills.index(request["skill"])
        if allocations[row][col] < 1:
            return False, "No allocated node to release."
        booked = request["hours"]
        used = request.get("hours_used", 0) if action == "cancel" else (booked if actual_hours is None else actual_hours)
        if used < 0 or used > booked:
            return False, "Actual hours must be between 0 and the booked hours."
        billed = billable_hours(used, booked)
        rate = request.get("rate", amount / booked)
        charge, refund = rate * billed, amount - rate * billed

        allocations[row][col] -= 1                      # semaphore V(): node returns to the pool
        company[key] -= amount
        if key == "escrow":
            company["wallet"] += refund                 # unused hours refunded
        else:
            company["invoice_due"] = company.get("invoice_due", 0) + charge
        company["spent"] = company.get("spent", 0) + charge
        request["status"] = "Completed" if action == "complete" else "Cancelled"
        request["billed_hours"], request["charge"] = billed, charge
        company.setdefault("usage", []).append({
            "Request": request["request_id"], "Resource": request["skill"], "Booked (h)": booked,
            "Billed (h)": billed, "Rate/h": rate, "Charge": charge, "Unused released": refund,
            "Outcome": request["status"]})
        ledger.append({"event": "RELEASE RESOURCE", "action": f"{request['request_id']} billed {billed}h = PKR {charge:,.0f}",
                       "status": request["status"]})
        return True, (f"{request['request_id']} {request['status'].lower()}; billed {billed}h = PKR {charge:,.0f}, "
                      f"PKR {refund:,.0f} unused released; node returned to pool.")

def requeue_blocked(requests):
    """After a release, blocked requests become Pending again and age by one cycle."""
    n = 0
    for q in requests:
        if q["status"].startswith("Blocked"):
            q["status"] = "Pending"; q["wait_cycles"] += 1; n += 1
    return n

def advance_clock(requests, companies, allocations, skills, ledger):
    """One scheduler tick = one 2-hour time slice: running bookings consume a slice (metered usage),
    finished ones are billed and released, waiting requests age (prevents starvation)."""
    msgs, released = [], False
    for r in requests:
        if r["status"] == "Pending":
            r["wait_cycles"] += 1
    for r in requests:
        if r["status"] != "Approved":
            continue
        r["hours_used"] = min(r["hours"], r.get("hours_used", 0) + TIME_SLICE_HOURS)
        ledger.append({"event": "TIME SLICE", "action": f"{r['request_id']} ran {TIME_SLICE_HOURS}h ({r['hours_used']}/{r['hours']}h)", "status": "Running"})
        if r["hours_used"] >= r["hours"]:
            company = next(c for c in companies if c["id"] == r["process"])
            ok, msg = settle_booking(company, r, allocations, skills, ledger, "complete", r["hours"])
            msgs.append(msg); released |= ok
    if released:
        requeue_blocked(requests)
    return msgs or ["Clock advanced one time slice."]

def fmt_hours(hours):
    """1.5 -> '1h 30m'."""
    h, m = divmod(round(hours * 60), 60)
    return f"{h}h {m:02d}m"

def run_minutes(requests, companies, allocations, skills, ledger, minutes):
    """Live demo clock: running bookings consume `minutes` of simulated time; finished ones are billed."""
    msgs, released = [], False
    slice_min = TIME_SLICE_HOURS * 60
    for r in requests:
        if r["status"] != "Approved":
            continue
        before = round(r.get("hours_used", 0) * 60)
        after = min(r["hours"] * 60, before + minutes)
        r["hours_used"] = after / 60
        if after // slice_min > before // slice_min:
            done = after // slice_min * TIME_SLICE_HOURS
            ledger.append({"event": "TIME SLICE", "action": f"{r['request_id']} reached {done}h of {r['hours']}h", "status": "Running"})
        if after >= r["hours"] * 60:
            company = next(c for c in companies if c["id"] == r["process"])
            ok, msg = settle_booking(company, r, allocations, skills, ledger, "complete", r["hours"])
            msgs.append(msg); released |= ok
    if released:
        requeue_blocked(requests)
    return msgs

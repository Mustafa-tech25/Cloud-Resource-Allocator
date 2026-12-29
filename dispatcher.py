"""Dispatcher: ties the scheduler, Banker's safety check, semaphores and mutex-protected billing together."""
from mock_data import RESOURCES
from os_engine import run_bankers_safety_check, build_semaphores, hold_wallet_credits, schedule_requests

def process_request(request, companies, allocations, max_needs, total, ledger):
    """Returns (allocations, ok, message). Flow: Banker's check -> semaphore P() -> mutex-protected payment."""
    company = next(c for c in companies if c["id"] == request["process"])
    vec = [0] * len(total); vec[RESOURCES.index(request["skill"])] = 1
    tag = f'{request["request_id"]} / {request["skill"]}'
    result = run_bankers_safety_check(total, allocations, max_needs, int(request["process"][1:]), vec)
    if not result["safe"]:
        request["status"] = "Blocked — Unsafe State"; request["safety_reason"] = result["reason"]
        ledger.append({"event": "BANKER REJECTED REQUEST", "action": tag, "status": "Blocked — Unsafe"})
        return allocations, False, "Request blocked: " + result["reason"]
    sem = build_semaphores(total, allocations)[request["skill"]]
    if not sem.wait(request["process"]):
        request["status"] = "Blocked — No Permit"
        ledger.append({"event": "SEMAPHORE WAIT", "action": tag, "status": "Blocked — No Permit"})
        return allocations, False, "No free node permit; request queued."
    ok, msg = hold_wallet_credits(company, request["estimated_cost"], ledger)
    if not ok:
        ledger.append({"event": "PAYMENT REFUSED", "action": tag, "status": "Pending"})
        return allocations, False, f"{request['request_id']}: {msg}"
    ledger.append({"event": "ALLOCATE RESOURCE (P)", "action": tag, "status": f"Permits left: {sem.value}"})
    request["status"] = "Approved"; request["hours_used"] = 0; request.pop("safety_reason", None)
    return result["allocation_after_request"], True, f"{request['request_id']}: {msg} Safe sequence: " + " → ".join(result["safe_sequence"])

def dispatch_all(requests, mode, companies, allocations, max_needs, total, ledger):
    """Process every Pending request once, in the order chosen by the scheduling policy."""
    order = [r["request_id"] for r in schedule_requests(requests, mode)]
    msgs = []
    for rid in order:
        req = next(r for r in requests if r["request_id"] == rid)
        allocations, _, msg = process_request(req, companies, allocations, max_needs, total, ledger)
        msgs.append(msg)
    return allocations, msgs

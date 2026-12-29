"""Core OS algorithms and PAYG transaction helpers."""
from copy import deepcopy
from contextlib import contextmanager
import threading
from mock_data import RESOURCES, MIN_BOOKING_HOURS, WORKDAY_HOURS, MAX_JOBS_PER_NODE_PER_DAY
from billing import can_afford, topup_needed

_wallet_mutex = threading.Lock()
_resource_mutex = threading.Lock()

def calculate_available(total_resources, allocations):
    used = [sum(row[i] for row in allocations) for i in range(len(total_resources))]
    return [total_resources[i] - used[i] for i in range(len(total_resources))]

def calculate_need(max_needs, allocations):
    return [[max_needs[p][r] - allocations[p][r] for r in range(len(max_needs[p]))]
            for p in range(len(max_needs))]

def run_bankers_safety_check(total_resources, allocations, max_needs,
                             request_process=None, request_vector=None):
    alloc = deepcopy(allocations)
    available = calculate_available(total_resources, alloc)
    request_vector = request_vector or [0] * len(available)
    if request_process is not None:
        p = request_process
        need_before = calculate_need(max_needs, alloc)
        if any(request_vector[i] > need_before[p][i] for i in range(len(available))):
            return {"safe":False,"reason":"Request exceeds declared maximum need.","available":available,"need":need_before,"safe_sequence":[],"trace":[]}
        if any(request_vector[i] > available[i] for i in range(len(available))):
            return {"safe":False,"reason":"Request exceeds currently available resources.","available":available,"need":need_before,"safe_sequence":[],"trace":[]}
        for i in range(len(available)):
            available[i] -= request_vector[i]
            alloc[p][i] += request_vector[i]
    need = calculate_need(max_needs, alloc)
    work, finish, sequence, trace = available[:], [False]*len(alloc), [], []
    while True:
        candidate = next((p for p in range(len(alloc))
                          if not finish[p] and all(need[p][r] <= work[r] for r in range(len(work)))), None)
        if candidate is None:
            break
        before = work[:]
        work = [work[r] + alloc[candidate][r] for r in range(len(work))]
        finish[candidate] = True
        sequence.append(f"P{candidate}")
        trace.append({"Step": len(sequence), "Process": f"P{candidate}", "Need": str(need[candidate]),
                      "Work before": str(before), "Work after (+ released)": str(work)})
    safe = all(finish)
    return {"safe":safe,"reason":"Safe state: all processes can finish." if safe else "Unsafe state: no safe completion sequence exists.",
            "available":available,"need":need,"allocation_after_request":alloc,"safe_sequence":sequence,"trace":trace}

def effective_priority(priority, wait_cycles, aging_step=1):
    return max(1, priority - wait_cycles * aging_step)

def schedule_requests(requests, mode="Priority + Aging"):
    items = [dict(x) for x in requests if x.get("status","Pending") == "Pending"]
    if mode == "FCFS":
        return sorted(items, key=lambda x:x.get("arrival_order",0))
    if mode == "SJF":
        return sorted(items, key=lambda x:(x.get("hours",0),x.get("arrival_order",0)))
    if mode == "Priority":
        return sorted(items, key=lambda x:(x.get("priority",99),x.get("arrival_order",0)))
    return sorted(items, key=lambda x:(effective_priority(x.get("priority",99),x.get("wait_cycles",0)),x.get("arrival_order",0)))

@contextmanager
def mutex_lock(lock, ledger, action):
    ledger.append({"event":"REQUEST LOCK","action":action,"status":"Waiting"})
    lock.acquire()
    try:
        ledger.append({"event":"ACQUIRE MUTEX","action":action,"status":"Locked"})
        yield
    finally:
        ledger.append({"event":"RELEASE MUTEX","action":action,"status":"Unlocked"})
        lock.release()

def hold_wallet_credits(company, amount, ledger):
    """PAYG reservation under a mutex: prepaid -> escrow (auto top-up if enabled); post-paid -> credit hold."""
    with mutex_lock(_wallet_mutex, ledger, "Wallet escrow: " + company["name"]):
        if company["billing"] == "Post-paid":
            ok, msg = can_afford(company, amount)
            if not ok:
                return False, msg
            company["postpaid_held"] = company.get("postpaid_held", 0) + amount
            return True, f"PKR {amount:,.0f} reserved against credit limit (billed on actual usage)."
        add = topup_needed(company, amount)
        if add is None:
            return False, "Insufficient wallet balance."
        if add:
            company["wallet"] += add
            company["topped_up"] = company.get("topped_up", 0) + add
            ledger.append({"event": "AUTO TOP-UP", "action": f"{company['name']} +PKR {add:,.0f}", "status": "Wallet credited"})
        company["wallet"] -= amount
        company["escrow"] = company.get("escrow", 0) + amount
        return True, f"PKR {amount:,.0f} placed in escrow."

def top_up_wallet(company, amount, ledger):
    with mutex_lock(_wallet_mutex, ledger, "Manual top-up: " + company["name"]):
        if company["billing"] == "Post-paid":
            return False, "Post-paid accounts settle invoices instead of topping up."
        if amount <= 0:
            return False, "Top-up must be positive."
        company["wallet"] += amount
        return True, f"Wallet credited with PKR {amount:,.0f}."

def pay_invoice(company, ledger):
    with mutex_lock(_wallet_mutex, ledger, "Invoice payment: " + company["name"]):
        due = company.get("invoice_due", 0)
        if due <= 0:
            return False, "No invoice is due."
        company["invoice_due"] = 0
        return True, f"Invoice of PKR {due:,.0f} paid."

def booking_validation(hours, projects_today=0, max_projects=MAX_JOBS_PER_NODE_PER_DAY):
    if hours < MIN_BOOKING_HOURS or hours % 2:
        return False, "Bookings must be in 2-hour time-slice blocks."
    if hours > WORKDAY_HOURS:
        return False, "A booking cannot exceed the simulated 8-hour workday."
    if projects_today >= max_projects:
        return False, "Daily project cap reached to limit context-switch overhead."
    return True, "Booking duration accepted."

class CountingSemaphore:
    """Counting semaphore for one resource pool. wait() is P, signal() is V; blocked callers queue FIFO."""
    def __init__(self, name, permits):
        self.name, self.value, self.blocked = name, permits, []
    def wait(self, pid):
        if self.value > 0:
            self.value -= 1
            return True
        if pid not in self.blocked:
            self.blocked.append(pid)
        return False
    def signal(self):
        self.value += 1
        return self.blocked.pop(0) if self.blocked else None

def build_semaphores(total_resources, allocations):
    avail = calculate_available(total_resources, allocations)
    return {RESOURCES[i]: CountingSemaphore(RESOURCES[i], avail[i]) for i in range(len(RESOURCES))}

def semaphore_table(total_resources, allocations, requests):
    pools = build_semaphores(total_resources, allocations)
    rows = []
    for i, name in enumerate(RESOURCES):
        waiting = [r["request_id"] for r in requests if r["skill"] == name and r["status"].startswith("Blocked")]
        rows.append({"Resource Pool": name, "Total permits": total_resources[i], "Free permits (S)": pools[name].value,
                     "In use": total_resources[i] - pools[name].value, "Blocked queue": ", ".join(waiting) or "-"})
    return rows

def semaphore_snapshot(counts):
    return {name:max(0,int(value)) for name,value in counts.items()}

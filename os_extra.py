"""PCB states, synchronization, file allocation and thrashing curve."""
import threading
from os_concepts import page_replacement

STATES = {"Pending": "Ready", "Approved": "Running", "Completed": "Terminated", "Cancelled": "Terminated"}

def pcb_table(requests):
    return [{"PID": r["request_id"], "Client": r["company"], "State": STATES.get(r["status"], "Waiting"),
             "Priority": r["priority"], "Burst (h)": r["hours"], "Used (h)": r.get("hours_used", 0), "History": " → ".join(history(r["status"]))}
            for r in requests]

def history(status):
    state = STATES.get(status, "Waiting")
    path = ["New", "Ready"]
    if status == "Cancelled":  # cancellation may happen before or after running
        return path + ["Terminated"]
    if state == "Terminated":
        path.append("Running")
    return path + ([state] if state != "Ready" else [])

def readers_writers(readers=3, writers=2):
    log, count = [], [0]
    mutex, room, turn = threading.Lock(), threading.Semaphore(1), threading.Lock()
    def reader(i):
        with turn: pass  # a waiting writer blocks new readers
        with mutex:
            count[0] += 1
            if count[0] == 1: room.acquire()
            log.append({"Event": f"R{i} reading", "Active readers": count[0]})
        with mutex:
            count[0] -= 1
            log.append({"Event": f"R{i} done", "Active readers": count[0]})
            if not count[0]: room.release()
    def writer(i):
        with turn:
            with room:
                log.append({"Event": f"W{i} writing", "Active readers": count[0]})
                log.append({"Event": f"W{i} done", "Active readers": count[0]})
    threads = [threading.Thread(target=reader, args=(i,)) for i in range(readers)]
    threads += [threading.Thread(target=writer, args=(i,)) for i in range(writers)]
    for t in threads: t.start()
    for t in threads: t.join()
    return log

def dining_philosophers(n=5, meals=2):
    """Deadlock prevention: every philosopher takes the lower-numbered fork first."""
    forks, log = [threading.Lock() for _ in range(n)], []
    def eat(p):
        first, second = sorted((p, (p + 1) % n))
        for m in range(meals):
            with forks[first], forks[second]:
                log.append({"Philosopher": p, "Meal": m + 1, "Forks": f"{first}, {second}"})
    threads = [threading.Thread(target=eat, args=(p,)) for p in range(n)]
    for t in threads: t.start()
    for t in threads: t.join()
    return log

def allocate_file(used, size, method="Contiguous", total=32):
    free = [b for b in range(total) if b not in used]
    if method == "Contiguous":
        for s in range(total - size + 1):
            blocks = list(range(s, s + size))
            if not set(blocks) & set(used):
                return {"Start": s, "Blocks": blocks}
        return None
    need = size + (method == "Indexed")
    if len(free) < need:
        return None
    if method == "Linked":
        chain = free[:size]
        return {"Start": chain[0], "Blocks": chain, "Pointers": " → ".join(map(str, chain)) + " → NULL"}
    return {"Index block": free[0], "Blocks": free[1:need]}

def fault_curve(pages, max_frames=7, policy="LRU"):
    return [page_replacement(pages, f, policy)[0] for f in range(1, max_frames + 1)]

def wallet_race(balance=10000, charges=(8000, 8000), use_mutex=False):
    """Deterministic interleaving of two bookings charging one wallet (shows the lost-update race)."""
    rows, services, start = [], 0, balance
    def log(t, action, wallet): rows.append({"Thread": t, "Action": action, "Wallet": wallet})
    if use_mutex:
        for i, c in enumerate(charges, 1):
            log(f"T{i}", "lock(wallet_mutex)", balance)
            log(f"T{i}", f"read balance = {balance}", balance)
            if balance >= c:
                balance -= c; services += 1
                log(f"T{i}", f"write balance = {balance}", balance)
            else:
                log(f"T{i}", f"REJECT: {balance} < {c}", balance)
            log(f"T{i}", "unlock(wallet_mutex)", balance)
    else:
        seen = {}
        for i in (1, 2):
            seen[i] = balance; log(f"T{i}", f"read balance = {balance}", balance)
        for i, c in enumerate(charges, 1):
            if seen[i] >= c:
                balance = seen[i] - c; services += 1
                log(f"T{i}", f"write balance = {seen[i]} - {c} = {balance}", balance)
            else:
                log(f"T{i}", "REJECT", balance)
    return {"rows": rows, "final_balance": balance, "services": services, "collected": start - balance, "due": sum(charges)}

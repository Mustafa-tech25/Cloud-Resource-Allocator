"""Additional OS concepts as pure, testable functions (plus threaded demos)."""
import threading
from collections import deque

def simulate_cpu(jobs, policy="FCFS", quantum=2):
    """jobs: [(pid, arrival, burst, priority)]. Unit-time simulation."""
    info = {p: (a, b, pr) for p, a, b, pr in jobs}
    left = {p: b for p, _, b, _ in jobs}
    queue, timeline, done, t, cur, used = deque(), [], {}, 0, None, 0
    order = sorted(info, key=lambda p: info[p][0])
    while len(done) < len(info):
        queue.extend(p for p in order if info[p][0] == t)
        if cur and policy == "Round Robin" and used == quantum:
            queue.append(cur); cur = None
        if cur and policy in ("SRTF", "Preemptive Priority"):
            queue.appendleft(cur); cur = None
        if not cur and queue:
            keys = {"SJF": lambda p: info[p][1], "SRTF": lambda p: left[p],
                    "Priority": lambda p: info[p][2], "Preemptive Priority": lambda p: info[p][2]}
            cur = min(queue, key=keys[policy]) if policy in keys else queue[0]
            queue.remove(cur); used = 0
        timeline.append(cur or "idle")
        t += 1
        if cur:
            left[cur] -= 1; used += 1
            if not left[cur]:
                done[cur] = t; cur = None
    rows = [{"PID": p, "Completion": done[p], "Turnaround": done[p] - a,
             "Waiting": done[p] - a - b} for p, (a, b, _) in info.items()]
    return timeline, rows

def page_replacement(pages, frames, policy="LRU"):
    memory, faults, steps = [], 0, []
    for i, page in enumerate(pages):
        hit = page in memory
        if hit:
            if policy == "LRU":
                memory.remove(page); memory.append(page)
        else:
            faults += 1
            if len(memory) == frames:
                if policy == "Optimal":
                    rest = pages[i + 1:]
                    memory.remove(max(memory, key=lambda x: rest.index(x) if x in rest else len(rest)))
                else:
                    memory.pop(0)
            memory.append(page)
        steps.append({"Page": page, "Frames": str(memory), "Result": "Hit" if hit else "Fault"})
    return faults, steps

def allocate_memory(blocks, processes, policy="First Fit"):
    free, result = list(blocks), []
    for size in processes:
        fits = [i for i, b in enumerate(free) if b >= size]
        if not fits:
            result.append({"Process KB": size, "Block": "Not allocated", "Left KB": 0}); continue
        i = (fits[0] if policy == "First Fit" else
             (min if policy == "Best Fit" else max)(fits, key=lambda j: free[j]))
        free[i] -= size
        result.append({"Process KB": size, "Block": str(i + 1), "Left KB": free[i]})
    return result

def disk_schedule(requests, head, policy="FCFS", max_track=199):
    """SCAN and C-SCAN move toward higher tracks first."""
    path = [head]
    if policy == "FCFS":
        path += requests
    elif policy == "SSTF":
        rest = list(requests)
        while rest:
            nxt = min(rest, key=lambda x: abs(x - path[-1]))
            rest.remove(nxt); path.append(nxt)
    else:
        up = sorted(r for r in requests if r >= head)
        down = sorted(r for r in requests if r < head)
        path += up
        if down:
            path += [max_track] + (down[::-1] if policy == "SCAN" else [0] + down)
    return path, sum(abs(b - a) for a, b in zip(path, path[1:]))

def detect_deadlock(available, allocation, request):
    work = list(available)
    finish = [not any(row) for row in allocation]
    progress = True
    while progress:
        progress = False
        for p, req in enumerate(request):
            if not finish[p] and all(r <= w for r, w in zip(req, work)):
                work = [w + a for w, a in zip(work, allocation[p])]
                finish[p] = progress = True
    return [f"P{p}" for p, f in enumerate(finish) if not f]

def producer_consumer(items=8, capacity=3):
    buf, log, mutex = deque(), [], threading.Lock()
    empty, full = threading.Semaphore(capacity), threading.Semaphore(0)
    def produce():
        for i in range(1, items + 1):
            empty.acquire()
            with mutex:
                buf.append(i); log.append({"Event": f"Produced {i}", "Buffered": len(buf)})
            full.release()
    def consume():
        for _ in range(items):
            full.acquire()
            with mutex:
                i = buf.popleft(); log.append({"Event": f"Consumed {i}", "Buffered": len(buf)})
            empty.release()
    threads = [threading.Thread(target=f) for f in (produce, consume)]
    for t in threads: t.start()
    for t in threads: t.join()
    return log

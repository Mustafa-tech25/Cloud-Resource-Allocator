

## Overview
A Python + Streamlit educational simulation of a GPU/CPU compute-rental marketplace. Four client companies rent compute-node hours from shared pools. The system demonstrates Banker's Algorithm, deadlock avoidance, CPU scheduling with aging, mutex-protected wallet escrow, counting-semaphore resource pools, two-hour booking slots, and PAYG billing.

## Project files
- `ui.py` — Theme CSS and HTML components (top bar, request-flow strip, KPI cards, bars, badges).
- `.streamlit/config.toml` — Light theme colours and font.
- `app.py` — Streamlit interface: Super Admin, Client PAYG Portal, OS Kernel, PAYG Billing & Usage, Mutex Ledger, OS Concepts.
- `os_engine.py` — Banker safety algorithm (with step trace), scheduling policies, mutex wallet helpers, counting semaphores.
- `billing.py` — PAYG rate card, quotes, per-slice metering, auto top-up and credit-limit rules.
- `dispatcher.py` — Scheduler -> Banker's check -> semaphore P() -> mutex-protected payment.
- `lifecycle.py` — Booking settlement (metered billing/refunds) and the 2-hour time-slice clock.
- `mock_data.py` — Four companies, rate card, resource pools, initial matrices, and sample requests.
- `requirements.txt` — Python dependencies.

## Compile and run

**Requirements:** Python 3.10 or later, pip, and an internet connection for the first install.

Open a terminal in the project folder (the one containing `app.py`).

**Windows (Command Prompt)**
```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

**Windows (PowerShell)**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\Activate.ps1
```
If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` and activate again.

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Compile (optional).** Python needs no separate build step. To check all files for syntax errors:
```bash
python -m compileall -q -x "venv" .
```

**Run**
```bash
streamlit run app.py
```
Open `http://localhost:8501` (or the URL shown in the terminal). Press `Ctrl+C` to stop.

**Test**
```bash
python -m unittest
```

## Live demonstration
1. Open **OS Kernel & Banker’s Algorithm**.
2. Confirm the initial safe sequence: `P1 → P0 → P3 → P2`.
3. Click **Run UrbanCart GPU Node (A100) Test**.
4. The tentative request for one more GPU Node (A100) should be rejected as unsafe.

You can also process UrbanCart's pending GPU Node (A100) request from the Client PAYG Portal.

## Pay-As-You-Go model (all services)
- No subscriptions or fixed packs. Every company is on a PAYG plan: prepaid wallet, auto-top-up wallet, rush tier (+25%), or metered post-billing with a credit limit.
- Price = rate-card hourly rate x hours. Urgent requests pay the rush surge on any plan.
- The quote is reserved at approval (escrow or credit hold). The final bill is rate x started 2-hour slices actually used; unused hours are refunded or released.
- Cancelling a running booking bills only the slices already consumed.
- Post-paid usage accrues to an invoice that can be paid in the PAYG Billing tab.

## OS concepts in the booking flow
- Process scheduling: FCFS, SJF, Priority, Priority + Aging; "Dispatch ALL" runs the queue in policy order.
- Time slicing: "Advance clock" gives each running booking one 2-hour quantum; waiting requests age each tick (starvation prevention).
- Deadlock avoidance: Banker's safety and resource-request algorithms (with a step trace and a custom-request tester).
- Counting semaphores: one per resource pool; P() on allocation, V() on release, with a blocked queue.
- Mutual exclusion: wallet, top-up and invoice operations run under a mutex; the OS Concepts tab has a race-condition demo.
- Daily project cap (3 open bookings per company) limits context-switch overhead.

## Scheduling
Four scheduling modes are available: FCFS, SJF, Priority, and Priority + Aging. Indus Logistics starts with three waiting cycles to demonstrate how aging improves its effective priority.

## Important OS accuracy notes
- Two-hour booking blocks demonstrate **time-slice / time-slot scheduling**, not paging. Paging is a virtual-memory technique and is not implemented in this version.
- The three-project daily cap is a workload policy inspired by thrashing prevention; it is not a literal page-fault or thrashing detector.
- Mutexes and semaphores are demonstrated in an in-process educational simulation. A production multi-user system would need database transactions and distributed locking.
- The matrices model four client processes and three compute resource types. The initial state is designed to show the requested safe sequence and an unsafe UrbanCart request.
- Profit margin is not calculated because operating costs have not been provided.

## Banker test configuration
Resource totals: GPU = 6, CPU = 4, High-RAM = 3.  
Initial Available vector: `[1, 2, 2]`.  
Expected safe sequence: `P1 → P0 → P3 → P2`.  
UrbanCart's additional GPU Node (A100) request should be rejected as unsafe.

## Added OS concepts
The **OS Concepts** tab covers FCFS, SJF, SRTF, Priority (both kinds) and Round Robin with waiting/turnaround times; FIFO, LRU and Optimal page replacement; First/Best/Worst Fit; FCFS, SSTF, SCAN and C-SCAN disk scheduling; deadlock detection; and producer-consumer with semaphores. These are standalone simulations, separate from the booking data (this replaces the earlier "paging is not implemented" note).

Bookings can be completed or cancelled, which releases the node, bills actual usage, refunds the rest, and re-queues blocked requests.

Also included: PCB/process states, Gantt chart and algorithm comparison, readers-writers, dining philosophers, file allocation and a thrashing (fault vs frames) graph.

## Work division (fill in names and roll numbers; edit to match actual work)
| Member | Name / Roll No | Module |
|---|---|---|
| 1 | | Banker's Algorithm, deadlock detection, booking lifecycle, PCB states |
| 2 | | CPU scheduling, aging, Gantt chart, comparison |
| 3 | | Mutex, semaphores, producer-consumer, readers-writers, dining philosophers |
| 4 | | Paging, memory allocation, thrashing graph, file allocation, disk scheduling |
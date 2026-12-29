import pandas as pd
import streamlit as st
from os_concepts import *
from os_extra import *

def nums(text):
    return [int(x) for x in text.replace(",", " ").split()]

def table(data):
    st.dataframe(pd.DataFrame(data), hide_index=True)

def render():
    topic = st.selectbox("Concept", ["CPU Scheduling", "Paging", "Memory Allocation",
                         "Disk Scheduling", "Deadlock Detection", "Producer-Consumer",
                         "Process States & PCB", "Readers-Writers", "Dining Philosophers",
                         "File Allocation", "Thrashing Graph", "Race Condition (Wallet)"])
    try:
        if topic == "CPU Scheduling":
            policy = st.selectbox("Algorithm", ["FCFS", "SJF", "SRTF", "Priority", "Preemptive Priority", "Round Robin"])
            q = st.number_input("Quantum", 1, 10, 2)
            jobs = [("P0", 0, 5, 3), ("P1", 1, 3, 1), ("P2", 2, 8, 4), ("P3", 3, 6, 2)]
            timeline, rows = simulate_cpu(jobs, policy, q)
            gantt = [{"PID": p, "Start": t, "End": t + 1} for t, p in enumerate(timeline)]
            st.vega_lite_chart(pd.DataFrame(gantt), {"mark": "bar", "encoding": {
                "x": {"field": "Start", "type": "quantitative", "title": "Time"}, "x2": {"field": "End"},
                "y": {"field": "PID", "type": "nominal"}, "color": {"field": "PID", "type": "nominal"}}})
            table(rows)
            st.write("Average waiting time:", sum(r["Waiting"] for r in rows) / len(rows))
            st.write("Average waiting time by algorithm")
            avg = {a: sum(r["Waiting"] for r in simulate_cpu(jobs, a, q)[1]) / len(jobs) for a in
                   ["FCFS", "SJF", "SRTF", "Priority", "Preemptive Priority", "Round Robin"]}
            st.bar_chart(pd.Series(avg))
        elif topic == "Paging":
            pages = nums(st.text_input("Reference string", "7 0 1 2 0 3 0 4 2 3 0 3 2"))
            frames = st.number_input("Frames", 1, 10, 3)
            faults, steps = page_replacement(pages, frames, st.selectbox("Policy", ["FIFO", "LRU", "Optimal"]))
            st.metric("Page faults", faults); table(steps)
        elif topic == "Memory Allocation":
            blocks = nums(st.text_input("Free blocks (KB)", "100 500 200 300 600"))
            procs = nums(st.text_input("Processes (KB)", "212 417 112 426"))
            table(allocate_memory(blocks, procs, st.selectbox("Strategy", ["First Fit", "Best Fit", "Worst Fit"])))
        elif topic == "Disk Scheduling":
            reqs = nums(st.text_input("Track requests (0-199)", "98 183 37 122 14 124 65 67"))
            head = st.number_input("Head", 0, 199, 53)
            if any(r < 0 or r > 199 for r in reqs):
                st.error("Tracks must be between 0 and 199.")
            else:
                path, total = disk_schedule(reqs, head, st.selectbox("Policy", ["FCFS", "SSTF", "SCAN", "C-SCAN"]))
                st.metric("Total head movement", total); st.code(" → ".join(map(str, path)))
        elif topic == "Deadlock Detection":
            circular = st.checkbox("Create circular wait", True)
            stuck = detect_deadlock([0, 0], [[1, 0], [0, 1]], [[0, 1], [1 if circular else 0, 0]])
            st.write("P0 holds R0 and waits for R1. P1 holds R1.")
            if stuck: st.error("Deadlocked: " + ", ".join(stuck))
            else: st.success("No deadlock.")
        elif topic == "Process States & PCB":
            st.caption("X")
            table(pcb_table(st.session_state.requests))
        elif topic == "Readers-Writers":
            table(readers_writers())
        elif topic == "Dining Philosophers":
            st.caption("Ordered fork pickup breaks circular wait, so no deadlock.")
            table(dining_philosophers())
        elif topic == "File Allocation":
            used = nums(st.text_input("Used blocks (0-31)", "2 3 7 8 9 15"))
            size = st.number_input("File size (blocks)", 1, 32, 4)
            result = allocate_file(used, size, st.selectbox("Method", ["Contiguous", "Linked", "Indexed"]))
            if result: st.write(result)
            else: st.error("Not enough suitable free blocks.")
        elif topic == "Thrashing Graph":
            pages = nums(st.text_input("Reference string", "1 2 3 4 1 2 5 1 2 3 4 5"))
            faults = fault_curve(pages, 7, st.selectbox("Policy", ["LRU", "FIFO", "Optimal"]))
            st.line_chart(pd.DataFrame({"Page faults": faults}, index=range(1, 8)))
            st.caption("X-axis: frames. Too few frames cause heavy faulting. With FIFO, more frames can cause more faults (Belady's anomaly).")
        elif topic == "Race Condition (Wallet)":
            st.caption("Two bookings charge the same PAYG wallet (PKR 10,000; each costs PKR 8,000).")
            res = wallet_race(use_mutex=st.checkbox("Protect wallet with a mutex", False))
            table(res["rows"])
            a, b, c = st.columns(3)
            a.metric("Services delivered", res["services"]); b.metric("Money actually collected", res["collected"])
            c.metric("Final wallet", res["final_balance"])
            if res["services"] * 8000 != res["collected"]:
                st.error("Lost update: both threads read the same balance, so one service was delivered unpaid.")
            else:
                st.success("Mutual exclusion: the second charge sees the updated balance and is rejected.")
        else:
            table(producer_consumer(8, st.slider("Buffer capacity", 1, 5, 3)))
    except ValueError:
        st.error("Enter whole numbers separated by spaces.")

import time
import streamlit as st
import pandas as pd
from copy import deepcopy
from mock_data import *
from os_engine import *
from billing import quote, can_afford, usage_statement
from lifecycle import settle_booking, advance_clock, requeue_blocked, run_minutes, fmt_hours
from dispatcher import process_request, dispatch_all
import concepts_ui
import ui

st.set_page_config( page_icon="⚙️", layout="wide", initial_sidebar_state="expanded")
ui.inject()

def init():
    defaults = {
      "companies": deepcopy(COMPANIES), "allocations": deepcopy(ALLOCATIONS),
      "max_needs": deepcopy(MAX_NEEDS), "requests": deepcopy(INITIAL_REQUESTS),
      "ledger": [], "next_request": 1005, "clock": 0, "last_tick": time.time(),
    }
    for k, v in defaults.items():
        if k not in st.session_state: st.session_state[k] = v
init()

def company(pid):
    return next(c for c in st.session_state.companies if c["id"] == pid)
def cash(v): return f"PKR {v:,.0f}"
def flash(kind, msg): st.session_state.flash = (kind, msg)
def requests_df():
    return pd.DataFrame([{"Request": r["request_id"], "Company": r["company"], "Resource": r["skill"], "Hours": r["hours"],
                          "Used": fmt_hours(r.get("hours_used", 0)), "Priority": r["priority"], "Rate / h": cash(r["rate"]),
                          "Quote": cash(r["estimated_cost"]), "Status": r["status"]} for r in st.session_state.requests])

# ---------------- live demo clock: 1 real second = 1 simulated minute ----------------
def sync_clock():
    """Apply the real time passed since the last call. Returns messages for finished bookings."""
    ss, now = st.session_state, time.time()
    if not ss.get("demo_mode", True):
        ss.last_tick = now
        return []
    minutes = int(now - ss.last_tick)
    if minutes < 1:
        return []
    ss.last_tick += minutes
    old = round(ss.clock * 60)
    ss.clock = (old + minutes) / 60
    step = TIME_SLICE_HOURS * 60
    aged = (old + minutes) // step - old // step        # waiting requests age every 2 simulated hours
    for r in ss.requests:
        if r["status"] == "Pending":
            r["wait_cycles"] += aged
    return run_minutes(ss.requests, ss.companies, ss.allocations, RESOURCES, ss.ledger, minutes)

done = sync_clock()
if done:
    flash("ok", "  \n".join(done))

alloc = st.session_state.allocations
avail = calculate_available(TOTAL_RESOURCES, alloc)
used = [TOTAL_RESOURCES[i] - avail[i] for i in range(3)]
state_check = run_bankers_safety_check(TOTAL_RESOURCES, alloc, st.session_state.max_needs)
companies = st.session_state.companies

# ---------------- sidebar ----------------
with st.sidebar:
    
    ui.banner("ok" if state_check["safe"] else "bad", "System state: SAFE" if state_check["safe"] else "System state: UNSAFE",
              " → ".join(state_check["safe_sequence"]) if state_check["safe"] else "No safe completion sequence.")
    ui.bars([(RESOURCES[i], used[i], TOTAL_RESOURCES[i], f"{used[i]}/{TOTAL_RESOURCES[i]} busy", "") for i in range(3)], "Compute pools")
    st.markdown('<div class="muted">Pending: <b>%d</b> · Running: <b>%d</b> · Blocked: <b>%d</b></div>' % (
        sum(r["status"] == "Pending" for r in st.session_state.requests), sum(r["status"] == "Approved" for r in st.session_state.requests),
        sum(r["status"].startswith("Blocked") for r in st.session_state.requests)), unsafe_allow_html=True)
    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)
    st.toggle("Demo speed: 1 min = 1 hour", value=True, key="demo_mode",
              help="Running bookings finish on their own: a 2-hour booking takes 2 real minutes. Turn off to pause.")
    if st.button("Reset simulation", use_container_width=True):
        for k in list(st.session_state.keys()): del st.session_state[k]
        st.rerun()
    st.caption("Academic simulation only. No real hiring or payments are connected.")

# ---------------- header ----------------
@st.fragment(run_every=1)
def live_clock():
    done = sync_clock()
    if done:                                            # a booking finished: refresh the whole page
        flash("ok", "  \n".join(done)); st.rerun()
    mode = "demo: 1 min = 1 hour" if st.session_state.get("demo_mode", True) else "paused"
    ui.topbar("Cloud Resource Allocator",
              "Rent GPU/CPU node hours from shared pools and pay only for the 2-hour slices you use.",
              fmt_hours(st.session_state.clock), mode)
    running = [r for r in st.session_state.requests if r["status"] == "Approved"]
    if running:
        ui.bars([(f'{r["request_id"]} · {r["company"]} · {r["skill"]}', r.get("hours_used", 0), r["hours"],
                  f'{fmt_hours(r.get("hours_used", 0))} / {r["hours"]}h', "teal") for r in running], "Running now")

live_clock()
ui.flow_strip()
if "flash" in st.session_state:
    kind, msg = st.session_state.pop("flash")
    {"ok": st.success, "warn": st.warning, "err": st.error}[kind](msg)

admin, portal, kernel, billing, ledger, concepts = st.tabs(
    ["Super Admin", "Client Portal", "Kernel & Banker’s Algorithm", "PAYG Billing", "Mutex Ledger", "OS Concepts"])

# ---------------- super admin ----------------
with admin:
    ui.kpis([("Client companies", len(companies), "all on pay-as-you-go", "blue"),
             ("Nodes allocated", f"{sum(used)} / {sum(TOTAL_RESOURCES)}", "across three resource pools", "teal"),
             ("Metered revenue", cash(sum(x.get("spent", 0) for x in companies)), "billed for usage so far", "blue"),
             ("Escrow held", cash(sum(x.get("escrow", 0) for x in companies)), "reserved for running bookings", "amber"),
             ("Invoices outstanding", cash(sum(x.get("invoice_due", 0) for x in companies)), "post-paid accounts", "red")])
    ui.section("Clients", "Plans, balances and scheduling priority")
    for col, c in zip(st.columns(len(companies)), companies):
        col.markdown(ui.company_card(c, cash), unsafe_allow_html=True)
    l, r = st.columns(2)
    with l:
        ui.section("Compute pool utilization")
        ui.bars([(f"{RESOURCES[i]} · {cash(RATE_CARD[RESOURCES[i]])}/h", used[i], TOTAL_RESOURCES[i],
                  f"{used[i]} of {TOTAL_RESOURCES[i]} allocated · {avail[i]} free", "") for i in range(3)])
    with r:
        ui.section("Billed revenue by client")
        top = max([x.get("spent", 0) for x in companies] + [1])
        ui.bars([(x["name"], x.get("spent", 0), top, cash(x.get("spent", 0)), "teal") for x in companies])
    ui.section("Client requests")
    ui.show(requests_df())
    st.caption("Profit margin is not estimated because provider operating costs have not been supplied.")

# ---------------- client portal ----------------
with portal:
    labels = {f'{x["id"]} — {x["name"]}': x["id"] for x in companies}
    pid = labels[st.selectbox("Client account", list(labels))]; c = company(pid)
    if c["billing"] == "Post-paid":
        ui.kpis([("Plan", c["plan"].split(" (")[0], c["plan"], "blue"), ("Credit used", cash(c.get("postpaid_held", 0) + c.get("invoice_due", 0)), "held + invoiced", "amber"),
                 ("Credit limit", cash(c["credit_limit"]), "maximum exposure", "blue")])
    else:
        ui.kpis([("Plan", c["plan"].split(" (")[0], c["plan"], "blue"), ("Wallet", cash(c["wallet"]), "available to spend", "teal"),
                 ("In escrow", cash(c.get("escrow", 0)), "reserved for running work", "amber"),
                 ("Auto top-up", "On" if c.get("auto_topup") else "Off", "adds funds when short", "blue")])

    ui.section("New booking", "Pick a resource type and duration. The price is locked when you submit.")
    f1, f2 = st.columns([3, 2])
    with f1:
        a, b = st.columns(2)
        skill = a.selectbox("Resource type", RESOURCES)
        hours = b.selectbox("Booking duration (hours)", [2, 4, 6, 8])
        urgent = st.checkbox("Urgent request (priority 1, +25% rush surge)")
    q = quote(c, skill, hours, urgent)
    with f2:
        ui.quote_card(cash(q["rate"]), hours, cash(q["amount"]), "Reserved now. You are billed only for 2-hour slices used; the rest is released.")
    if st.button("Submit booking request", type="primary"):
        open_count = sum(r["process"] == pid and r["status"] not in ("Completed", "Cancelled") for r in st.session_state.requests)
        ok, msg = booking_validation(hours, open_count)
        if ok: ok, msg = can_afford(c, q["amount"])
        if not ok: st.error(msg)
        else:
            n = st.session_state.next_request; st.session_state.next_request += 1
            st.session_state.requests.append({"request_id": f"REQ-{n}", "process": pid, "company": c["name"], "skill": skill,
                "hours": hours, "priority": 1 if urgent else c["priority"], "wait_cycles": c["wait_cycles"], "status": "Pending",
                "arrival_order": n, "urgent": urgent, "rate": q["rate"], "estimated_cost": q["amount"], "hours_used": 0})
            flash("ok", f"Request REQ-{n} submitted. Quote: {cash(q['amount'])}"); st.rerun()

    ui.section("Scheduling queue", "Choose how waiting requests are ordered, then dispatch them through the Banker’s check.")
    mode = st.selectbox("Scheduling policy", ["Priority + Aging", "FCFS", "SJF", "Priority"])
    pending = [r for r in st.session_state.requests if r["status"] == "Pending"]
    ordered = schedule_requests(pending, mode)
    if ordered:
        ui.show(pd.DataFrame([{"Order": i + 1, "Request": r["request_id"], "Company": r["company"], "Resource": r["skill"], "Hours": r["hours"],
                               "Effective priority": effective_priority(r["priority"], r["wait_cycles"]), "Quote": cash(r["estimated_cost"])}
                              for i, r in enumerate(ordered)]))
        reqid = st.selectbox("Request to process", [r["request_id"] for r in ordered])
        b1, b2 = st.columns(2)
        run_one = b1.button("Process selected request", use_container_width=True)
        run_all = b2.button("Dispatch all pending in policy order", type="primary", use_container_width=True)
        if run_one:
            r = next(x for x in st.session_state.requests if x["request_id"] == reqid)
            st.session_state.allocations, ok, msg = process_request(r, companies, st.session_state.allocations,
                                                                    st.session_state.max_needs, TOTAL_RESOURCES, st.session_state.ledger)
            flash("ok" if ok else "warn", msg); st.rerun()
        if run_all:
            st.session_state.allocations, msgs = dispatch_all(st.session_state.requests, mode, companies, st.session_state.allocations,
                                                              st.session_state.max_needs, TOTAL_RESOURCES, st.session_state.ledger)
            flash("warn" if any("blocked" in m_.lower() for m_ in msgs) else "ok", "  \n".join(msgs)); st.rerun()
    else:
        ui.banner("info", "The queue is empty", "Submit a booking above to see it scheduled here.")

    ui.section("Running bookings and settlement", "Each clock tick gives running bookings one 2-hour slice and ages waiting requests.")
    if st.button("Advance clock by one 2-hour slice", type="primary"):
        st.session_state.clock += TIME_SLICE_HOURS
        msgs = advance_clock(st.session_state.requests, companies, st.session_state.allocations, RESOURCES, st.session_state.ledger)
        flash("ok", "  \n".join(msgs)); st.rerun()
    open_ids = [r["request_id"] for r in st.session_state.requests if r["status"] not in ("Completed", "Cancelled")]
    if open_ids:
        s1, s2 = st.columns(2)
        sid = s1.selectbox("Booking", open_ids)
        r = next(q_ for q_ in st.session_state.requests if q_["request_id"] == sid)
        slices = list(range(TIME_SLICE_HOURS, r["hours"] + 1, TIME_SLICE_HOURS))
        actual = s2.selectbox("Actual hours used (billed per started slice)", slices, index=len(slices) - 1, key=f"actual_{sid}")
        x, y = st.columns(2)
        do_complete = x.button("Complete and bill actual usage", use_container_width=True)
        do_cancel = y.button("Cancel and bill consumed slices only", use_container_width=True)
        if do_complete or do_cancel:
            ok, msg = settle_booking(company(r["process"]), r, st.session_state.allocations, RESOURCES, st.session_state.ledger,
                                     "complete" if do_complete else "cancel", actual if do_complete else None)
            if ok:
                requeue_blocked(st.session_state.requests); flash("ok", msg); st.rerun()
            else: st.error(msg)
    ui.section("All requests")
    ui.show(requests_df())

# ---------------- kernel ----------------
with kernel:
    need = calculate_need(st.session_state.max_needs, alloc)
    names = [f"P{i}" for i in range(4)]
    if state_check["safe"]:
        ui.banner("ok", "Current state is SAFE", "Every client can finish in some order, so no deadlock can form.")
        ui.sequence(state_check["safe_sequence"])
    else:
        ui.banner("bad", "Current state is UNSAFE", "No order lets every client finish.")
    st.caption("Resource order (columns): GPU Node (A100), CPU Node (16-core), High-RAM Node (128 GB). " + "  ".join(f"P{i} = {c_['name']}" for i, c_ in enumerate(companies)))
    m1, m2, m3, m4 = st.columns(4)
    for col, title, data, idx in ((m1, "Allocation", alloc, names), (m2, "Maximum", st.session_state.max_needs, names),
                                  (m3, "Need (Max − Allocation)", need, names)):
        with col:
            st.markdown(f"**{title}**"); ui.show(pd.DataFrame(data, index=idx, columns=RESOURCE_SHORT), True)
    with m4:
        st.markdown("**Available**"); ui.show(pd.DataFrame([avail], index=["Available"], columns=RESOURCE_SHORT), True)
    with st.expander("Safety algorithm trace (Work vector at each step)"):
        ui.show(pd.DataFrame(state_check["trace"]))

    ui.section("Resource-request algorithm", "The OS grants a request only if it is within Need, within Available, and leaves the state safe.")
    if st.button("Preset: UrbanCart (P2) asks for +1 GPU Node (A100)", type="primary"):
        test = run_bankers_safety_check(TOTAL_RESOURCES, alloc, st.session_state.max_needs, 2, [1, 0, 0])
        if test["safe"]: ui.banner("ok", "Request is safe", "Sequence: " + " → ".join(test["safe_sequence"]))
        else:
            ui.banner("bad", "Deadlock avoided: request would enter an UNSAFE state", test["reason"])
            st.write("Tentative available:", test["available"])
            ui.show(pd.DataFrame(test["need"], index=names, columns=RESOURCE_SHORT), True)
    cp = st.columns(4)
    who = cp[0].selectbox("Process", range(4), format_func=lambda i: f"P{i}")
    vec = [cp[i + 1].number_input(f"Request {RESOURCE_SHORT[i]}", 0, 6, 0) for i in range(3)]
    if st.button("Test custom request"):
        t = run_bankers_safety_check(TOTAL_RESOURCES, alloc, st.session_state.max_needs, who, vec)
        ui.banner("ok" if t["safe"] else "bad", "Grant" if t["safe"] else "Deny",
                  t["reason"] + ("  Sequence: " + " → ".join(t["safe_sequence"]) if t["safe"] else ""))
        if t["trace"]: ui.show(pd.DataFrame(t["trace"]))

    ui.section("Counting semaphores", "One per resource pool: P() on allocation, V() on release. Unsafe requests wait in the blocked queue.")
    ui.show(pd.DataFrame(semaphore_table(TOTAL_RESOURCES, alloc, st.session_state.requests)))

# ---------------- billing ----------------
with billing:
    ui.section("Rate card", "No subscriptions or fixed packs. Price = rate × hours reserved; the final bill covers started 2-hour slices actually used.")
    for col, (k_, v_) in zip(st.columns(3), RATE_CARD.items()):
        col.markdown(ui.kpi_html(k_, f"{cash(v_)} / h", f"Rush or urgent: {cash(v_ * SURGE_MULTIPLIER)} / h", "blue"), unsafe_allow_html=True)
    labels2 = {f'{x["id"]} — {x["name"]}': x["id"] for x in companies}
    bp = labels2[st.selectbox("Account", list(labels2), key="bill_acct")]; bc = company(bp)
    ui.kpis([("Wallet", cash(bc["wallet"]), "", "teal"), ("Escrow", cash(bc.get("escrow", 0)), "", "amber"),
             ("Billed to date", cash(bc.get("spent", 0)), "", "blue"), ("Invoice due", cash(bc.get("invoice_due", 0)), "", "red")])
    if bc["billing"] == "Prepaid":
        t1, t2 = st.columns([2, 1])
        amt = t1.number_input("Top-up amount (PKR)", 1000, 100000, 10000, 1000, key=f"topup_{bp}")
        t2.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
        if t2.button("Top up wallet", key=f"topbtn_{bp}", use_container_width=True):
            ok, msg = top_up_wallet(bc, amt, st.session_state.ledger); flash("ok" if ok else "err", msg); st.rerun()
        if bc.get("auto_topup"):
            st.caption(f"Auto top-up adds {cash(bc['topup_amount'])} when a reservation exceeds the wallet "
                       f"({cash(bc.get('topped_up', 0))} of {cash(bc['topup_limit'])} limit used).")
    else:
        if st.button("Pay outstanding invoice", key=f"pay_{bp}", type="primary"):
            ok, msg = pay_invoice(bc, st.session_state.ledger); flash("ok" if ok else "err", msg); st.rerun()
    ui.section("Usage statement")
    rows = usage_statement([bc])
    if rows: ui.show(pd.DataFrame(rows))
    else: ui.banner("info", "No metered usage yet", "Process a booking in the Client Portal and complete it to see charges here.")

# ---------------- ledger ----------------
with ledger:
    ui.section("Mutex locks and transaction ledger", "Wallet escrow, semaphore permits, time slices and rejected requests are recorded here.")
    if st.session_state.ledger:
        df = pd.DataFrame(st.session_state.ledger)
        kinds = st.multiselect("Filter by event", sorted(df["event"].unique()), default=sorted(df["event"].unique()))
        ui.show(df[df["event"].isin(kinds)])
    else:
        ui.banner("info", "No events yet", "Process a request in the Client Portal and its lock activity will appear here.")
    if st.button("Clear ledger"): st.session_state.ledger = []; st.rerun()

with concepts:
    concepts_ui.render()

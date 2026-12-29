"""Presentation layer: theme CSS and small HTML components for the Streamlit app."""
import html
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
:root{--ink:#14213D;--muted:#5B6B82;--paper:#F3F5F8;--panel:#FFFFFF;--line:#D9DFE7;--blue:#2F5BEA;
--teal:#0E8A7D;--amber:#B7791F;--red:#C0392B;--r:8px;}
html,body,[class*="css"],.stApp{font-family:'IBM Plex Sans',-apple-system,'Segoe UI',Roboto,sans-serif;color:var(--ink);}
.stApp{background:var(--paper);}
#MainMenu,footer{visibility:hidden;}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:1.4rem;padding-bottom:3rem;max-width:1280px;}
h1,h2,h3{letter-spacing:-0.01em;color:var(--ink);}
h3{font-size:1.15rem!important;font-weight:600!important;margin-top:.4rem;}

/* top bar */
.topbar{display:flex;align-items:center;justify-content:space-between;gap:1rem;background:var(--panel);
border:1px solid var(--line);border-radius:var(--r);padding:.9rem 1.2rem;margin-bottom:.8rem;}
.topbar .t{font-size:1.35rem;font-weight:700;line-height:1.2;}
.topbar .s{color:var(--muted);font-size:.86rem;margin-top:.15rem;}
.topbar .clock{text-align:right;border-left:1px solid var(--line);padding-left:1.2rem;white-space:nowrap;}
.topbar .clock b{display:block;font-size:1.5rem;font-variant-numeric:tabular-nums;}
.topbar .clock span{color:var(--muted);font-size:.78rem;}

/* request flow strip */
.flow{display:grid;grid-template-columns:repeat(7,1fr);gap:0;background:var(--ink);border-radius:var(--r);padding:.2rem;margin-bottom:1.1rem;}
.flow .st{padding:.6rem .85rem;color:#DCE4F2;border-right:1px solid rgba(255,255,255,.12);}
.flow .st:last-child{border-right:none;}
.flow .st b{display:block;color:#fff;font-size:.88rem;font-weight:600;}
.flow .st span{font-size:.75rem;color:#9FB0CC;line-height:1.3;display:block;margin-top:.1rem;}
.flow .st i{font-style:normal;display:inline-block;width:1.25rem;height:1.25rem;line-height:1.25rem;text-align:center;
border-radius:50%;background:var(--blue);color:#fff;font-size:.7rem;margin-right:.4rem;font-weight:600;}

/* panels and kpis */
.kpi{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:var(--r);padding:.75rem .95rem;min-height:104px;}
.kpi.teal{border-left-color:var(--teal);} .kpi.amber{border-left-color:var(--amber);} .kpi.red{border-left-color:var(--red);}
.kpi .l{color:var(--muted);font-size:.8rem;font-weight:500;}
.kpi .v{font-size:1.55rem;font-weight:700;line-height:1.25;font-variant-numeric:tabular-nums;}
.kpi .n{color:var(--muted);font-size:.76rem;}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:.9rem 1.1rem;margin-bottom:.8rem;}
.panel h4{margin:0 0 .5rem 0;font-size:.98rem;font-weight:600;}
.muted{color:var(--muted);font-size:.84rem;}
.sec{margin:1.3rem 0 .5rem 0;}
.sec .a{font-size:1.12rem;font-weight:600;}
.sec .b{color:var(--muted);font-size:.84rem;}

/* badges and chips */
.badge{display:inline-block;padding:.1rem .55rem;border-radius:999px;font-size:.74rem;font-weight:600;border:1px solid;}
.badge.green{background:#E3F4F1;color:#0A6B61;border-color:#B6E0DA;}
.badge.amber{background:#FBF0DA;color:#8A5A12;border-color:#EBD2A0;}
.badge.red{background:#FBE5E2;color:#9A2A1E;border-color:#EDBDB7;}
.badge.blue{background:#E6ECFD;color:#1F44B8;border-color:#BCCBF6;}
.badge.gray{background:#EDF0F4;color:#4A596F;border-color:#D3DAE3;}
.chip{display:inline-block;background:#E6ECFD;color:#1F44B8;border-radius:6px;padding:.15rem .6rem;font-weight:600;margin-right:.3rem;font-variant-numeric:tabular-nums;}
.arrow{color:var(--muted);margin-right:.3rem;}

/* banners */
.banner{border-radius:var(--r);padding:.8rem 1rem;border:1px solid;margin:.4rem 0 .8rem 0;}
.banner b{display:block;font-size:1rem;}
.banner.ok{background:#E3F4F1;border-color:#B6E0DA;color:#0A5C53;}
.banner.bad{background:#FBE5E2;border-color:#EDBDB7;color:#8A261B;}
.banner.info{background:#E6ECFD;border-color:#BCCBF6;color:#1F44B8;}

/* bars */
.bar{margin:.55rem 0;}
.bar .top{display:flex;justify-content:space-between;font-size:.86rem;margin-bottom:.2rem;}
.bar .top span:last-child{color:var(--muted);font-variant-numeric:tabular-nums;}
.bar .trk{height:9px;background:#E6EAF0;border-radius:5px;overflow:hidden;}
.bar .fill{height:100%;border-radius:5px;background:var(--blue);}
.bar .fill.hot{background:var(--amber);} .bar .fill.full{background:var(--red);} .bar .fill.teal{background:var(--teal);}

/* quote */
.quote{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:.9rem 1.1rem;}
.quote .amt{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.2;}
.quote .eq{color:var(--muted);font-size:.86rem;}

/* company card */
.co{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:.85rem 1rem;min-height:232px;}
.co .nm{font-weight:600;font-size:.98rem;}
.co .in{color:var(--muted);font-size:.78rem;margin-bottom:.45rem;}
.co .row{display:flex;justify-content:space-between;font-size:.84rem;padding:.18rem 0;border-top:1px solid #EDF0F4;}
.co .row span:first-child{color:var(--muted);}
.co .row span:last-child{font-variant-numeric:tabular-nums;font-weight:500;}

/* tabs, buttons, inputs */
.stTabs [data-baseweb="tab-list"]{gap:.25rem;border-bottom:1px solid var(--line);}
.stTabs [data-baseweb="tab"]{padding:.55rem .9rem;font-weight:500;color:var(--muted);border-radius:6px 6px 0 0;}
.stTabs [aria-selected="true"]{color:var(--blue)!important;font-weight:600;}
.stTabs [data-baseweb="tab-highlight"]{background-color:var(--blue)!important;}
.stButton>button{border-radius:var(--r);font-weight:600;border:1px solid var(--line);background:var(--panel);}
.stButton>button:hover{border-color:var(--blue);color:var(--blue);}
.stButton>button[kind="primary"]{background:var(--blue);border-color:var(--blue);color:#fff;}
.stButton>button[kind="primary"]:hover{background:#2449C4;color:#fff;}
.stButton>button:focus-visible{outline:3px solid #9DB4F7;outline-offset:1px;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:var(--r);overflow:hidden;}
[data-testid="stSidebar"]{background:var(--panel);border-right:1px solid var(--line);}
[data-testid="stSidebar"] .block-container{padding-top:1rem;}
.side-h{font-weight:700;font-size:1.05rem;margin-bottom:.1rem;}
.side-s{color:var(--muted);font-size:.78rem;margin-bottom:.8rem;}
.hr{border-top:1px solid var(--line);margin:.8rem 0;}
@media (max-width:1100px){.flow{grid-template-columns:repeat(4,1fr);}}
@media (max-width:760px){.flow{grid-template-columns:repeat(2,1fr);}.topbar{flex-direction:column;align-items:flex-start;}.topbar .clock{text-align:left;border-left:none;padding-left:0;}}
</style>
"""

FLOW = [("Request", "Client rents node hours; PAYG quote is shown"),
        ("Scheduler", "FCFS, SJF, Priority or Priority + Aging"),
        ("Banker’s check", "Grant only if the state stays safe"),
        ("Semaphore P()", "Take a permit from the resource pool"),
        ("Mutex escrow", "Wallet or credit locked under a mutex"),
        ("Time slices", "2-hour usage metered per tick"),
        ("Settlement", "Bill actual use, release the rest")]

def inject():
    st.markdown(CSS, unsafe_allow_html=True)

def esc(x):
    return html.escape(str(x))

def topbar(title, subtitle, clock_text, mode="simulated clock"):
    st.markdown(f'<div class="topbar"><div><div class="t">{esc(title)}</div><div class="s">{esc(subtitle)}</div></div>'
                f'<div class="clock"><b>{esc(clock_text)}</b><span>{esc(mode)}</span></div></div>', unsafe_allow_html=True)

def flow_strip():
    steps = "".join(f'<div class="st"><b><i>{i}</i>{esc(a)}</b><span>{esc(b)}</span></div>' for i, (a, b) in enumerate(FLOW, 1))
    st.markdown(f'<div class="flow">{steps}</div>', unsafe_allow_html=True)

def kpi_html(label, value, note="", accent="blue"):
    return f'<div class="kpi {accent}"><div class="l">{esc(label)}</div><div class="v">{esc(value)}</div><div class="n">{esc(note)}</div></div>'

def kpis(items):
    for col, it in zip(st.columns(len(items)), items):
        col.markdown(kpi_html(*it), unsafe_allow_html=True)

def section(title, note=""):
    n = f'<div class="b">{esc(note)}</div>' if note else ""
    st.markdown(f'<div class="sec"><div class="a">{esc(title)}</div>{n}</div>', unsafe_allow_html=True)

def kind_of(text):
    t = str(text).lower()
    if any(w in t for w in ("blocked", "refused", "unsafe", "reject", "unsafe")): return "red"
    if any(w in t for w in ("complet", "released", "unlocked", "credited", "terminated", "safe", "paid")): return "green"
    if any(w in t for w in ("pending", "ready", "waiting")): return "amber"
    if any(w in t for w in ("approved", "running", "locked", "permits", "allocat")): return "blue"
    return "gray"

def badge(text, kind=None):
    return f'<span class="badge {kind or kind_of(text)}">{esc(text)}</span>'

def banner(kind, title, body=""):
    b = f"<span>{esc(body)}</span>" if body else ""
    st.markdown(f'<div class="banner {kind}"><b>{esc(title)}</b>{b}</div>', unsafe_allow_html=True)

def sequence(seq):
    chips = '<span class="arrow">→</span>'.join(f'<span class="chip">{esc(p)}</span>' for p in seq)
    st.markdown(f'<div class="muted" style="margin:-.3rem 0 .8rem 0">Safe sequence&nbsp; {chips}</div>', unsafe_allow_html=True)

def bars(rows, title=""):
    """rows: (label, value, maximum, right_text, tone) with tone in {'', 'teal'}; colour warns when nearly full."""
    out = f"<h4>{esc(title)}</h4>" if title else ""
    for label, value, maximum, right, tone in rows:
        pct = 0 if not maximum else min(100, value / maximum * 100)
        cls = tone or ("full" if pct >= 100 else "hot" if pct >= 75 else "")
        out += (f'<div class="bar"><div class="top"><span>{esc(label)}</span><span>{esc(right)}</span></div>'
                f'<div class="trk"><div class="fill {cls}" style="width:{pct:.0f}%"></div></div></div>')
    st.markdown(f'<div class="panel">{out}</div>', unsafe_allow_html=True)

def company_card(c, cash):
    held = c.get("postpaid_held", 0) + c.get("invoice_due", 0)
    rows = ([("Credit used", f'{cash(held)} / {cash(c["credit_limit"])}')] if c["billing"] == "Post-paid"
            else [("Wallet", cash(c["wallet"])), ("In escrow", cash(c.get("escrow", 0)))])
    rows += [("Billed so far", cash(c.get("spent", 0))), ("Priority", f'{c["priority"]} (aging {c["wait_cycles"]})')]
    body = "".join(f'<div class="row"><span>{esc(a)}</span><span>{esc(b)}</span></div>' for a, b in rows)
    return (f'<div class="co"><div class="nm">{esc(c["id"])} · {esc(c["name"])}</div><div class="in">{esc(c["industry"])}</div>'
            f'{badge(c["plan"], "blue")}<div style="height:.45rem"></div>{body}</div>')

def quote_card(rate, hours, amount, note):
    st.markdown(f'<div class="quote"><div class="eq">PAYG quote</div><div class="amt">{esc(amount)}</div>'
                f'<div class="eq">{esc(rate)} per hour × {hours} h</div><div class="muted" style="margin-top:.4rem">{esc(note)}</div></div>',
                unsafe_allow_html=True)

STATUS_COLS = ("status", "Status", "State", "Outcome")
_STYLE = {"green": "background-color:#E3F4F1;color:#0A6B61;font-weight:600",
          "amber": "background-color:#FBF0DA;color:#8A5A12;font-weight:600",
          "red": "background-color:#FBE5E2;color:#9A2A1E;font-weight:600",
          "blue": "background-color:#E6ECFD;color:#1F44B8;font-weight:600",
          "gray": "background-color:#EDF0F4;color:#4A596F;font-weight:600"}

def show(df, index=False):
    """Version-tolerant table with colour-coded status columns."""
    cols = [c for c in df.columns if c in STATUS_COLS]
    data = df
    if cols and len(df):
        sty = df.style
        fn = getattr(sty, "map", None) or sty.applymap
        data = fn(lambda v: _STYLE[kind_of(v)], subset=cols)
    try: st.dataframe(data, width="stretch", hide_index=not index)
    except TypeError: st.dataframe(data, use_container_width=True, hide_index=not index)

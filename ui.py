"""Visual layer for the Streamlit app: palette, styles and HTML components."""
from html import escape

import streamlit as st

NAVY = "#0E1F3D"
TEAL = "#256F6B"
SLATE = "#5B6880"
LINE = "#DAE1EA"

PRIORITIES = ["URGENT", "HIGH", "MEDIUM", "LOW"]
# Warm means act now, cool means it can be scheduled.
PRIORITY_COLORS = ["#9A5B0B", "#DDA54A", "#256F6B", "#A8CECA"]

CSS = f"""
<style>
.block-container {{ max-width: 1280px; padding-top: 3.5rem; padding-bottom: 4rem; }}
h1, h2, h3 {{ color: {NAVY}; letter-spacing: -0.01em; }}
h3 {{ font-size: 1.15rem !important; font-weight: 600 !important; }}

.masthead h1 {{ font-size: 2rem; font-weight: 700; margin: 0; padding: 0; }}
.masthead p {{ color: {SLATE}; margin: .35rem 0 1.25rem; max-width: 68ch; }}

.summary {{ display: flex; flex-wrap: wrap; gap: 1px; background: #2B3E63; border-radius: 10px; overflow: hidden; margin-bottom: 1.25rem; }}
.stat {{ flex: 1 1 160px; background: {NAVY}; padding: 1.1rem 1.25rem; color: #FFFFFF; }}
.stat .label {{ font-size: .85rem; color: #B9C6DA; }}
.stat .value {{ font-size: 2.1rem; font-weight: 600; line-height: 1.25;
  font-variant-numeric: tabular-nums; }}
.stat .note {{ font-size: .8rem; color: #8FC7C1; }}
.stat.alert .value, .stat.alert .note {{ color: #F0BC62; }}

button[data-baseweb="tab"] {{ padding: .75rem .25rem; margin-right: 1.5rem; }}
button[data-baseweb="tab"] p {{ font-size: .95rem; font-weight: 600; }}

div[data-testid="stForm"] {{ border: 1px solid {LINE}; border-radius: 10px; padding: 1.25rem; }}

.ticket {{ border: 1px solid {LINE}; border-radius: 10px; overflow: hidden; margin-bottom: 1rem; }}
.ticket header {{ display: flex; justify-content: space-between; align-items: center;
  background: {NAVY}; color: #FFFFFF; padding: .8rem 1.1rem; font-weight: 600; }}
.ticket dl {{ display: grid; grid-template-columns: 8rem 1fr; gap: .6rem 1rem; margin: 0; padding: 1.1rem; }}
.ticket dt {{ color: {SLATE}; }}
.ticket dd {{ margin: 0; color: {NAVY}; overflow-wrap: anywhere; }}

.badge {{ padding: .15rem .7rem; border-radius: 999px; font-size: .78rem; font-weight: 700; }}
.badge-urgent {{ background: #9A5B0B; color: #FFFFFF; }}
.badge-high {{ background: #F6D99F; color: #5C3705; }}
.badge-medium {{ background: #CFE6E3; color: #164744; }}
.badge-low {{ background: #EEF2F6; color: #3D4A63; }}

.brand {{ font-size: 1.25rem; font-weight: 700; color: #FFFFFF; }}
.brand-sub {{ font-size: .85rem; color: #B9C6DA; margin-bottom: .5rem; }}
.engine {{ display: flex; gap: .55rem; align-items: center; font-size: .9rem; }}
.engine i {{ width: .55rem; height: .55rem; border-radius: 50%; background: #F0BC62; }}
.engine.on i {{ background: #7FBDB6; }}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{ color: #B9C6DA; opacity: 1; }}
</style>
"""


def column_labels(df):
    """Readable table headers without renaming the underlying data."""
    acronyms = {"Id": "ID", "Sla": "SLA", "Usd": "(USD)", "Pm": "PM"}
    labels = {}
    for col in df.columns:
        words = str(col).replace("_", " ").title().split()
        label = " ".join(acronyms.get(w, w) for w in words)
        labels[col] = label[0] + label[1:]
    return labels


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def masthead(title: str, subtitle: str):
    st.markdown(
        f"<div class='masthead'><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>",
        unsafe_allow_html=True,
    )


def summary_band(stats):
    """stats: list of (label, value, note, needs_attention)."""
    cells = "".join(
        f"<div class='stat{' alert' if alert else ''}'><div class='label'>{escape(label)}</div>"
        f"<div class='value'>{escape(str(value))}</div><div class='note'>{escape(note)}</div></div>"
        for label, value, note, alert in stats
    )
    st.markdown(f"<div class='summary'>{cells}</div>", unsafe_allow_html=True)


def sidebar_brand(engine_label: str, ai_active: bool):
    st.markdown(
        "<div class='brand'>Ops Command Center</div>"
        "<div class='brand-sub'>Facilities and administration</div>"
        f"<div class='engine{' on' if ai_active else ''}'><i></i>{escape(engine_label)}</div>",
        unsafe_allow_html=True,
    )


def ticket_card(t: dict):
    # Ticket text comes from inbound messages, so everything is escaped.
    rows = [
        ("Category", t["category"]),
        ("Assigned team", t["assigned_team"]),
        ("Location", t["location"]),
        ("Due by", t["sla_due_by"]),
        ("Summary", t["issue_summary"]),
    ]
    body = "".join(f"<dt>{k}</dt><dd>{escape(str(v))}</dd>" for k, v in rows)
    prio = str(t["priority"])
    st.markdown(
        f"<div class='ticket'><header><span>{escape(str(t['ticket_id']))}</span>"
        f"<span class='badge badge-{escape(prio.lower())}'>{escape(prio.title())}</span></header>"
        f"<dl>{body}</dl></div>",
        unsafe_allow_html=True,
    )


def style_chart(chart):
    return (
        chart.configure_view(strokeWidth=0)
        .configure_axis(labelColor=SLATE, titleColor=SLATE, gridColor="#EBEFF4",
                        domainColor=LINE, tickColor=LINE, labelFontSize=12,
                        titleFontWeight="normal", labelLimit=220)
        .configure_legend(orient="top", title=None, labelColor=NAVY, symbolType="square")
    )

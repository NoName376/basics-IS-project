"""Family Budget Tracker - web application (Streamlit).

Information Systems team project, Team 38.
Application & Development: Akhmetshiev Arman (24B030051).

Run locally:
    streamlit run app.py
With PostgreSQL:
    set DATABASE_URL=postgresql://budget_user:password@localhost:5432/family_budget
"""

from __future__ import annotations

import html
import os
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

# Streamlit Community Cloud passes configuration through st.secrets, not through
# environment variables. Promote the secret before settings are read.
try:  # pragma: no cover - only runs on Streamlit Cloud
    if not os.getenv("DATABASE_URL") and "DATABASE_URL" in st.secrets:
        os.environ["DATABASE_URL"] = str(st.secrets["DATABASE_URL"])
except Exception:  # noqa: BLE001 - no secrets file locally
    pass

from core.config import load_settings
from core.db import Database
from core.export import transactions_to_csv
from core.i18n import DEFAULT_LANGUAGE, LANGUAGES, category_label, month_label, t
from core.insights import build_insights
from core.presentation import budget_rows_html, trend_html
from core.report import monthly_report_csv
from core.services import (
    AccessDenied,
    AuthError,
    BudgetService,
    ConflictError,
    NotFound,
)
from core.validators import ValidationError, add_months, format_money, month_bounds

settings = load_settings()

PROJECT_ROOT = Path(__file__).resolve().parent
RECEIPT_DIR = PROJECT_ROOT / "data" / "receipts"

PAGE_ICON = "💰"
NAV_ITEMS = [
    "Dashboard",
    "Add transaction",
    "History",
    "Search",
    "Categories & budgets",
    "Family members",
    "Audit log",
]

# Screens that only the family admin may open. The service layer checks the role
# again on every action, so this list only keeps the menu honest.
ADMIN_PAGES = {"Categories & budgets", "Family members", "Audit log"}

NAV_KEYS = {
    "Dashboard": "nav.dashboard",
    "Add transaction": "nav.add",
    "History": "nav.history",
    "Search": "nav.search",
    "Categories & budgets": "nav.categories",
    "Family members": "nav.members",
    "Audit log": "nav.audit",
}


def lang() -> str:
    return st.session_state.get("language", DEFAULT_LANGUAGE)


def tr(key: str, **params: object) -> str:
    return t(key, lang(), **params)


def language_selector(key: str = "language_name") -> None:
    """Pick a language by its name; the code is stored separately.

    Keeping the widget value as the human name avoids the mismatch between a
    formatted label and the stored code.
    """
    names = list(LANGUAGES.values())
    current = LANGUAGES.get(lang(), names[0])
    picked = st.selectbox(tr("shell.language"), names, index=names.index(current), key=key)
    st.session_state["language"] = next(code for code, name in LANGUAGES.items() if name == picked)

CSS = """
<style>
:root {
    --fbt-ink: #101828;
    --fbt-muted: #667085;
    --fbt-line: #E4E7EC;
    --fbt-brand: #0F766E;
}
.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px;}
h1, h2, h3 {letter-spacing: -0.02em; color: var(--fbt-ink);}
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid var(--fbt-line);
    border-radius: 14px;
    padding: 16px 18px 12px 18px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, .04);
}
[data-testid="stMetricLabel"] p {color: var(--fbt-muted); font-size: .82rem; letter-spacing: .02em;}
[data-testid="stMetricValue"] {font-size: 1.55rem;}
.fbt-hero {
    background: linear-gradient(135deg, #0F766E 0%, #115E59 55%, #134E4A 100%);
    color: #FFFFFF; border-radius: 22px; padding: 34px 34px 30px 34px;
    box-shadow: 0 18px 40px -18px rgba(15, 118, 110, .55);
}
.fbt-hero h1 {color: #FFFFFF; font-size: 2.05rem; margin: 0 0 .4rem 0;}
.fbt-hero p {color: #CCFBF1; margin: 0; font-size: .98rem; line-height: 1.55;}
.fbt-pill {
    display: inline-block; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25);
    color: #F0FDFA; border-radius: 999px; padding: 4px 12px; font-size: .74rem;
    letter-spacing: .06em; text-transform: uppercase; margin-bottom: 16px;
}
.fbt-sub {color: var(--fbt-muted); font-size: .84rem; margin: 0 0 14px 0;}
.budget-head {display:flex; justify-content:space-between; font-size:.86rem; color:var(--fbt-ink); margin: 12px 0 5px 0;}
.budget-head span:last-child {color: var(--fbt-muted); font-variant-numeric: tabular-nums;}
.budget-track {background:#F2F4F7; border-radius:999px; height:9px; overflow:hidden;}
.budget-fill {height:100%; border-radius:999px;}
.fill-ok {background: #12B76A;}
.fill-warning {background: #F79009;}
.fill-over {background: #F04438;}
.budget-note {font-size:.76rem; color:var(--fbt-muted); margin-top:4px;}
.fbt-empty {border:1px dashed var(--fbt-line); border-radius:14px; padding:34px; text-align:center; color:var(--fbt-muted);}
[data-testid="stSidebar"] {background:#FCFCFD; border-right:1px solid var(--fbt-line);}
.fbt-brand {font-weight:700; font-size:1.02rem; color:var(--fbt-ink); letter-spacing:-.01em;}
.fbt-brand small {display:block; font-weight:500; color:var(--fbt-muted); font-size:.76rem; letter-spacing:.04em;}
.trend-plot {display:flex; align-items:flex-end; gap:10px; height:190px; padding-top:8px;}
.trend-col {flex:1; display:flex; flex-direction:column; align-items:center; height:100%;}
.trend-bars {flex:1; display:flex; align-items:flex-end; gap:4px; width:100%; justify-content:center;}
.trend-bar {width:15px; border-radius:4px 4px 0 0; min-height:2px;}
.trend-bar.income {background:#0F766E;}
.trend-bar.expense {background:#F04438;}
.trend-label {font-size:.72rem; color:#667085; margin-top:6px;}
.trend-legend {display:flex; gap:16px; font-size:.76rem; color:#667085; margin-top:10px;}
.legend-dot {width:9px;height:9px;border-radius:3px;display:inline-block;margin-right:5px;}

/* ---------- phones: 360-430 px wide ---------- */
@media (max-width: 700px) {
    .block-container {padding: 0.9rem 0.7rem 2rem 0.7rem;}
    h1 {font-size: 1.55rem;}
    h2 {font-size: 1.3rem;}
    h3 {font-size: 1.1rem;}
    p, li {font-size: 0.95rem; line-height: 1.45;}

    [data-testid="stMetric"] {padding: 12px 12px 8px 12px; border-radius: 12px;}
    [data-testid="stMetricValue"] {font-size: 1.25rem;}
    [data-testid="stMetricLabel"] p {font-size: 0.75rem;}
    [data-testid="stMetricDelta"] {font-size: 0.72rem;}

    /* Metric cards wrap into two columns instead of four squeezed ones. */
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
        flex-wrap: wrap; gap: 0.55rem;
    }
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div {
        flex: 1 1 46% !important;
        min-width: 46% !important;
        width: auto !important;
    }

    /* Everything else stacks: content columns, forms, filters. */
    div[data-testid="stHorizontalBlock"]:not(:has([data-testid="stMetric"])) {
        flex-direction: column; gap: 0.6rem;
    }
    div[data-testid="stHorizontalBlock"]:not(:has([data-testid="stMetric"])) > div {
        width: 100% !important;
        min-width: 100% !important;
    }

    /* Full-width tap targets. */
    div.stButton > button, div.stDownloadButton > button {width: 100%; min-height: 2.75rem;}
    div[data-testid="stForm"] button {min-height: 2.75rem;}

    /* Tables scroll sideways instead of clipping. */
    [data-testid="stDataFrame"] {overflow-x: auto;}
    [data-testid="stDataFrame"] > div {min-width: 640px;}

    /* Chart and budget bars need a little less height on a phone. */
    .trend-plot {height: 150px; gap: 6px;}
    .trend-bar {width: 10px;}
    .budget-head {font-size: 0.82rem;}

    /* Login hero: smaller, less padding. */
    .fbt-hero {padding: 22px 18px 20px 18px; border-radius: 16px;}
    .fbt-hero h1 {font-size: 1.6rem;}
    .fbt-hero p {font-size: 0.9rem;}
    .fbt-pill {font-size: 0.66rem;}
}

/* Very narrow phones (iPhone SE and similar). */
@media (max-width: 380px) {
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div {
        flex: 1 1 100% !important; min-width: 100% !important;
    }
}
</style>
"""


# --------------------------------------------------------------------------- runtime
@st.cache_resource(show_spinner=False)
def get_runtime(database_url: str | None, sqlite_path: str, currency: str) -> tuple[Database, BudgetService]:
    db = Database(database_url, sqlite_path)
    db.init_schema()
    return db, BudgetService(db, currency)


def get_service() -> tuple[Database, BudgetService]:
    return get_runtime(settings.database_url, str(settings.sqlite_path), settings.currency)


# --------------------------------------------------------------------------- helpers
def money(cents: int | None) -> str:
    return format_money(cents, settings.currency)


def full_date(day: date) -> str:
    return day.strftime("%d %b %Y")


def flash(kind: str, message: str) -> None:
    st.session_state["flash"] = (kind, message)


def show_flash() -> None:
    payload = st.session_state.pop("flash", None)
    if not payload:
        return
    kind, message = payload
    {"success": st.success, "error": st.error, "warning": st.warning}.get(kind, st.info)(message)


def recent_months(count: int = 12) -> list[tuple[int, int, str]]:
    today = date.today()
    options = []
    for offset in range(count):
        year, month = add_months(today.year, today.month, -offset)
        options.append((year, month, month_label(year, month, lang())))
    return options


def month_picker(key: str, count: int = 12) -> tuple[int, int]:
    options = recent_months(count)
    labels = [label for _, _, label in options]
    chosen = st.selectbox(tr("dash.month"), labels, key=key)
    index = labels.index(chosen)
    year, month, _ = options[index]
    return year, month


# --------------------------------------------------------------------------- auth screen
def render_auth(svc: BudgetService) -> None:
    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        st.markdown(
            f"""
            <div class="fbt-hero">
                <div class="fbt-pill">{html.escape(settings.team)} · Information Systems</div>
                <h1>Family Budget Tracker</h1>
                <p>{html.escape(tr("auth.tagline"))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        c1, c2, c3 = st.columns(3)
        c1.metric(tr("auth.tables"), "4")
        c2.metric(tr("auth.roles"), "2")
        c3.metric(tr("auth.members"), "5")
        st.caption(tr("auth.note"))

    with right:
        st.write("")
        language_selector()
        tab_login, tab_register = st.tabs([tr("auth.signin"), tr("auth.signup")])

        with tab_login:
            with st.form("login_form"):
                st.subheader(tr("auth.welcome"))
                email = st.text_input(tr("auth.email"), placeholder="name@mail.com")
                password = st.text_input(tr("auth.password"), type="password")
                submitted = st.form_submit_button(tr("auth.signin"), type="primary", use_container_width=True)

            if submitted:
                locked_until = st.session_state.get("locked_until", 0)
                now = pd.Timestamp.now().timestamp()
                if locked_until and now < locked_until:
                    st.error(f"{tr('auth.locked')} {int(locked_until - now)}")
                else:
                    try:
                        user = svc.authenticate(email, password)
                    except (AuthError, ValidationError) as exc:
                        attempts = st.session_state.get("failed_attempts", 0) + 1
                        st.session_state["failed_attempts"] = attempts
                        if attempts >= settings.max_login_attempts:
                            st.session_state["locked_until"] = now + settings.lockout_seconds
                            st.session_state["failed_attempts"] = 0
                            st.error(tr("auth.locked_long"))
                        else:
                            st.error(str(exc))
                    else:
                        st.session_state.update(
                            {"user": user, "failed_attempts": 0, "locked_until": 0}
                        )
                        st.rerun()

        with tab_register:
            mode_labels = {tr("auth.new_family"): True, tr("auth.join_family"): False}
            mode_choice = st.radio(
                "How do you join?", list(mode_labels), horizontal=True, label_visibility="collapsed"
            )
            creating = mode_labels[mode_choice]
            with st.form("register_form"):
                st.subheader(tr("auth.new_family") if creating else tr("auth.join_family"))
                family_name = st.text_input(tr("auth.family_name"), placeholder="Akhmetshiev Family") if creating else ""
                invite_code = "" if creating else st.text_input(tr("auth.invite_code"), placeholder="A7K2QX", max_chars=6)
                full_name = st.text_input(tr("auth.full_name"), placeholder="Arman Akhmetshiev")
                email = st.text_input(tr("auth.email"), placeholder="name@mail.com")
                password = st.text_input(
                    tr("auth.password"), type="password", help=tr("auth.password_help")
                )
                submitted = st.form_submit_button(tr("auth.signup"), type="primary", use_container_width=True)

            if submitted:
                try:
                    if creating:
                        user = svc.register_family(family_name, full_name, email, password)
                    else:
                        user = svc.join_family(invite_code, full_name, email, password)
                except (ValidationError, ConflictError) as exc:
                    st.error(str(exc))
                else:
                    st.session_state.update({"user": user})
                    st.rerun()

        st.caption(f"{tr('shell.backend')}: {settings.backend}")


# --------------------------------------------------------------------------- app shell
def render_sidebar(svc: BudgetService, db: Database, user: dict[str, Any]) -> str:
    family = svc.get_family(user["family_id"])
    counts = db.query_one(
        "SELECT COUNT(*) AS n FROM transactions WHERE family_id = ?", (user["family_id"],)
    ) or {"n": 0}

    with st.sidebar:
        st.markdown(
            f'<div class="fbt-brand">💰 {html.escape(settings.app_name)}<small>{html.escape(settings.team)}</small></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(f"**{html.escape(user['full_name'])}**")
        role_label = tr("shell.admin") if user["role"] == "admin" else tr("shell.member")
        st.caption(f"{role_label} · {html.escape(family['name'])}")

        # Admin-only screens are not shown to members at all. The server still
        # checks the role on every action, so hiding the menu is only cosmetic.
        visible = [item for item in NAV_ITEMS if item not in ADMIN_PAGES or user["role"] == "admin"]
        page_labels = {tr(NAV_KEYS[item]): item for item in visible}
        page_label = st.radio(
            "Navigation", list(page_labels), key="page_label", label_visibility="collapsed"
        )
        page = page_labels[page_label]

        st.divider()
        language_selector()
        st.caption(f"{tr('shell.backend')}: {db.label}")
        st.caption(f"{tr('shell.stored')}: {int(counts['n'])}")
        if st.button(tr("shell.signout"), use_container_width=True):
            # Clearing session_state while widgets exist raises in Streamlit,
            # so the request is handled at the top of the next run.
            st.session_state["logout_requested"] = True
            st.rerun()
    return page


def render_app(svc: BudgetService, db: Database, user: dict[str, Any]) -> None:
    page = render_sidebar(svc, db, user)
    show_flash()
    if page == "Dashboard":
        render_dashboard(svc, user)
    elif page == "Add transaction":
        render_add_transaction(svc, user)
    elif page == "History":
        render_history(svc, user)
    elif page == "Search":
        render_search(svc, user)
    elif page == "Categories & budgets":
        render_categories(svc, user)
    elif page == "Family members":
        render_members(svc, user)
    elif page == "Audit log":
        render_audit(svc, user)


# --------------------------------------------------------------------------- dashboard
def render_dashboard(svc: BudgetService, user: dict[str, Any]) -> None:
    head_left, head_right = st.columns([3, 1])
    with head_right:
        year, month = month_picker("dash_month")

    summary = svc.month_summary(user["family_id"], year, month)
    lifetime = svc.lifetime_balance(user["family_id"])
    budgets = svc.budget_status(user["family_id"], year, month)
    trend = svc.monthly_trend(user["family_id"], 6)

    first_name = user["full_name"].split()[0]
    with head_left:
        st.markdown(f"## {month_label(year, month, lang())}")
        st.caption(f"{tr('dash.subtitle')} · {first_name}")

    quick_add, quick_limits, _ = st.columns([1, 1, 2])
    if quick_add.button(f"＋ {tr('dash.quick_add')}", use_container_width=True):
        st.session_state["page_label"] = tr("nav.add")
        st.rerun()
    if quick_limits.button(tr("dash.manage_budgets"), use_container_width=True):
        st.session_state["page_label"] = tr("nav.categories")
        st.rerun()

    c1, c2, c3, c4 = st.columns(4)
    income_delta = summary["income_cents"] - summary["prev_income_cents"]
    expense_delta = summary["expense_cents"] - summary["prev_expense_cents"]
    c1.metric(tr("dash.income"), money(summary["income_cents"]), f"{money(income_delta)} {tr('dash.vs_prev')}")
    c2.metric(
        tr("dash.expenses"),
        money(summary["expense_cents"]),
        f"{money(expense_delta)} {tr('dash.vs_prev')}",
        delta_color="inverse",
    )
    c3.metric(tr("dash.balance"), money(summary["balance_cents"]))
    rate = summary["savings_rate"]
    c4.metric(tr("dash.savings"), "—" if rate is None else f"{rate * 100:.0f}%")

    st.caption(
        f"{tr('dash.all_time')}: {money(lifetime['balance_cents'])}  ·  "
        f"{summary['transaction_count']} {tr('dash.tx_count')}  ·  "
        f"{tr('dash.income').lower()} {money(lifetime['income_cents'])} / "
        f"{tr('dash.expenses').lower()} {money(lifetime['expense_cents'])}"
    )

    alerts = [
        row
        for row in budgets
        if row.get("limit_cents") and row["spent_cents"] >= row["limit_cents"] * 0.8
    ]
    for row in alerts[:3]:
        share = row["spent_cents"] / row["limit_cents"]
        status = tr("dash.over_limit") if share >= 1 else tr("dash.near_limit")
        text = f"**{row['name']}** — {money(row['spent_cents'])} / {money(row['limit_cents'])} · {status}"
        if share >= 1:
            st.error(text)
        else:
            st.warning(text)

    st.download_button(
        tr("dash.report"),
        data=monthly_report_csv(summary, budgets, settings.currency),
        file_name=f"family-budget-report-{year:04d}-{month:02d}.csv",
        mime="text/csv",
    )

    left, right = st.columns([1, 1], gap="large")
    with left, st.container(border=True):
        st.markdown(f"#### {tr('dash.budgets')}")
        st.caption(tr("dash.budgets_hint"))
        if budgets:
            st.markdown(budget_rows_html(budgets, label=lambda name: category_label(name, lang())), unsafe_allow_html=True)
        else:
            st.info(tr("dash.empty"))

    with right, st.container(border=True):
        st.markdown(f"#### {tr('dash.insights')}")
        st.caption(tr("dash.insights_hint"))
        for insight in build_insights(svc, user["family_id"], year, month):
            params = dict(insight["params"])
            if "category" in params:
                params["category"] = category_label(str(params["category"]), lang())
            st.markdown(f"- {tr(insight['key'], **params)}")

    st.write("")
    with st.container(border=True):
        st.markdown(f"#### {tr('dash.trend')}")
        st.caption(tr("dash.trend_hint"))
        st.markdown(
            trend_html(
                trend,
                settings.currency,
                income_label=tr("dash.income"),
                expense_label=tr("dash.expenses"),
            ),
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown(f"### {tr('dash.recent')}")
    rows = svc.list_transactions(user["family_id"], limit=8)
    if not rows:
        st.markdown(
            f'<div class="fbt-empty">{html.escape(tr("dash.empty"))}</div>',
            unsafe_allow_html=True,
        )
    else:
        table = pd.DataFrame(
            [
                {
                    "Date": full_date(row["occurred_on"]),
                    "Type": row["kind"].title(),
                    "Category": category_label(row["category"], lang()),
                    "Member": row["member"],
                    "Amount": money(row["amount_cents"] * (1 if row["kind"] == "income" else -1)),
                    "Note": row["note"],
                }
                for row in rows
            ]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------- add transaction
def render_add_transaction(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('page.add')}")
    st.caption(tr("page.add_hint"))

    version = st.session_state.setdefault("tx_version", 0)
    categories = svc.list_categories(user["family_id"])
    expense = [c for c in categories if c["kind"] == "expense"]
    income = [c for c in categories if c["kind"] == "income"]
    kind_labels = {"expense": tr("add.expense"), "income": tr("add.income")}

    left, right = st.columns([1.15, 0.85], gap="large")
    with left:
        with st.container(border=True):
            with st.form(f"tx_form_{version}"):
                kind_choice = st.radio(
                    tr("add.type"),
                    [kind_labels["expense"], kind_labels["income"]],
                    horizontal=True,
                    key=f"kind_{version}",
                )
                kind = "expense" if kind_choice == kind_labels["expense"] else "income"
                pool = expense if kind == "expense" else income
                amount = st.number_input(
                    tr("add.amount"), min_value=0.0, step=500.0, format="%.2f", key=f"amt_{version}"
                )
                name_to_id = {category_label(c["name"], lang()): c["id"] for c in pool}
                chosen_name = st.selectbox(
                    tr("add.category"),
                    list(name_to_id) or [tr("add.no_categories")],
                    key=f"cat_{version}",
                )
                category_id = name_to_id.get(chosen_name)
                occurred = st.date_input(
                    tr("add.date"), value=date.today(), max_value=date.today(), key=f"day_{version}"
                )
                note = st.text_input(
                    tr("add.note"), placeholder=tr("add.note_ph"), max_chars=280, key=f"note_{version}"
                )
                receipt = st.file_uploader(
                    tr("add.receipt"),
                    type=["png", "jpg", "jpeg", "pdf"],
                    key=f"receipt_{version}",
                )
                allow_duplicate = st.checkbox(tr("add.allow_duplicate"), key=f"dup_{version}")
                submitted = st.form_submit_button(tr("add.save"), type="primary", use_container_width=True)

        if submitted:
            try:
                transaction_id = svc.add_transaction(
                    user, kind, amount, category_id, occurred, note, allow_duplicate=allow_duplicate
                )
                if receipt is not None:
                    data = receipt.getvalue()
                    # All checks run before the file is written: a rejected
                    # receipt must not leave an orphan file in data/receipts.
                    svc.validate_receipt(receipt.type, len(data), receipt.name)
                    svc.check_receipt_target(user, transaction_id)
                    suffix = Path(receipt.name).suffix.lower() or ".bin"
                    stored = f"{uuid.uuid4().hex}{suffix}"
                    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
                    target = RECEIPT_DIR / stored
                    target.write_bytes(data)
                    try:
                        svc.add_receipt(
                            user,
                            transaction_id,
                            receipt.name,
                            str(target.relative_to(PROJECT_ROOT)),
                            receipt.type,
                            len(data),
                        )
                    except Exception:
                        target.unlink(missing_ok=True)
                        raise
            except ValidationError as exc:
                if getattr(exc, "field", "") == "duplicate":
                    st.warning(tr("add.duplicate_warning"))
                else:
                    st.error(exc.message)
                if "transaction_id" in locals():
                    st.caption(tr("add.receipt_failed"))
                    st.session_state["tx_version"] = version + 1
            else:
                st.session_state["tx_version"] = version + 1
                selected = chosen_name if category_id else tr("add.category")
                suffix = tr("add.with_receipt") if receipt is not None else ""
                flash(
                    "success",
                    tr(
                        "add.saved",
                        kind=kind_labels[kind],
                        amount=money(int(round(amount * 100))),
                        category=selected,
                        receipt=suffix,
                    ),
                )
                st.rerun()

    with right:
        with st.container(border=True):
            st.markdown(f"#### {tr('add.rules_title')}")
            st.caption(tr("add.rules_hint"))
            st.markdown(
                "\n".join(
                    f"- {tr(key)}"
                    for key in ("add.rule1", "add.rule2", "add.rule3", "add.rule4", "add.rule5")
                )
            )
        st.write("")
        with st.container(border=True):
            st.markdown(f"#### {tr('add.this_month')}")
            summary = svc.month_summary(user["family_id"], date.today().year, date.today().month)
            st.metric(tr("add.spent_so_far"), money(summary["expense_cents"]))
            st.metric(tr("add.balance"), money(summary["balance_cents"]))


# --------------------------------------------------------------------------- history
PERIOD_KEYS = {
    "This month": "hist.this_month",
    "Last 3 months": "hist.last3",
    "This year": "hist.this_year",
    "All time": "hist.all_time",
}


def render_history(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('page.history')}")
    st.caption(tr("page.history_hint"))

    categories = svc.list_categories(user["family_id"])
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2])
    period_labels = {tr(i18n_key): english for english, i18n_key in PERIOD_KEYS.items()}
    period = period_labels[c1.selectbox(tr("hist.period"), list(period_labels), index=0)]
    kind_labels = {tr("hist.all"): "All", tr("hist.expenses"): "Expenses", tr("hist.income"): "Income"}
    kind_filter = kind_labels[c2.selectbox(tr("hist.type"), list(kind_labels))]
    category_filter = c3.selectbox(
        tr("hist.category"),
        [tr("hist.all")] + sorted({category_label(c["name"], lang()) for c in categories}),
    )
    search = c4.text_input(tr("hist.search"), placeholder=tr("hist.search_ph"))

    today = date.today()
    start: date | None = None
    end: date | None = today
    if period == "This month":
        start, end = month_bounds(today.year, today.month)
    elif period == "Last 3 months":
        year, month = add_months(today.year, today.month, -2)
        start = date(year, month, 1)
    elif period == "This year":
        start = date(today.year, 1, 1)

    kind = None if kind_filter == "All" else ("expense" if kind_filter == "Expenses" else "income")
    category_id = None
    if category_filter != tr("hist.all"):
        category_id = next(
            (c["id"] for c in categories if category_label(c["name"], lang()) == category_filter), None
        )

    rows = svc.list_transactions(
        user["family_id"], start=start, end=end, kind=kind, category_id=category_id, search=search
    )
    income = sum(r["amount_cents"] for r in rows if r["kind"] == "income")
    expense = sum(r["amount_cents"] for r in rows if r["kind"] == "expense")

    m1, m2, m3 = st.columns(3)
    m1.metric(tr("hist.rows"), len(rows))
    m2.metric(tr("hist.income_sel"), money(income))
    m3.metric(tr("hist.expense_sel"), money(expense))

    if not rows:
        st.markdown(
            f'<div class="fbt-empty">{html.escape(tr("hist.empty"))}</div>', unsafe_allow_html=True
        )
        return

    table = pd.DataFrame(
        [
            {
                tr("hist.col_id"): row["code"],
                tr("hist.col_date"): full_date(row["occurred_on"]),
                tr("hist.col_type"): tr("add.income") if row["kind"] == "income" else tr("add.expense"),
                tr("hist.col_category"): category_label(row["category"], lang()),
                tr("hist.col_member"): row["member"],
                tr("hist.col_amount"): money(row["amount_cents"]),
                tr("hist.col_receipt"): "📎" if row.get("has_receipt") else "—",
                tr("hist.col_note"): row["note"],
            }
            for row in rows
        ]
    )
    st.dataframe(table, use_container_width=True, hide_index=True, height=380)

    with_receipts = [row for row in rows if row.get("has_receipt")]
    if with_receipts:
        with st.expander(tr("hist.view_receipt")):
            labels = {
                f'{row["code"]} · {full_date(row["occurred_on"])} · {money(row["amount_cents"])}': row["id"]
                for row in with_receipts
            }
            choice = st.selectbox(tr("hist.transaction"), list(labels), label_visibility="collapsed")
            attachments = svc.receipts_for(user["family_id"], labels[choice])
            if attachments:
                record = attachments[0]
                path = PROJECT_ROOT / record["stored_name"]
                if not path.exists():
                    st.caption(tr("hist.file_missing"))
                elif record["content_type"] == "application/pdf":
                    st.download_button(
                        tr("hist.open_pdf"),
                        data=path.read_bytes(),
                        file_name=record["original_name"],
                        mime="application/pdf",
                    )
                else:
                    st.image(str(path), width=380)
                st.caption(
                    f'{record["original_name"]} · {record["content_type"]} · {record["file_size"] / 1024:.0f} KB'
                )

    dl, manage = st.columns([1, 1.4])
    dl.download_button(
        tr("hist.download_csv"),
        data=transactions_to_csv(rows),
        file_name=f"family-budget-{today.isoformat()}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    with manage:
        with st.expander(tr("hist.delete")):
            options = {
                f'{r["code"]} · {full_date(r["occurred_on"])} · {category_label(r["category"], lang())} · {money(r["amount_cents"])}': r["id"]
                for r in rows
            }
            label = st.selectbox(tr("hist.row"), list(options), label_visibility="collapsed")
            if st.button(tr("hist.delete_selected"), type="primary"):
                try:
                    svc.delete_transaction(user, options[label])
                except (AccessDenied, NotFound) as exc:
                    st.error(str(exc))
                else:
                    flash("success", tr("hist.deleted"))
                    st.rerun()


# --------------------------------------------------------------------------- search
def render_search(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('search.title')}")
    st.caption(tr("search.hint"))

    query = st.text_input(
        tr("search.placeholder"),
        placeholder=tr("search.example"),
        label_visibility="collapsed",
    )
    if len((query or "").strip()) < 2:
        st.info(tr("search.too_short"))
        return

    found = svc.search_all(user, query)
    total = sum(len(rows) for rows in found.values())
    if not total:
        st.info(tr("search.nothing"))
        return
    st.caption(tr("search.found", count=total))

    if found["transactions"]:
        st.markdown(f"### {tr('search.transactions')} · {len(found['transactions'])}")
        table = pd.DataFrame(
            [
                {
                    tr("hist.col_id"): row["code"],
                    tr("hist.col_date"): full_date(row["occurred_on"]),
                    tr("hist.col_type"): tr("add.income") if row["kind"] == "income" else tr("add.expense"),
                    tr("hist.col_category"): category_label(row["category"], lang()),
                    tr("hist.col_member"): row["member"],
                    tr("hist.col_amount"): money(row["amount_cents"]),
                    tr("hist.col_note"): row["note"],
                }
                for row in found["transactions"]
            ]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)

    if found["categories"]:
        st.markdown(f"### {tr('search.categories')} · {len(found['categories'])}")
        table = pd.DataFrame(
            [
                {
                    tr("search.col_name"): row["name"],
                    tr("search.col_kind"): tr("add.income") if row["kind"] == "income" else tr("add.expense"),
                    tr("search.col_limit"): money(int(row["monthly_limit_cents"]))
                    if row["monthly_limit_cents"]
                    else tr("search.no_limit"),
                    tr("search.col_status"): tr("search.active") if int(row["is_active"]) else tr("search.archived"),
                }
                for row in found["categories"]
            ]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)

    if found["members"]:
        st.markdown(f"### {tr('search.members')} · {len(found['members'])}")
        table = pd.DataFrame(
            [
                {
                    tr("mem.col_name"): row["full_name"],
                    tr("mem.col_email"): row["email"],
                    tr("search.col_role"): tr("mem.admin") if row["role"] == "admin" else tr("mem.member"),
                    tr("search.col_status"): tr("mem.active") if int(row["is_active"]) else tr("mem.deactivated"),
                }
                for row in found["members"]
            ]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------- categories
def render_categories(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('page.categories')}")
    st.caption(tr("page.categories_hint"))

    year, month = month_picker("cat_month")
    budgets = svc.budget_status(user["family_id"], year, month)
    categories = svc.list_categories(user["family_id"])

    left, right = st.columns([1.2, 0.8], gap="large")
    with left, st.container(border=True):
        st.markdown(f"#### {tr('cat.limits')}")
        st.caption(month_label(year, month, lang()))
        st.markdown(
            budget_rows_html(budgets, label=lambda name: category_label(name, lang()))
            or f"<p class='fbt-sub'>{html.escape(tr('cat.no_expenses'))}</p>",
            unsafe_allow_html=True,
        )

    with right:
        if user["role"] != "admin":
            st.info(tr("cat.admin_only"))
            return

        version = st.session_state.setdefault("cat_version", 0)
        with st.container(border=True):
            with st.form(f"limit_form_{version}"):
                st.markdown(f"#### {tr('cat.change_limit')}")
                options = {category_label(c["name"], lang()): c["id"] for c in categories if c["kind"] == "expense"}
                if not options:
                    st.caption(tr("cat.create_first"))
                else:
                    target = st.selectbox(tr("cat.category"), list(options), label_visibility="collapsed")
                    current = next((c for c in categories if c["id"] == options[target]), None)
                    default = (current["monthly_limit_cents"] or 0) / 100 if current else 0.0
                    limit = st.number_input(
                        tr("cat.new_limit"), min_value=0.0, value=float(default), step=5000.0
                    )
                    if st.form_submit_button(tr("cat.save_limit"), type="primary", use_container_width=True):
                        try:
                            svc.set_category_limit(user, options[target], None if limit == 0 else limit)
                        except ValidationError as exc:
                            st.error(exc.message)
                        else:
                            st.session_state["cat_version"] = version + 1
                            flash("success", tr("cat.limit_updated", category=target))
                            st.rerun()

        st.write("")
        with st.expander(tr("cat.add")):
            with st.form("new_category"):
                name = st.text_input(tr("cat.name"), placeholder=tr("cat.name_ph"))
                kind_label = st.radio(
                    tr("cat.type"),
                    [tr("add.expense"), tr("add.income")],
                    horizontal=True,
                )
                kind = "expense" if kind_label == tr("add.expense") else "income"
                initial = st.number_input(tr("cat.limit_optional"), min_value=0.0, step=1000.0)
                if st.form_submit_button(tr("cat.add_btn"), use_container_width=True):
                    try:
                        svc.create_category(user, name, kind, None if initial == 0 else initial)
                    except (ValidationError, ConflictError) as exc:
                        st.error(str(exc))
                    else:
                        flash("success", tr("cat.added", name=name))
                        st.rerun()

        active = [c for c in categories if c["kind"] == "expense"]
        if active:
            with st.expander(tr("cat.archive")):
                st.caption(tr("cat.archive_hint"))
                labels = {category_label(c["name"], lang()): c["id"] for c in active}
                chosen = st.selectbox(tr("cat.category"), list(labels))
                if st.button(tr("cat.archive_btn"), key="archive_btn"):
                    try:
                        svc.archive_category(user, labels[chosen])
                    except NotFound as exc:
                        st.error(str(exc))
                    else:
                        flash("success", tr("cat.archived", name=chosen))
                        st.rerun()


# --------------------------------------------------------------------------- members
def render_members(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('page.members')}")
    family = svc.get_family(user["family_id"])
    members = svc.list_members(user["family_id"])

    left, right = st.columns([1.25, 0.75], gap="large")
    with left:
        frame = pd.DataFrame(
            [
                {
                    tr("mem.col_name"): m["full_name"],
                    tr("mem.col_email"): m["email"],
                    tr("mem.col_role"): tr("mem.admin") if m["role"] == "admin" else tr("mem.member"),
                    tr("mem.col_status"): tr("mem.active") if int(m["is_active"]) else tr("mem.deactivated"),
                }
                for m in members
            ]
        )
        st.dataframe(frame, use_container_width=True, hide_index=True)
        st.caption(tr("mem.caption"))

    with right:
        with st.container(border=True):
            st.markdown(f"#### {tr('mem.invite')}")
            st.caption(tr("mem.invite_hint"))
            st.code(family["invite_code"], language=None)
            st.caption(tr("mem.invite_note"))

        if user["role"] == "admin":
            others = [m for m in members if int(m["id"]) != int(user["id"])]
            if others:
                st.write("")
                with st.expander(tr("mem.manage"), expanded=True):
                    labels = {f'{m["full_name"]} · {tr("mem.admin") if m["role"] == "admin" else tr("mem.member")}': m for m in others}
                    chosen = st.selectbox(tr("mem.member_label"), list(labels), label_visibility="collapsed")
                    member = labels[chosen]
                    role_labels = [tr("mem.member"), tr("mem.admin")]
                    role_choice = st.radio(
                        tr("mem.role"),
                        role_labels,
                        horizontal=True,
                        index=0 if member["role"] == "member" else 1,
                    )
                    new_role = "admin" if role_choice == role_labels[1] else "member"
                    if st.button(tr("mem.save_role"), use_container_width=True):
                        try:
                            svc.set_member_role(user, member["id"], new_role)
                        except AccessDenied as exc:
                            st.error(str(exc))
                        else:
                            flash("success", tr("mem.role_updated", name=member["full_name"]))
                            st.rerun()
                    active = bool(int(member["is_active"]))
                    if st.button(
                        tr("mem.deactivate") if active else tr("mem.reactivate"), use_container_width=True
                    ):
                        try:
                            svc.set_member_active(user, member["id"], not active)
                        except AccessDenied as exc:
                            st.error(str(exc))
                        else:
                            flash("success", tr("mem.updated", name=member["full_name"]))
                            st.rerun()


# --------------------------------------------------------------------------- audit
ACTION_KEYS = {
    "transaction.create": "act.transaction.create",
    "transaction.delete": "act.transaction.delete",
    "category.create": "act.category.create",
    "category.limit": "act.category.limit",
    "category.archive": "act.category.archive",
    "category.delete": "act.category.delete",
    "member.role": "act.member.role",
    "member.active": "act.member.active",
    "receipt.attach": "act.receipt.attach",
}


def render_audit(svc: BudgetService, user: dict[str, Any]) -> None:
    st.markdown(f"## {tr('audit.title')}")
    st.caption(tr("audit.hint"))

    if user["role"] != "admin":
        st.info(tr("audit.admin_only"))
        return

    members = svc.list_members(user["family_id"])
    periods = {tr("audit.all_time"): None, tr("audit.last_week"): 7, tr("audit.last_month"): 30}
    action_labels = {tr(key): name for name, key in ACTION_KEYS.items()}
    member_labels = {tr("audit.all_members"): None}
    member_labels.update({member["full_name"]: member["id"] for member in members})

    c1, c2, c3 = st.columns([1, 1.2, 1.2])
    period = periods[c1.selectbox(tr("audit.period"), list(periods))]
    chosen_action = c2.selectbox(tr("audit.action"), [tr("audit.all_actions")] + list(action_labels))
    chosen_member = c3.selectbox(tr("audit.member"), list(member_labels))

    start = date.today() - timedelta(days=period) if period else None
    action = None if chosen_action == tr("audit.all_actions") else action_labels[chosen_action]

    rows = svc.list_audit(
        user,
        start=start,
        action=action,
        member_id=member_labels[chosen_member],
    )

    if not rows:
        st.info(tr("audit.empty"))
        return

    table = pd.DataFrame(
        [
            {
                tr("audit.col_time"): row["created_at"],
                tr("audit.col_member"): row["member"],
                tr("audit.col_action"): tr(ACTION_KEYS.get(row["action"], row["action"])),
                tr("audit.col_details"): row["details"],
            }
            for row in rows
        ]
    )
    st.dataframe(table, use_container_width=True, hide_index=True, height=420)
    st.download_button(
        tr("audit.download"),
        data="\ufeff" + table.to_csv(index=False),
        file_name=f"family-budget-audit-{date.today().isoformat()}.csv",
        mime="text/csv",
    )


# --------------------------------------------------------------------------- entry point
def sync_language() -> None:
    """Apply the language chosen in the widget before anything is drawn.

    Streamlit updates a widget's session value before the script reruns, so the
    new language is available here. Doing it at the top keeps every block -
    the hero on the left, the navigation, the page body - in one language on
    the same run, instead of catching up on the next click.
    """
    name = st.session_state.get("language_name")
    if name in LANGUAGES.values():
        st.session_state["language"] = next(code for code, label in LANGUAGES.items() if label == name)


def main() -> None:
    st.set_page_config(
        page_title=settings.app_name,
        page_icon=PAGE_ICON,
        layout="wide",
        initial_sidebar_state="auto",
    )
    sync_language()
    st.markdown(CSS, unsafe_allow_html=True)

    if st.session_state.pop("logout_requested", False):
        st.session_state.clear()
        st.rerun()

    try:
        db, svc = get_service()
    except Exception as exc:  # pragma: no cover - configuration problem
        st.error(f"Cannot start the application: {exc}")
        st.stop()
        return

    user = st.session_state.get("user")
    if user:
        try:
            user = svc.get_user(user["id"])  # refresh role and status on every run
        except NotFound:
            st.session_state.clear()
            st.rerun()
            return
        st.session_state["user"] = user
        render_app(svc, db, user)
    else:
        render_auth(svc)


main()

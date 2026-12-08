"""Pagina de simulare a portofoliului."""
from copy import deepcopy
from datetime import datetime

import plotly.graph_objects as go
import streamlit as st

import mobile
import notice
import privacy
from core import load_config
from history_multi import current_portfolio_entries
from holdings_ui import _fmt
from i18n import lang, lang_button, t
from lang_prefs import load_pref, save_pref
from market_hours import local_zone
from simulation import annual_percent_from_monthly, monthly_withdrawal_from_percent, project, solve_withdrawal
from t212_api import fetch_account_currency, fetch_fx_rate

_DEFAULTS = {
    "monthly": 1000.0, "contrib_years": 5, "wait_years": 10,
    "low": 5.0, "realistic": 7.0, "high": 10.0, "custom": None,
    "inflation": 2.5, "indexed": False,
    "retirement": False, "withdrawal_years": 25,
    "index_withdrawals": True,
    "withdrawal_mode": "fixed",
}
_RESULT_COLUMNS = ("scenario", "contribution_end", "final", "contributed", "multiple", "real_final")
_SCENARIO_COLORS = {"low": "#4da3ff", "realistic": "#1baf7a", "high": "#b78cff", "custom": "#ff9f43"}


def _current_value(display_ccy):
    cfg = load_config()
    account_ccy, _ = fetch_account_currency(cfg.get("api_key_id"), cfg.get("api_secret"))
    entries = current_portfolio_entries(account_ccy)
    if not entries:
        return None
    rates = {display_ccy: 1.0}
    total = 0.0
    for entry in entries.values():
        currency = entry["ccy"]
        if currency not in rates:
            rate, error = fetch_fx_rate(currency, display_ccy)
            if error and "USD" not in (currency, display_ccy):
                to_usd, first_error = fetch_fx_rate(currency, "USD")
                from_usd, second_error = fetch_fx_rate("USD", display_ccy)
                if not first_error and not second_error:
                    rate, error = to_usd * from_usd, None
            if error:
                return None
            rates[currency] = rate
        total += entry["value"] * rates[currency]
    return round(total, 2)


def _render_inputs(me, display_ccy):
    pref_key = f"simulation_{display_ccy}"
    saved = load_pref(pref_key) or {}
    defaults = deepcopy(_DEFAULTS)
    defaults.update(saved)
    key_prefix = f"sim_{me}_{display_ccy}_"

    def widget_key(field):
        key = key_prefix + field
        if key not in st.session_state:
            st.session_state[key] = defaults[field]
        return key

    start_key = key_prefix + "start"
    if start_key not in st.session_state:
        start = saved.get("start")
        if start is None:
            start = _current_value(display_ccy)
            if start is None:
                st.session_state[key_prefix + "unavailable"] = True
        st.session_state[start_key] = start if start is not None else 0.0

    def use_current():
        current = _current_value(display_ccy)
        if current is None:
            st.session_state[key_prefix + "unavailable"] = True
        else:
            st.session_state[start_key] = current

    with st.form(key_prefix + "form"):
        left, right = st.columns(2)
        left.number_input(t("sim.start", ccy=display_ccy), min_value=0.0, step=100.0,
                          format="%.2f", key=start_key)
        right.number_input(t("sim.monthly", ccy=display_ccy), min_value=0.0, step=100.0,
                           format="%.2f", key=widget_key("monthly"))
        left.number_input(t("sim.contrib_years"), min_value=0, max_value=100, key=widget_key("contrib_years"))
        right.number_input(t("sim.wait_years"), min_value=0, max_value=100, key=widget_key("wait_years"))
        for column, field in zip((*st.columns(2), *st.columns(2)), ("low", "realistic", "high", "custom")):
            column.number_input(t(f"sim.{field}"), min_value=-100.0, max_value=100.0,
                                value=None, step=0.1, format="%.2f", key=widget_key(field))
        st.number_input(t("sim.inflation"), min_value=-99.0, max_value=100.0,
                        step=0.1, format="%.2f", key=widget_key("inflation"))
        st.checkbox(t("sim.indexed"), key=widget_key("indexed"))
        st.checkbox(t("sim.retirement"), key=widget_key("retirement"), help=t("sim.retirement_help"))
        st.number_input(t("sim.withdrawal_years"), min_value=1, max_value=100,
                        key=widget_key("withdrawal_years"), help=t("sim.withdrawal_years_help"))
        st.checkbox(t("sim.index_withdrawals"), key=widget_key("index_withdrawals"),
                    help=t("sim.index_withdrawals_help"))
        apply_col, current_col = st.columns(2)
        applied = apply_col.form_submit_button(t("sim.calculate"), type="primary")
        reset = current_col.form_submit_button(t("sim.current"), on_click=use_current)
    unavailable = st.session_state.pop(key_prefix + "unavailable", False)
    if unavailable:
        st.info(t("sim.unavailable"))
    values = {field: st.session_state[widget_key(field)] for field in _DEFAULTS}
    for field, default in _DEFAULTS.items():
        if values[field] is None:
            values[field] = default
    values["start"] = st.session_state[start_key] or 0.0
    calculated_annual = None
    if values["retirement"]:
        mode_key = widget_key("withdrawal_mode")

        def save_mode():
            save_pref(pref_key, {**(load_pref(pref_key) or {}),
                                 "withdrawal_mode": st.session_state[mode_key]})

        mode = st.radio(t("sim.withdrawal_mode"), ("fixed", "zero", "contributed"),
                        format_func=lambda option: t(f"sim.withdrawal_mode_{option}"),
                        horizontal=True, key=mode_key, on_change=save_mode)
        values["withdrawal_mode"] = mode
        inflation = values["inflation"] / 100
        projection_args = (values["start"], values["monthly"], values["contrib_years"], values["wait_years"],
                           values["realistic"] / 100, inflation, values["indexed"])
        baseline = project(*projection_args)
        if mode == "fixed":
            settings = _render_withdrawal_inputs(pref_key, key_prefix, saved, baseline.final, display_ccy)
            values.update(settings)
        else:
            years = values["withdrawal_years"]
            total_years = values["contrib_years"] + values["wait_years"] + years
            target = baseline.contributed * (1 + inflation) ** total_years if mode == "contributed" else 0.0
            annual = solve_withdrawal(*projection_args, years, values["index_withdrawals"], target)
            _render_calculated_withdrawal(annual, baseline.final, target, mode, display_ccy)
            calculated_annual = annual or 0.0
    if applied or (reset and not unavailable):
        save_pref(pref_key, {**saved, **values})
    if calculated_annual is not None:
        values["calculated_annual_withdrawal"] = calculated_annual
    return values


def _render_calculated_withdrawal(annual, ref, target, mode, display_ccy):
    monthly = None if annual is None else annual / 12
    percent = None if monthly is None else annual_percent_from_monthly(ref, monthly)
    left, right = st.columns(2)
    left.number_input(t("sim.monthly_withdrawal", ccy=display_ccy), value=monthly,
                      format="%.2f", placeholder="—", disabled=True)
    right.number_input(t("sim.annual_withdrawal_percent"), value=percent,
                       format="%.2f", placeholder="—", disabled=True)

    def money(amount):
        return _fmt(amount, display_ccy, decimals=2, private=True)

    if annual is None:
        st.caption(t("sim.withdrawal_target_unreachable", target=money(target)))
    else:
        rate = "—" if percent is None else f"{percent:.2f}%"
        if lang() == "RO":
            rate = rate.replace(".", ",")
        end = money(target)
        if mode == "contributed":
            end = t("sim.withdrawal_target_contributed", amount=end)
        st.caption(t("sim.withdrawal_target_result", monthly=money(monthly), annual=money(annual),
                     rate=rate, target=end))


def _render_withdrawal_inputs(pref_key, key_prefix, saved, ref, display_ccy):
    monthly_key = key_prefix + "monthly_withdrawal"
    percent_key = key_prefix + "annual_withdrawal_percent"
    settings_key = key_prefix + "withdrawal_settings"
    if settings_key not in st.session_state:
        legacy_annual = saved.get("annual_withdrawal")
        default_basis = "monthly" if legacy_annual is not None else "percent"
        st.session_state[settings_key] = {
            "withdrawal_basis": saved.get("withdrawal_basis", default_basis),
            "monthly_withdrawal": saved.get("monthly_withdrawal", (legacy_annual or 0.0) / 12),
            "annual_withdrawal_percent": saved.get("annual_withdrawal_percent", 4.0),
        }
    settings = st.session_state[settings_key]

    def sync():
        if settings["withdrawal_basis"] == "monthly":
            monthly = settings["monthly_withdrawal"]
            percent = annual_percent_from_monthly(ref, monthly)
            settings["annual_withdrawal_percent"] = percent
        else:
            percent = settings["annual_withdrawal_percent"]
            monthly = monthly_withdrawal_from_percent(ref, percent)
            settings["monthly_withdrawal"] = monthly
            if ref <= 0:
                percent = None
        return monthly, percent

    def change_monthly():
        settings["withdrawal_basis"] = "monthly"
        settings["monthly_withdrawal"] = st.session_state[monthly_key] or 0.0
        _, st.session_state[percent_key] = sync()
        save_pref(pref_key, {**(load_pref(pref_key) or {}), **settings})

    def change_percent():
        settings["withdrawal_basis"] = "percent"
        settings["annual_withdrawal_percent"] = st.session_state[percent_key] or 0.0
        st.session_state[monthly_key], _ = sync()
        save_pref(pref_key, {**(load_pref(pref_key) or {}), **settings})

    monthly, percent = sync()
    for key, amount in ((monthly_key, monthly), (percent_key, percent)):
        if key not in st.session_state or st.session_state[key] != amount:
            st.session_state[key] = amount
    left, right = st.columns(2)
    left.number_input(t("sim.monthly_withdrawal", ccy=display_ccy), min_value=0.0,
                      value=None, step=100.0, format="%.2f", key=monthly_key,
                      help=t("sim.annual_withdrawal_help"), on_change=change_monthly)
    right.number_input(t("sim.annual_withdrawal_percent"), min_value=0.0, value=None, step=0.1,
                       format="%.2f", key=percent_key, placeholder="—", disabled=ref <= 0,
                       on_change=change_percent)

    monthly = monthly or 0.0
    rate = "—" if percent is None else f"{percent:.2f}%"
    if lang() == "RO":
        rate = rate.replace(".", ",")
    st.caption(t("sim.withdrawal_amounts", monthly=_fmt(monthly, display_ccy, decimals=2, private=True),
                 annual=_fmt(monthly * 12, display_ccy, decimals=2, private=True), rate=rate,
                 balance=_fmt(ref, display_ccy, decimals=2, private=True)))
    if percent is not None and percent > 6:
        notice.card(t("sim.withdrawal_high_rate"))
    return settings


def _render_results(me, values, display_ccy):
    def money(amount, decimals=2):
        return _fmt(amount, display_ccy, decimals=decimals, private=True)

    contrib_years = values["contrib_years"]
    wait_years = values["wait_years"]
    retirement_start = contrib_years + wait_years
    withdrawal_years = values["withdrawal_years"] if values["retirement"] else 0
    total_years = retirement_start + withdrawal_years
    args = (values["start"], values["monthly"], contrib_years, wait_years)
    inflation = values["inflation"] / 100
    annual_withdrawal = values.get("calculated_annual_withdrawal", (values.get("monthly_withdrawal") or 0.0) * 12)

    labels = {
        field: t(f"sim.{field}_label", rate=f"{values[field]:g}%")
        for field in _SCENARIO_COLORS if values[field] is not None
    }
    st.caption(t("sim.chart_scenarios"))
    contributed_label = t("sim.contributed_chart")
    chart_labels = {**labels, "contributed": contributed_label}
    chart_fields = (*_SCENARIO_COLORS, "contributed")
    visible = {}
    for column, field in zip(st.columns(len(chart_fields)), chart_fields):
        pref_key = f"simulation_show_{field}"
        widget_key = f"{pref_key}_{me}"
        if widget_key not in st.session_state:
            st.session_state[widget_key] = load_pref(pref_key) is not False
        visible[field] = column.checkbox(
            chart_labels.get(field, t("sim.custom_chart_label")), key=widget_key,
            disabled=field not in chart_labels,
            on_change=lambda pref=pref_key, key=widget_key: save_pref(pref, st.session_state[key]),
        )

    rows = []
    fig = go.Figure()
    start_year = datetime.now(local_zone()).year
    final_year = start_year + total_years
    years = list(range(start_year, final_year + 1))
    hovertemplate = "%{x}: %{y:,.0f} " + display_ccy
    for field, label in labels.items():
        rate = values[field]
        result = project(*args, rate / 100, inflation, values["indexed"],
                         annual_withdrawal=annual_withdrawal, withdrawal_years=withdrawal_years,
                         index_withdrawals=values["index_withdrawals"])
        row = {
            "scenario": label,
            "contribution_end": money(result.contribution_end),
            "final": money(result.final),
            "contributed": money(result.contributed),
            "multiple": "—" if result.multiple is None else f"{result.multiple:.2f}×",
            "real_final": money(result.real_final),
        }
        if withdrawal_years:
            depleted = result.depletion_year is not None
            dot = "\U0001F534 " if depleted else "\U0001F7E2 "  # 🔴 se epuizează / 🟢 rezistă
            row["withdrawal_outcome"] = dot + (
                t("sim.withdrawal_depleted", year=result.depletion_year)
                if depleted
                else t("sim.withdrawal_survives", years=withdrawal_years)
            )
        rows.append(row)
        if field == "realistic":
            contributed_values = result.contributed_values
            if withdrawal_years:
                st.write(t("sim.withdrawal_summary", amount=money(annual_withdrawal),
                           years=withdrawal_years, rate=f"{rate:g}%", outcome=row["withdrawal_outcome"],
                           final=money(result.final)))
                st.caption(t("sim.withdrawal_guide"))
            else:
                st.write(t("sim.summary", paid=money(result.contributed, 0), final=money(result.final, 0),
                           real=money(result.real_final, 0)))
        if visible[field]:
            fig.add_trace(go.Scatter(
                x=years, y=result.full_values, mode="lines+markers",
                name=label, line=dict(color=_SCENARIO_COLORS[field]),
                hovertemplate=hovertemplate,
            ))
    if visible["contributed"]:
        fig.add_trace(go.Scatter(
            x=years, y=contributed_values, mode="lines", name=contributed_label,
            line=dict(color="#888", dash="dot", width=1.5), hovertemplate=hovertemplate,
        ))

    result_columns = _RESULT_COLUMNS + (("withdrawal_outcome",) if withdrawal_years else ())
    columns = {
        field: st.column_config.TextColumn(t(f"sim.{field}"), help=t(f"sim.{field}_help"))
        for field in result_columns
    }
    st.dataframe(rows, column_config=columns, column_order=result_columns, hide_index=True, width="stretch")
    st.caption(t("sim.calculation_help"))

    if not fig.data:
        return
    stop_year = start_year + contrib_years
    fig.add_vline(x=stop_year, line_dash="dot", annotation_text=t("sim.stop", year=stop_year),
                  annotation_position="top left" if contrib_years else "top right")
    if withdrawal_years:
        withdrawal_year = start_year + retirement_start
        fig.add_vline(x=withdrawal_year, line_dash="dashdot",
                      annotation_text=t("sim.withdrawal_start", year=withdrawal_year),
                      annotation_position="bottom right")
    fig.add_vline(x=final_year, line_dash="dash", annotation_text=t("sim.finish", year=final_year),
                  annotation_position="bottom left" if total_years else "bottom right")
    fig.update_layout(
        hovermode="x unified", height=340, margin=dict(l=10, r=10, t=15, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.05, x=0, itemclick=False,
                    itemdoubleclick=False),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title=t("sim.year"), tick0=start_year, dtick=max(1, total_years // 10),
                   tickformat="d"),
        yaxis=dict(title=display_ccy, tickformat=",.0f"),
    )
    mobile.plotly_chart(fig, width="stretch", key="simulation_chart")


def render_simulation(me, display_ccy):
    back, language, amounts = st.columns([3, 1, 2])
    if back.button(t("dv.back"), key="simulation_back"):
        st.session_state.pop("_page", None)
        st.query_params.pop("page", None)
        st.session_state["scroll_to_top_main"] = True
        st.rerun()
    with language:
        lang_button("simulation_lang")
    with amounts:
        privacy.toggle_button("simulation_privacy")
    st.title(t("sim.title"))
    if privacy.hidden():
        st.caption(t("sim.hidden"))
        return
    values = _render_inputs(me, display_ccy)
    _render_results(me, values, display_ccy)

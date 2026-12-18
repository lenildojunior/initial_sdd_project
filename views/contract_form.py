"""Contract list and add/edit form shared by the client and user contract screens."""

from datetime import date

import streamlit as st

from credit_control import contracts, db, rules
from views import formats

MONTHS_BACK, MONTHS_AHEAD = 12, 120
WIDTHS = [3, 2, 2, 2, 2, 2]


def render(company_id, user_id, limits):
    """Draw the contracts of a user or, with user_id None, of the client itself.

    `limits` receives the contract being edited, or None for a new one, and returns a text.
    """
    today = db.today()
    holder = f"{company_id}-{user_id}"
    editing_key = f"editing-{holder}"
    rows = contracts.list_contracts(company_id, user_id)

    if message := st.session_state.pop("saved_message", None):
        st.success(message)

    st.subheader("Contratos")
    if rows:
        for column, title in zip(st.columns(WIDTHS), ["Tipo", "Créditos", "Início", "Fim", "Situação", ""]):
            column.caption(title)
    else:
        st.info("Ainda não há contratos.")
    for row in rows:
        type_, credits, start, end, status, action = st.columns(WIDTHS, vertical_alignment="center")
        type_.write(formats.TYPES[row["type"]])
        credits.write(formats.number(row["credits"]))
        start.write(formats.day(row["start_date"]))
        end.write(formats.day(row["end_date"]))
        status.write(formats.STATUSES[rules.status(row, today)])
        action.button(
            "Editar",
            key=f"edit-{row['id']}",
            on_click=st.session_state.update,
            args=({editing_key: row["id"]},),
        )
        if rules.about_to_end(row, today):
            st.markdown(formats.ABOUT_TO_END)
        st.caption(_authors(row))
    st.button(
        "Adicionar contrato",
        type="primary",
        on_click=st.session_state.update,
        args=({editing_key: "new"},),
    )

    editing = st.session_state.get(editing_key)
    if editing is not None:
        current = next((row for row in rows if row["id"] == editing), None)
        _form(company_id, user_id, limits, current, editing_key)


def _authors(row):
    text = f"Criado por {row['created_by_name']} em {formats.moment(row['created_at'])}"
    if row["updated_at"]:
        text += (
            f" · Alterado por {row['updated_by_name']} em {formats.moment(row['updated_at'])}"
        )
    return text


def _form(company_id, user_id, limits, current, editing_key):
    this_month = db.first_day(db.today())
    start = date.fromisoformat(current["start_date"]) if current else this_month
    end = db.first_day(date.fromisoformat(current["end_date"])) if current else this_month
    months = sorted(
        {db.add_months(this_month, n) for n in range(-MONTHS_BACK, MONTHS_AHEAD + 1)}
        | {start, end}
    )
    minimum = 1 if user_id is None else 0
    key = f"{editing_key}-{current['id'] if current else 'new'}"

    with st.form(key):
        st.markdown("**Editar contrato**" if current else "**Novo contrato**")
        st.caption(limits(current))
        type_ = st.selectbox(
            "Tipo",
            contracts.TYPES,
            format_func=formats.TYPES.get,
            index=contracts.TYPES.index(current["type"]) if current else 0,
            disabled=current is not None,
            key=f"{key}-type",
        )
        credits = st.number_input(
            "Créditos por mês",
            min_value=minimum,
            value=current["credits"] if current else minimum,
            step=1,
            key=f"{key}-credits",
        )
        left, right = st.columns(2)
        start = left.selectbox(
            "Mês inicial",
            months,
            index=months.index(start),
            format_func=formats.month,
            key=f"{key}-start",
        )
        end = right.selectbox(
            "Mês final",
            months,
            index=months.index(end),
            format_func=formats.month,
            key=f"{key}-end",
        )
        save = st.form_submit_button("Salvar", type="primary")
        cancel = st.form_submit_button("Cancelar")

    if cancel:
        del st.session_state[editing_key]
        st.rerun()
    if save:
        admin_id = st.session_state.admin["id"]
        try:
            if current:
                contracts.edit_contract(
                    admin_id, current["id"], credits, start, db.last_day(end)
                )
            else:
                contracts.add_contract(
                    admin_id, company_id, user_id, type_, credits, start, db.last_day(end)
                )
        except contracts.Rejected as error:
            st.error(str(error))
            return
        del st.session_state[editing_key]
        st.session_state.saved_message = "Contrato salvo."
        st.rerun()

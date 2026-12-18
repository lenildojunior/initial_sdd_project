import streamlit as st

from credit_control import contracts, db, rules
from views import contract_form, formats


def render():
    user = contracts.get_user(st.session_state.user_id)
    st.title(f"{user['name']}: contratos")
    known = user["spent"] is not None
    quota, spent, available = st.columns(3)
    quota.metric("Cota atual", formats.number(user["quota"]))
    spent.metric("Gasto neste mês", formats.number(user["spent"]) if known else "–")
    available.metric(
        "Disponível",
        formats.number(rules.available(user["quota"], user["spent"])) if known else "–",
    )
    if not known:
        st.warning(contracts.SPENDING_UNAVAILABLE)

    contract_form.render(
        user["company_id"], user["id"], lambda current: _limits(user, current)
    )
    if known:
        _end_quota(user)


def _limits(user, current):
    minimum, maximum = user["minimum"], user["maximum"]
    if minimum is None:
        return f"Neste mês, a cota total pode ser de no máximo {formats.number(maximum)}."
    if minimum > maximum:
        return contracts.no_valid_quota(minimum, maximum)
    text = (
        f"Neste mês, a cota total pode ir de {formats.number(minimum)} a"
        f" {formats.number(maximum)}."
    )
    counts_now = current is None or rules.in_force(current, db.today())
    others = user["quota"] - (current["credits"] if current and counts_now else 0)
    if others and counts_now:
        text += (
            f" Os outros contratos somam {formats.number(others)}, então este pode ir de"
            f" {formats.number(max(0, minimum - others))} a {formats.number(maximum - others)}."
        )
    return text


def _end_quota(user):
    key = f"ending-{user['id']}"
    preview = contracts.preview_end_quota(user["id"])
    if preview is None:
        return
    st.divider()
    if not st.session_state.get(key):
        st.button("Encerrar cota", on_click=st.session_state.update, args=({key: True},))
        return

    with st.container(border=True):
        st.markdown(f"**Encerrar a cota de {user['name']}?**")
        st.write(f"Créditos devolvidos agora: {formats.number(preview['now'])}")
        if preview["reduces_excess"]:
            st.write(
                f"Desse total, {formats.number(preview['reduces_excess'])} reduzem o excesso do"
                f" cliente e {formats.number(preview['unallocated'])} ficam livres para alocar."
            )
        st.write(
            "Créditos devolvidos a partir do próximo mês:"
            f" {formats.number(preview['next_month'])}"
        )
        st.caption("Contratos futuros deste usuário também deixam de liberar créditos.")
        confirm, cancel = st.columns(2)
        confirmed = confirm.button("Confirmar", type="primary", width="stretch")
        cancel.button(
            "Manter cota",
            width="stretch",
            on_click=st.session_state.update,
            args=({key: False},),
        )
    if confirmed:
        try:
            contracts.end_quota(st.session_state.admin["id"], user["id"])
        except contracts.Rejected as error:
            st.error(str(error))
            return
        del st.session_state[key]
        st.session_state.saved_message = "Cota encerrada."
        st.rerun()

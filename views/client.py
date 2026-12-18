import streamlit as st

from credit_control import contracts, db, rules, usage
from views import formats

WIDTHS = [3, 1, 1, 1, 2]


def render():
    client = contracts.get_client(st.session_state.client_id)
    with_contracts, without_contracts = contracts.list_users(client["id"])
    try:
        spending = usage.read_client(client["id"])
    except usage.Unavailable:
        spending = None

    st.title(client["name"])
    _cards(client, with_contracts, spending)
    _spending_status(spending)
    _users(with_contracts, spending)
    _first_contract(without_contracts)
    if spending is not None:
        _spending_outside_the_list(with_contracts, without_contracts, spending)


def _cards(client, users, spending):
    total, unallocated = st.columns(2)
    with total.container(border=True, height="stretch"):
        st.metric("Créditos totais", formats.number(client["cap"]))
        st.button(
            "Ver contratos",
            key="total-credits",
            width="stretch",
            on_click=st.session_state.update,
            kwargs={"screen": "client_contracts"},
        )
    with unallocated.container(border=True, height="stretch"):
        st.metric("Créditos não alocados", formats.number(client["unallocated"]))
        if not client["excess"]:
            return
        st.markdown(formats.over_allocated(client["excess"]))
        if spending is not None and client["cap"] < sum(
            rules.quota_after_ending(user["quota"], spending.get(user["id"], 0))
            for user in users
        ):
            st.caption(
                "Os usuários já gastaram mais do que o total atual, então reduzir cotas não"
                " basta. Adicione ou altere um contrato do cliente, ou reduza as cotas depois da"
                " virada do mês."
            )
        else:
            st.caption("Reduza cotas, ou adicione ou altere um contrato do cliente.")


def _spending_status(spending):
    if spending is None:
        st.warning(
            "O consumo não pôde ser lido agora. Até ele voltar, não é possível reduzir nem"
            " encerrar cotas."
        )
    text, action = st.columns([3, 1], vertical_alignment="center")
    if spending is not None:
        text.caption(f"Consumo deste mês, lido em {formats.moment(db.utc_now(), seconds=True)}")
    action.button("Atualizar", icon=":material/refresh:", width="stretch")


def _users(users, spending):
    st.subheader("Usuários")
    if not users:
        st.info("Nenhum usuário tem contratos ainda. Dê o primeiro contrato a um usuário abaixo.")
        return
    titles = ["Usuário", "Cota atual", "Gasto", "Disponível", "Alertas"]
    for column, title in zip(st.columns(WIDTHS), titles):
        column.caption(title)
    for user in users:
        name, quota, spent, available, alerts = st.columns(WIDTHS, vertical_alignment="center")
        name.button(
            user["name"],
            key=f"user-{user['id']}",
            width="stretch",
            on_click=st.session_state.update,
            kwargs={"screen": "user_contracts", "user_id": user["id"]},
        )
        quota.write(formats.number(user["quota"]))
        if spending is None:
            spent.write(formats.UNAVAILABLE)
            available.write(formats.UNAVAILABLE)
            continue
        amount = spending.get(user["id"], 0)
        spent.write(formats.number(amount))
        available.write(formats.number(rules.available(user["quota"], amount)))
        if amount > user["quota"]:
            alerts.markdown(":red-badge[Gasto acima da cota]")
        elif rules.spent_whole_quota(user["quota"], amount):
            alerts.markdown(":orange-badge[Cota toda gasta]")


def _first_contract(users):
    st.subheader("Dar o primeiro contrato")
    if not users:
        st.caption("Todos os usuários deste cliente já têm contratos.")
        return
    user = st.selectbox("Usuário sem contratos", users, format_func=lambda user: user["name"])
    st.button(
        "Continuar",
        on_click=st.session_state.update,
        kwargs={"screen": "user_contracts", "user_id": user["id"]},
    )


def _spending_outside_the_list(with_contracts, without_contracts, spending):
    listed = {user["id"] for user in with_contracts}
    names = {user["id"]: f"{user['name']} (sem contrato)" for user in without_contracts}
    outside = {user_id: spent for user_id, spent in spending.items() if user_id not in listed}
    if not outside:
        return
    st.subheader("Consumo fora da lista")
    for user_id, spent in outside.items():
        name = names.get(user_id, f"Usuário {user_id} (não pertence a este cliente)")
        st.write(f"{name}: {formats.number(spent)} créditos neste mês")

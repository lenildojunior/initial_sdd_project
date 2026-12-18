import streamlit as st

from credit_control import contracts, usage
from views import formats

WIDTHS = [3, 2, 3]


def render():
    st.title("Clientes")
    clients = contracts.list_clients()
    if not clients:
        st.info("Ainda não há clientes.")
        return
    name, total, alerts = st.columns(WIDTHS)
    name.caption("Cliente")
    total.caption("Créditos totais hoje")
    alerts.caption("Alertas")
    for client in clients:
        name, total, alerts = st.columns(WIDTHS, vertical_alignment="center")
        name.button(
            client["name"],
            key=f"client-{client['id']}",
            width="stretch",
            on_click=st.session_state.update,
            kwargs={"screen": "client", "client_id": client["id"]},
        )
        total.write(formats.number(client["cap"]))
        if client["excess"]:
            alerts.markdown(formats.over_allocated(client["excess"]))
        if client["about_to_end"]:
            alerts.markdown(formats.ABOUT_TO_END)

    try:
        unknown = usage.read_unknown_clients()
    except usage.Unavailable:
        st.warning("O consumo não pôde ser lido agora.")
        return
    if unknown:
        st.subheader("Consumo de clientes não cadastrados")
        for company_id, spent in unknown.items():
            st.write(f"Cliente {company_id}: {formats.number(spent)} créditos neste mês")

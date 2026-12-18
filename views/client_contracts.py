import streamlit as st

from credit_control import contracts
from views import contract_form, formats


def render():
    client = contracts.get_client(st.session_state.client_id)
    st.title(f"{client['name']}: contratos")
    st.metric("Créditos totais", formats.number(client["cap"]))
    contract_form.render(
        client["id"],
        None,
        lambda current: "Neste mês, o total de créditos do cliente deve ser de no mínimo"
        f" {formats.number(client['allocated'])}, já alocados para usuários.",
    )

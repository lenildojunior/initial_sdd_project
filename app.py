"""Streamlit entry point. Run with: streamlit run app.py"""

import sqlite3

import streamlit as st

from views import client, client_contracts, home, login, user_contracts

SCREENS = {
    "home": home.render,
    "client": client.render,
    "client_contracts": client_contracts.render,
    "user_contracts": user_contracts.render,
}
PREVIOUS = {"client": "home", "client_contracts": "client", "user_contracts": "client"}


def render():
    if "admin" not in st.session_state:
        login.render()
        return

    screen = st.session_state.screen
    if st.session_state.get("shown_screen") != screen:
        _close_open_forms()
        st.session_state.shown_screen = screen

    with st.sidebar:
        st.write(f"Conectado como {st.session_state.admin['name']}")
        st.button("Sair", on_click=st.session_state.clear)
    if screen in PREVIOUS:
        st.button(
            "Voltar",
            icon=":material/arrow_back:",
            on_click=st.session_state.update,
            kwargs={"screen": PREVIOUS[screen]},
        )
    SCREENS[screen]()


def _close_open_forms():
    for key in list(st.session_state):
        if str(key).startswith(("editing-", "ending-")):
            del st.session_state[key]


st.set_page_config(
    page_title="Controle de créditos", page_icon=":material/toll:", layout="wide"
)
try:
    render()
except sqlite3.Error:
    st.error(
        "Não foi possível acessar o banco de dados, e nenhuma alteração foi salva. Tente de novo."
        " Se continuar, verifique se o arquivo data/credits.db existe e pode ser lido."
    )

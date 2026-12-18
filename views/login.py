import streamlit as st

from credit_control import auth


def render():
    st.title("Controle de créditos")
    with st.form("sign-in"):
        login = st.text_input("Login")
        password = st.text_input("Senha", type="password")
        submitted = st.form_submit_button("Entrar", type="primary")
    if submitted:
        admin = auth.sign_in(login, password)
        if admin is None:
            st.error("Login ou senha incorretos.")
        else:
            st.session_state.admin = admin
            st.session_state.screen = "home"
            st.rerun()

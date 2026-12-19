"""Point d'entree de l'application : lancer avec  streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Planning CM", layout="centered")

pages = [
    st.Page("pages_app/reserver.py", title="Réserver un tournage", default=True),
    st.Page("pages_app/espace_cm.py", title="Espace CM"),
]
st.navigation(pages).run()

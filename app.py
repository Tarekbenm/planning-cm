"""Point d'entree de l'application : lancer avec  streamlit run app.py

Deux liens :
  - /           -> page de reservation (lien pour les clients, bio Instagram)
  - /espace_cm  -> espace de gestion de la CM (protege par mot de passe)
Le menu de navigation est cache : un client ne voit que la page de reservation.
"""
import streamlit as st

LOGO = "assets/logo.png"

st.set_page_config(
    page_title="Quoi de neuf Pau - Réservation",
    page_icon=LOGO,
    layout="centered",
)

pages = [
    st.Page("pages_app/reserver.py", title="Réserver un tournage", default=True),
    st.Page("pages_app/espace_cm.py", title="Espace CM", url_path="espace_cm"),
]
st.navigation(pages, position="hidden").run()

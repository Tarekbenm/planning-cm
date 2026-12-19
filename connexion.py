"""Connexion a Supabase.

Securite : chaque visiteur (chaque onglet de navigateur) a SON propre client
Supabase, range dans st.session_state. On ne le partage jamais entre visiteurs,
sinon la connexion de la CM pourrait profiter a quelqu'un d'autre.
Les cles viennent de .streamlit/secrets.toml, qui n'est jamais envoye sur GitHub.
"""
import streamlit as st
from supabase import Client, create_client


def get_client() -> Client:
    if "supabase" not in st.session_state:
        st.session_state.supabase = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_ANON_KEY"],
        )
    return st.session_state.supabase

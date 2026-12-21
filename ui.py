"""Elements visuels communs (charte Quoi de neuf Pau)."""
import base64
from pathlib import Path

import streamlit as st

LOGO = Path(__file__).parent / "assets" / "logo.png"
ROSE = "#C8408A"


@st.cache_data
def _logo_base64() -> str:
    return base64.b64encode(LOGO.read_bytes()).decode()


def entete(titre: str, taille_logo: int = 130) -> None:
    """Logo centre + titre centre, lisibles sur telephone comme sur ordinateur."""
    st.markdown(
        f"""
        <div style="text-align:center">
          <img src="data:image/png;base64,{_logo_base64()}" width="{taille_logo}" alt="Quoi de neuf Pau">
          <h1 style="color:{ROSE}; margin:0.3rem 0 0 0; font-size:1.9rem">{titre}</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )

"""Page publique de reservation : le client choisit une prestation, une zone et un creneau libre."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from connexion import get_client
from ui import entete

PARIS = ZoneInfo("Europe/Paris")
ZONES = ["Pau", "Lons", "Lescar", "Billère", "Tarbes", "Autre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

sb = get_client()

entete("Réserver un tournage")

# Ecran de confirmation apres une reservation reussie
if "confirmation" in st.session_state:
    st.success(st.session_state.confirmation)
    if st.button("Faire une autre réservation"):
        del st.session_state["confirmation"]
        st.rerun()
    st.stop()

st.write("Choisissez votre prestation et un créneau libre. Vous serez recontacté pour confirmer les détails.")

# ---------------------------------------------------------------- Donnees publiques
prestations = (
    sb.table("prestations").select("id, nom, duree_minutes").order("id").execute().data
)
creneaux = (
    sb.table("creneaux").select("id, debut, fin, zone").order("debut").execute().data
)

if not prestations:
    st.info("Aucune prestation n'est réservable en ligne pour le moment.")
    st.stop()

# ---------------------------------------------------------------- Choix
prestation = st.radio(
    "Prestation",
    prestations,
    format_func=lambda p: f"{p['nom']} (environ {p['duree_minutes'] // 60} h"
    + (f" {p['duree_minutes'] % 60:02d}" if p["duree_minutes"] % 60 else "")
    + ")",
)
zone = st.selectbox("Où aura lieu le tournage ?", ZONES)


def libelle(c):
    debut = datetime.fromisoformat(c["debut"]).astimezone(PARIS)
    fin = datetime.fromisoformat(c["fin"]).astimezone(PARIS)
    return f"{JOURS[debut.weekday()]} {debut:%d/%m} de {debut:%H:%M} à {fin:%H:%M}"


def duree_minutes(c):
    return (datetime.fromisoformat(c["fin"]) - datetime.fromisoformat(c["debut"])).seconds // 60


# Creneaux de la zone choisie (ou sans zone), assez longs pour la prestation
possibles = [
    c for c in creneaux
    if c["zone"] in (zone, None) and duree_minutes(c) >= prestation["duree_minutes"]
]

if not possibles:
    st.warning("Aucun créneau disponible pour cette zone et cette prestation. "
               "Essayez une autre zone ou revenez plus tard.")
    st.stop()

creneau = st.selectbox("Créneau", possibles, format_func=libelle)

# ---------------------------------------------------------------- Coordonnees
with st.form("reservation"):
    st.subheader("Vos coordonnées")
    nom = st.text_input("Nom et prénom *", max_chars=100)
    telephone = st.text_input("Téléphone *", max_chars=20)
    entreprise = st.text_input("Établissement ou entreprise", max_chars=100)
    email = st.text_input("Email", max_chars=150)
    note = st.text_area(
        "Votre projet",
        max_chars=2000,
        placeholder="Ex. : 3 vidéos pour la fête des pères, présenter nos nouveaux plats...",
    )
    consentement = st.checkbox(
        "J'accepte que ces informations soient utilisées uniquement pour organiser ce rendez-vous. *"
    )
    envoyer = st.form_submit_button("Réserver ce créneau", type="primary")

if envoyer:
    tel_chiffres = re.sub(r"\D", "", telephone)
    if not nom.strip() or not telephone.strip():
        st.error("Le nom et le téléphone sont obligatoires.")
    elif len(tel_chiffres) < 10:
        st.error("Le numéro de téléphone semble incomplet.")
    elif email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.error("L'adresse email n'est pas valide.")
    elif not consentement:
        st.error("Merci de cocher la case d'accord pour réserver.")
    else:
        try:
            sb.rpc(
                "reserver_creneau",
                {
                    "p_creneau_id": creneau["id"],
                    "p_prestation_id": prestation["id"],
                    "p_nom": nom.strip(),
                    "p_telephone": telephone.strip(),
                    "p_entreprise": entreprise.strip() or None,
                    "p_email": email.strip() or None,
                    "p_zone": zone,
                    "p_note": note.strip() or None,
                },
            ).execute()
            st.session_state.confirmation = (
                f"C'est réservé : {prestation['nom']}, {libelle(creneau).lower()}. "
                "Vous serez recontacté avant le rendez-vous."
            )
            st.rerun()
        except Exception as exc:
            if "plus disponible" in str(exc):
                st.error("Désolé, ce créneau vient d'être pris. Choisissez-en un autre.")
            else:
                st.error("La réservation n'a pas pu être enregistrée. Réessayez dans un instant.")

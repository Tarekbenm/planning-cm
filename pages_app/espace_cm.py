"""Espace CM : connexion, ouverture et gestion des creneaux."""
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import streamlit as st

from connexion import get_client
from ui import entete
from ia import preparer_fiche

PARIS = ZoneInfo("Europe/Paris")
ZONES = ["Pau", "Lons", "Lescar", "Billère", "Tarbes", "Autre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
STATUTS = {"libre": "Libre", "reserve": "Réservé", "ferme": "Fermé"}

# Traduction des regles de la base en messages clairs
ERREURS = {
    "ni_vendredi_ni_dimanche": "Pas de créneau le vendredi ni le dimanche.",
    "pas_de_soiree": "Les créneaux doivent être entre 8 h et 19 h.",
    "meme_journee": "Un créneau doit commencer et finir le même jour.",
    "fin_apres_debut": "L'heure de fin doit être après l'heure de début.",
    "pas_de_chevauchement": "Ce créneau chevauche un créneau existant.",
}


def message_erreur(exc: Exception) -> str:
    texte = str(exc)
    for cle, message in ERREURS.items():
        if cle in texte:
            return message
    return "Une erreur est survenue. Réessaie."


sb = get_client()


# ---------------------------------------------------------------- Connexion
if "user_email" not in st.session_state:
    entete("Espace CM", taille_logo=90)
    with st.form("connexion"):
        email = st.text_input("Email")
        mot_de_passe = st.text_input("Mot de passe", type="password")
        valider = st.form_submit_button("Se connecter", type="primary")
    if valider:
        try:
            res = sb.auth.sign_in_with_password({"email": email, "password": mot_de_passe})
            st.session_state.user_email = res.user.email
            st.rerun()
        except Exception:
            st.error("Email ou mot de passe incorrect.")
    st.stop()


# ---------------------------------------------------------------- En-tete
entete("Mes créneaux", taille_logo=70)
if st.button("Se déconnecter"):
    sb.auth.sign_out()
    st.session_state.clear()
    st.rerun()


# ---------------------------------------------------------------- Ouvrir un creneau
st.subheader("Ouvrir un créneau")
with st.form("ajout", clear_on_submit=True):
    jour = st.date_input("Jour", min_value=date.today(), format="DD/MM/YYYY")
    c1, c2 = st.columns(2)
    heure_debut = c1.time_input("Début", time(9, 0), step=1800)
    heure_fin = c2.time_input("Fin", time(13, 0), step=1800)
    zone = st.selectbox("Zone", ["Toutes zones"] + ZONES)
    if st.form_submit_button("Ajouter le créneau", type="primary"):
        debut = datetime.combine(jour, heure_debut, tzinfo=PARIS)
        fin = datetime.combine(jour, heure_fin, tzinfo=PARIS)
        try:
            sb.table("creneaux").insert(
                {"debut": debut.isoformat(), "fin": fin.isoformat(),
                 "zone": None if zone == "Toutes zones" else zone}
            ).execute()
            st.success("Créneau ajouté.")
        except Exception as exc:
            st.error(message_erreur(exc))


# ---------------------------------------------------------------- Liste des creneaux a venir
st.subheader("Mes prochains créneaux")
creneaux = (
    sb.table("creneaux")
    .select("*")
    .gte("fin", datetime.now(PARIS).isoformat())
    .order("debut")
    .execute()
    .data
)

if not creneaux:
    st.info("Aucun créneau à venir.")

# Details des rendez-vous confirmes, en une seule requete
ids_reserves = [c["id"] for c in creneaux if c["statut"] == "reserve"]
details = {}
if ids_reserves:
    resas = (
        sb.table("reservations")
        .select("id, creneau_id, note_client, resume_ia, zone, clients(nom, entreprise, telephone, email), prestations(nom)")
        .in_("creneau_id", ids_reserves)
        .eq("statut", "confirmee")
        .execute()
        .data
    )
    details = {r["creneau_id"]: r for r in resas}

for c in creneaux:
    debut = datetime.fromisoformat(c["debut"]).astimezone(PARIS)
    fin = datetime.fromisoformat(c["fin"]).astimezone(PARIS)
    libelle = (
        f"**{JOURS[debut.weekday()]} {debut:%d/%m}** · {debut:%H:%M}-{fin:%H:%M}"
        f" · {c['zone'] or 'Toutes zones'}"
    )
    col_info, col_statut, col_action = st.columns([4, 1.3, 1.7])
    col_info.markdown(libelle)
    col_statut.write(STATUTS[c["statut"]])

    r = details.get(c["id"])
    if r:
        client = r["clients"] or {}
        ouvert = st.session_state.get("rdv_ouvert") == r["id"]
        with st.expander(f"Rendez-vous : {client.get('entreprise') or client.get('nom', '')}", expanded=ouvert):
            st.write(f"**Prestation** : {r['prestations']['nom']}")
            st.write(f"**Client** : {client.get('nom', '')}"
                     + (f" ({client['entreprise']})" if client.get("entreprise") else ""))
            st.write(f"**Téléphone** : {client.get('telephone', '')}")
            if client.get("email"):
                st.write(f"**Email** : {client['email']}")
            if r.get("zone"):
                st.write(f"**Zone** : {r['zone']}")
            st.write(f"**Son projet** : {r['note_client'] or '(pas de note)'}")

            # Fiche de preparation par l'IA
            if r.get("resume_ia"):
                st.markdown("---")
                st.markdown("**Fiche de préparation (IA)**")
                st.markdown(r["resume_ia"])
            if r["note_client"]:
                libelle_bouton = "Refaire la fiche" if r.get("resume_ia") else "Préparer avec l'IA"
                if st.button(libelle_bouton, key=f"ia-{r['id']}", type="primary"):
                    st.session_state.rdv_ouvert = r["id"]  # garder ce rendez-vous ouvert
                    with st.spinner("Claude prépare la fiche..."):
                        try:
                            fiche = preparer_fiche(r["prestations"]["nom"], r["note_client"])
                        except Exception as exc:
                            print(f"[IA] Erreur lors de l'appel a Claude : {exc!r}")  # visible dans le terminal
                            st.error("L'IA n'a pas pu préparer la fiche. Réessaie dans un instant.")
                        else:
                            try:
                                sb.table("reservations").update({"resume_ia": fiche}).eq("id", r["id"]).execute()
                            except Exception as exc:
                                print(f"[IA] Erreur d'enregistrement de la fiche : {exc!r}")
                                st.error("La fiche a été créée mais n'a pas pu être enregistrée.")
                                st.markdown(fiche)
                            else:
                                st.rerun()

    try:
        if c["statut"] == "libre":
            if col_action.button("Fermer", key=f"fermer-{c['id']}"):
                sb.table("creneaux").update({"statut": "ferme"}).eq("id", c["id"]).execute()
                st.rerun()
        elif c["statut"] == "ferme":
            if col_action.button("Rouvrir", key=f"rouvrir-{c['id']}"):
                sb.table("creneaux").update({"statut": "libre"}).eq("id", c["id"]).execute()
                st.rerun()
        elif c["statut"] == "reserve":
            if col_action.button("Annuler le RDV", key=f"annuler-{c['id']}"):
                sb.table("reservations").update({"statut": "annulee"}).eq(
                    "creneau_id", c["id"]
                ).eq("statut", "confirmee").execute()
                sb.table("creneaux").update({"statut": "ferme"}).eq("id", c["id"]).execute()
                st.rerun()
    except Exception as exc:
        st.error(message_erreur(exc))

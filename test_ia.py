"""Test de l'appel a Claude, en dehors de l'appli.
Lancer avec :  python test_ia.py
La cle est lue dans .streamlit/secrets.toml et n'est jamais affichee.
"""
from ia import MODELE, preparer_fiche

print("Modele :", MODELE)
print("----- Fiche recue -----")
print(preparer_fiche(
    "Tournage community management",
    "Boulangerie, 3 videos pour la fete des peres, montrer nos tartes.",
))

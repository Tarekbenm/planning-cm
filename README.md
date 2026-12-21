# Planning CM : réservation en ligne et préparation de tournage par IA

Application de prise de rendez-vous pour une community manager indépendante à Pau
(vidéos Instagram et TikTok pour des restaurants et des commerces).

**Application en ligne : https://quoideneufpau-rdv.streamlit.app**

## Le besoin

La community manager enchaîne 2 à 4 tournages par jour et cale chaque rendez-vous par
téléphone, WhatsApp ou Instagram. Le projet est parti d'un entretien de cadrage avec elle :

- les échanges pour fixer un rendez-vous lui font perdre du temps ;
- elle prépare ses tournages à partir de notes dispersées ;
- elle veut garder la main sur ses horaires (ni vendredi, ni dimanche, ni soirée).

Les besoins ont été formalisés en User Stories, priorisés avec la méthode MoSCoW,
puis découpés en versions.

## Fonctionnalités (V1)

| Pour qui | Fonctionnalité |
| --- | --- |
| Client | Réservation en ligne : choix de la prestation, de la zone et d'un créneau libre |
| CM | Espace protégé par mot de passe pour ouvrir, fermer et annuler ses créneaux |
| CM | Détail de chaque rendez-vous : client, téléphone, projet |
| CM | **Fiche de préparation générée par IA** (Claude) à partir de la demande du client |
| Base de données | Règles métier appliquées par PostgreSQL : ni vendredi ni dimanche, pas de soirée, pas de chevauchement, une seule réservation par créneau |

## La fiche de préparation par IA

Pour chaque rendez-vous, l'IA lit la demande du client et produit une fiche courte :
ce que veut le client, ce qu'il faut préparer, et au plus trois questions pratiques
pour le jour du tournage. Les consignes ont été ajustées à partir des retours de l'utilisatrice.

![Fiche de préparation générée par l'IA](docs/fiche-ia.png)

## Architecture

```
Client (téléphone)  ──>  Streamlit (Python)  ──>  Supabase (PostgreSQL, région Paris)
CM (téléphone)      ──>        │
                               └──>  API Claude (fiche de préparation)
```

- **Interface et logique** : Python, Streamlit, déployé sur Streamlit Community Cloud
- **Données** : PostgreSQL hébergé par Supabase en France
- **IA** : API Anthropic, modèle Claude Haiku

## Sécurité et données personnelles

- **Row Level Security** sur toutes les tables : le public ne voit que les créneaux libres
  et ne peut réserver que via une fonction SQL transactionnelle (`reserver_creneau`).
- **Moindre privilège** : aucune table exposée automatiquement, droits accordés un par un ;
  les prix ne sont jamais lisibles par le public (droits par colonne).
- **Secrets** hors du code (fichier ignoré par Git, secrets chiffrés en production).
- **Minimisation RGPD** : seule la description du projet est envoyée à l'IA,
  jamais le nom ni le téléphone du client ; consentement demandé à la réservation.
- **Propriété** : les comptes appartiennent à l'utilisatrice, le développeur y est invité.

## Structure du projet

```
app.py                  point d'entrée et navigation (menu caché aux clients)
pages_app/reserver.py   page publique de réservation
pages_app/espace_cm.py  espace de gestion de la CM
ia.py                   appel à Claude et consignes de la fiche de préparation
connexion.py            client Supabase (un par session)
ui.py                   charte graphique
sql/schema.sql          schéma, règles métier et sécurité
sql/02_prix_caches.sql  migration : prix invisibles pour le public
```

## Démarche

1. Entretien de cadrage avec l'utilisatrice et compte rendu
2. User Stories et priorisation MoSCoW, découpage en versions
3. Modélisation de la base et des règles de sécurité
4. Développement itératif avec les retours de l'utilisatrice
   (durée des tournages, créneaux toutes zones, prix cachés, fiche IA plus courte)
5. Mise en ligne

## Prochaines étapes

- Notification par email à chaque réservation
- Affichage de prix « à partir de » (choix en cours avec l'utilisatrice)
- Lien avec son logiciel de facturation agréé (facturation électronique obligatoire en 2027)
- Tableau de bord : temps passé et chiffre d'affaires par client

## Lancer le projet en local

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
# copier .streamlit/secrets.toml.exemple en secrets.toml et le remplir
streamlit run app.py
```

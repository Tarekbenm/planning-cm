-- =====================================================================
-- Assistant planning CM - V1 - Schema de la base de donnees
-- PostgreSQL / Supabase
--
-- A executer UNE SEULE FOIS dans Supabase :
--   SQL Editor > New query > coller tout le fichier > Run
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. Parametres de l'entreprise (une seule ligne, utilisee sur les factures)
-- ---------------------------------------------------------------------
create table parametres (
  id            smallint primary key default 1 check (id = 1),
  nom_commercial text,
  nom_dirigeante text,
  adresse        text,
  siret          text,      -- a remplir au retour de vacances
  email          text,
  telephone      text,
  mention_tva    text not null default 'TVA non applicable, art. 293 B du CGI'
);
insert into parametres (id) values (1);


-- ---------------------------------------------------------------------
-- 2. Prestations proposees
-- ---------------------------------------------------------------------
create table prestations (
  id                  bigint generated always as identity primary key,
  nom                 text not null,
  duree_minutes       int not null check (duree_minutes > 0),
  prix_ht             numeric(10,2) not null check (prix_ht >= 0),
  reservable_en_ligne boolean not null default true,
  actif               boolean not null default true
);
insert into prestations (nom, duree_minutes, prix_ht) values
  ('Tournage community management', 240, 670.00),
  ('Video Quoi de Neuf Pau',         90, 250.00);


-- ---------------------------------------------------------------------
-- 3. Clients
-- ---------------------------------------------------------------------
create table clients (
  id         bigint generated always as identity primary key,
  nom        text not null check (length(nom) between 1 and 100),
  entreprise text check (length(entreprise) <= 100),
  telephone  text check (length(telephone) <= 20),
  email      text check (length(email) <= 150),
  adresse    text check (length(adresse) <= 200),
  zone       text check (zone in ('Pau','Lons','Lescar','Billère','Tarbes','Autre')),
  cree_le    timestamptz not null default now()
);


-- ---------------------------------------------------------------------
-- 4. Creneaux ouverts par la CM
--    Regles metier verifiees par la base elle-meme :
--    - ni vendredi, ni dimanche
--    - entre 8 h et 19 h (pas de soiree), heure de Paris
--    - deux creneaux actifs ne peuvent pas se chevaucher
-- ---------------------------------------------------------------------
create table creneaux (
  id     bigint generated always as identity primary key,
  debut  timestamptz not null,
  fin    timestamptz not null,
  zone   text check (zone in ('Pau','Lons','Lescar','Billère','Tarbes','Autre')),
  statut text not null default 'libre' check (statut in ('libre','reserve','ferme')),

  constraint fin_apres_debut check (fin > debut),
  constraint ni_vendredi_ni_dimanche
    check (extract(isodow from (debut at time zone 'Europe/Paris')) not in (5, 7)),
  constraint meme_journee
    check ((debut at time zone 'Europe/Paris')::date = (fin at time zone 'Europe/Paris')::date),
  constraint pas_de_soiree
    check ((debut at time zone 'Europe/Paris')::time >= time '08:00'
       and (fin   at time zone 'Europe/Paris')::time <= time '19:00'),
  constraint pas_de_chevauchement
    exclude using gist (tstzrange(debut, fin) with &&) where (statut <> 'ferme')
);


-- ---------------------------------------------------------------------
-- 5. Reservations faites par les clients
-- ---------------------------------------------------------------------
create table reservations (
  id            bigint generated always as identity primary key,
  creneau_id    bigint not null references creneaux(id),
  client_id     bigint not null references clients(id),
  prestation_id bigint not null references prestations(id),
  zone          text check (zone in ('Pau','Lons','Lescar','Billère','Tarbes','Autre')),
  note_client   text check (length(note_client) <= 2000),
  resume_ia     text,    -- rempli au jour 3 par le resume IA
  statut        text not null default 'confirmee'
                check (statut in ('confirmee','annulee','realisee')),
  cree_le       timestamptz not null default now()
);
-- Un creneau ne peut porter qu'une seule reservation active
create unique index une_reservation_active_par_creneau
  on reservations (creneau_id) where statut <> 'annulee';


-- ---------------------------------------------------------------------
-- 6. Factures et lignes de facture
--    Numerotation continue par annee (obligation legale) : 2026-0001, 2026-0002...
-- ---------------------------------------------------------------------
create table factures (
  id             bigint generated always as identity primary key,
  numero         text not null unique,
  client_id      bigint not null references clients(id),
  date_emission  date not null default current_date,
  date_echeance  date,
  statut         text not null default 'emise' check (statut in ('emise','payee')),
  date_paiement  date
);

create table lignes_facture (
  id             bigint generated always as identity primary key,
  facture_id     bigint not null references factures(id) on delete cascade,
  prestation_id  bigint references prestations(id),
  libelle        text not null,
  quantite       numeric(8,2)  not null default 1 check (quantite > 0),
  prix_unitaire  numeric(10,2) not null check (prix_unitaire >= 0)
);

-- Total de chaque facture, calcule a partir des lignes
create view factures_totaux with (security_invoker = true) as
select f.*, coalesce(sum(l.quantite * l.prix_unitaire), 0)::numeric(10,2) as total_ht
from factures f
left join lignes_facture l on l.facture_id = f.id
group by f.id;

-- Prochain numero de facture pour l'annee en cours
create function prochain_numero_facture() returns text
language sql security invoker set search_path = public as $$
  select to_char(current_date, 'YYYY') || '-' || lpad((
    coalesce(max(split_part(numero, '-', 2)::int), 0) + 1)::text, 4, '0')
  from factures
  where numero like to_char(current_date, 'YYYY') || '-%';
$$;


-- ---------------------------------------------------------------------
-- 7. Securite : Row Level Security sur toutes les tables
--    - Le public (role anon) voit seulement les prestations reservables
--      et les creneaux libres a venir. Il ne voit ni clients, ni factures.
--    - Le public ne peut reserver QUE via la fonction reserver_creneau().
--    - L'espace de la CM (role authenticated) a acces a tout.
--      IMPORTANT : desactiver les inscriptions publiques dans Supabase
--      (Authentication > Sign In / Providers > decocher "Allow new users to sign up").
-- ---------------------------------------------------------------------
alter table parametres     enable row level security;
alter table prestations    enable row level security;
alter table clients        enable row level security;
alter table creneaux       enable row level security;
alter table reservations   enable row level security;
alter table factures       enable row level security;
alter table lignes_facture enable row level security;

-- Acces complet pour la CM connectee
create policy cm_parametres     on parametres     for all to authenticated using (true) with check (true);
create policy cm_prestations    on prestations    for all to authenticated using (true) with check (true);
create policy cm_clients        on clients        for all to authenticated using (true) with check (true);
create policy cm_creneaux       on creneaux       for all to authenticated using (true) with check (true);
create policy cm_reservations   on reservations   for all to authenticated using (true) with check (true);
create policy cm_factures       on factures       for all to authenticated using (true) with check (true);
create policy cm_lignes_facture on lignes_facture for all to authenticated using (true) with check (true);

-- Lecture publique limitee
create policy public_prestations on prestations for select to anon
  using (actif and reservable_en_ligne);
create policy public_creneaux on creneaux for select to anon
  using (statut = 'libre' and debut > now());


-- ---------------------------------------------------------------------
-- 8. Reservation par le public (page de reservation)
--    Tout se fait en une seule transaction : verrouillage du creneau,
--    creation du client, creation de la reservation, creneau passe a "reserve".
-- ---------------------------------------------------------------------
create function reserver_creneau(
  p_creneau_id    bigint,
  p_prestation_id bigint,
  p_nom           text,
  p_telephone     text,
  p_entreprise    text default null,
  p_email         text default null,
  p_zone          text default null,
  p_note          text default null
) returns bigint
language plpgsql security definer set search_path = public as $$
declare
  v_creneau     creneaux%rowtype;
  v_client_id   bigint;
  v_resa_id     bigint;
begin
  if coalesce(trim(p_nom), '') = '' or coalesce(trim(p_telephone), '') = '' then
    raise exception 'Le nom et le telephone sont obligatoires.';
  end if;

  select * into v_creneau from creneaux where id = p_creneau_id for update;
  if not found or v_creneau.statut <> 'libre' or v_creneau.debut <= now() then
    raise exception 'Ce creneau n''est plus disponible.';
  end if;

  if not exists (select 1 from prestations
                 where id = p_prestation_id and actif and reservable_en_ligne) then
    raise exception 'Prestation inconnue.';
  end if;

  insert into clients (nom, entreprise, telephone, email, zone)
  values (trim(p_nom), p_entreprise, trim(p_telephone), p_email, p_zone)
  returning id into v_client_id;

  insert into reservations (creneau_id, client_id, prestation_id, zone, note_client)
  values (p_creneau_id, v_client_id, p_prestation_id, p_zone, p_note)
  returning id into v_resa_id;

  update creneaux set statut = 'reserve' where id = p_creneau_id;

  return v_resa_id;
end;
$$;

revoke all on function reserver_creneau(bigint, bigint, text, text, text, text, text, text) from public;
grant execute on function reserver_creneau(bigint, bigint, text, text, text, text, text, text) to anon, authenticated;


-- ---------------------------------------------------------------------
-- 9. Droits d'acces explicites a l'API (moindre privilege)
--    Le projet Supabase n'expose aucune table automatiquement :
--    on autorise ici, une par une, ce dont l'application a besoin.
-- ---------------------------------------------------------------------
grant usage on schema public to anon, authenticated;

-- Public : lecture des prestations et des creneaux (filtree par les regles RLS ci-dessus)
grant select on creneaux to anon;
-- Prestations : le public voit le nom et la duree, JAMAIS le prix
grant select (id, nom, duree_minutes, actif, reservable_en_ligne) on prestations to anon;

-- CM connectee : gestion complete
grant select, insert, update, delete
  on parametres, prestations, clients, creneaux, reservations, factures, lignes_facture
  to authenticated;
grant select on factures_totaux to authenticated;
grant usage, select on all sequences in schema public to authenticated;

revoke all on function prochain_numero_facture() from public;
grant execute on function prochain_numero_facture() to authenticated;

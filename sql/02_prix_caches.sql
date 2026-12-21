-- =====================================================================
-- Migration 02 : les prix ne sont jamais lisibles par le public
-- A executer une fois dans Supabase : SQL Editor > New query > Run
-- Le public (anon) ne peut lire que le nom et la duree des prestations.
-- =====================================================================
revoke select on prestations from anon;
grant select (id, nom, duree_minutes, actif, reservable_en_ligne) on prestations to anon;

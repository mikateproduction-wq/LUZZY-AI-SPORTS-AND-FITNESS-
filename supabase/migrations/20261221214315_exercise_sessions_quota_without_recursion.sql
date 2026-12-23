-- Correctif du quota de séances.
-- La politique d'insertion comptait les séances avec une sous-requête sur la même table :
-- erreur 42P17 (récursion RLS), aucune séance ne pouvait être enregistrée.
-- Le compteur passe par une fonction SECURITY DEFINER du schéma « private » (déjà existant, non exposé
-- par l'API REST). Elle filtre toujours sur auth.uid().

create or replace function private.exercise_sessions_recent_count()
returns bigint
language sql
stable
security definer
set search_path = ''
as $$
  select count(*)
  from public.exercise_sessions s
  where s.user_id = (select auth.uid())
    and s.completed_at > now() - interval '1 day';
$$;

revoke all on function private.exercise_sessions_recent_count() from public, anon;
grant execute on function private.exercise_sessions_recent_count() to authenticated;

alter policy exercise_sessions_insert_own on public.exercise_sessions
  with check (
    (select auth.uid()) = user_id
    and (select private.exercise_sessions_recent_count()) < 200
  );

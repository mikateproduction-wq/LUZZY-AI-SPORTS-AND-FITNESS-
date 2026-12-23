-- Historique des séances terminées, par utilisateur et par exercice.
-- Sert uniquement au bilan de fin de séance (comparaison avec la dernière fois).
--
-- Sécurité :
-- - RLS activée ; lecture et insertion limitées à la ligne de l'utilisateur connecté.
-- - user_id et completed_at ne sont pas accordés à l'écriture : ils sont fixés par la base
--   (auth.uid() et now()). Un client ne peut ni usurper un autre utilisateur ni antidater une séance.
-- - Plafond de 200 séances par utilisateur sur 24 heures, vérifié dans la politique d'insertion.

create table if not exists public.exercise_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  exercise_key text not null check (char_length(exercise_key) between 1 and 100),
  duration_minutes smallint not null check (duration_minutes between 1 and 180),
  calories smallint not null check (calories between 0 and 2000),
  completed_at timestamptz not null default now()
);

create index if not exists exercise_sessions_user_exercise_idx
  on public.exercise_sessions (user_id, exercise_key, completed_at desc);

create index if not exists exercise_sessions_user_completed_idx
  on public.exercise_sessions (user_id, completed_at desc);

alter table public.exercise_sessions enable row level security;

revoke all on public.exercise_sessions from public, anon, authenticated;
grant select on public.exercise_sessions to authenticated;
grant insert (exercise_key, duration_minutes, calories) on public.exercise_sessions to authenticated;

create policy exercise_sessions_select_own
  on public.exercise_sessions
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy exercise_sessions_insert_own
  on public.exercise_sessions
  for insert
  to authenticated
  with check (
    (select auth.uid()) = user_id
    and (
      select count(*)
      from public.exercise_sessions s
      where s.user_id = (select auth.uid())
        and s.completed_at > now() - interval '1 day'
    ) < 200
  );

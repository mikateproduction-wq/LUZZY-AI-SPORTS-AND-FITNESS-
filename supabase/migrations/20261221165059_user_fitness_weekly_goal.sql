-- Objectif hebdomadaire de séances (de 1 à 7), stocké avec le profil fitness de l'utilisateur.
--
-- Droits :
-- - La RLS existante ne change pas : lecture et écriture restent limitées à la ligne du propriétaire.
-- - L'écriture client n'est accordée que sur la nouvelle colonne.
-- - created_at n'est plus écrivable par le client : il sert de date de départ au plan de 7 jours et doit
--   être fixé par la base (valeur par défaut now()).

alter table public.user_fitness_profiles
  add column if not exists weekly_goal smallint not null default 3
  constraint user_fitness_profiles_weekly_goal_range check (weekly_goal between 1 and 7);

grant insert (weekly_goal), update (weekly_goal) on public.user_fitness_profiles to authenticated;

revoke insert (created_at), update (created_at) on public.user_fitness_profiles from authenticated;

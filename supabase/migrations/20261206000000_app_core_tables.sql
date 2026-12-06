-- LUZZY AI — tables applicatives manquantes.
-- Périmètre : catalogue d'exercices et d'aliments (lecture publique), profil sportif et
-- activité quotidienne (données personnelles, accès limité au propriétaire).
-- Idempotente : peut être rejouée sans erreur.

-- ---------------------------------------------------------------------------
-- Fonction commune : mise à jour automatique de updated_at
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- Catalogue : exercices
-- Lecture pour tous (anon et connectés), aucune écriture côté client.
-- ---------------------------------------------------------------------------
create table if not exists public.exercises (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  category text,
  muscle_group text,
  equipment text,
  instructions text,
  created_at timestamptz not null default now(),
  constraint exercises_name_length check (char_length(name) between 1 and 200),
  constraint exercises_name_unique unique (name),
  constraint exercises_category_length check (category is null or char_length(category) <= 100),
  constraint exercises_muscle_group_length check (muscle_group is null or char_length(muscle_group) <= 100),
  constraint exercises_equipment_length check (equipment is null or char_length(equipment) <= 100),
  constraint exercises_instructions_length check (instructions is null or char_length(instructions) <= 4000)
);

alter table public.exercises enable row level security;

drop policy if exists exercises_read_all on public.exercises;
create policy exercises_read_all on public.exercises
  for select to anon, authenticated
  using (true);

revoke all on public.exercises from anon, authenticated;
grant select on public.exercises to anon, authenticated;

-- ---------------------------------------------------------------------------
-- Catalogue : aliments
-- ---------------------------------------------------------------------------
create table if not exists public.foods (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  brand text,
  calories_per_100g numeric(7,2),
  protein_g numeric(7,2),
  carbs_g numeric(7,2),
  fat_g numeric(7,2),
  created_at timestamptz not null default now(),
  constraint foods_name_length check (char_length(name) between 1 and 200),
  constraint foods_name_unique unique (name),
  constraint foods_brand_length check (brand is null or char_length(brand) <= 150),
  constraint foods_calories_range check (calories_per_100g is null or calories_per_100g between 0 and 1000),
  constraint foods_protein_range check (protein_g is null or protein_g between 0 and 100),
  constraint foods_carbs_range check (carbs_g is null or carbs_g between 0 and 100),
  constraint foods_fat_range check (fat_g is null or fat_g between 0 and 100)
);

alter table public.foods enable row level security;

drop policy if exists foods_read_all on public.foods;
create policy foods_read_all on public.foods
  for select to anon, authenticated
  using (true);

revoke all on public.foods from anon, authenticated;
grant select on public.foods to anon, authenticated;

-- ---------------------------------------------------------------------------
-- Profil sportif de l'utilisateur (une ligne par compte)
-- ---------------------------------------------------------------------------
create table if not exists public.user_fitness_profiles (
  user_id uuid primary key references auth.users (id) on delete cascade,
  age integer,
  height_cm numeric(6,2),
  weight_kg numeric(6,2),
  gender text,
  fitness_level text,
  fitness_goal text,
  activity_level text,
  dietary_preference text,
  medical_restrictions text,
  phone_number text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint user_fitness_profiles_age_range check (age is null or age between 0 and 150),
  constraint user_fitness_profiles_height_range check (height_cm is null or height_cm between 0 and 300),
  constraint user_fitness_profiles_weight_range check (weight_kg is null or weight_kg between 0 and 700),
  constraint user_fitness_profiles_gender_length check (gender is null or char_length(gender) <= 50),
  constraint user_fitness_profiles_level_length check (fitness_level is null or char_length(fitness_level) <= 50),
  constraint user_fitness_profiles_goal_length check (fitness_goal is null or char_length(fitness_goal) <= 100),
  constraint user_fitness_profiles_activity_length check (activity_level is null or char_length(activity_level) <= 50),
  constraint user_fitness_profiles_diet_length check (dietary_preference is null or char_length(dietary_preference) <= 50),
  constraint user_fitness_profiles_restrictions_length check (medical_restrictions is null or char_length(medical_restrictions) <= 2000),
  constraint user_fitness_profiles_phone_length check (phone_number is null or char_length(phone_number) <= 30)
);

drop trigger if exists user_fitness_profiles_set_updated_at on public.user_fitness_profiles;
create trigger user_fitness_profiles_set_updated_at
  before update on public.user_fitness_profiles
  for each row execute function public.set_updated_at();

alter table public.user_fitness_profiles enable row level security;

drop policy if exists user_fitness_profiles_select_own on public.user_fitness_profiles;
create policy user_fitness_profiles_select_own on public.user_fitness_profiles
  for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists user_fitness_profiles_insert_own on public.user_fitness_profiles;
create policy user_fitness_profiles_insert_own on public.user_fitness_profiles
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists user_fitness_profiles_update_own on public.user_fitness_profiles;
create policy user_fitness_profiles_update_own on public.user_fitness_profiles
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists user_fitness_profiles_delete_own on public.user_fitness_profiles;
create policy user_fitness_profiles_delete_own on public.user_fitness_profiles
  for delete to authenticated
  using ((select auth.uid()) = user_id);

revoke all on public.user_fitness_profiles from anon, authenticated;
grant select, insert, update, delete on public.user_fitness_profiles to authenticated;

-- ---------------------------------------------------------------------------
-- Activité quotidienne : une ligne par utilisateur et par jour
-- La clé primaire (user_id, activity_date) sert de cible à on_conflict côté app.
-- ---------------------------------------------------------------------------
create table if not exists public.daily_activity (
  user_id uuid not null references auth.users (id) on delete cascade,
  activity_date date not null,
  exercise_minutes integer not null default 0,
  exercises_completed integer not null default 0,
  calories_from_exercises integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (user_id, activity_date),
  constraint daily_activity_minutes_range check (exercise_minutes between 0 and 1440),
  constraint daily_activity_exercises_range check (exercises_completed between 0 and 500),
  constraint daily_activity_calories_range check (calories_from_exercises between 0 and 20000)
);

drop trigger if exists daily_activity_set_updated_at on public.daily_activity;
create trigger daily_activity_set_updated_at
  before update on public.daily_activity
  for each row execute function public.set_updated_at();

alter table public.daily_activity enable row level security;

drop policy if exists daily_activity_select_own on public.daily_activity;
create policy daily_activity_select_own on public.daily_activity
  for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists daily_activity_insert_own on public.daily_activity;
create policy daily_activity_insert_own on public.daily_activity
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists daily_activity_update_own on public.daily_activity;
create policy daily_activity_update_own on public.daily_activity
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists daily_activity_delete_own on public.daily_activity;
create policy daily_activity_delete_own on public.daily_activity
  for delete to authenticated
  using ((select auth.uid()) = user_id);

revoke all on public.daily_activity from anon, authenticated;
grant select, insert, update, delete on public.daily_activity to authenticated;

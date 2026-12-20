create table if not exists public.exercise_favorites (
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  exercise_key text not null check (char_length(exercise_key) between 1 and 100),
  created_at timestamptz not null default now(),
  primary key (user_id, exercise_key)
);

alter table public.exercise_favorites enable row level security;

revoke all on public.exercise_favorites from public, anon, authenticated;
grant select, insert, delete on public.exercise_favorites to authenticated;

create policy exercise_favorites_select_own on public.exercise_favorites
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy exercise_favorites_insert_own on public.exercise_favorites
  for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy exercise_favorites_delete_own on public.exercise_favorites
  for delete
  to authenticated
  using ((select auth.uid()) = user_id);

create or replace function public.streak_from_days(p_days date[], p_today date)
returns integer
language sql
immutable
set search_path = ''
as $function$
  with days as (
    select distinct d
    from unnest(p_days) as u(d)
    where d is not null
  ),
  anchor as (
    select case
      when exists (select 1 from days where d = p_today) then p_today
      when exists (select 1 from days where d = p_today - 1) then p_today - 1
      else null::date
    end as start_day
  ),
  islands as (
    select d, d - (row_number() over (order by d))::int as grp
    from days
    where d <= (select start_day from anchor)
  )
  select coalesce(
    (select count(*)::int
     from islands
     where grp = (select i.grp from islands i where i.d = (select start_day from anchor))),
    0
  );
$function$;

revoke all on function public.streak_from_days(date[], date) from public, anon;
grant execute on function public.streak_from_days(date[], date) to authenticated;

create or replace function public.get_my_streak(p_today date default null)
returns integer
language sql
stable
set search_path = ''
as $function$
  select public.streak_from_days(
    coalesce(array_agg(da.activity_date), '{}'::date[]),
    coalesce(p_today, (now() at time zone 'UTC')::date)
  )
  from public.daily_activity da
  where da.user_id = (select auth.uid())
    and (da.exercises_completed > 0 or da.exercise_minutes > 0);
$function$;

revoke all on function public.get_my_streak(date) from public, anon;
grant execute on function public.get_my_streak(date) to authenticated;

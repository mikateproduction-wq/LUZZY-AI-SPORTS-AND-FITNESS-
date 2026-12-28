-- L'XP est calculée par Supabase à partir des séances. L'application n'envoie plus jamais un total d'XP.
--
-- Avant : sync_xp(p_xp) acceptait la valeur envoyée par l'app (jusqu'à 1000 XP par jour sans aucune séance).
-- Après : complete_exercise() enregistre une séance avec la durée et les calories officielles, refuse deux
-- séances qui se chevauchent dans le temps, puis crédite l'XP (400 par jour au plus).

create table private.exercise_rewards (
  exercise_key text primary key check (char_length(exercise_key) between 1 and 100),
  duration_minutes smallint not null check (duration_minutes between 1 and 180),
  calories smallint not null check (calories between 0 and 2000),
  -- Même formule que computeSessionXp : durée * 0,5 + calories * 0,1, arrondie.
  xp smallint generated always as (round((duration_minutes * 5 + calories) / 10.0)::smallint) stored
);
alter table private.exercise_rewards enable row level security;
revoke all on table private.exercise_rewards from public, anon, authenticated;

insert into private.exercise_rewards (exercise_key, duration_minutes, calories) values
  ('b01', 20, 90),
  ('b02', 6, 55),
  ('b03', 6, 65),
  ('b04', 10, 120),
  ('b05', 8, 70),
  ('b06', 5, 45),
  ('b07', 6, 45),
  ('b08', 6, 45),
  ('b09', 6, 55),
  ('b10', 6, 35),
  ('b11', 4, 30),
  ('b12', 6, 30),
  ('b13', 4, 10),
  ('b14', 5, 5),
  ('b15', 5, 10),
  ('b16', 5, 10),
  ('b17', 4, 8),
  ('b18', 6, 18),
  ('b19', 5, 12),
  ('b20', 5, 20),
  ('b21', 10, 40),
  ('b22', 5, 35),
  ('b23', 6, 40),
  ('b24', 8, 75),
  ('i01', 25, 260),
  ('i02', 20, 220),
  ('i03', 6, 95),
  ('i04', 12, 170),
  ('i05', 6, 55),
  ('i06', 8, 85),
  ('i07', 8, 90),
  ('i08', 5, 35),
  ('i09', 6, 60),
  ('i10', 7, 65),
  ('i11', 7, 80),
  ('i12', 5, 45),
  ('i13', 6, 15),
  ('i14', 5, 10),
  ('i15', 5, 8),
  ('i16', 6, 15),
  ('i17', 5, 15),
  ('i18', 7, 20),
  ('i19', 6, 25),
  ('i20', 4, 35),
  ('i21', 5, 35),
  ('i22', 6, 80),
  ('i23', 10, 140),
  ('i24', 8, 110),
  ('e01', 8, 140),
  ('e02', 12, 210),
  ('e03', 12, 220),
  ('e04', 7, 120),
  ('e05', 7, 70),
  ('e06', 7, 75),
  ('e07', 7, 130),
  ('e08', 10, 120),
  ('e09', 8, 85),
  ('e10', 6, 55),
  ('e11', 5, 45),
  ('e12', 7, 80),
  ('e13', 6, 20),
  ('e14', 6, 15),
  ('e15', 6, 12),
  ('e16', 7, 30),
  ('e17', 6, 35),
  ('e18', 12, 90),
  ('e19', 6, 35),
  ('e20', 7, 70),
  ('e21', 8, 120),
  ('e22', 15, 260),
  ('e23', 14, 240),
  ('e24', 10, 90),
  ('n01', 5, 30),
  ('n02', 4, 5),
  ('n03', 3, 5),
  ('n04', 5, 40),
  ('n05', 5, 25),
  ('n06', 4, 5),
  ('n07', 4, 5),
  ('n08', 7, 65),
  ('n09', 6, 45),
  ('n10', 4, 5),
  ('n11', 8, 85),
  ('n12', 6, 65),
  ('n13', 8, 130),
  ('n14', 4, 10),
  ('n15', 6, 55),
  ('n16', 6, 110),
  ('n17', 6, 50),
  ('n18', 6, 65),
  ('n19', 5, 30),
  ('n20', 8, 90),
  ('n21', 8, 100),
  ('n22', 6, 60),
  ('n23', 7, 50),
  ('n24', 5, 45),
  ('n25', 6, 55),
  ('n26', 6, 85),
  ('n27', 8, 80),
  ('n28', 10, 110),
  ('x01', 6, 40),
  ('x02', 6, 35),
  ('x03', 5, 30),
  ('x04', 6, 25),
  ('x05', 4, 15),
  ('x06', 5, 15),
  ('x07', 5, 12),
  ('x08', 5, 8),
  ('x09', 5, 8),
  ('x10', 5, 20),
  ('x11', 7, 70),
  ('x12', 7, 75),
  ('x13', 6, 60),
  ('x14', 8, 80),
  ('x15', 8, 85),
  ('x16', 7, 95),
  ('x17', 8, 100),
  ('x18', 7, 85),
  ('x19', 5, 40),
  ('x20', 5, 35),
  ('x21', 7, 65),
  ('x22', 5, 15),
  ('x23', 6, 120),
  ('x24', 8, 115),
  ('x25', 6, 80),
  ('x26', 6, 65),
  ('x27', 7, 80),
  ('x28', 8, 90),
  ('x29', 6, 20),
  ('x30', 7, 55),
  ('x31', 5, 50),
  ('x32', 7, 45),
  ('x33', 7, 150),
  ('x34', 10, 175),
  ('x35', 7, 70),
  ('x36', 5, 12),
  ('x37', 5, 10),
  ('x38', 5, 5),
  ('x39', 5, 8),
  ('x40', 4, 8),
  ('x41', 6, 25),
  ('x42', 7, 70),
  ('x43', 6, 35),
  ('x44', 6, 18),
  ('x45', 8, 75),
  ('x46', 6, 15),
  ('x47', 5, 10),
  ('x48', 6, 50),
  ('x49', 6, 90),
  ('x50', 5, 45);

create function public.complete_exercise(
  p_session_id uuid,
  p_exercise_key text,
  p_seconds_ago integer default 0
)
returns table (status text, xp integer, gained integer)
language plpgsql
security definer
set search_path to ''
as $function$
declare
  c_daily_cap constant integer := 400;
  c_max_age constant integer := 259200;          -- séances faites hors connexion : 3 jours
  c_tolerance constant interval := interval '15 seconds';
  v_uid uuid := (select auth.uid());
  v_reward private.exercise_rewards%rowtype;
  v_completed timestamptz;
  v_started timestamptz;
  v_day date;
  v_current integer;
  v_granted integer;
  v_gain integer;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;
  perform private.assert_active();
  if p_session_id is null then
    raise exception 'invalid_session_id' using errcode = '22023';
  end if;

  -- Verrou sur la ligne du compte : deux appels simultanés passent l'un après l'autre.
  insert into public.user_xp (user_id, xp) values (v_uid, 0) on conflict (user_id) do nothing;
  select x.xp into v_current from public.user_xp x where x.user_id = v_uid for update;

  if exists (select 1 from public.exercise_sessions s where s.id = p_session_id and s.user_id = v_uid) then
    return query select 'duplicate'::text, v_current, 0;
    return;
  end if;

  select r.* into v_reward from private.exercise_rewards r where r.exercise_key = p_exercise_key;
  if not found then
    return query select 'unknown_exercise'::text, v_current, 0;
    return;
  end if;

  -- L'app envoie un délai, pas une date : une horloge de téléphone déréglée ne fausse rien.
  if coalesce(p_seconds_ago, 0) > c_max_age then
    return query select 'expired'::text, v_current, 0;
    return;
  end if;
  v_completed := now() - make_interval(secs => greatest(coalesce(p_seconds_ago, 0), 0));
  v_started := v_completed - make_interval(mins => v_reward.duration_minutes);

  if exists (select 1 from auth.users u where u.id = v_uid and u.created_at > v_started + c_tolerance)
     or exists (
       select 1 from public.exercise_sessions s
       where s.user_id = v_uid
         and s.completed_at > v_started + c_tolerance
         and s.completed_at - make_interval(mins => s.duration_minutes) < v_completed - c_tolerance
     ) then
    return query select 'overlap'::text, v_current, 0;
    return;
  end if;

  insert into public.exercise_sessions (id, user_id, exercise_key, duration_minutes, calories, completed_at)
  values (p_session_id, v_uid, v_reward.exercise_key, v_reward.duration_minutes, v_reward.calories, v_completed);

  v_day := (v_completed at time zone 'UTC')::date;
  insert into public.xp_daily_grants (user_id, grant_day, granted) values (v_uid, v_day, 0)
  on conflict (user_id, grant_day) do nothing;
  select g.granted into v_granted from public.xp_daily_grants g
  where g.user_id = v_uid and g.grant_day = v_day for update;

  v_gain := greatest(least(v_reward.xp::integer, c_daily_cap - v_granted, 1000000 - v_current), 0);
  if v_gain > 0 then
    update public.user_xp x set xp = x.xp + v_gain where x.user_id = v_uid;
    update public.xp_daily_grants g set granted = g.granted + v_gain
    where g.user_id = v_uid and g.grant_day = v_day;
  end if;

  return query select 'ok'::text, v_current + v_gain, v_gain;
end;
$function$;
revoke all on function public.complete_exercise(uuid, text, integer) from public, anon;
grant execute on function public.complete_exercise(uuid, text, integer) to authenticated;

-- Une seule porte d'entrée : plus d'écriture directe des séances, plus de total d'XP envoyé par l'app.
drop function public.sync_xp(integer);
drop policy exercise_sessions_insert_own on public.exercise_sessions;
revoke insert on table public.exercise_sessions from authenticated;
revoke insert (exercise_key, duration_minutes, calories) on table public.exercise_sessions from authenticated;
drop function private.exercise_sessions_recent_count();

-- Classement : la ligne du joueur connecté est toujours renvoyée, même hors des premières places.
drop function public.get_leaderboard(text, text, text, integer);
create function public.get_leaderboard(
  p_scope text,
  p_continent text default null,
  p_country text default null,
  p_limit integer default 50
)
returns table (rank bigint, pseudo text, country_code character, continent text, xp integer, is_me boolean)
language sql
stable
security definer
set search_path to ''
as $function$
  with ranked as (
    select p.pseudo, p.country_code, c.continent, x.xp,
           p.id = (select auth.uid()) as is_me,
           row_number() over (order by x.xp desc, p.pseudo asc) as rank
    from public.profiles p
    join public.countries c on c.code = p.country_code
    join public.user_xp x on x.user_id = p.id
    join auth.users u on u.id = p.id
    where x.xp > 0
      and (u.banned_until is null or u.banned_until <= now())
      and ((p_scope = 'world')
        or (p_scope = 'continent' and c.continent = p_continent)
        or (p_scope = 'country' and p.country_code = upper(p_country)))
  )
  select r.rank, r.pseudo, r.country_code, r.continent, r.xp, r.is_me
  from ranked r
  where (select private.is_active())
    and (r.rank <= least(greatest(coalesce(p_limit, 50), 1), 100) or r.is_me)
  order by r.rank;
$function$;
revoke all on function public.get_leaderboard(text, text, text, integer) from public, anon;
grant execute on function public.get_leaderboard(text, text, text, integer) to authenticated;

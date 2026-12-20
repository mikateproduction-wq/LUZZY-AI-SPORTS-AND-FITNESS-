create table public.xp_daily_grants (
  user_id uuid not null references auth.users (id) on delete cascade,
  grant_day date not null,
  granted integer not null default 0 check (granted between 0 and 1000),
  primary key (user_id, grant_day)
);

alter table public.xp_daily_grants enable row level security;

revoke all on public.xp_daily_grants from public, anon, authenticated;

create or replace function public.sync_xp(p_xp integer)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
  v_day date := (now() at time zone 'UTC')::date;
  v_current integer;
  v_granted integer;
  v_gain integer;
  v_new integer;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  if p_xp is null then
    raise exception 'invalid_xp' using errcode = '22023';
  end if;

  insert into public.user_xp (user_id, xp)
  values (v_uid, 0)
  on conflict (user_id) do nothing;

  select ux.xp
    into v_current
  from public.user_xp as ux
  where ux.user_id = v_uid
  for update;

  if p_xp <= v_current then
    return v_current;
  end if;

  insert into public.xp_daily_grants (user_id, grant_day, granted)
  values (v_uid, v_day, 0)
  on conflict (user_id, grant_day) do nothing;

  select g.granted
    into v_granted
  from public.xp_daily_grants as g
  where g.user_id = v_uid
    and g.grant_day = v_day
  for update;

  v_gain := least(p_xp - v_current, 1000 - v_granted, 1000000 - v_current);

  if v_gain <= 0 then
    return v_current;
  end if;

  v_new := v_current + v_gain;

  update public.user_xp
  set xp = v_new
  where user_id = v_uid;

  update public.xp_daily_grants
  set granted = granted + v_gain
  where user_id = v_uid
    and grant_day = v_day;

  return v_new;
end;
$$;

revoke all on function public.sync_xp(integer) from public, anon;
grant execute on function public.sync_xp(integer) to authenticated;

drop policy if exists user_xp_insert_own on public.user_xp;
drop policy if exists user_xp_update_own on public.user_xp;

revoke insert (user_id, xp, updated_at) on public.user_xp from authenticated;
revoke update (xp, updated_at) on public.user_xp from authenticated;

-- Un lien d'ami intercepté ne suffit plus : le créateur confirme le pseudo du demandeur.
alter table public.friend_invites add column decided_at timestamptz;

create or replace function public.redeem_friend_invite(p_token text)
returns table(status text, friend_pseudo text)
language plpgsql security definer set search_path = '' as $$
declare
  v_uid uuid := auth.uid();
  v_recent integer;
  v_invite public.friend_invites%rowtype;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('friends:' || v_uid::text, 0));
  if not exists (select 1 from public.profiles p where p.id = v_uid) then
    raise exception 'profile_required' using errcode = 'P0001';
  end if;

  select count(*) into v_recent from public.friend_invite_attempts a
  where a.user_id = v_uid and a.attempted_at > now() - interval '10 minutes';
  if v_recent >= 10 then
    raise exception 'too_many_attempts' using errcode = 'P0001';
  end if;
  insert into public.friend_invite_attempts (user_id) values (v_uid);
  delete from public.friend_invite_attempts a
  where a.user_id = v_uid and a.attempted_at < now() - interval '1 day';

  if p_token is null or p_token !~ '^[0-9a-f]{64}$' then
    return query select 'invalid'::text, null::text; return;
  end if;

  select fi.* into v_invite from public.friend_invites fi
  where fi.token_hash = encode(extensions.digest(p_token, 'sha256'), 'hex')
  for update;

  if not found or v_invite.redeemed_at is not null or v_invite.expires_at <= now() then
    return query select 'invalid'::text, null::text; return;
  end if;
  if v_invite.creator_id = v_uid then
    return query select 'self'::text, null::text; return;
  end if;
  if exists (
    select 1 from public.friendships f
    where f.user_a = least(v_uid, v_invite.creator_id) and f.user_b = greatest(v_uid, v_invite.creator_id)
  ) then
    return query select 'already_friends'::text, null::text; return;
  end if;
  if exists (
    select 1 from public.friend_invites fi
    where fi.creator_id = v_invite.creator_id and fi.redeemed_by = v_uid
      and fi.decided_at is null and fi.redeemed_at > now() - interval '1 day'
  ) then
    return query select 'pending'::text, null::text; return;
  end if;

  update public.friend_invites fi set redeemed_at = now(), redeemed_by = v_uid
  where fi.id = v_invite.id;

  -- Aucun pseudo n'est révélé avant la confirmation du créateur.
  return query select 'pending'::text, null::text;
end;
$$;

create function public.get_my_friend_requests()
returns table(request_id uuid, pseudo text)
language sql stable security definer set search_path = '' as $$
  select fi.id, p.pseudo
  from public.friend_invites fi
  join public.profiles p on p.id = fi.redeemed_by
  join auth.users u on u.id = fi.redeemed_by
  where fi.creator_id = (select auth.uid())
    and fi.decided_at is null
    and fi.redeemed_at > now() - interval '1 day'
    and (u.banned_until is null or u.banned_until <= now())
  order by fi.redeemed_at
  limit 20;
$$;

create function public.respond_friend_request(p_request_id uuid, p_accept boolean)
returns text
language plpgsql security definer set search_path = '' as $$
declare
  v_uid uuid := auth.uid();
  v_invite public.friend_invites%rowtype;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('friends:' || v_uid::text, 0));

  select fi.* into v_invite from public.friend_invites fi
  where fi.id = p_request_id and fi.creator_id = v_uid and fi.decided_at is null
    and fi.redeemed_at > now() - interval '1 day'
  for update;
  if not found then
    return 'gone';
  end if;

  if not coalesce(p_accept, false) then
    update public.friend_invites fi set decided_at = now() where fi.id = v_invite.id;
    return 'declined';
  end if;

  if exists (select 1 from auth.users u where u.id = v_invite.redeemed_by and u.banned_until > now()) then
    return 'gone';
  end if;
  if (select count(*) from public.friendships f where v_uid in (f.user_a, f.user_b)) >= 100
     or (select count(*) from public.friendships f where v_invite.redeemed_by in (f.user_a, f.user_b)) >= 100 then
    return 'friend_limit';
  end if;

  insert into public.friendships (user_a, user_b)
  values (least(v_uid, v_invite.redeemed_by), greatest(v_uid, v_invite.redeemed_by))
  on conflict (user_a, user_b) do nothing;
  update public.friend_invites fi set decided_at = now() where fi.id = v_invite.id;
  return 'ok';
end;
$$;

revoke all on function public.get_my_friend_requests() from public, anon;
revoke all on function public.respond_friend_request(uuid, boolean) from public, anon;
grant execute on function public.get_my_friend_requests() to authenticated;
grant execute on function public.respond_friend_request(uuid, boolean) to authenticated;

-- Série : un jour de repos par semaine calendaire ne la casse pas (il n'est pas compté).
create or replace function public.streak_from_days(p_days date[], p_today date)
returns integer
language plpgsql immutable set search_path = '' as $$
declare
  v_day date := p_today;
  v_count integer := 0;
  v_rest_weeks date[] := '{}';
  v_week date;
begin
  if p_days is null or p_today is null then
    return 0;
  end if;
  if not coalesce(v_day = any(p_days), false) then
    v_day := v_day - 1;  -- la journée en cours n'est pas encore manquée
  end if;
  loop
    if coalesce(v_day = any(p_days), false) then
      v_count := v_count + 1;
    else
      v_week := date_trunc('week', v_day::timestamp)::date;
      exit when not coalesce((v_day - 1) = any(p_days), false) or v_week = any(v_rest_weeks);
      v_rest_weeks := v_rest_weeks || v_week;
    end if;
    v_day := v_day - 1;
  end loop;
  return v_count;
end;
$$;

-- Comptes bannis depuis Supabase : retirés des classements.
create or replace function public.get_leaderboard(p_scope text, p_continent text default null, p_country text default null, p_limit integer default 50)
returns table(rank bigint, pseudo text, country_code character, continent text, xp integer)
language sql stable security definer set search_path = '' as $$
  with ranked as (
    select p.pseudo, p.country_code, c.continent, x.xp,
           row_number() over (order by x.xp desc, p.pseudo asc) as rank
    from public.profiles p
    join public.countries c on c.code = p.country_code
    join public.user_xp x on x.user_id = p.id
    join auth.users u on u.id = p.id
    where (u.banned_until is null or u.banned_until <= now())
      and ((p_scope = 'world')
        or (p_scope = 'continent' and c.continent = p_continent)
        or (p_scope = 'country' and p.country_code = upper(p_country)))
  )
  select rank, pseudo, country_code, continent, xp
  from ranked
  where (select auth.uid()) is not null
  order by rank
  limit least(greatest(coalesce(p_limit, 50), 1), 100);
$$;

create or replace function public.get_friend_leaderboard(p_limit integer default 101)
returns table(rank bigint, pseudo text, xp integer, is_me boolean)
language sql stable security definer set search_path = '' as $$
  with me as (select (select auth.uid()) as uid),
  members as (
    select m.uid as member_id from me m where m.uid is not null
    union
    select case when f.user_a = m.uid then f.user_b else f.user_a end
    from me m join public.friendships f on m.uid in (f.user_a, f.user_b)
  ),
  ranked as (
    select p.pseudo, coalesce(x.xp, 0) as xp, (mb.member_id = m.uid) as is_me,
           row_number() over (order by coalesce(x.xp, 0) desc, p.pseudo asc) as rank
    from members mb
    cross join me m
    join public.profiles p on p.id = mb.member_id
    join auth.users u on u.id = mb.member_id
    left join public.user_xp x on x.user_id = mb.member_id
    where u.banned_until is null or u.banned_until <= now()
  )
  select r.rank, r.pseudo, r.xp, r.is_me from ranked r
  order by r.rank
  limit least(greatest(coalesce(p_limit, 101), 1), 101);
$$;

-- Classements « Amis » et « Cohorte ».
--
-- Principes de sécurité :
-- - Aucune table n'est accessible directement aux rôles anon et authenticated. Toutes les lectures et
--   écritures passent par des fonctions SECURITY DEFINER qui exigent auth.uid() et utilisent un
--   search_path vide (tous les noms sont qualifiés).
-- - Lien d'invitation : 256 bits aléatoires (pgcrypto). Seul le hash SHA-256 est stocké. Validité 10 minutes,
--   usage unique (verrou FOR UPDATE), refusé à son propre créateur.
-- - Anti-abus, sous verrou consultatif par utilisateur (aucune course possible) : 10 liens créés par heure,
--   5 liens actifs au maximum, 10 tentatives de validation sur 10 minutes, 100 amis au maximum.
-- - Les échecs de validation renvoient un statut générique : expiré, déjà utilisé et inexistant ne sont pas
--   distingués.
-- - Le classement ne renvoie que le pseudo, l'XP, le rang et l'indicateur « c'est moi ». Aucun identifiant
--   interne n'est exposé.
-- - La cohorte reprend les seuils de rang du client (bronze 0, argent 1000, or 2000, diamant 3000). Ces valeurs
--   doivent rester identiques à RANK_THRESHOLDS dans contexts/ProfileContext.tsx.

create index if not exists user_xp_xp_idx on public.user_xp (xp);

-- ---------------------------------------------------------------------------
-- Tables (aucun droit pour les rôles client)
-- ---------------------------------------------------------------------------

create table if not exists public.friendships (
  user_a uuid not null references auth.users (id) on delete cascade,
  user_b uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (user_a, user_b),
  constraint friendships_ordered_pair check (user_a < user_b)
);

create index if not exists friendships_user_b_idx on public.friendships (user_b);

create table if not exists public.friend_invites (
  id uuid primary key default gen_random_uuid(),
  creator_id uuid not null references auth.users (id) on delete cascade,
  token_hash text not null unique check (token_hash ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null,
  redeemed_by uuid references auth.users (id) on delete cascade,
  redeemed_at timestamptz,
  constraint friend_invites_ttl check (
    expires_at > created_at and expires_at <= created_at + interval '10 minutes'
  ),
  constraint friend_invites_redeem_pair check ((redeemed_at is null) = (redeemed_by is null))
);

create index if not exists friend_invites_creator_active_idx
  on public.friend_invites (creator_id)
  where redeemed_at is null;

create index if not exists friend_invites_creator_created_idx
  on public.friend_invites (creator_id, created_at desc);

create table if not exists public.friend_invite_attempts (
  user_id uuid not null references auth.users (id) on delete cascade,
  attempted_at timestamptz not null default now()
);

create index if not exists friend_invite_attempts_user_idx
  on public.friend_invite_attempts (user_id, attempted_at desc);

alter table public.friendships enable row level security;
alter table public.friend_invites enable row level security;
alter table public.friend_invite_attempts enable row level security;

revoke all on public.friendships from public, anon, authenticated;
revoke all on public.friend_invites from public, anon, authenticated;
revoke all on public.friend_invite_attempts from public, anon, authenticated;

-- ---------------------------------------------------------------------------
-- create_friend_invite : crée un lien valable 10 minutes et renvoie le jeton une seule fois.
-- Seul le hash est conservé ; le jeton en clair n'existe que dans la réponse.
-- ---------------------------------------------------------------------------

create or replace function public.create_friend_invite()
returns table (invite_token text, invite_expires_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_token text;
  v_expires timestamptz := now() + interval '10 minutes';
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  perform pg_advisory_xact_lock(hashtextextended('friends:' || v_uid::text, 0));

  if not exists (select 1 from public.profiles p where p.id = v_uid) then
    raise exception 'profile_required' using errcode = 'P0001';
  end if;

  delete from public.friend_invites fi
  where fi.creator_id = v_uid
    and fi.expires_at < now() - interval '1 day';

  if (
    select count(*)
    from public.friend_invites fi
    where fi.creator_id = v_uid
      and fi.created_at > now() - interval '1 hour'
  ) >= 10 then
    raise exception 'too_many_invites_created' using errcode = 'P0001';
  end if;

  if (
    select count(*)
    from public.friend_invites fi
    where fi.creator_id = v_uid
      and fi.redeemed_at is null
      and fi.expires_at > now()
  ) >= 5 then
    raise exception 'too_many_active_invites' using errcode = 'P0001';
  end if;

  v_token := encode(extensions.gen_random_bytes(32), 'hex');

  insert into public.friend_invites (creator_id, token_hash, expires_at)
  values (v_uid, encode(extensions.digest(v_token, 'sha256'), 'hex'), v_expires);

  return query select v_token, v_expires;
end;
$$;

-- ---------------------------------------------------------------------------
-- redeem_friend_invite : valide un lien et crée l'amitié. Les refus métier renvoient un statut
-- au lieu d'une exception, pour que la tentative reste comptabilisée.
-- ---------------------------------------------------------------------------

create or replace function public.redeem_friend_invite(p_token text)
returns table (status text, friend_pseudo text)
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_recent integer;
  v_invite public.friend_invites%rowtype;
  v_low uuid;
  v_high uuid;
  v_pseudo text;
  v_count_me integer;
  v_count_creator integer;
  v_inserted integer;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  perform pg_advisory_xact_lock(hashtextextended('friends:' || v_uid::text, 0));

  if not exists (select 1 from public.profiles p where p.id = v_uid) then
    raise exception 'profile_required' using errcode = 'P0001';
  end if;

  select count(*) into v_recent
  from public.friend_invite_attempts a
  where a.user_id = v_uid
    and a.attempted_at > now() - interval '10 minutes';

  if v_recent >= 10 then
    raise exception 'too_many_attempts' using errcode = 'P0001';
  end if;

  insert into public.friend_invite_attempts (user_id) values (v_uid);

  delete from public.friend_invite_attempts a
  where a.user_id = v_uid
    and a.attempted_at < now() - interval '1 day';

  if p_token is null or p_token !~ '^[0-9a-f]{64}$' then
    return query select 'invalid'::text, null::text;
    return;
  end if;

  select fi.* into v_invite
  from public.friend_invites fi
  where fi.token_hash = encode(extensions.digest(p_token, 'sha256'), 'hex')
  for update;

  if not found or v_invite.redeemed_at is not null or v_invite.expires_at <= now() then
    return query select 'invalid'::text, null::text;
    return;
  end if;

  if v_invite.creator_id = v_uid then
    return query select 'self'::text, null::text;
    return;
  end if;

  v_low := least(v_uid, v_invite.creator_id);
  v_high := greatest(v_uid, v_invite.creator_id);

  select p.pseudo into v_pseudo
  from public.profiles p
  where p.id = v_invite.creator_id;

  if exists (
    select 1 from public.friendships f
    where f.user_a = v_low and f.user_b = v_high
  ) then
    return query select 'already_friends'::text, v_pseudo;
    return;
  end if;

  select count(*) into v_count_me
  from public.friendships f
  where f.user_a = v_uid or f.user_b = v_uid;

  select count(*) into v_count_creator
  from public.friendships f
  where f.user_a = v_invite.creator_id or f.user_b = v_invite.creator_id;

  if v_count_me >= 100 or v_count_creator >= 100 then
    return query select 'friend_limit'::text, null::text;
    return;
  end if;

  insert into public.friendships (user_a, user_b)
  values (v_low, v_high)
  on conflict (user_a, user_b) do nothing;

  get diagnostics v_inserted = row_count;

  if v_inserted = 0 then
    return query select 'already_friends'::text, v_pseudo;
    return;
  end if;

  update public.friend_invites fi
  set redeemed_at = now(),
      redeemed_by = v_uid
  where fi.id = v_invite.id;

  return query select 'ok'::text, v_pseudo;
end;
$$;

-- ---------------------------------------------------------------------------
-- get_friend_leaderboard : l'utilisateur connecté et ses amis, par XP décroissant.
-- 101 au maximum : 100 amis plus l'utilisateur lui-même.
-- ---------------------------------------------------------------------------

create or replace function public.get_friend_leaderboard(p_limit integer default 101)
returns table (rank bigint, pseudo text, xp integer, is_me boolean)
language sql
stable
security definer
set search_path = ''
as $$
  with me as (
    select (select auth.uid()) as uid
  ),
  members as (
    select m.uid as member_id
    from me m
    where m.uid is not null
    union
    select case when f.user_a = m.uid then f.user_b else f.user_a end
    from me m
    join public.friendships f on m.uid in (f.user_a, f.user_b)
  ),
  ranked as (
    select
      p.pseudo,
      coalesce(x.xp, 0) as xp,
      (mb.member_id = m.uid) as is_me,
      row_number() over (order by coalesce(x.xp, 0) desc, p.pseudo asc) as rank
    from members mb
    cross join me m
    join public.profiles p on p.id = mb.member_id
    left join public.user_xp x on x.user_id = mb.member_id
  )
  select r.rank, r.pseudo, r.xp, r.is_me
  from ranked r
  order by r.rank
  limit least(greatest(coalesce(p_limit, 101), 1), 101);
$$;

-- ---------------------------------------------------------------------------
-- remove_friend : retire un ami à partir de son pseudo public. Ne touche que la paire de l'appelant.
-- ---------------------------------------------------------------------------

create or replace function public.remove_friend(p_pseudo text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_friend uuid;
  v_deleted integer;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  select p.id into v_friend
  from public.profiles p
  where p.pseudo = lower(trim(p_pseudo));

  if v_friend is null or v_friend = v_uid then
    return false;
  end if;

  delete from public.friendships f
  where f.user_a = least(v_uid, v_friend)
    and f.user_b = greatest(v_uid, v_friend);

  get diagnostics v_deleted = row_count;
  return v_deleted > 0;
end;
$$;

-- ---------------------------------------------------------------------------
-- get_cohort_leaderboard : joueurs de la même tranche de rang que l'appelant.
-- Les N premiers de la tranche sont sélectionnés avant toute jointure avec profiles (coût borné).
-- La ligne de l'appelant est toujours renvoyée, même hors du top N, avec son rang réel dans la tranche.
-- ---------------------------------------------------------------------------

create or replace function public.get_cohort_leaderboard(p_limit integer default 100)
returns table (rank bigint, pseudo text, xp integer, tier text, is_me boolean)
language sql
stable
security definer
set search_path = ''
as $$
  with me as (
    select
      (select auth.uid()) as uid,
      coalesce((select x.xp from public.user_xp x where x.user_id = (select auth.uid())), 0) as my_xp
  ),
  bounds as (
    select
      m.uid,
      m.my_xp,
      case
        when m.my_xp >= 3000 then 3000
        when m.my_xp >= 2000 then 2000
        when m.my_xp >= 1000 then 1000
        else 0
      end as min_xp,
      case
        when m.my_xp >= 3000 then 1000000
        when m.my_xp >= 2000 then 2999
        when m.my_xp >= 1000 then 1999
        else 999
      end as max_xp,
      case
        when m.my_xp >= 3000 then 'diamond'
        when m.my_xp >= 2000 then 'gold'
        when m.my_xp >= 1000 then 'silver'
        else 'bronze'
      end as tier
    from me m
    where m.uid is not null
  ),
  band_top as (
    select x.user_id, x.xp
    from bounds b
    join public.user_xp x on x.xp between b.min_xp and b.max_xp
    order by x.xp desc, x.user_id asc
    limit least(greatest(coalesce(p_limit, 100), 1), 100)
  ),
  listed as (
    select
      t.user_id,
      t.xp,
      row_number() over (order by t.xp desc, t.user_id asc) as rank
    from band_top t
  ),
  own_rank as (
    select 1 + count(*) as rank
    from bounds b
    join public.user_xp x on x.xp between b.min_xp and b.max_xp
    where x.xp > b.my_xp
       or (x.xp = b.my_xp and x.user_id < b.uid)
  ),
  shown as (
    select l.user_id, l.xp, l.rank
    from listed l
    union all
    select b.uid, b.my_xp, o.rank
    from bounds b
    cross join own_rank o
    where not exists (select 1 from listed l where l.user_id = b.uid)
  )
  select s.rank, p.pseudo, s.xp, b.tier, (s.user_id = b.uid) as is_me
  from shown s
  join public.profiles p on p.id = s.user_id
  cross join bounds b
  order by s.rank;
$$;

-- ---------------------------------------------------------------------------
-- Droits d'exécution : uniquement pour les utilisateurs connectés.
-- ---------------------------------------------------------------------------

revoke all on function public.create_friend_invite() from public, anon;
grant execute on function public.create_friend_invite() to authenticated;

revoke all on function public.redeem_friend_invite(text) from public, anon;
grant execute on function public.redeem_friend_invite(text) to authenticated;

revoke all on function public.get_friend_leaderboard(integer) from public, anon;
grant execute on function public.get_friend_leaderboard(integer) to authenticated;

revoke all on function public.remove_friend(text) from public, anon;
grant execute on function public.remove_friend(text) to authenticated;

revoke all on function public.get_cohort_leaderboard(integer) from public, anon;
grant execute on function public.get_cohort_leaderboard(integer) to authenticated;

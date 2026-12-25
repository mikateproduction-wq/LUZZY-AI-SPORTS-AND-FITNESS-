-- Bannissement effectif immédiatement, sans attendre l'expiration du jeton.
-- GoTrue refuse déjà la connexion et le rafraîchissement d'un compte banni (user_banned) ;
-- cette migration bloque en plus le jeton d'accès encore valide, sur les tables, le stockage et les RPC.

create or replace function private.is_active()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from auth.users u
    where u.id = auth.uid()
      and u.deleted_at is null
      and (u.banned_until is null or u.banned_until <= now())
  );
$$;

create or replace function private.assert_active()
returns void
language plpgsql
stable
security definer
set search_path = ''
as $$
begin
  if not private.is_active() then
    raise exception 'account_banned' using errcode = 'P0001';
  end if;
end;
$$;

revoke all on function private.is_active() from public, anon;
revoke all on function private.assert_active() from public, anon;
grant execute on function private.is_active() to authenticated;
grant execute on function private.assert_active() to authenticated;

-- Politiques restrictives : elles s'ajoutent (ET) aux politiques « own » existantes.
do $$
declare
  t text;
begin
  foreach t in array array['profiles','user_xp','user_fitness_profiles','daily_activity','exercise_favorites','exercise_sessions']
  loop
    execute format(
      'create policy %I on public.%I as restrictive for all to authenticated using ((select private.is_active())) with check ((select private.is_active()))',
      t || '_active_only', t);
  end loop;
end;
$$;

create policy avatars_active_only on storage.objects
  as restrictive for all to authenticated
  using (bucket_id <> 'avatars' or (select private.is_active()))
  with check (bucket_id <> 'avatars' or (select private.is_active()));

-- Les fonctions SECURITY DEFINER contournent le RLS : garde explicite dans chacune.
do $$
declare
  f record;
  src text;
  patched text;
begin
  for f in
    select p.oid, p.proname
    from pg_proc p
    where p.pronamespace = 'public'::regnamespace
      and p.proname in ('create_friend_invite','redeem_friend_invite','respond_friend_request',
                        'remove_friend','sync_xp','get_my_medical_restrictions')
  loop
    src := pg_get_functiondef(f.oid);
    patched := regexp_replace(src, E'(raise exception ''not_authenticated''[^\n]*\n\\s*end if;\n)',
                              E'\\1  perform private.assert_active();\n');
    if patched = src then
      raise exception 'garde non insérée dans %', f.proname;
    end if;
    execute patched;
  end loop;

  for f in
    select p.oid, p.proname, m.needle, m.replacement
    from pg_proc p
    join (values
      ('get_leaderboard', 'where (select auth.uid()) is not null',
                          'where (select private.is_active())'),
      ('get_friend_leaderboard', 'select (select auth.uid()) as uid)',
                          'select (select auth.uid()) as uid where (select private.is_active()))'),
      ('get_my_friend_requests', 'where fi.creator_id = (select auth.uid())',
                          'where fi.creator_id = (select auth.uid()) and (select private.is_active())'),
      ('is_pseudo_available', 'select not exists',
                          'select (select private.is_active()) and not exists')
    ) as m(name, needle, replacement) on m.name = p.proname
    where p.pronamespace = 'public'::regnamespace
  loop
    src := pg_get_functiondef(f.oid);
    patched := replace(src, f.needle, f.replacement);
    if patched = src then
      raise exception 'garde non insérée dans %', f.proname;
    end if;
    execute patched;
  end loop;
end;
$$;

-- Permet à l'application d'afficher le message « compte banni » tant que le jeton est valide.
create or replace function public.get_account_status()
returns text
language sql
stable
security definer
set search_path = ''
as $$
  select case
    when auth.uid() is null then null
    when private.is_active() then 'active'
    else 'banned'
  end;
$$;

revoke all on function public.get_account_status() from public, anon;
grant execute on function public.get_account_status() to authenticated;

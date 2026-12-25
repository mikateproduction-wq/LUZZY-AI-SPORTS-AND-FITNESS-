-- Suppression de compte : quel que soit son origine (application, tableau de bord, API admin),
-- les fichiers du stockage sont retirés. Les tables applicatives disparaissent déjà par ON DELETE CASCADE.
-- Les lignes de storage.objects ne peuvent pas être supprimées en SQL (storage.protect_delete) et les
-- fichiers eux-mêmes ne partiraient pas : le nettoyage passe par l'API Storage, via l'Edge Function
-- cleanup-user-storage, appelée par pg_net et relancée par pg_cron jusqu'à réussite.

create extension if not exists pg_net with schema extensions;

create table if not exists private.account_cleanup_queue (
  user_id uuid primary key,
  created_at timestamptz not null default now(),
  attempts integer not null default 0,
  done_at timestamptz
);
alter table private.account_cleanup_queue enable row level security;
revoke all on private.account_cleanup_queue from public, anon, authenticated;

create or replace function private.dispatch_account_cleanup(p_user_id uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform net.http_post(
    url := 'https://fssmvqhfxxwizegftflk.supabase.co/functions/v1/cleanup-user-storage',
    headers := jsonb_build_object('Content-Type', 'application/json'),
    body := jsonb_build_object('user_id', p_user_id),
    timeout_milliseconds := 10000
  );
exception when others then
  -- Un échec d'envoi ne doit jamais bloquer la suppression : pg_cron relancera.
  null;
end;
$$;

create or replace function private.enqueue_account_cleanup()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into private.account_cleanup_queue (user_id) values (old.id)
  on conflict (user_id) do nothing;
  perform private.dispatch_account_cleanup(old.id);
  return old;
end;
$$;

create or replace trigger account_storage_cleanup_trg
  after delete on auth.users
  for each row execute function private.enqueue_account_cleanup();

create or replace function private.retry_account_cleanup()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  r record;
begin
  for r in
    update private.account_cleanup_queue q
    set attempts = q.attempts + 1
    where q.done_at is null
      and q.attempts < 50
      and q.created_at < now() - interval '2 minutes'
    returning q.user_id
  loop
    perform private.dispatch_account_cleanup(r.user_id);
  end loop;

  -- Les identifiants traités ne sont gardés que 7 jours.
  delete from private.account_cleanup_queue q
  where q.done_at is not null and q.done_at < now() - interval '7 days';
end;
$$;

create or replace function public.mark_account_cleanup_done(p_user_id uuid)
returns void
language sql
security definer
set search_path = ''
as $$
  update private.account_cleanup_queue set done_at = now() where user_id = p_user_id;
$$;

revoke all on function private.dispatch_account_cleanup(uuid) from public, anon, authenticated;
revoke all on function private.enqueue_account_cleanup() from public, anon, authenticated;
revoke all on function private.retry_account_cleanup() from public, anon, authenticated;
revoke all on function public.mark_account_cleanup_done(uuid) from public, anon, authenticated;
grant execute on function public.mark_account_cleanup_done(uuid) to service_role;

select cron.schedule('account-cleanup-retry', '*/10 * * * *', 'select private.retry_account_cleanup()');

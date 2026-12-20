drop policy if exists daily_activity_insert_own on public.daily_activity;
drop policy if exists daily_activity_update_own on public.daily_activity;

create policy daily_activity_insert_own on public.daily_activity
  for insert
  to authenticated
  with check (
    (select auth.uid()) = user_id
    and activity_date between (now() at time zone 'UTC')::date - 30 and (now() at time zone 'UTC')::date + 1
  );

create policy daily_activity_update_own on public.daily_activity
  for update
  to authenticated
  using (
    (select auth.uid()) = user_id
    and activity_date between (now() at time zone 'UTC')::date - 30 and (now() at time zone 'UTC')::date + 1
  )
  with check (
    (select auth.uid()) = user_id
    and activity_date between (now() at time zone 'UTC')::date - 30 and (now() at time zone 'UTC')::date + 1
  );

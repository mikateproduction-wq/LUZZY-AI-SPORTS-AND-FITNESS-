alter table public.user_fitness_profiles
  add column if not exists medical_restrictions_enc bytea;

create or replace function public.user_fitness_profiles_encrypt_medical()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_key text;
begin
  if new.medical_restrictions is null then
    new.medical_restrictions_enc := null;
    return new;
  end if;

  if char_length(new.medical_restrictions) > 2000 then
    raise exception 'medical_restrictions_too_long' using errcode = '22001';
  end if;

  select ds.decrypted_secret
    into v_key
  from vault.decrypted_secrets as ds
  where ds.name = 'medical_restrictions_key';

  if v_key is null then
    raise exception 'medical_restrictions_key_missing' using errcode = 'XX000';
  end if;

  new.medical_restrictions_enc := extensions.pgp_sym_encrypt(
    new.user_id::text || E'\n' || new.medical_restrictions,
    v_key
  );
  new.medical_restrictions := null;
  return new;
end;
$$;

revoke all on function public.user_fitness_profiles_encrypt_medical() from public, anon, authenticated;

drop trigger if exists user_fitness_profiles_encrypt_medical_trg on public.user_fitness_profiles;
create trigger user_fitness_profiles_encrypt_medical_trg
before insert or update on public.user_fitness_profiles
for each row execute function public.user_fitness_profiles_encrypt_medical();

create or replace function public.get_my_medical_restrictions()
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
  v_enc bytea;
  v_key text;
  v_plain text;
  v_prefix text;
begin
  if v_uid is null then
    raise exception 'not_authenticated' using errcode = '42501';
  end if;

  select f.medical_restrictions_enc
    into v_enc
  from public.user_fitness_profiles as f
  where f.user_id = v_uid;

  if v_enc is null then
    return null;
  end if;

  select ds.decrypted_secret
    into v_key
  from vault.decrypted_secrets as ds
  where ds.name = 'medical_restrictions_key';

  v_plain := extensions.pgp_sym_decrypt(v_enc, v_key);
  v_prefix := v_uid::text || E'\n';

  if left(v_plain, length(v_prefix)) <> v_prefix then
    raise exception 'medical_restrictions_integrity_failed' using errcode = 'XX001';
  end if;

  return substr(v_plain, length(v_prefix) + 1);
end;
$$;

revoke all on function public.get_my_medical_restrictions() from public, anon;
grant execute on function public.get_my_medical_restrictions() to authenticated;

revoke insert, update, select on public.user_fitness_profiles from authenticated;
grant select on public.user_fitness_profiles to authenticated;
grant insert (user_id, age, height_cm, weight_kg, gender, fitness_level, fitness_goal, activity_level, dietary_preference, medical_restrictions, phone_number, created_at, updated_at)
  on public.user_fitness_profiles to authenticated;
grant update (user_id, age, height_cm, weight_kg, gender, fitness_level, fitness_goal, activity_level, dietary_preference, medical_restrictions, phone_number, created_at, updated_at)
  on public.user_fitness_profiles to authenticated;

update public.user_fitness_profiles
set medical_restrictions = medical_restrictions
where medical_restrictions is not null;

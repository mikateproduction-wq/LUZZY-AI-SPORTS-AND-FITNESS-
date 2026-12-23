-- Correctif du chiffrement des restrictions médicales (user_fitness_profiles).
--
-- Défaut corrigé : toute mise à jour dont le champ médical en clair était NULL effaçait la valeur chiffrée
-- (medical_restrictions_enc := null). Le texte en clair étant toujours remis à NULL après chiffrement, une simple
-- mise à jour d'un autre champ (par exemple l'objectif hebdomadaire) supprimait les restrictions de l'utilisateur.
--
-- Nouvelle règle, identique pour INSERT et UPDATE :
--   - NULL  : champ non fourni. À l'UPDATE, la valeur chiffrée existante est conservée ; à l'INSERT, elle reste NULL.
--   - vide  : suppression volontaire des restrictions (valeur chiffrée et texte en clair remis à NULL).
--   - texte : chiffrement avec la clé Vault medical_restrictions_key ; le texte en clair n'est jamais stocké.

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
    if tg_op = 'UPDATE' then
      new.medical_restrictions_enc := old.medical_restrictions_enc;
    else
      new.medical_restrictions_enc := null;
    end if;
    return new;
  end if;

  if btrim(new.medical_restrictions) = '' then
    new.medical_restrictions_enc := null;
    new.medical_restrictions := null;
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

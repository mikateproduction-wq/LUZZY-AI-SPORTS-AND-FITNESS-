do $$
begin
  if not exists (select 1 from vault.secrets where name = 'medical_restrictions_key') then
    perform vault.create_secret(
      encode(extensions.gen_random_bytes(32), 'base64'),
      'medical_restrictions_key',
      'Clé pgcrypto pour user_fitness_profiles.medical_restrictions_enc'
    );
  end if;
end
$$;

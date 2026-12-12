-- Accept the intended license whether a legacy Vault value contains accidental spaces.
-- Only whitespace is normalized; all other characters remain significant.
create or replace function public.cs240_activate_desktop_install_license(
  p_license text,
  p_client_hash text
) returns jsonb
language plpgsql
security definer
set search_path = 'pg_catalog', 'public', 'cs240_private', 'vault', 'extensions'
as $function$
declare
  v_expected text;
  v_attempts integer;
  v_activation_token text;
  v_expires_at timestamptz;
  v_submitted_normalized text;
  v_expected_normalized text;
begin
  if p_license is null or length(p_license) < 1 or length(p_license) > 128
     or p_client_hash is null or p_client_hash !~ '^[0-9a-f]{64}$' then
    return jsonb_build_object('success', false, 'error', 'invalid_activation_request');
  end if;

  perform pg_advisory_xact_lock(hashtextextended(p_client_hash, 0));
  delete from cs240_private.desktop_license_attempts
  where attempted_at < now() - interval '1 day';

  select count(*) into v_attempts
  from cs240_private.desktop_license_attempts
  where client_hash = p_client_hash
    and attempted_at > now() - interval '15 minutes';

  if v_attempts >= 5 then
    return jsonb_build_object('success', false, 'error', 'license_rate_limited');
  end if;

  select decrypted_secret into v_expected
  from vault.decrypted_secrets
  where name = 'cs240-desktop-install-license'
  limit 1;

  if v_expected is null then
    return jsonb_build_object('success', false, 'error', 'license_not_configured');
  end if;

  v_submitted_normalized := regexp_replace(p_license, '[[:space:]]', '', 'g');
  v_expected_normalized := regexp_replace(v_expected, '[[:space:]]', '', 'g');

  if extensions.digest(v_submitted_normalized, 'sha256') is distinct from
     extensions.digest(v_expected_normalized, 'sha256') then
    insert into cs240_private.desktop_license_attempts(client_hash) values (p_client_hash);
    return jsonb_build_object('success', false, 'error', 'license_invalid');
  end if;

  v_activation_token := encode(extensions.gen_random_bytes(32), 'hex');
  v_expires_at := now() + interval '365 days';

  insert into cs240_private.desktop_install_activations(token_hash, expires_at)
  values (encode(extensions.digest(v_activation_token, 'sha256'), 'hex'), v_expires_at);

  delete from cs240_private.desktop_license_attempts
  where client_hash = p_client_hash;

  return jsonb_build_object(
    'success', true,
    'activation_token', v_activation_token,
    'expires_at', v_expires_at
  );
end;
$function$;

revoke all on function public.cs240_activate_desktop_install_license(text, text)
  from public, anon, authenticated, service_role;
grant execute on function public.cs240_activate_desktop_install_license(text, text)
  to service_role;

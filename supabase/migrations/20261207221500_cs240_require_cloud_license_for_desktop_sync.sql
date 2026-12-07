-- Desktop installation license is stored in Supabase Vault, never in client code.
create table if not exists cs240_private.desktop_install_activations (
  id uuid primary key default gen_random_uuid(),
  token_hash text not null unique,
  business_id uuid references public.cs240_businesses(id) on delete set null,
  issued_at timestamptz not null default now(),
  expires_at timestamptz not null,
  revoked_at timestamptz,
  last_used_at timestamptz
);

create table if not exists cs240_private.desktop_license_attempts (
  client_hash text not null,
  attempted_at timestamptz not null default now()
);

create index if not exists idx_cs240_desktop_license_attempts_client_time
  on cs240_private.desktop_license_attempts(client_hash, attempted_at desc);

alter table cs240_private.desktop_install_activations enable row level security;
alter table cs240_private.desktop_license_attempts enable row level security;
revoke all on cs240_private.desktop_install_activations from public, anon, authenticated, service_role;
revoke all on cs240_private.desktop_license_attempts from public, anon, authenticated, service_role;

drop function if exists public.cs240_validate_desktop_sync_token(text);
drop function if exists public.cs240_register_business_database(text, text, bigint);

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

  if extensions.digest(p_license, 'sha256') is distinct from
     extensions.digest(v_expected, 'sha256') then
    insert into cs240_private.desktop_license_attempts(client_hash) values (p_client_hash);
    return jsonb_build_object('success', false, 'error', 'license_invalid');
  end if;

  v_activation_token := encode(extensions.gen_random_bytes(32), 'hex');
  v_expires_at := now() + interval '365 days';

  insert into cs240_private.desktop_install_activations(token_hash, expires_at)
  values (
    encode(extensions.digest(v_activation_token, 'sha256'), 'hex'),
    v_expires_at
  );

  delete from cs240_private.desktop_license_attempts
  where client_hash = p_client_hash;

  return jsonb_build_object(
    'success', true,
    'activation_token', v_activation_token,
    'expires_at', v_expires_at
  );
end;
$function$;

create or replace function public.cs240_validate_desktop_sync_token(
  p_token text,
  p_activation_token text
) returns jsonb
language plpgsql
security definer
set search_path = 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_row cs240_private.desktop_sync_tokens%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_activation cs240_private.desktop_install_activations%rowtype;
begin
  select * into v_row
  from cs240_private.desktop_sync_tokens
  where token_hash = encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex')
    and revoked_at is null
    and (expires_at is null or expires_at > now())
  limit 1;

  if not found then
    return jsonb_build_object('error', 'desktop_sync_token_invalid');
  end if;

  select * into v_business
  from public.cs240_businesses
  where id = v_row.business_id and active = true;
  if not found then return jsonb_build_object('error', 'business_inactive'); end if;

  select * into v_chain
  from public.cs240_chains
  where id = v_business.chain_id and active = true;
  if not found then return jsonb_build_object('error', 'chain_inactive'); end if;

  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash = encode(extensions.digest(coalesce(p_activation_token, ''), 'sha256'), 'hex')
    and revoked_at is null
    and expires_at > now()
  limit 1
  for update;

  if not found then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;

  if v_activation.business_id is null then
    update cs240_private.desktop_install_activations
    set business_id = v_row.business_id, last_used_at = now()
    where id = v_activation.id;
  elsif v_activation.business_id <> v_row.business_id then
    return jsonb_build_object('error', 'desktop_install_license_wrong_business');
  else
    update cs240_private.desktop_install_activations
    set last_used_at = now()
    where id = v_activation.id;
  end if;

  update cs240_private.desktop_sync_tokens
  set last_used_at = now()
  where id = v_row.id;

  return jsonb_build_object(
    'success', true, 'business_id', v_row.business_id,
    'token_id', v_row.id, 'label', v_row.label
  );
end;
$function$;

create or replace function public.cs240_register_business_database(
  p_sync_token text,
  p_activation_token text,
  p_sha256 text,
  p_size_bytes bigint
) returns jsonb
language plpgsql
security definer
set search_path = 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_business_id uuid;
  v_version bigint;
  v_repo text := 'francilaffita1027/240-control-system-data';
  v_activation cs240_private.desktop_install_activations%rowtype;
begin
  v_business_id := cs240_private.desktop_sync_business_id(p_sync_token);
  if v_business_id is null then
    return jsonb_build_object('error', 'desktop_sync_token_invalid');
  end if;

  if p_sha256 is null or p_sha256 !~ '^[0-9a-f]{64}$'
     or p_size_bytes is null or p_size_bytes < 1 or p_size_bytes > 104857600 then
    return jsonb_build_object('error', 'invalid_cab_metadata');
  end if;

  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash = encode(extensions.digest(coalesce(p_activation_token, ''), 'sha256'), 'hex')
    and revoked_at is null
    and expires_at > now()
  limit 1
  for update;

  if not found then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;

  if v_activation.business_id is null then
    update cs240_private.desktop_install_activations
    set business_id = v_business_id, last_used_at = now()
    where id = v_activation.id;
  elsif v_activation.business_id <> v_business_id then
    return jsonb_build_object('error', 'desktop_install_license_wrong_business');
  else
    update cs240_private.desktop_install_activations
    set last_used_at = now()
    where id = v_activation.id;
  end if;

  insert into public.cs240_business_databases(
    business_id, database_name, provider, repository, file_path, format,
    active, sha256, size_bytes, last_synced_at, sync_version
  ) values (
    v_business_id, 'data.CAB', 'huggingface_dataset', v_repo,
    'businesses/' || v_business_id::text || '/data.CAB', 'access_jet',
    true, p_sha256, p_size_bytes, now(), 1
  )
  on conflict (business_id, database_name) do update set
    provider = 'huggingface_dataset',
    repository = v_repo,
    file_path = 'businesses/' || v_business_id::text || '/data.CAB',
    format = 'access_jet',
    active = true,
    sha256 = excluded.sha256,
    size_bytes = excluded.size_bytes,
    last_synced_at = now(),
    sync_version = public.cs240_business_databases.sync_version + 1
  returning sync_version into v_version;

  insert into cs240_private.business_sync_events(business_id, sha256, size_bytes)
  values (v_business_id, p_sha256, p_size_bytes);

  return jsonb_build_object(
    'success', true, 'business_id', v_business_id,
    'repository', v_repo,
    'file_path', 'businesses/' || v_business_id::text || '/data.CAB',
    'sha256', p_sha256, 'size_bytes', p_size_bytes,
    'sync_version', v_version
  );
end;
$function$;

revoke all on function public.cs240_activate_desktop_install_license(text, text) from public, authenticated, service_role;
grant execute on function public.cs240_activate_desktop_install_license(text, text) to anon, service_role;

revoke all on function public.cs240_validate_desktop_sync_token(text, text) from public, authenticated;
grant execute on function public.cs240_validate_desktop_sync_token(text, text) to anon, service_role;

revoke all on function public.cs240_register_business_database(text, text, text, bigint) from public, authenticated;
grant execute on function public.cs240_register_business_database(text, text, text, bigint) to anon, service_role;

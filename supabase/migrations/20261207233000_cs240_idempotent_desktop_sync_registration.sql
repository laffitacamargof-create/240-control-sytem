-- A lost HTTP acknowledgement must not create a second logical database version.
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
  v_existing public.cs240_business_databases%rowtype;
  v_unchanged boolean := false;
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

  select * into v_existing
  from public.cs240_business_databases
  where business_id = v_business_id and database_name = 'data.CAB'
  for update;

  if found and v_existing.active
     and v_existing.sha256 = p_sha256
     and v_existing.size_bytes = p_size_bytes then
    v_version := v_existing.sync_version;
    v_unchanged := true;
    update public.cs240_business_databases
    set last_synced_at = now()
    where business_id = v_business_id and database_name = 'data.CAB';
  elsif found then
    update public.cs240_business_databases set
      provider = 'huggingface_dataset',
      repository = v_repo,
      file_path = 'businesses/' || v_business_id::text || '/data.CAB',
      format = 'access_jet',
      active = true,
      sha256 = p_sha256,
      size_bytes = p_size_bytes,
      last_synced_at = now(),
      sync_version = v_existing.sync_version + 1
    where business_id = v_business_id and database_name = 'data.CAB'
    returning sync_version into v_version;

    insert into cs240_private.business_sync_events(business_id, sha256, size_bytes)
    values (v_business_id, p_sha256, p_size_bytes);
  else
    insert into public.cs240_business_databases(
      business_id, database_name, provider, repository, file_path, format,
      active, sha256, size_bytes, last_synced_at, sync_version
    ) values (
      v_business_id, 'data.CAB', 'huggingface_dataset', v_repo,
      'businesses/' || v_business_id::text || '/data.CAB', 'access_jet',
      true, p_sha256, p_size_bytes, now(), 1
    )
    returning sync_version into v_version;

    insert into cs240_private.business_sync_events(business_id, sha256, size_bytes)
    values (v_business_id, p_sha256, p_size_bytes);
  end if;

  return jsonb_build_object(
    'success', true,
    'unchanged', v_unchanged,
    'business_id', v_business_id,
    'repository', v_repo,
    'file_path', 'businesses/' || v_business_id::text || '/data.CAB',
    'sha256', p_sha256,
    'size_bytes', p_size_bytes,
    'sync_version', v_version
  );
end;
$function$;

revoke all on function public.cs240_register_business_database(text, text, text, bigint)
  from public, authenticated;
grant execute on function public.cs240_register_business_database(text, text, text, bigint)
  to anon, service_role;

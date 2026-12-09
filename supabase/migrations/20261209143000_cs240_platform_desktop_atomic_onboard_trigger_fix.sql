-- Fix desktop onboarding to respect the existing business-creation trigger.
-- The trigger creates the initial data.CAB metadata row; update it instead of
-- inserting a duplicate key, and keep provisioning in one idempotent transaction.
create or replace function public.cs240_platform_desktop_onboard(
  p_token text,
  p_mode text,
  p_chain_id uuid,
  p_chain_name text,
  p_business_name text,
  p_business_code text,
  p_activation_token text,
  p_label text default '240Sync desktop'
) returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_admin_id uuid;
  v_admin cs240_private.platform_admins%rowtype;
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_owner_username text;
  v_sync_token text;
  v_sync_token_id uuid;
  v_label text;
begin
  v_admin_id := cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;

  select * into v_admin
  from cs240_private.platform_admins
  where id = v_admin_id and active = true;
  if not found then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;

  if length(trim(coalesce(p_activation_token, ''))) < 32 then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;

  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash = encode(extensions.digest(p_activation_token, 'sha256'), 'hex')
    and revoked_at is null
    and expires_at > now()
  for update;
  if not found then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;

  -- A retry after a lost HTTP response reuses the original business instead of
  -- creating a second chain/business for the same one-time activation.
  if v_activation.business_id is not null then
    select * into v_business
    from public.cs240_businesses
    where id = v_activation.business_id and active = true;
    if not found then
      return jsonb_build_object('error', 'desktop_activation_business_missing');
    end if;
    select * into v_chain
    from public.cs240_chains
    where id = v_business.chain_id and active = true;
    if not found then
      return jsonb_build_object('error', 'desktop_activation_chain_missing');
    end if;
  else
    if length(trim(coalesce(p_business_name, ''))) < 2
       or length(trim(coalesce(p_business_code, ''))) < 3
       or length(trim(coalesce(p_business_code, ''))) > 40 then
      return jsonb_build_object('error', 'invalid_business_fields');
    end if;

    -- Stable, non-random tenant username derived from the authenticated platform
    -- identity and business code. The password hash is copied server-side; no
    -- generated or plaintext tenant password is returned or stored on desktop.
    v_owner_username :=
      left(regexp_replace(lower(v_admin.username), '[^a-z0-9_.-]', '', 'g'), 24)
      || '_' ||
      left(regexp_replace(lower(trim(p_business_code)), '[^a-z0-9_.-]', '', 'g'), 30)
      || '_' ||
      substr(encode(extensions.digest(lower(v_admin.username || '|' || trim(p_business_code)), 'sha256'), 'hex'), 1, 8);

    if exists (
      select 1 from cs240_private.user_credentials
      where lower(username) = lower(v_owner_username)
    ) or exists (
      select 1 from public.cs240_chains
      where lower(login_username) = lower(v_owner_username)
    ) then
      return jsonb_build_object('error', 'business_login_already_exists');
    end if;

    if p_mode = 'new' then
      if length(trim(coalesce(p_chain_name, ''))) < 2 then
        return jsonb_build_object('error', 'invalid_chain_name');
      end if;
      insert into public.cs240_chains(code, name, login_username, active)
      values (
        'CH-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)),
        trim(p_chain_name),
        v_owner_username,
        true
      ) returning * into v_chain;
    elsif p_mode = 'existing' then
      if p_chain_id is null then
        return jsonb_build_object('error', 'chain_required');
      end if;
      select * into v_chain
      from public.cs240_chains
      where id = p_chain_id and active = true;
      if not found then
        return jsonb_build_object('error', 'chain_not_found');
      end if;
    else
      return jsonb_build_object('error', 'invalid_onboarding_mode');
    end if;

    insert into public.cs240_businesses(code, name, active, chain_id)
    values (upper(trim(p_business_code)), trim(p_business_name), true, v_chain.id)
    returning * into v_business;

    insert into cs240_private.user_credentials(
      business_id, user_id, username, password_hash, admin, role, active
    ) values (
      v_business.id,
      gen_random_uuid()::text,
      v_owner_username,
      v_admin.password_hash,
      true,
      'owner',
      true
    );

    -- The cs240_businesses AFTER INSERT trigger creates the data.CAB row
    -- with the legacy Supabase Storage provider. Update that row instead of
    -- inserting a duplicate (business_id, database_name) key.
    insert into public.cs240_business_databases(
      business_id, database_name, provider, repository, file_path, format, active
    ) values (
      v_business.id, 'controlsystem240.sqlite3', 'supabase_rpc',
      'cs240_db_save', 'businesses/' || v_business.id::text || '/controlsystem240.sqlite3',
      'sqlite_snapshot', true
    ) on conflict (business_id, database_name) do nothing;

    insert into public.cs240_business_databases(
      business_id, database_name, provider, repository, file_path, format, active
    ) values (
      v_business.id, 'data.CAB', 'huggingface_dataset',
      'francilaffita1027/240-control-system-data',
      'businesses/' || v_business.id::text || '/data.CAB', 'access_jet', true
    )
    on conflict (business_id, database_name) do update set
      provider = excluded.provider,
      repository = excluded.repository,
      file_path = excluded.file_path,
      format = excluded.format,
      active = true;

    insert into public.cs240_business_ui(business_id, ui_mode, config)
    values (v_business.id, 'default', '{}'::jsonb)
    on conflict (business_id) do nothing;

    update cs240_private.desktop_install_activations
    set business_id = v_business.id, last_used_at = now()
    where id = v_activation.id;
  end if;

  -- If the client lost the previous response, revoke only the token issued for
  -- this activation and replace it; tokens belonging to other devices are intact.
  if v_activation.sync_token_id is not null then
    update cs240_private.desktop_sync_tokens
    set revoked_at = coalesce(revoked_at, now())
    where id = v_activation.sync_token_id;
  end if;

  v_sync_token := encode(extensions.gen_random_bytes(32), 'hex');
  v_label := left(trim(coalesce(p_label, '240Sync desktop')), 80);
  insert into cs240_private.desktop_sync_tokens(
    business_id, token_hash, label, expires_at
  ) values (
    v_business.id,
    encode(extensions.digest(v_sync_token, 'sha256'), 'hex'),
    coalesce(nullif(v_label, ''), '240Sync desktop'),
    now() + interval '365 days'
  ) returning id into v_sync_token_id;

  update cs240_private.desktop_install_activations
  set sync_token_id = v_sync_token_id, last_used_at = now()
  where id = v_activation.id;

  return jsonb_build_object(
    'success', true,
    'chain_id', v_chain.id,
    'chain_code', v_chain.code,
    'business_id', v_business.id,
    'business_code', v_business.code,
    'business_name', v_business.name,
    'login_username', v_owner_username,
    'sync_token', v_sync_token,
    'sync_token_id', v_sync_token_id,
    'label', coalesce(nullif(v_label, ''), '240Sync desktop')
  );
exception
  when unique_violation then
    return jsonb_build_object('error', 'duplicate_chain_or_business_identifier');
end;
$function$;

revoke all on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) from public;
grant execute on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) to service_role;

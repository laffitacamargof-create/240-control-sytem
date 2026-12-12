-- Persist the chain-level password hash separately from business credentials.
-- Repair older chains only when a single unambiguous matching owner hash exists.
update public.cs240_chains c
set password_hash = (
  select uc.password_hash
  from public.cs240_businesses b
  join cs240_private.user_credentials uc on uc.business_id = b.id
  where b.chain_id = c.id
    and lower(uc.username) = lower(c.login_username)
    and uc.active = true
  limit 1
)
where c.password_hash is null
  and (
    select count(distinct uc.password_hash)
    from public.cs240_businesses b
    join cs240_private.user_credentials uc on uc.business_id = b.id
    where b.chain_id = c.id
      and lower(uc.username) = lower(c.login_username)
      and uc.active = true
  ) = 1;

create or replace function public.cs240_create_chain(
  p_name text, p_login_username text, p_password_hash text,
  p_business_name text, p_business_code text
) returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $function$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_user_id text;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now() for update;
  if not found or v_session.role <> 'owner' then
    return jsonb_build_object('error', 'admin_required');
  end if;
  if length(trim(coalesce(p_name, ''))) < 2
     or length(trim(coalesce(p_login_username, ''))) < 3
     or length(coalesce(p_password_hash, '')) < 40
     or length(trim(coalesce(p_business_name, ''))) < 2
     or length(trim(coalesce(p_business_code, ''))) < 3 then
    return jsonb_build_object('error', 'invalid_chain');
  end if;
  v_user_id := gen_random_uuid()::text;
  insert into public.cs240_chains(code, name, login_username, password_hash, active)
  values ('CH-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)),
          trim(p_name), lower(trim(p_login_username)), p_password_hash, true)
  returning * into v_chain;
  insert into public.cs240_businesses(code, name, active, chain_id)
  values (upper(trim(p_business_code)), trim(p_business_name), true, v_chain.id)
  returning * into v_business;
  insert into cs240_private.user_credentials(
    business_id, user_id, username, password_hash, admin, role, active
  ) values (
    v_business.id, v_user_id, lower(trim(p_login_username)),
    p_password_hash, true, 'owner', true
  );
  insert into public.cs240_business_databases(
    business_id, database_name, provider, repository, file_path, format, active
  ) values
    (v_business.id, 'controlsystem240.sqlite3', 'supabase_rpc', 'cs240_db_save',
     'businesses/' || v_business.id || '/controlsystem240.sqlite3', 'sqlite_snapshot', true),
    (v_business.id, 'data.CAB', 'supabase_storage', 'cs240-business-data',
     v_business.id || '/data.CAB', 'access_jet', true);
  return jsonb_build_object('success', true, 'chain_id', v_chain.id,
    'chain_code', v_chain.code, 'business_id', v_business.id,
    'business_code', v_business.code);
exception when unique_violation then
  return jsonb_build_object('error', 'duplicate_chain_or_business_identifier');
end;
$function$;

create or replace function public.cs240_platform_create_chain(
  p_token text, p_name text, p_login_username text, p_password text,
  p_business_name text, p_business_code text
) returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $function$
declare
  v_admin uuid;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_username text := lower(trim(coalesce(p_login_username, '')));
  v_repo text := 'francilaffita1027/240-control-system-data';
  v_password_hash text;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error', 'platform_admin_required'); end if;
  if length(trim(coalesce(p_name, ''))) < 2
     or length(v_username) < 3 or length(v_username) > 80
     or p_password is null or length(p_password) < 12 or length(p_password) > 1024
     or length(trim(coalesce(p_business_name, ''))) < 2
     or length(trim(coalesce(p_business_code, ''))) < 3
     or length(trim(p_business_code)) > 40 then
    return jsonb_build_object('error', 'invalid_chain_fields');
  end if;
  if exists(select 1 from cs240_private.user_credentials where lower(username) = v_username) then
    return jsonb_build_object('error', 'username_already_exists');
  end if;
  v_password_hash := extensions.crypt(p_password, extensions.gen_salt('bf', 12));
  insert into public.cs240_chains(code, name, login_username, password_hash, active)
  values ('CH-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)),
          trim(p_name), v_username, v_password_hash, true)
  returning * into v_chain;
  insert into public.cs240_businesses(code, name, active, chain_id)
  values (upper(trim(p_business_code)), trim(p_business_name), true, v_chain.id)
  returning * into v_business;
  insert into cs240_private.user_credentials(
    business_id, user_id, username, password_hash, admin, role, active
  ) values (
    v_business.id, gen_random_uuid()::text, v_username,
    v_password_hash, true, 'owner', true
  );
  insert into public.cs240_business_databases(
    business_id, database_name, provider, repository, file_path, format, active
  ) values (
    v_business.id, 'data.CAB', 'huggingface_dataset', v_repo,
    'businesses/' || v_business.id::text || '/data.CAB', 'access_jet', true
  );
  insert into public.cs240_business_ui(business_id, ui_mode, config)
  values (v_business.id, 'default', '{}'::jsonb)
  on conflict (business_id) do nothing;
  return jsonb_build_object('success', true, 'chain_id', v_chain.id,
    'chain_code', v_chain.code, 'business_id', v_business.id,
    'business_code', v_business.code, 'login_username', v_username);
exception when unique_violation then
  return jsonb_build_object('error', 'duplicate_chain_or_business_identifier');
end;
$function$;

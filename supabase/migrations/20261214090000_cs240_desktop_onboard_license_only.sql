-- Alta del sincronizador autorizada SOLO por la licencia general.
-- Diseno confirmado por Franci (2026-12-14): pantalla 1 licencia, pantalla 2
-- negocio + cuenta local (nunca llega al servidor) + data.CAB, pantalla 3
-- cadena existente o nueva. Sin usuario ni contrasena de plataforma: el
-- token de activacion que emite la licencia autoriza listar cadenas y la
-- transaccion atomica que crea el negocio en su cadena y emite su token.
-- La cuenta local y su contrasena se quedan en el equipo del usuario.

create or replace function public.cs240_desktop_list_chains(
  p_activation_token text
) returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
begin
  if length(trim(coalesce(p_activation_token, ''))) < 32 or not exists (
    select 1 from cs240_private.desktop_install_activations
    where token_hash = encode(extensions.digest(p_activation_token, 'sha256'), 'hex')
      and revoked_at is null
      and expires_at > now()
  ) then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;
  return jsonb_build_object(
    'success', true,
    'chains', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', c.id, 'code', c.code, 'name', c.name
      ) order by c.name)
      from public.cs240_chains c
      where c.active = true
    ), '[]'::jsonb)
  );
end;
$function$;

create or replace function public.cs240_desktop_onboard_license(
  p_activation_token text,
  p_mode text,
  p_chain_id uuid,
  p_chain_name text,
  p_business_name text,
  p_business_code text,
  p_label text default '240Sync desktop',
  p_chain_password text default ''
) returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_sync_token text;
  v_sync_token_id uuid;
  v_label text;
begin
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
       or length(trim(coalesce(p_business_code, ''))) > 40 then
      return jsonb_build_object('error', 'invalid_business_fields');
    end if;
    if length(trim(coalesce(p_business_code, ''))) < 3 then
      p_business_code := 'B-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10));
    end if;

    if p_mode = 'new' then
      if length(trim(coalesce(p_chain_name, ''))) < 2 then
        return jsonb_build_object('error', 'invalid_chain_name');
      end if;
      -- Rama del arbol: la cadena tiene nombre y su contrasena de acceso.
      if p_chain_password is null or length(p_chain_password) < 8 then
        return jsonb_build_object('error', 'invalid_chain_password');
      end if;
      if exists (select 1 from public.cs240_chains
                 where active = true and lower(name) = lower(trim(p_chain_name))) then
        return jsonb_build_object('error', 'chain_name_already_exists');
      end if;
      insert into public.cs240_chains(code, name, login_username, password_hash, active)
      values (
        'CH-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)),
        trim(p_chain_name),
        lower(trim(p_chain_name)),
        extensions.crypt(p_chain_password, extensions.gen_salt('bf', 12)),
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
      if v_chain.password_hash is not null and
         extensions.crypt(coalesce(p_chain_password, ''), v_chain.password_hash) is distinct from v_chain.password_hash then
        return jsonb_build_object('error', 'chain_password_invalid');
      end if;
    else
      return jsonb_build_object('error', 'invalid_onboarding_mode');
    end if;

    insert into public.cs240_businesses(code, name, active, chain_id)
    values (upper(trim(p_business_code)), trim(p_business_name), true, v_chain.id)
    returning * into v_business;

    -- The business INSERT trigger creates the data.CAB metadata row.
    -- Update that row; do not insert a duplicate (business_id, database_name).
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

  -- Acceso web de la rama: nombre y contrasena de la cadena, adjunto a
  -- este negocio para la logica de sesion/seleccion existente. La cuenta
  -- local del sincronizador nunca llega al servidor.
  if v_chain.login_username is not null and v_chain.password_hash is not null
     and not exists (select 1 from cs240_private.user_credentials
                     where lower(username) = lower(v_chain.login_username) and active = true) then
    insert into cs240_private.user_credentials(
      business_id, user_id, username, password_hash, admin, role, active)
    values (v_business.id, gen_random_uuid()::text, v_chain.login_username,
            v_chain.password_hash, true, 'owner', true);
  end if;

  -- Revoke only the token issued for this activation on a retry.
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
    'chain_name', v_chain.name,
    'business_id', v_business.id,
    'business_code', v_business.code,
    'business_name', v_business.name,
    'sync_token', v_sync_token,
    'sync_token_id', v_sync_token_id,
    'label', coalesce(nullif(v_label, ''), '240Sync desktop')
  );
exception
  when unique_violation then
    return jsonb_build_object('error', 'duplicate_chain_or_business_identifier');
end;
$function$;


revoke all on function public.cs240_desktop_list_chains(text) from public;
grant execute on function public.cs240_desktop_list_chains(text)
  to anon, authenticated, service_role;
revoke all on function public.cs240_desktop_onboard_license(text,text,uuid,text,text,text,text,text) from public;
grant execute on function public.cs240_desktop_onboard_license(text,text,uuid,text,text,text,text,text)
  to anon, authenticated, service_role;

-- Administrar cuenta (autogestión del dueño/admin de la cadena):
-- cambiar nombre de la cadena, nombre del negocio y contraseña de la cadena.
-- La sesión web autoriza; las acciones de cadena exigen ser la cuenta
-- principal de la cadena (login_username) con rol owner/admin.
create or replace function public.cs240_manage_account(
  p_action text,
  p_name text default '',
  p_current_password text default '',
  p_new_password text default ''
)
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_name text;
  v_hash text;
  v_count integer;
  v_can_chain boolean;
  v_can_business boolean;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if not found then
    return jsonb_build_object('error', 'unauthorized');
  end if;
  select * into v_business
  from public.cs240_businesses
  where id = v_session.business_id and active = true;
  if not found then
    return jsonb_build_object('error', 'business_not_found');
  end if;
  select * into v_chain
  from public.cs240_chains
  where id = v_business.chain_id and active = true;
  if not found then
    return jsonb_build_object('error', 'chain_not_found');
  end if;
  v_can_business := v_session.role in ('owner', 'admin');
  v_can_chain := v_can_business
    and lower(coalesce(v_session.username, '')) = lower(coalesce(v_chain.login_username, ''));

  if p_action = 'get' then
    return jsonb_build_object(
      'success', true,
      'username', v_session.username,
      'chain_id', v_chain.id, 'chain_name', v_chain.name,
      'business_id', v_business.id, 'business_name', v_business.name,
      'can_manage_chain', v_can_chain,
      'can_manage_business', v_can_business
    );
  end if;

  if p_action = 'rename_chain' then
    if not v_can_chain then return jsonb_build_object('error', 'forbidden'); end if;
    v_name := trim(coalesce(p_name, ''));
    if length(v_name) < 2 or length(v_name) > 120 then
      return jsonb_build_object('error', 'invalid_name');
    end if;
    update public.cs240_chains set name = v_name where id = v_chain.id;
    return jsonb_build_object('success', true, 'chain_id', v_chain.id, 'chain_name', v_name);
  end if;

  if p_action = 'rename_business' then
    if not v_can_business then return jsonb_build_object('error', 'forbidden'); end if;
    v_name := trim(coalesce(p_name, ''));
    if length(v_name) < 2 or length(v_name) > 120 then
      return jsonb_build_object('error', 'invalid_name');
    end if;
    update public.cs240_businesses set name = v_name where id = v_business.id;
    return jsonb_build_object('success', true, 'business_id', v_business.id, 'business_name', v_name);
  end if;

  if p_action = 'change_chain_password' then
    if not v_can_chain then return jsonb_build_object('error', 'forbidden'); end if;
    if p_new_password is null or length(p_new_password) < 10 or length(p_new_password) > 128 then
      return jsonb_build_object('error', 'password_policy');
    end if;
    select password_hash into v_hash
    from cs240_private.user_credentials
    where lower(username) = lower(v_chain.login_username)
      and business_id in (select id from public.cs240_businesses where chain_id = v_chain.id)
    limit 1;
    if v_hash is null
       or extensions.crypt(coalesce(p_current_password, ''), v_hash) <> v_hash then
      return jsonb_build_object('error', 'current_password_invalid');
    end if;
    v_hash := extensions.crypt(p_new_password, extensions.gen_salt('bf', 12));
    update cs240_private.user_credentials
    set password_hash = v_hash
    where lower(username) = lower(v_chain.login_username)
      and business_id in (select id from public.cs240_businesses where chain_id = v_chain.id);
    get diagnostics v_count = row_count;
    if v_count = 0 then
      return jsonb_build_object('error', 'credentials_not_found');
    end if;
    update public.cs240_chains set password_hash = v_hash where id = v_chain.id;
    -- Cierra las demás sesiones de la cadena; conserva la sesión actual.
    update cs240_private.app_sessions
    set expires_at = now()
    where business_id in (select id from public.cs240_businesses where chain_id = v_chain.id)
      and token_hash <> encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex');
    return jsonb_build_object('success', true, 'updated_credentials', v_count);
  end if;

  return jsonb_build_object('error', 'invalid_action');
end;
$function$;

revoke all on function public.cs240_manage_account(text, text, text, text) from public;
grant execute on function public.cs240_manage_account(text, text, text, text) to anon, authenticated;
notify pgrst, 'reload schema';

-- Persist web session context and selected business in Supabase, not worker-local SQLite.
alter table cs240_private.app_sessions
  add column if not exists selected_business_id uuid;

create or replace function public.cs240_get_web_session_context()
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  if coalesce(v_token, '') = '' then
    return jsonb_build_object('valid', false);
  end if;
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(v_token, 'sha256'), 'hex')
    and expires_at > now()
  limit 1;
  if not found then
    return jsonb_build_object('valid', false);
  end if;
  return jsonb_build_object(
    'valid', true,
    'user_id', v_session.user_id,
    'username', v_session.username,
    'role', v_session.role,
    'admin', (v_session.role = 'owner'),
    'business_id', v_session.business_id,
    'selected_business_id', v_session.selected_business_id
  );
end;
$$;
revoke all on function public.cs240_get_web_session_context() from public;
grant execute on function public.cs240_get_web_session_context() to anon, authenticated;

create or replace function public.cs240_select_business(p_business_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain uuid;
  v_chain_login text;
  v_target public.cs240_businesses%rowtype;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now()
  for update;
  if not found then
    return jsonb_build_object('error', 'unauthorized');
  end if;
  select chain_id into v_chain
  from public.cs240_businesses
  where id = v_session.business_id and active = true;
  select login_username into v_chain_login
  from public.cs240_chains
  where id = v_chain and active = true;
  select * into v_target
  from public.cs240_businesses
  where id = p_business_id and active = true;
  if not found or v_chain is null or v_target.chain_id is distinct from v_chain
     or (lower(v_session.username) <> lower(coalesce(v_chain_login, ''))
         and v_target.id <> v_session.business_id) then
    return jsonb_build_object('error', 'business_forbidden');
  end if;
  update cs240_private.app_sessions
  set business_id = v_target.id, selected_business_id = v_target.id
  where token_hash = encode(extensions.digest(v_token, 'sha256'), 'hex');
  return jsonb_build_object(
    'success', true,
    'business', jsonb_build_object('id', v_target.id, 'name', v_target.name, 'code', v_target.code)
  );
end;
$$;
revoke all on function public.cs240_select_business(uuid) from public;
grant execute on function public.cs240_select_business(uuid) to anon, authenticated;

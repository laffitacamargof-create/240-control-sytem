-- Keep the chain-level verifier and all chain owner credentials in sync on reset.
create or replace function public.cs240_platform_reset_chain_password(
  p_token text, p_chain_id uuid, p_new_password text
) returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $function$
declare
  v_admin_id uuid;
  v_login text;
  v_count integer;
  v_password_hash text;
begin
  v_admin_id := cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;
  if p_new_password is null or length(p_new_password) < 10 or length(p_new_password) > 128 then
    return jsonb_build_object('error', 'password_policy');
  end if;
  select login_username into v_login
  from public.cs240_chains
  where id = p_chain_id and active = true;
  if not found then
    return jsonb_build_object('error', 'chain_not_found');
  end if;
  v_password_hash := extensions.crypt(p_new_password, extensions.gen_salt('bf', 12));
  update cs240_private.user_credentials
  set password_hash = v_password_hash
  where lower(username) = lower(v_login)
    and business_id in (select id from public.cs240_businesses where chain_id = p_chain_id);
  get diagnostics v_count = row_count;
  if v_count > 0 then
    update public.cs240_chains set password_hash = v_password_hash where id = p_chain_id;
  end if;
  update cs240_private.app_sessions
  set expires_at = now()
  where business_id in (select id from public.cs240_businesses where chain_id = p_chain_id);
  return jsonb_build_object('success', v_count > 0, 'updated_credentials', v_count);
end;
$function$;

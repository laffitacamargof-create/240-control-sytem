-- Tenant-scoped desktop sync token issuance for a verified platform administrator.
create or replace function public.cs240_platform_issue_desktop_sync_token(
  p_token text,
  p_business_id uuid,
  p_activation_token text,
  p_label text default '240Sync desktop'
) returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_admin uuid;
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_raw text;
  v_token_id uuid;
  v_label text;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;

  select * into v_business
  from public.cs240_businesses
  where id = p_business_id and active = true;
  if not found then
    return jsonb_build_object('error', 'business_inactive');
  end if;

  select * into v_chain
  from public.cs240_chains
  where id = v_business.chain_id and active = true;
  if not found then
    return jsonb_build_object('error', 'chain_inactive');
  end if;

  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash = encode(extensions.digest(coalesce(p_activation_token, ''), 'sha256'), 'hex')
    and revoked_at is null
    and expires_at > now()
  for update;

  if not found then
    return jsonb_build_object('error', 'desktop_install_license_invalid');
  end if;

  if v_activation.business_id is not null and v_activation.business_id <> p_business_id then
    return jsonb_build_object('error', 'desktop_install_license_wrong_business');
  end if;

  update cs240_private.desktop_install_activations
  set business_id = p_business_id, last_used_at = now()
  where id = v_activation.id;

  v_raw := encode(extensions.gen_random_bytes(32), 'hex');
  v_label := left(trim(coalesce(p_label, '240Sync desktop')), 80);

  insert into cs240_private.desktop_sync_tokens(
    business_id, token_hash, label, expires_at
  ) values (
    p_business_id,
    encode(extensions.digest(v_raw, 'sha256'), 'hex'),
    coalesce(nullif(v_label, ''), '240Sync desktop'),
    now() + interval '365 days'
  ) returning id into v_token_id;

  return jsonb_build_object(
    'success', true,
    'token_id', v_token_id,
    'business_id', p_business_id,
    'sync_token', v_raw,
    'label', coalesce(nullif(v_label, ''), '240Sync desktop')
  );
exception
  when unique_violation then
    return jsonb_build_object('error', 'desktop_sync_token_conflict');
end;
$function$;

revoke all on function public.cs240_platform_issue_desktop_sync_token(text, uuid, text, text) from public;
grant execute on function public.cs240_platform_issue_desktop_sync_token(text, uuid, text, text) to anon, authenticated, service_role;

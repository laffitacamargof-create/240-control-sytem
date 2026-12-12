-- Verify the password of an existing chain before attaching a new business.
-- The installer activation is checked server-side and remains unbound until business creation.
create or replace function public.cs240_desktop_verify_chain(
  p_activation_token text,
  p_chain_id uuid,
  p_password text
) returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_chain public.cs240_chains%rowtype;
begin
  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash = encode(extensions.digest(coalesce(p_activation_token, ''), 'sha256'), 'hex')
    and revoked_at is null and expires_at > now()
  limit 1
  for update;

  if not found or v_activation.business_id is not null then
    return jsonb_build_object('error', 'installer_license_invalid_or_already_used');
  end if;

  select * into v_chain
  from public.cs240_chains
  where id = p_chain_id and active = true;

  if not found or v_chain.password_hash is null
     or p_password is null
     or extensions.crypt(p_password, v_chain.password_hash) <> v_chain.password_hash then
    return jsonb_build_object('error', 'chain_password_invalid');
  end if;

  return jsonb_build_object(
    'success', true,
    'chain_id', v_chain.id,
    'chain_name', v_chain.name
  );
end;
$$;

revoke all on function public.cs240_desktop_verify_chain(text, uuid, text)
  from public, anon, authenticated, service_role;
grant execute on function public.cs240_desktop_verify_chain(text, uuid, text)
  to service_role;

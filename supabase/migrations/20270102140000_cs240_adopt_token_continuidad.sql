-- 0.3.9 (2027-01-02, orden de Franci): continuidad por token. Cambiar de
-- computadora sin crear negocio/establecimiento nuevos: el instalador pega
-- el token del establecimiento (visible en el administrador de escritorio
-- debajo de la direccion, o generado en el panel de control), el servidor
-- lo valida, vincula la activacion de licencia de este equipo a ese
-- establecimiento y devuelve negocio/establecimiento. No se emite token
-- nuevo ni se invalida el anterior; queda en el historial global.
create or replace function public.cs240_desktop_adopt_token(
  p_activation_token text, p_sync_token text)
returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_token cs240_private.desktop_sync_tokens%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_chain public.cs240_chains%rowtype;
begin
  if length(trim(coalesce(p_activation_token,''))) < 32 then
    return jsonb_build_object('error','desktop_install_license_invalid');
  end if;
  if length(trim(coalesce(p_sync_token,''))) < 32 then
    return jsonb_build_object('error','desktop_sync_token_invalid');
  end if;
  select * into v_activation from cs240_private.desktop_install_activations
   where token_hash = encode(extensions.digest(p_activation_token,'sha256'),'hex')
     and revoked_at is null and expires_at > now() for update;
  if not found then
    return jsonb_build_object('error','desktop_install_license_invalid');
  end if;
  select * into v_token from cs240_private.desktop_sync_tokens
   where token_hash = encode(extensions.digest(trim(p_sync_token),'sha256'),'hex')
     and revoked_at is null and (expires_at is null or expires_at > now())
   limit 1;
  if not found then
    return jsonb_build_object('error','desktop_sync_token_invalid');
  end if;
  select * into v_business from public.cs240_businesses
   where id = v_token.business_id and active = true;
  if not found then return jsonb_build_object('error','business_inactive'); end if;
  select * into v_chain from public.cs240_chains
   where id = v_business.chain_id and active = true;
  if not found then return jsonb_build_object('error','chain_inactive'); end if;
  if v_activation.business_id is not null
     and v_activation.business_id <> v_business.id then
    return jsonb_build_object('error','desktop_install_license_wrong_business');
  end if;
  update cs240_private.desktop_install_activations
     set business_id = v_business.id, sync_token_id = v_token.id,
         last_used_at = now()
   where id = v_activation.id;
  update cs240_private.desktop_sync_tokens set last_used_at = now()
   where id = v_token.id;
  perform cs240_private.audit_event('desktop_sync.adopt', v_chain.id, v_business.id,
    jsonb_build_object('chain_name', v_chain.name,
                       'business_name', v_business.name,
                       'code', v_business.code));
  return jsonb_build_object('success', true,
    'chain_id', v_chain.id, 'chain_name', v_chain.name,
    'business_id', v_business.id, 'business_name', v_business.name,
    'business_code', v_business.code);
end $$;
revoke all on function public.cs240_desktop_adopt_token(text,text) from public;
grant execute on function public.cs240_desktop_adopt_token(text,text)
  to anon, authenticated, service_role;

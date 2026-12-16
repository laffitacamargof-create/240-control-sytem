-- La IA de solo consulta (scope read:finance) debe ver el mismo modo y
-- tasas de cambio que el usuario en Ajustes. RPC acotada: valida el hash
-- del token IA (no revocado, no vencido, con read:finance) y devuelve
-- solo currency_mode y exchange_rates de la configuración fusionada
-- cadena + negocio. No expone el resto de la configuración.
create or replace function public.cs240_get_ai_exchange_settings(p_token_hash text)
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private'
as $function$
declare
  v_token cs240_private.ai_access_tokens%rowtype;
  v_chain uuid;
  v_chain_config jsonb := '{}'::jsonb;
  v_business_config jsonb := '{}'::jsonb;
  v_merged jsonb;
begin
  select * into v_token
  from cs240_private.ai_access_tokens
  where token_hash = p_token_hash
    and revoked_at is null
    and (expires_at is null or expires_at > now())
    and 'read:finance' = any(scopes);
  if not found then
    return jsonb_build_object('error', 'unauthorized');
  end if;
  select b.chain_id into v_chain
  from public.cs240_businesses b
  where b.id = v_token.business_id and b.active = true;
  if v_chain is null then
    return jsonb_build_object('error', 'business_not_found');
  end if;
  select coalesce(s.config, '{}'::jsonb) into v_chain_config
  from cs240_private.chain_settings s where s.chain_id = v_chain;
  select coalesce(s.config, '{}'::jsonb) into v_business_config
  from cs240_private.business_settings s where s.business_id = v_token.business_id;
  v_merged := coalesce(v_chain_config, '{}'::jsonb) || coalesce(v_business_config, '{}'::jsonb);
  return jsonb_build_object(
    'business_id', v_token.business_id,
    'currency_mode', v_merged->'currency_mode',
    'exchange_rates', coalesce(v_merged->'exchange_rates', '{}'::jsonb)
  );
end;
$function$;

revoke all on function public.cs240_get_ai_exchange_settings(text) from public;
grant execute on function public.cs240_get_ai_exchange_settings(text) to anon, authenticated;

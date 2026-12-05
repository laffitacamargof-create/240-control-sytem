create table if not exists cs240_private.chain_settings (
  chain_id uuid primary key references public.cs240_chains(id) on delete cascade,
  config jsonb not null default '{}'::jsonb check (jsonb_typeof(config) = 'object'),
  updated_by text,
  updated_at timestamptz not null default now()
);
create table if not exists cs240_private.business_settings (
  business_id uuid primary key references public.cs240_businesses(id) on delete cascade,
  config jsonb not null default '{}'::jsonb check (jsonb_typeof(config) = 'object'),
  updated_by text,
  updated_at timestamptz not null default now()
);
alter table cs240_private.chain_settings enable row level security;
alter table cs240_private.business_settings enable row level security;
revoke all on table cs240_private.chain_settings from public, anon, authenticated;
revoke all on table cs240_private.business_settings from public, anon, authenticated;

create or replace function public.cs240_get_context_settings()
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain uuid;
  v_chain_username text;
  v_chain_config jsonb := '{}'::jsonb;
  v_business_config jsonb := '{}'::jsonb;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if not found then
    return jsonb_build_object('error', 'unauthorized');
  end if;
  select b.chain_id into v_chain
  from public.cs240_businesses b
  where b.id = v_session.business_id and b.active = true;
  if v_chain is null then
    return jsonb_build_object('error', 'chain_not_found');
  end if;
  select c.login_username into v_chain_username
  from public.cs240_chains c where c.id = v_chain and c.active = true;
  select coalesce(s.config, '{}'::jsonb) into v_chain_config
  from cs240_private.chain_settings s where s.chain_id = v_chain;
  select coalesce(s.config, '{}'::jsonb) into v_business_config
  from cs240_private.business_settings s where s.business_id = v_session.business_id;
  return jsonb_build_object(
    'chain_id', v_chain,
    'business_id', v_session.business_id,
    'chain_config', coalesce(v_chain_config, '{}'::jsonb),
    'business_config', coalesce(v_business_config, '{}'::jsonb),
    'can_manage_business', v_session.role in ('owner', 'admin'),
    'can_manage_chain', v_session.role in ('owner', 'admin')
      and lower(coalesce(v_session.username, '')) = lower(coalesce(v_chain_username, ''))
  );
end;
$function$;

create or replace function public.cs240_save_business_settings(p_config jsonb)
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if not found then return jsonb_build_object('error', 'unauthorized'); end if;
  if v_session.role not in ('owner', 'admin') then
    return jsonb_build_object('error', 'forbidden');
  end if;
  if p_config is null or jsonb_typeof(p_config) <> 'object'
     or octet_length(p_config::text) > 32768 then
    return jsonb_build_object('error', 'invalid_config');
  end if;
  insert into cs240_private.business_settings(business_id, config, updated_by, updated_at)
  values (v_session.business_id, p_config, v_session.user_id, now())
  on conflict (business_id) do update
    set config = excluded.config, updated_by = excluded.updated_by, updated_at = now();
  return jsonb_build_object('success', true, 'business_id', v_session.business_id);
end;
$function$;

create or replace function public.cs240_save_chain_settings(p_config jsonb)
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain uuid;
  v_chain_username text;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session
  from cs240_private.app_sessions
  where token_hash = encode(extensions.digest(coalesce(v_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if not found then return jsonb_build_object('error', 'unauthorized'); end if;
  select b.chain_id into v_chain
  from public.cs240_businesses b
  where b.id = v_session.business_id and b.active = true;
  if v_chain is null then return jsonb_build_object('error', 'chain_not_found'); end if;
  select c.login_username into v_chain_username
  from public.cs240_chains c where c.id = v_chain and c.active = true;
  if v_session.role not in ('owner', 'admin')
     or lower(coalesce(v_session.username, '')) <> lower(coalesce(v_chain_username, '')) then
    return jsonb_build_object('error', 'forbidden');
  end if;
  if p_config is null or jsonb_typeof(p_config) <> 'object'
     or octet_length(p_config::text) > 32768 then
    return jsonb_build_object('error', 'invalid_config');
  end if;
  insert into cs240_private.chain_settings(chain_id, config, updated_by, updated_at)
  values (v_chain, p_config, v_session.user_id, now())
  on conflict (chain_id) do update
    set config = excluded.config, updated_by = excluded.updated_by, updated_at = now();
  return jsonb_build_object('success', true, 'chain_id', v_chain);
end;
$function$;

revoke all on function public.cs240_get_context_settings() from public;
revoke all on function public.cs240_save_business_settings(jsonb) from public;
revoke all on function public.cs240_save_chain_settings(jsonb) from public;
grant execute on function public.cs240_get_context_settings() to anon, authenticated;
grant execute on function public.cs240_save_business_settings(jsonb) to anon, authenticated;
grant execute on function public.cs240_save_chain_settings(jsonb) to anon, authenticated;

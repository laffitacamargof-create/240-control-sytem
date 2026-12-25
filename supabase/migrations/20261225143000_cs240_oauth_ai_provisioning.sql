-- OAuth 2.0 authorization-code + PKCE provisioning for read-only AI access.
-- The access token created here is the existing permanent ai_access_tokens row:
-- expires_at is null, scopes are read-only, and Ajustes revocation still applies.

create table if not exists cs240_private.oauth_clients (
  client_id text primary key,
  client_name text not null default 'Cliente IA',
  redirect_uris text[] not null,
  scopes text[] not null default '{}'::text[],
  created_at timestamptz not null default now()
);

create table if not exists cs240_private.oauth_pending_authorizations (
  id uuid primary key default gen_random_uuid(),
  session_token_hash text not null,
  client_id text not null references cs240_private.oauth_clients(client_id) on delete cascade,
  redirect_uri text not null,
  state text,
  code_challenge text not null,
  resource text,
  scopes text[] not null,
  expires_at timestamptz not null default (now() + interval '10 minutes'),
  created_at timestamptz not null default now()
);

create table if not exists cs240_private.oauth_authorization_codes (
  code_hash text primary key,
  client_id text not null references cs240_private.oauth_clients(client_id) on delete cascade,
  business_id uuid not null,
  issued_by text not null,
  redirect_uri text not null,
  code_challenge text not null,
  resource text,
  scopes text[] not null,
  expires_at timestamptz not null default (now() + interval '10 minutes'),
  used_at timestamptz,
  created_at timestamptz not null default now()
);

alter table cs240_private.oauth_clients enable row level security;
alter table cs240_private.oauth_pending_authorizations enable row level security;
alter table cs240_private.oauth_authorization_codes enable row level security;
revoke all on cs240_private.oauth_clients from public, anon, authenticated;
revoke all on cs240_private.oauth_pending_authorizations from public, anon, authenticated;
revoke all on cs240_private.oauth_authorization_codes from public, anon, authenticated;

create or replace function public.cs240_oauth_register_client(
  p_client_id text, p_client_name text, p_redirect_uris text[], p_scopes text[]
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare
  v_allowed text[] := array['read:dashboard','read:catalog','read:inventory','read:sales','read:purchases','read:finance','read:operations'];
begin
  if p_client_id !~ '^cs240_[a-f0-9]{48}$'
     or coalesce(cardinality(p_redirect_uris),0) not between 1 and 5
     or exists(select 1 from unnest(p_redirect_uris) u where length(u)>2048 or u !~ '^https://[^[:space:]]+$' and u !~ '^http://(localhost|127\.0\.0\.1)(:[0-9]+)?/[^[:space:]]*$')
     or exists(select 1 from unnest(coalesce(p_scopes,'{}'::text[])) s where not (s=any(v_allowed))) then
    return jsonb_build_object('error','invalid_client_metadata');
  end if;
  insert into cs240_private.oauth_clients(client_id,client_name,redirect_uris,scopes)
  values(p_client_id,left(coalesce(nullif(trim(p_client_name),''),'Cliente IA'),120),p_redirect_uris,coalesce(p_scopes,'{}'::text[]));
  return jsonb_build_object('success',true,'client_id',p_client_id);
exception when unique_violation then
  return jsonb_build_object('error','client_exists');
end;
$function$;

create or replace function public.cs240_oauth_get_client(p_client_id text)
returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_client cs240_private.oauth_clients%rowtype;
begin
  select * into v_client from cs240_private.oauth_clients where client_id=p_client_id;
  if not found then return jsonb_build_object('error','invalid_client'); end if;
  return jsonb_build_object('success',true,'client_id',v_client.client_id,'client_name',v_client.client_name,
    'redirect_uris',v_client.redirect_uris,'scopes',v_client.scopes);
end;
$function$;

create or replace function public.cs240_oauth_begin(
  p_session_token text, p_client_id text, p_redirect_uri text, p_state text,
  p_code_challenge text, p_resource text, p_scopes text[]
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare
  v_session cs240_private.app_sessions%rowtype;
  v_client cs240_private.oauth_clients%rowtype;
  v_pending uuid;
  v_chain uuid;
  v_chain_login text;
  v_businesses jsonb;
  v_allowed text[] := array['read:dashboard','read:catalog','read:inventory','read:sales','read:purchases','read:finance','read:operations'];
begin
  select * into v_session from cs240_private.app_sessions
  where token_hash=encode(extensions.digest(coalesce(p_session_token,''),'sha256'),'hex') and expires_at>now();
  if not found or v_session.role not in ('owner','admin') then
    return jsonb_build_object('error','admin_required');
  end if;
  select * into v_client from cs240_private.oauth_clients where client_id=p_client_id;
  if not found or not (p_redirect_uri=any(v_client.redirect_uris))
     or p_code_challenge !~ '^[A-Za-z0-9_-]{43,128}$'
     or coalesce(cardinality(p_scopes),0)=0
     or exists(select 1 from unnest(p_scopes) s where not (s=any(v_allowed))) then
    return jsonb_build_object('error','invalid_authorization_request');
  end if;
  delete from cs240_private.oauth_pending_authorizations where expires_at<=now();
  insert into cs240_private.oauth_pending_authorizations(
    session_token_hash,client_id,redirect_uri,state,code_challenge,resource,scopes)
  values(v_session.token_hash,p_client_id,p_redirect_uri,nullif(p_state,''),p_code_challenge,nullif(p_resource,''),p_scopes)
  returning id into v_pending;
  select chain_id into v_chain from public.cs240_businesses where id=v_session.business_id and active=true;
  select login_username into v_chain_login from public.cs240_chains where id=v_chain and active=true;
  if lower(v_session.username)=lower(coalesce(v_chain_login,'')) then
    select coalesce(jsonb_agg(jsonb_build_object('id',b.id,'name',b.name,'code',b.code) order by b.name),'[]'::jsonb)
    into v_businesses from public.cs240_businesses b where b.chain_id=v_chain and b.active=true;
  else
    select coalesce(jsonb_agg(jsonb_build_object('id',b.id,'name',b.name,'code',b.code) order by b.name),'[]'::jsonb)
    into v_businesses from public.cs240_businesses b where b.id=v_session.business_id and b.active=true;
  end if;
  return jsonb_build_object('success',true,'pending_id',v_pending,'businesses',v_businesses,'client_name',v_client.client_name);
end;
$function$;

create or replace function public.cs240_oauth_consent(
  p_pending_id uuid, p_business_id uuid, p_code_hash text
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare
  v_pending cs240_private.oauth_pending_authorizations%rowtype;
  v_session cs240_private.app_sessions%rowtype;
  v_chain uuid;
  v_chain_login text;
  v_target public.cs240_businesses%rowtype;
begin
  select * into v_pending from cs240_private.oauth_pending_authorizations
  where id=p_pending_id and expires_at>now() for update;
  if not found or p_code_hash !~ '^[a-f0-9]{64}$' then
    return jsonb_build_object('error','invalid_pending_authorization');
  end if;
  select * into v_session from cs240_private.app_sessions
  where token_hash=v_pending.session_token_hash and expires_at>now();
  if not found or v_session.role not in ('owner','admin') then
    return jsonb_build_object('error','admin_required');
  end if;
  select chain_id into v_chain from public.cs240_businesses where id=v_session.business_id and active=true;
  select login_username into v_chain_login from public.cs240_chains where id=v_chain and active=true;
  select * into v_target from public.cs240_businesses where id=p_business_id and active=true;
  if not found or v_chain is null or v_target.chain_id is distinct from v_chain
     or (lower(v_session.username)<>lower(coalesce(v_chain_login,'')) and v_target.id<>v_session.business_id) then
    return jsonb_build_object('error','business_forbidden');
  end if;
  insert into cs240_private.oauth_authorization_codes(
    code_hash,client_id,business_id,issued_by,redirect_uri,code_challenge,resource,scopes)
  values(p_code_hash,v_pending.client_id,v_target.id,v_session.user_id,v_pending.redirect_uri,
    v_pending.code_challenge,v_pending.resource,v_pending.scopes);
  delete from cs240_private.oauth_pending_authorizations where id=v_pending.id;
  return jsonb_build_object('success',true,'redirect_uri',v_pending.redirect_uri,'state',v_pending.state,
    'business',jsonb_build_object('id',v_target.id,'name',v_target.name,'code',v_target.code));
end;
$function$;

create or replace function public.cs240_oauth_exchange(
  p_code_hash text, p_client_id text, p_redirect_uri text, p_code_challenge text,
  p_resource text, p_access_token_hash text
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare
  v_code cs240_private.oauth_authorization_codes%rowtype;
  v_token cs240_private.ai_access_tokens%rowtype;
begin
  select * into v_code from cs240_private.oauth_authorization_codes
  where code_hash=p_code_hash for update;
  if not found or v_code.used_at is not null or v_code.expires_at<=now()
     or v_code.client_id<>p_client_id or v_code.redirect_uri<>p_redirect_uri
     or v_code.code_challenge<>p_code_challenge
     or coalesce(v_code.resource,'')<>coalesce(nullif(p_resource,''),'')
     or p_access_token_hash !~ '^[a-f0-9]{64}$' then
    return jsonb_build_object('error','invalid_grant');
  end if;
  insert into cs240_private.ai_access_tokens(token_hash,business_id,issued_by,label,scopes,expires_at)
  values(p_access_token_hash,v_code.business_id,v_code.issued_by,'Muse OAuth permanente',v_code.scopes,null)
  returning * into v_token;
  update cs240_private.oauth_authorization_codes set used_at=now() where code_hash=v_code.code_hash;
  return jsonb_build_object('success',true,'id',v_token.id,'business_id',v_token.business_id,
    'scopes',v_token.scopes,'permanent',true);
end;
$function$;

create or replace function public.cs240_oauth_revoke(p_access_token_hash text)
returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
begin
  update cs240_private.ai_access_tokens set revoked_at=now()
  where token_hash=p_access_token_hash and revoked_at is null;
  return jsonb_build_object('success',true);
end;
$function$;

revoke all on function public.cs240_oauth_register_client(text,text,text[],text[]) from public, anon, authenticated;
revoke all on function public.cs240_oauth_get_client(text) from public, anon, authenticated;
revoke all on function public.cs240_oauth_begin(text,text,text,text,text,text,text[]) from public, anon, authenticated;
revoke all on function public.cs240_oauth_consent(uuid,uuid,text) from public, anon, authenticated;
revoke all on function public.cs240_oauth_exchange(text,text,text,text,text,text) from public, anon, authenticated;
revoke all on function public.cs240_oauth_revoke(text) from public, anon, authenticated;
grant execute on function public.cs240_oauth_register_client(text,text,text[],text[]) to service_role;
grant execute on function public.cs240_oauth_get_client(text) to service_role;
grant execute on function public.cs240_oauth_begin(text,text,text,text,text,text,text[]) to service_role;
grant execute on function public.cs240_oauth_consent(uuid,uuid,text) to service_role;
grant execute on function public.cs240_oauth_exchange(text,text,text,text,text,text) to service_role;
grant execute on function public.cs240_oauth_revoke(text) to service_role;

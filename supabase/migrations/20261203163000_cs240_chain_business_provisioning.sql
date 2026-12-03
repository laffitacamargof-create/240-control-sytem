-- Control System 240: authenticated chain/business provisioning RPCs.
-- These functions are called by the private backend with the per-session x-cs240-session header.
create or replace function public.cs240_create_business(p_name text, p_code text)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain uuid;
  v_business public.cs240_businesses%rowtype;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session from cs240_private.app_sessions
   where token_hash=encode(extensions.digest(coalesce(v_token,''),'sha256'),'hex')
     and expires_at>now() for update;
  if not found or v_session.role <> 'owner' then
    return jsonb_build_object('error','admin_required');
  end if;
  select chain_id into v_chain from public.cs240_businesses
   where id=v_session.business_id and active=true;
  if v_chain is null then return jsonb_build_object('error','chain_not_found'); end if;
  if length(trim(coalesce(p_name,''))) < 2 or length(trim(coalesce(p_code,''))) < 3 then
    return jsonb_build_object('error','invalid_business');
  end if;
  insert into public.cs240_businesses(code,name,active,chain_id)
  values (upper(trim(p_code)),trim(p_name),true,v_chain)
  returning * into v_business;
  insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
  values (v_business.id,'controlsystem240.sqlite3','supabase_rpc','cs240_db_save',
          'businesses/'||v_business.id||'/controlsystem240.sqlite3','sqlite_snapshot',true)
  on conflict (business_id,database_name) do nothing;
  return jsonb_build_object('success',true,'business_id',v_business.id,'code',v_business.code,'name',v_business.name);
exception when unique_violation then
  return jsonb_build_object('error','duplicate_code');
end;
$$;

create or replace function public.cs240_create_chain(
  p_name text, p_login_username text, p_password_hash text,
  p_business_name text, p_business_code text
)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_token text;
  v_session cs240_private.app_sessions%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_user_id text;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select * into v_session from cs240_private.app_sessions
   where token_hash=encode(extensions.digest(coalesce(v_token,''),'sha256'),'hex')
     and expires_at>now() for update;
  if not found or v_session.role <> 'owner' then
    return jsonb_build_object('error','admin_required');
  end if;
  if length(trim(coalesce(p_name,''))) < 2
     or length(trim(coalesce(p_login_username,''))) < 3
     or length(coalesce(p_password_hash,'')) < 40
     or length(trim(coalesce(p_business_name,''))) < 2
     or length(trim(coalesce(p_business_code,''))) < 3 then
    return jsonb_build_object('error','invalid_chain');
  end if;
  v_user_id := gen_random_uuid()::text;
  insert into public.cs240_chains(code,name,login_username,active)
  values ('CH-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,10)),
          trim(p_name),lower(trim(p_login_username)),true)
  returning * into v_chain;
  insert into public.cs240_businesses(code,name,active,chain_id)
  values (upper(trim(p_business_code)),trim(p_business_name),true,v_chain.id)
  returning * into v_business;
  insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
  values (v_business.id,v_user_id,lower(trim(p_login_username)),p_password_hash,true,'owner',true);
  insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
  values (v_business.id,'controlsystem240.sqlite3','supabase_rpc','cs240_db_save',
          'businesses/'||v_business.id||'/controlsystem240.sqlite3','sqlite_snapshot',true);
  return jsonb_build_object('success',true,'chain_id',v_chain.id,'chain_code',v_chain.code,
                            'business_id',v_business.id,'business_code',v_business.code);
exception when unique_violation then
  return jsonb_build_object('error','duplicate_chain_or_business_identifier');
end;
$$;

revoke all on function public.cs240_create_business(text,text) from public;
revoke all on function public.cs240_create_chain(text,text,text,text,text) from public;
grant execute on function public.cs240_create_business(text,text) to anon, authenticated;
grant execute on function public.cs240_create_chain(text,text,text,text,text) to anon, authenticated;

-- 240 Control System platform-admin tenant provisioning.
-- Run through Supabase migrations; all privileged operations require a live platform-admin token.

create or replace function public.cs240_platform_create_chain(
  p_token text, p_name text, p_login_username text, p_password text,
  p_business_name text, p_business_code text
) returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_admin uuid;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_username text := lower(trim(coalesce(p_login_username,'')));
  v_repo text := 'francilaffita1027/240-control-system-data';
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if length(trim(coalesce(p_name,''))) < 2
     or length(v_username) < 3 or length(v_username) > 80
     or p_password is null or length(p_password) < 12 or length(p_password) > 1024
     or length(trim(coalesce(p_business_name,''))) < 2
     or length(trim(coalesce(p_business_code,''))) < 3
     or length(trim(p_business_code)) > 40 then
    return jsonb_build_object('error','invalid_chain_fields');
  end if;
  if exists(select 1 from cs240_private.user_credentials where lower(username)=v_username) then
    return jsonb_build_object('error','username_already_exists');
  end if;
  insert into public.cs240_chains(code,name,login_username,active)
  values('CH-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,10)),trim(p_name),v_username,true)
  returning * into v_chain;
  insert into public.cs240_businesses(code,name,active,chain_id)
  values(upper(trim(p_business_code)),trim(p_business_name),true,v_chain.id)
  returning * into v_business;
  insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
  values(v_business.id,gen_random_uuid()::text,v_username,extensions.crypt(p_password,extensions.gen_salt('bf',12)),true,'owner',true);
  insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
  values(v_business.id,'data.CAB','huggingface_dataset',v_repo,'businesses/'||v_business.id::text||'/data.CAB','access_jet',true);
  insert into public.cs240_business_ui(business_id,ui_mode,config)
  values(v_business.id,'default','{}'::jsonb)
  on conflict (business_id) do nothing;
  return jsonb_build_object('success',true,'chain_id',v_chain.id,'chain_code',v_chain.code,
    'business_id',v_business.id,'business_code',v_business.code,'login_username',v_username);
exception when unique_violation then
  return jsonb_build_object('error','duplicate_chain_or_business_identifier');
end;
$$;

create or replace function public.cs240_platform_create_business(
  p_token text, p_chain_id uuid, p_name text, p_code text,
  p_owner_username text, p_owner_password text
) returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_admin uuid;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_username text := lower(trim(coalesce(p_owner_username,'')));
  v_repo text := 'francilaffita1027/240-control-system-data';
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  select * into v_chain from public.cs240_chains where id=p_chain_id and active=true;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  if length(trim(coalesce(p_name,''))) < 2
     or length(trim(coalesce(p_code,''))) < 3 or length(trim(p_code)) > 40
     or length(v_username) < 3 or length(v_username) > 80
     or p_owner_password is null or length(p_owner_password) < 12 or length(p_owner_password) > 1024 then
    return jsonb_build_object('error','invalid_business_fields');
  end if;
  if exists(select 1 from cs240_private.user_credentials where lower(username)=v_username) then
    return jsonb_build_object('error','username_already_exists');
  end if;
  insert into public.cs240_businesses(code,name,active,chain_id)
  values(upper(trim(p_code)),trim(p_name),true,v_chain.id)
  returning * into v_business;
  insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
  values(v_business.id,gen_random_uuid()::text,v_username,extensions.crypt(p_owner_password,extensions.gen_salt('bf',12)),true,'owner',true);
  insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
  values(v_business.id,'data.CAB','huggingface_dataset',v_repo,'businesses/'||v_business.id::text||'/data.CAB','access_jet',true);
  insert into public.cs240_business_ui(business_id,ui_mode,config)
  values(v_business.id,'default','{}'::jsonb)
  on conflict (business_id) do nothing;
  return jsonb_build_object('success',true,'chain_id',v_chain.id,'business_id',v_business.id,
    'business_code',v_business.code,'login_username',v_username);
exception when unique_violation then
  return jsonb_build_object('error','duplicate_business_or_username');
end;
$$;

create or replace function public.cs240_platform_overview(p_token text)
returns jsonb
language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare v_admin_id uuid;
begin
  v_admin_id := cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then return jsonb_build_object('error','platform_admin_required'); end if;
  return jsonb_build_object(
    'success',true,
    'chains',coalesce((
      select jsonb_agg(jsonb_build_object(
        'id',ch.id,'code',ch.code,'name',ch.name,'login_username',ch.login_username,
        'active',ch.active,'created_at',ch.created_at,
        'business_count',(select count(*) from public.cs240_businesses b where b.chain_id=ch.id and b.active=true)
      ) order by ch.created_at) from public.cs240_chains ch
    ),'[]'::jsonb),
    'businesses',coalesce((
      select jsonb_agg(jsonb_build_object(
        'id',b.id,'code',b.code,'name',b.name,'chain_id',b.chain_id,
        'chain_name',ch.name,'active',b.active,'created_at',b.created_at,
        'database_provider',d.provider,'data_repository',d.repository,'data_path',d.file_path,
        'sha256',d.sha256,'size_bytes',d.size_bytes,'last_synced_at',d.last_synced_at,
        'sync_version',d.sync_version,
        'ui_mode',coalesce(u.ui_mode,'default'),'ui_version',u.interface_version
      ) order by b.created_at)
      from public.cs240_businesses b
      left join public.cs240_chains ch on ch.id=b.chain_id
      left join lateral (
        select bd.* from public.cs240_business_databases bd
        where bd.business_id=b.id and bd.database_name='data.CAB' and bd.active=true
        order by bd.last_synced_at desc nulls last, bd.created_at desc
        limit 1
      ) d on true
      left join public.cs240_business_ui u on u.business_id=b.id
    ),'[]'::jsonb)
  );
end;
$$;

revoke all on function public.cs240_platform_create_chain(text,text,text,text,text,text) from public, anon, authenticated;
revoke all on function public.cs240_platform_create_business(text,uuid,text,text,text,text) from public, anon, authenticated;
revoke all on function public.cs240_platform_overview(text) from public, anon, authenticated;
grant execute on function public.cs240_platform_create_chain(text,text,text,text,text,text) to anon, authenticated;
grant execute on function public.cs240_platform_create_business(text,uuid,text,text,text,text) to anon, authenticated;
grant execute on function public.cs240_platform_overview(text) to anon, authenticated;

-- Panel: crear negocio/establecimiento no debe duplicar data.CAB creado por trigger.
-- Nombre del negocio = usuario de acceso.
create or replace function public.cs240_platform_create_chain(p_token text,p_name text,p_login_username text,p_password text,p_business_name text,p_business_code text)
returns jsonb language plpgsql security definer set search_path=public,cs240_private,extensions as $$
declare v_admin uuid; v_chain public.cs240_chains%rowtype; v_business public.cs240_businesses%rowtype;
 v_username text:=lower(trim(coalesce(p_name,''))); v_hash text;
begin
 v_admin:=cs240_private.platform_admin_id(p_token);
 if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
 if length(v_username)<3 or length(v_username)>80 or p_password is null or length(p_password)<12 or length(p_password)>1024
  or length(trim(coalesce(p_business_name,'')))<2 or length(trim(coalesce(p_business_code,'')))<3 or length(trim(p_business_code))>40
 then return jsonb_build_object('error','invalid_chain_fields'); end if;
 if exists(select 1 from cs240_private.user_credentials where lower(username)=v_username)
  or exists(select 1 from public.cs240_chains where lower(login_username)=v_username)
 then return jsonb_build_object('error','username_already_exists'); end if;
 v_hash:=extensions.crypt(p_password,extensions.gen_salt('bf',12));
 insert into public.cs240_chains(code,name,login_username,password_hash,active)
 values('CH-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,10)),trim(p_name),v_username,v_hash,true) returning * into v_chain;
 insert into public.cs240_businesses(code,name,active,chain_id)
 values(upper(trim(p_business_code)),trim(p_business_name),true,v_chain.id) returning * into v_business;
 insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
 values(v_business.id,gen_random_uuid()::text,v_username,v_hash,true,'owner',true);
 insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
 values(v_business.id,'data.CAB','huggingface_dataset','francilaffita1027/240-control-system-data','businesses/'||v_business.id::text||'/data.CAB','access_jet',true)
 on conflict(business_id,database_name) do update set provider=excluded.provider,repository=excluded.repository,file_path=excluded.file_path,format=excluded.format,active=true;
 insert into public.cs240_business_ui(business_id,ui_mode,config) values(v_business.id,'default','{}'::jsonb) on conflict(business_id) do nothing;
 return jsonb_build_object('success',true,'chain_id',v_chain.id,'chain_code',v_chain.code,'business_id',v_business.id,'business_code',v_business.code,'login_username',v_username);
exception when unique_violation then return jsonb_build_object('error','duplicate_chain_or_business_identifier'); end $$;

create or replace function public.cs240_platform_create_business(p_token text,p_chain_id uuid,p_name text,p_code text,p_owner_username text,p_owner_password text)
returns jsonb language plpgsql security definer set search_path=public,cs240_private,extensions as $$
declare v_admin uuid; v_chain public.cs240_chains%rowtype; v_business public.cs240_businesses%rowtype; v_hash text;
begin
 v_admin:=cs240_private.platform_admin_id(p_token);
 if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
 select * into v_chain from public.cs240_chains where id=p_chain_id and active=true;
 if not found or v_chain.login_username is null then return jsonb_build_object('error','chain_not_found'); end if;
 if length(trim(coalesce(p_name,'')))<2 or length(trim(coalesce(p_code,'')))<3 or length(trim(p_code))>40
  or (v_chain.password_hash is null and (p_owner_password is null or length(p_owner_password)<12))
 then return jsonb_build_object('error','invalid_business_fields'); end if;
 v_hash:=coalesce(v_chain.password_hash,extensions.crypt(p_owner_password,extensions.gen_salt('bf',12)));
 insert into public.cs240_businesses(code,name,active,chain_id)
 values(upper(trim(p_code)),trim(p_name),true,v_chain.id) returning * into v_business;
 insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
 values(v_business.id,'data.CAB','huggingface_dataset','francilaffita1027/240-control-system-data','businesses/'||v_business.id::text||'/data.CAB','access_jet',true)
 on conflict(business_id,database_name) do update set provider=excluded.provider,repository=excluded.repository,file_path=excluded.file_path,format=excluded.format,active=true;
 insert into public.cs240_business_ui(business_id,ui_mode,config) values(v_business.id,'default','{}'::jsonb) on conflict(business_id) do nothing;
 return jsonb_build_object('success',true,'chain_id',v_chain.id,'business_id',v_business.id,'business_code',v_business.code,'login_username',lower(v_chain.login_username));
exception when unique_violation then return jsonb_build_object('error','duplicate_business_or_username'); end $$;

-- Contraseña admin: frontend anuncia mínimo 10.
create or replace function public.cs240_platform_change_password(p_token text,p_new_password text)
returns jsonb language plpgsql security definer set search_path=public,cs240_private,extensions as $$
declare v_admin_id uuid;
begin
 v_admin_id:=cs240_private.platform_admin_id(p_token);
 if v_admin_id is null then return jsonb_build_object('error','platform_admin_required'); end if;
 if p_new_password is null or length(p_new_password)<10 or length(p_new_password)>128 then return jsonb_build_object('error','password_policy'); end if;
 update cs240_private.platform_admins set password_hash=extensions.crypt(p_new_password,extensions.gen_salt('bf',12)) where id=v_admin_id and active=true;
 if not found then return jsonb_build_object('error','platform_admin_required'); end if;
 update cs240_private.platform_sessions set expires_at=now() where admin_id=v_admin_id;
 return jsonb_build_object('success',true,'reauthentication_required',true);
end $$;

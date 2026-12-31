-- Panel: restablecer contraseña debe funcionar aunque falte la credencial.
-- Causa (2026-12-31, Restaurante venamy): el negocio conservaba
-- login_username y password_hash, pero no quedaba ninguna fila en
-- cs240_private.user_credentials (la credencial vivía en un establecimiento
-- borrado). El login solo mira user_credentials, así que ningún acceso
-- entraba, y «Restablecer contraseña de negocio» devolvía
-- credentials_not_found sin crearla: el botón no podía arreglarlo.
-- Arreglo: reset/rename/create_business recrean la credencial owner del
-- negocio sobre su primer establecimiento activo si falta.

create or replace function public.cs240_platform_reset_chain_password(p_token text, p_chain_id uuid, p_new_password text)
 returns jsonb language plpgsql security definer
 set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_login text; v_count integer; v_hash text; v_business uuid;
begin
  if cs240_private.platform_admin_id(p_token) is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if p_new_password is null or length(p_new_password)<3 or length(p_new_password)>128 then return jsonb_build_object('error','password_policy'); end if;
  select login_username into v_login from public.cs240_chains where id=p_chain_id for update;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  if v_login is null or length(trim(v_login))=0 then return jsonb_build_object('error','login_username_missing'); end if;
  v_hash:=extensions.crypt(p_new_password,extensions.gen_salt('bf',12));
  update cs240_private.user_credentials set password_hash=v_hash,active=true
   where lower(username)=lower(v_login)
     and business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  get diagnostics v_count=row_count;
  if v_count=0 then
    select id into v_business from public.cs240_businesses
     where chain_id=p_chain_id and active=true order by created_at limit 1;
    if v_business is null then return jsonb_build_object('error','business_not_found','updated_credentials',0); end if;
    insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
    values(v_business,gen_random_uuid()::text,lower(trim(v_login)),v_hash,true,'owner',true);
    v_count:=1;
  end if;
  update public.cs240_chains set password_hash=v_hash where id=p_chain_id;
  delete from cs240_private.app_sessions
   where business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  delete from cs240_private.login_throttle where username_key=lower(trim(v_login));
  return jsonb_build_object('success',true,'updated_credentials',v_count);
end $function$;

create or replace function public.cs240_platform_rename_chain(p_token text, p_chain_id uuid, p_name text)
 returns jsonb language plpgsql security definer
 set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_name text; v_login text; v_old text; v_count integer; v_hash text; v_business uuid;
begin
  if cs240_private.platform_admin_id(p_token) is null then return jsonb_build_object('error','platform_admin_required'); end if;
  v_name:=trim(coalesce(p_name,'')); v_login:=lower(v_name);
  if length(v_name)<2 or length(v_name)>80 then return jsonb_build_object('error','invalid_name'); end if;
  select login_username,password_hash into v_old,v_hash from public.cs240_chains where id=p_chain_id for update;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  if exists(select 1 from cs240_private.user_credentials where lower(username)=v_login
      and business_id not in (select id from public.cs240_businesses where chain_id=p_chain_id))
     or exists(select 1 from public.cs240_chains where lower(login_username)=v_login and id<>p_chain_id) then
    return jsonb_build_object('error','username_already_exists');
  end if;
  update cs240_private.user_credentials set username=v_login
   where lower(username)=lower(coalesce(v_old,''))
     and business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  get diagnostics v_count=row_count;
  if v_count=0 and v_hash is not null then
    select id into v_business from public.cs240_businesses
     where chain_id=p_chain_id and active=true order by created_at limit 1;
    if v_business is not null then
      insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
      values(v_business,gen_random_uuid()::text,v_login,v_hash,true,'owner',true);
      v_count:=1;
    end if;
  end if;
  update public.cs240_chains set name=v_name, login_username=v_login where id=p_chain_id;
  delete from cs240_private.app_sessions
   where business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  return jsonb_build_object('success',true,'chain_id',p_chain_id,'name',v_name,'login_username',v_login,'updated_credentials',v_count);
exception when unique_violation then return jsonb_build_object('error','username_already_exists');
end $function$;

-- Reparación de datos: todo negocio activo con login y hash pero sin
-- credencial recupera su credencial owner en su primer establecimiento.
insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
select b.id, gen_random_uuid()::text, lower(trim(c.login_username)), c.password_hash, true, 'owner', true
from public.cs240_chains c
join lateral (
  select id from public.cs240_businesses
  where chain_id=c.id and active=true order by created_at limit 1
) b on true
where c.active=true and c.login_username is not null and c.password_hash is not null
  and not exists (
    select 1 from cs240_private.user_credentials uc
    where lower(uc.username)=lower(trim(c.login_username))
      and uc.business_id in (select id from public.cs240_businesses where chain_id=c.id)
  );

-- Panel: nombre del negocio = usuario de acceso.
create or replace function public.cs240_platform_rename_chain(p_token text, p_chain_id uuid, p_name text)
 returns jsonb language plpgsql security definer
 set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_name text; v_login text; v_old text; v_count integer;
begin
  if cs240_private.platform_admin_id(p_token) is null then return jsonb_build_object('error','platform_admin_required'); end if;
  v_name:=trim(coalesce(p_name,'')); v_login:=lower(v_name);
  if length(v_name)<2 or length(v_name)>80 then return jsonb_build_object('error','invalid_name'); end if;
  select login_username into v_old from public.cs240_chains where id=p_chain_id for update;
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
  update public.cs240_chains set name=v_name, login_username=v_login where id=p_chain_id;
  delete from cs240_private.app_sessions
   where business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  return jsonb_build_object('success',true,'chain_id',p_chain_id,'name',v_name,'login_username',v_login,'updated_credentials',v_count);
exception when unique_violation then return jsonb_build_object('error','username_already_exists');
end $function$;

create or replace function public.cs240_platform_reset_chain_password(p_token text, p_chain_id uuid, p_new_password text)
 returns jsonb language plpgsql security definer
 set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_login text; v_count integer; v_hash text;
begin
  if cs240_private.platform_admin_id(p_token) is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if p_new_password is null or length(p_new_password)<3 or length(p_new_password)>128 then return jsonb_build_object('error','password_policy'); end if;
  select login_username into v_login from public.cs240_chains where id=p_chain_id for update;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  select count(*) into v_count from cs240_private.user_credentials
   where lower(username)=lower(coalesce(v_login,''))
     and business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  if v_count=0 then return jsonb_build_object('error','credentials_not_found','updated_credentials',0); end if;
  v_hash:=extensions.crypt(p_new_password,extensions.gen_salt('bf',12));
  update cs240_private.user_credentials set password_hash=v_hash,active=true
   where lower(username)=lower(v_login)
     and business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  get diagnostics v_count=row_count;
  if v_count=0 then raise exception 'credentials_not_found'; end if;
  update public.cs240_chains set password_hash=v_hash where id=p_chain_id;
  delete from cs240_private.app_sessions
   where business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  return jsonb_build_object('success',true,'updated_credentials',v_count);
end $function$;

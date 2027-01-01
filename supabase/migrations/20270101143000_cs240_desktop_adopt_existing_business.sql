-- 2027-01-01: el sincronizador debe poder VINCULAR un establecimiento ya
-- existente en el negocio escogido (creado por panel/salva), no solo crear
-- uno nuevo. Sin esto, actualizar el data.CAB local de un establecimiento
-- existente nunca sube: el residente queda atado a otro/duplicado.
-- La licencia general verificada (activation) + negocio escogido autorizan;
-- el asistente verifica la contrasena del negocio antes de llamar.
create or replace function public.cs240_desktop_create_business(p_activation_token text, p_chain_id uuid, p_name text, p_local_password text)
 returns jsonb
 language plpgsql
 security definer
 set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_sync_token text;
  v_sync_token_id uuid;
  v_username text;
  v_code text;
  v_adopted boolean := false;
  v_repo text := 'francilaffita1027/240-control-system-data';
begin
  select * into v_activation
  from cs240_private.desktop_install_activations
  where token_hash=encode(extensions.digest(coalesce(p_activation_token,''),'sha256'),'hex')
    and revoked_at is null and expires_at>now()
  limit 1 for update;
  if not found or v_activation.business_id is not null then
    return jsonb_build_object('error','installer_license_invalid_or_already_used');
  end if;
  select * into v_chain from public.cs240_chains where id=p_chain_id and active=true;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  if length(trim(coalesce(p_name,'')))<2 or length(trim(coalesce(p_name,'')))>120
     or p_local_password is null or length(p_local_password)<8 or length(p_local_password)>1024 then
    return jsonb_build_object('error','invalid_business_fields');
  end if;
  v_username := lower(trim(p_name));
  if v_username = lower(v_chain.login_username) then
    return jsonb_build_object('error','business_name_conflicts_with_chain_login');
  end if;
  -- Adopcion: mismo nombre dentro del mismo negocio = mismo establecimiento.
  select * into v_business from public.cs240_businesses
  where chain_id=v_chain.id and active=true and lower(name)=v_username
  order by created_at limit 1;
  if found then
    v_adopted := true;
  else
    if exists(select 1 from cs240_private.user_credentials where lower(username)=v_username and active=true) then
      return jsonb_build_object('error','business_login_name_already_exists');
    end if;
    v_code := 'B-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,10));
    insert into public.cs240_businesses(code,name,active,chain_id)
    values(v_code,trim(p_name),true,v_chain.id) returning * into v_business;
    insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
    values(v_business.id,gen_random_uuid()::text,v_username,
           extensions.crypt(p_local_password,extensions.gen_salt('bf',12)),true,'owner',true);
  end if;
  if not exists(select 1 from cs240_private.user_credentials where lower(username)=lower(v_chain.login_username) and active=true) then
    insert into cs240_private.user_credentials(business_id,user_id,username,password_hash,admin,role,active)
    values(v_business.id,gen_random_uuid()::text,v_chain.login_username,v_chain.password_hash,true,'owner',true);
  end if;
  insert into public.cs240_business_databases(business_id,database_name,provider,repository,file_path,format,active)
  values(v_business.id,'data.CAB','huggingface_dataset',v_repo,
         'businesses/'||v_business.id::text||'/data.CAB','access_jet',true)
  on conflict (business_id,database_name) do nothing;
  insert into public.cs240_business_ui(business_id,ui_mode,config)
  values(v_business.id,'default','{}'::jsonb) on conflict (business_id) do nothing;

  v_sync_token := encode(extensions.gen_random_bytes(32),'hex');
  insert into cs240_private.desktop_sync_tokens(business_id,token_hash,label,expires_at)
  values(v_business.id,encode(extensions.digest(v_sync_token,'sha256'),'hex'),
         '240 Control System installer',now()+interval '365 days')
  returning id into v_sync_token_id;

  update cs240_private.desktop_install_activations
  set business_id=v_business.id,sync_token_id=v_sync_token_id,last_used_at=now()
  where id=v_activation.id;

  return jsonb_build_object('success',true,'adopted_existing',v_adopted,
    'chain_id',v_chain.id,'chain_name',v_chain.name,
    'business_id',v_business.id,'business_name',v_business.name,'business_code',v_business.code,
    'login_username',v_username,'sync_token',v_sync_token,'sync_token_id',v_sync_token_id,
    'repository',v_repo,'file_path','businesses/'||v_business.id::text||'/data.CAB');
exception when unique_violation then
  return jsonb_build_object('error','business_or_login_name_already_exists');
end;
$function$;

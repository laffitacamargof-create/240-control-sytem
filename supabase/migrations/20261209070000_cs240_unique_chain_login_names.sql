create or replace function public.cs240_desktop_create_chain(p_activation_token text,p_name text,p_password text)
returns jsonb language plpgsql security definer
set search_path=pg_catalog,public,cs240_private,extensions
as $$
declare v_activation cs240_private.desktop_install_activations%rowtype; v_chain public.cs240_chains%rowtype; v_code text;
begin
 select * into v_activation from cs240_private.desktop_install_activations
 where token_hash=encode(extensions.digest(coalesce(p_activation_token,''),'sha256'),'hex')
 and revoked_at is null and expires_at>now() limit 1 for update;
 if not found or v_activation.business_id is not null then return jsonb_build_object('error','installer_license_invalid_or_already_used'); end if;
 if length(trim(coalesce(p_name,'')))<2 or length(trim(coalesce(p_name,'')))>100 or p_password is null or length(p_password)<8 or length(p_password)>1024 then return jsonb_build_object('error','invalid_chain_fields'); end if;
 if exists(select 1 from public.cs240_chains where active=true and lower(name)=lower(trim(p_name))) then return jsonb_build_object('error','chain_name_already_exists'); end if;
 if exists(select 1 from cs240_private.user_credentials where active=true and lower(username)=lower(trim(p_name))) then return jsonb_build_object('error','chain_login_name_already_exists'); end if;
 v_code:='CH-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,10));
 insert into public.cs240_chains(code,name,login_username,password_hash,active)
 values(v_code,trim(p_name),lower(trim(p_name)),extensions.crypt(p_password,extensions.gen_salt('bf',12)),true)
 returning * into v_chain;
 return jsonb_build_object('success',true,'chain_id',v_chain.id,'chain_name',v_chain.name,'chain_code',v_chain.code);
exception when unique_violation then return jsonb_build_object('error','chain_name_already_exists'); end; $$;
revoke all on function public.cs240_desktop_create_chain(text,text,text) from public;
grant execute on function public.cs240_desktop_create_chain(text,text,text) to anon,authenticated;
create or replace function public.cs240_desktop_recover_business_password(
  p_activation_token text, p_business_name text, p_new_password text
) returns jsonb
language plpgsql security definer
set search_path=pg_catalog,public,cs240_private,extensions
as $$
declare
  v_activation cs240_private.desktop_install_activations%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_username text;
begin
  select * into v_activation from cs240_private.desktop_install_activations
  where token_hash=encode(extensions.digest(coalesce(p_activation_token,''),'sha256'),'hex')
    and revoked_at is null and expires_at>now()
  limit 1 for update;
  if not found then return jsonb_build_object('error','installer_license_invalid'); end if;
  select * into v_business from public.cs240_businesses
  where active=true and lower(name)=lower(trim(coalesce(p_business_name,'')))
  order by created_at desc limit 1;
  if not found then return jsonb_build_object('error','business_not_found'); end if;
  if v_activation.business_id is not null and v_activation.business_id<>v_business.id then
    return jsonb_build_object('error','installer_license_wrong_business');
  end if;
  if p_new_password is null or length(p_new_password)<8 or length(p_new_password)>1024 then
    return jsonb_build_object('error','invalid_local_password');
  end if;
  v_username:=lower(trim(v_business.name));
  update cs240_private.user_credentials
  set password_hash=extensions.crypt(p_new_password,extensions.gen_salt('bf',12))
  where business_id=v_business.id and lower(username)=v_username and role='owner' and active=true;
  if not found then return jsonb_build_object('error','business_local_account_not_found'); end if;
  update cs240_private.desktop_install_activations
  set business_id=v_business.id,last_used_at=now()
  where id=v_activation.id;
  return jsonb_build_object('success',true,'business_name',v_business.name);
end;
$$;
revoke all on function public.cs240_desktop_recover_business_password(text,text,text) from public;
grant execute on function public.cs240_desktop_recover_business_password(text,text,text) to anon,authenticated;
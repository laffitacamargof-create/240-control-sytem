-- Allow the platform administrator to choose an 11-character password.
-- Keep database-side validation aligned with PlatformPasswordIn.
CREATE OR REPLACE FUNCTION public.cs240_platform_change_password(p_token text, p_new_password text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'public', 'cs240_private', 'extensions'
AS $function$
declare v_admin_id uuid;
begin
  v_admin_id:=cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if p_new_password is null or length(p_new_password)<11 or length(p_new_password)>128 then
    return jsonb_build_object('error','password_policy');
  end if;
  update cs240_private.platform_admins
  set password_hash=extensions.crypt(p_new_password,extensions.gen_salt('bf',12))
  where id=v_admin_id and active=true;
  update cs240_private.platform_sessions set expires_at=now()
  where admin_id=v_admin_id;
  return jsonb_build_object('success',true,'reauthentication_required',true);
end;
$function$;

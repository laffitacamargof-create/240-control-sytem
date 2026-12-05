-- Fix bcrypt prefix normalization for Python-generated $2b$ and $2y$ hashes.
-- The previous regex escaped dollar signs twice, so the prefix was never rewritten.
CREATE OR REPLACE FUNCTION public.cs240_login_with_password(p_username text, p_password text)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog', 'public', 'cs240_private', 'extensions'
AS $function$
declare
  v_username text := lower(trim(coalesce(p_username,'')));
  v_exact_username text;
  v_password_hash text;
  v_salt text;
  v_locked_until timestamptz;
begin
  if length(v_username)=0 or length(v_username)>128
     or p_password is null or length(p_password)>1024 then
    return jsonb_build_object('error','invalid_credentials');
  end if;

  insert into cs240_private.login_throttle(username_key,failed_attempts,window_started_at)
  values(v_username,0,now()) on conflict (username_key) do nothing;

  select locked_until into v_locked_until
  from cs240_private.login_throttle where username_key=v_username;
  if v_locked_until is not null and v_locked_until > now() then
    return jsonb_build_object('error','invalid_credentials');
  end if;

  select username,password_hash into v_exact_username,v_password_hash
  from cs240_private.user_credentials
  where lower(username)=v_username and active=true
  limit 1;

  if v_password_hash is null then
    update cs240_private.login_throttle
    set failed_attempts=case when window_started_at < now()-interval '15 minutes' then 1 else failed_attempts+1 end,
        window_started_at=case when window_started_at < now()-interval '15 minutes' then now() else window_started_at end,
        locked_until=case when (case when window_started_at < now()-interval '15 minutes' then 1 else failed_attempts+1 end)>=5 then now()+interval '15 minutes' else locked_until end
    where username_key=v_username;
    return jsonb_build_object('error','invalid_credentials');
  end if;

  v_salt := regexp_replace(v_password_hash, '^[$]2[by][$]', '$2a$');
  if extensions.crypt(p_password,v_salt) is distinct from v_salt then
    update cs240_private.login_throttle
    set failed_attempts=case when window_started_at < now()-interval '15 minutes' then 1 else failed_attempts+1 end,
        window_started_at=case when window_started_at < now()-interval '15 minutes' then now() else window_started_at end,
        locked_until=case when (case when window_started_at < now()-interval '15 minutes' then 1 else failed_attempts+1 end)>=5 then now()+interval '15 minutes' else locked_until end
    where username_key=v_username;
    return jsonb_build_object('error','invalid_credentials');
  end if;

  delete from cs240_private.login_throttle where username_key=v_username;
  return public.cs240_login(v_exact_username,v_password_hash);
end;
$function$;

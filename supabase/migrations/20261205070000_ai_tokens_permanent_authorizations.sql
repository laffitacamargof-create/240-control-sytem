-- Allow owner/admin AI integrations to remain authorized until explicitly revoked.
alter table cs240_private.ai_access_tokens
  alter column expires_at drop not null;

create or replace function public.cs240_issue_ai_token(
  p_token_hash text, p_label text, p_scopes text[], p_expires_at timestamptz
) returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_session cs240_private.app_sessions%rowtype;
  v_token cs240_private.ai_access_tokens%rowtype;
  v_allowed text[] := array['read:dashboard','read:catalog','read:inventory','read:sales','read:purchases','read:finance','read:operations'];
begin
  select * into v_session from cs240_private.app_sessions
  where token_hash=encode(extensions.digest(coalesce((coalesce(current_setting('request.headers',true),'{}')::jsonb)->>'x-cs240-session',''),'sha256'),'hex')
    and expires_at>now();
  if not found or v_session.role not in ('owner','admin') then
    return jsonb_build_object('error','admin_required');
  end if;
  if p_token_hash !~ '^[a-f0-9]{64}$'
    or length(trim(coalesce(p_label,'')))<2
    or (p_expires_at is not null and (p_expires_at<=now() or p_expires_at>now()+interval '90 days'))
    or coalesce(cardinality(p_scopes),0)=0
    or exists(select 1 from unnest(p_scopes) s where not (s=any(v_allowed))) then
    return jsonb_build_object('error','invalid_token_configuration');
  end if;
  insert into cs240_private.ai_access_tokens(token_hash,business_id,issued_by,label,scopes,expires_at)
  values(p_token_hash,v_session.business_id,v_session.user_id,trim(p_label),p_scopes,p_expires_at)
  returning * into v_token;
  return jsonb_build_object('success',true,'id',v_token.id,'business_id',v_token.business_id,
    'label',v_token.label,'scopes',v_token.scopes,'created_at',v_token.created_at,'expires_at',v_token.expires_at);
end;
$function$;

create or replace function public.cs240_list_ai_tokens()
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private', 'extensions'
as $function$
declare
  v_session cs240_private.app_sessions%rowtype;
  v_rows jsonb;
begin
  select * into v_session from cs240_private.app_sessions
  where token_hash=encode(extensions.digest(coalesce((coalesce(current_setting('request.headers',true),'{}')::jsonb)->>'x-cs240-session',''),'sha256'),'hex')
    and expires_at>now();
  if not found or v_session.role not in ('owner','admin') then
    return jsonb_build_object('error','admin_required');
  end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'id',id,'label',label,'scopes',scopes,'created_at',created_at,
    'expires_at',expires_at,'permanent',expires_at is null,
    'revoked',revoked_at is not null or (expires_at is not null and expires_at<=now())
  ) order by created_at desc),'[]'::jsonb)
  into v_rows
  from cs240_private.ai_access_tokens where business_id=v_session.business_id;
  return jsonb_build_object('success',true,'tokens',v_rows);
end;
$function$;

create or replace function public.cs240_validate_ai_token(p_token_hash text)
returns jsonb
language plpgsql
security definer
set search_path to 'pg_catalog', 'public', 'cs240_private'
as $function$
declare
  v_token cs240_private.ai_access_tokens%rowtype;
begin
  select * into v_token from cs240_private.ai_access_tokens
  where token_hash=p_token_hash and revoked_at is null
    and (expires_at is null or expires_at>now());
  if not found then return jsonb_build_object('valid',false); end if;
  return jsonb_build_object('valid',true,'token_id',v_token.id,'business_id',v_token.business_id,
    'scopes',v_token.scopes,'label',v_token.label,'expires_at',v_token.expires_at,
    'permanent',v_token.expires_at is null);
end;
$function$;

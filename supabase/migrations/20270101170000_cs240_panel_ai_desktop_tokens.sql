-- Conector de IA y sincronizador de escritorio se gestionan desde el
-- panel de control (orden de Franci 2027-01-01), no desde Ajustes.
-- Funciones de plataforma: exigen sesion de administrador del panel.

create or replace function public.cs240_platform_list_ai_tokens(
  p_token text, p_business_id uuid
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_admin uuid; v_rows jsonb;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if not exists(select 1 from public.cs240_businesses where id=p_business_id and active=true) then
    return jsonb_build_object('error','business_not_found'); end if;
  select coalesce(jsonb_agg(jsonb_build_object(
    'id',id,'label',label,'scopes',scopes,'created_at',created_at,
    'expires_at',expires_at,'permanent',expires_at is null,
    'revoked',revoked_at is not null or (expires_at is not null and expires_at<=now())
  ) order by created_at desc),'[]'::jsonb) into v_rows
  from cs240_private.ai_access_tokens where business_id=p_business_id;
  return jsonb_build_object('success',true,'tokens',v_rows);
end; $function$;

create or replace function public.cs240_platform_issue_ai_token(
  p_token text, p_business_id uuid, p_token_hash text, p_label text,
  p_scopes text[], p_expires_at timestamptz
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_admin uuid; v_row cs240_private.ai_access_tokens%rowtype;
  v_allowed text[] := array['read:dashboard','read:catalog','read:inventory','read:sales','read:purchases','read:finance','read:operations'];
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if not exists(select 1 from public.cs240_businesses where id=p_business_id and active=true) then
    return jsonb_build_object('error','business_not_found'); end if;
  if p_token_hash !~ '^[a-f0-9]{64}$' or length(trim(coalesce(p_label,'')))<2
    or (p_expires_at is not null and (p_expires_at<=now() or p_expires_at>now()+interval '90 days'))
    or coalesce(cardinality(p_scopes),0)=0
    or exists(select 1 from unnest(p_scopes) s where not (s=any(v_allowed))) then
    return jsonb_build_object('error','invalid_token_configuration'); end if;
  insert into cs240_private.ai_access_tokens(token_hash,business_id,issued_by,label,scopes,expires_at)
  values(p_token_hash,p_business_id,v_admin::text,trim(p_label),p_scopes,p_expires_at)
  returning * into v_row;
  return jsonb_build_object('success',true,'id',v_row.id,'business_id',v_row.business_id,
    'label',v_row.label,'scopes',v_row.scopes,'created_at',v_row.created_at,'expires_at',v_row.expires_at);
end; $function$;

create or replace function public.cs240_platform_revoke_ai_token(
  p_token text, p_token_id uuid
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_admin uuid;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  update cs240_private.ai_access_tokens set revoked_at=now()
  where id=p_token_id and revoked_at is null;
  return jsonb_build_object('success',found);
end; $function$;

create or replace function public.cs240_platform_issue_desktop_token(
  p_token text, p_business_id uuid, p_label text default '240Sync desktop'
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_admin uuid; v_raw text; v_id uuid; v_label text; v_expires timestamptz;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  if not exists(select 1 from public.cs240_businesses b join public.cs240_chains c on c.id=b.chain_id
                where b.id=p_business_id and b.active=true and c.active=true) then
    return jsonb_build_object('error','business_not_found'); end if;
  v_label := coalesce(nullif(left(trim(coalesce(p_label,'240Sync desktop')),80),''),'240Sync desktop');
  v_raw := encode(extensions.gen_random_bytes(32),'hex');
  v_expires := now() + interval '365 days';
  insert into cs240_private.desktop_sync_tokens(business_id,token_hash,label,expires_at)
  values(p_business_id,encode(extensions.digest(v_raw,'sha256'),'hex'),v_label,v_expires)
  returning id into v_id;
  return jsonb_build_object('success',true,'token_id',v_id,'business_id',p_business_id,
    'sync_token',v_raw,'label',v_label,'expires_at',v_expires);
end; $function$;

create or replace function public.cs240_platform_revoke_desktop_token(
  p_token text, p_token_id uuid
) returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions'
as $function$
declare v_admin uuid;
begin
  v_admin := cs240_private.platform_admin_id(p_token);
  if v_admin is null then return jsonb_build_object('error','platform_admin_required'); end if;
  update cs240_private.desktop_sync_tokens set revoked_at=now()
  where id=p_token_id and revoked_at is null;
  return jsonb_build_object('success',found);
end; $function$;

revoke all on function public.cs240_platform_list_ai_tokens(text,uuid) from public;
revoke all on function public.cs240_platform_issue_ai_token(text,uuid,text,text,text[],timestamptz) from public;
revoke all on function public.cs240_platform_revoke_ai_token(text,uuid) from public;
revoke all on function public.cs240_platform_issue_desktop_token(text,uuid,text) from public;
revoke all on function public.cs240_platform_revoke_desktop_token(text,uuid) from public;
grant execute on function public.cs240_platform_list_ai_tokens(text,uuid) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_issue_ai_token(text,uuid,text,text,text[],timestamptz) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_revoke_ai_token(text,uuid) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_issue_desktop_token(text,uuid,text) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_revoke_desktop_token(text,uuid) to anon, authenticated, service_role;

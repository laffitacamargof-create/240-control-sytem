-- Prevent desktop credentials from syncing after their business or chain is deactivated.
create or replace function cs240_private.desktop_sync_business_id(p_token text)
returns uuid
language sql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
  select t.business_id
  from cs240_private.desktop_sync_tokens t
  join public.cs240_businesses b on b.id=t.business_id and b.active=true
  join public.cs240_chains ch on ch.id=b.chain_id and ch.active=true
  where t.token_hash=encode(extensions.digest(coalesce(p_token,''),'sha256'),'hex')
    and t.revoked_at is null
    and (t.expires_at is null or t.expires_at>now())
  limit 1;
$$;

create or replace function public.cs240_validate_desktop_sync_token(p_token text)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_row cs240_private.desktop_sync_tokens%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_chain public.cs240_chains%rowtype;
begin
  select * into v_row
  from cs240_private.desktop_sync_tokens
  where token_hash=encode(extensions.digest(coalesce(p_token,''),'sha256'),'hex')
    and revoked_at is null
    and (expires_at is null or expires_at>now())
  limit 1;
  if not found then return jsonb_build_object('error','desktop_sync_token_invalid'); end if;

  select * into v_business from public.cs240_businesses where id=v_row.business_id and active=true;
  if not found then return jsonb_build_object('error','business_inactive'); end if;
  select * into v_chain from public.cs240_chains where id=v_business.chain_id and active=true;
  if not found then return jsonb_build_object('error','chain_inactive'); end if;

  update cs240_private.desktop_sync_tokens set last_used_at=now() where id=v_row.id;
  return jsonb_build_object('success',true,'business_id',v_row.business_id,'token_id',v_row.id,'label',v_row.label);
end;
$$;

create or replace function public.cs240_issue_desktop_sync_token(p_label text)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare
  v_session cs240_private.app_sessions%rowtype;
  v_business public.cs240_businesses%rowtype;
  v_chain public.cs240_chains%rowtype;
  v_token text;
  v_id uuid;
  v_label text;
  v_expires timestamptz;
begin
  select * into v_session
  from cs240_private.app_sessions
  where token_hash=encode(extensions.digest(
    coalesce((coalesce(current_setting('request.headers',true),'{}'::jsonb)->>'x-cs240-session'), ''),
    'sha256'),'hex')
    and expires_at>now();
  if not found or v_session.role not in ('owner','admin') then
    return jsonb_build_object('error','admin_required');
  end if;

  select * into v_business from public.cs240_businesses where id=v_session.business_id and active=true;
  if not found then return jsonb_build_object('error','business_inactive'); end if;
  select * into v_chain from public.cs240_chains where id=v_business.chain_id and active=true;
  if not found then return jsonb_build_object('error','chain_inactive'); end if;

  v_label:=left(trim(coalesce(p_label,'240Sync desktop')),80);
  v_token:=encode(extensions.gen_random_bytes(32),'hex');
  v_expires:=now()+interval '365 days';
  insert into cs240_private.desktop_sync_tokens(business_id,token_hash,label,expires_at)
  values(v_session.business_id,encode(extensions.digest(v_token,'sha256'),'hex'),
    coalesce(nullif(v_label,''),'240Sync desktop'),v_expires)
  returning id into v_id;
  return jsonb_build_object('success',true,'token_id',v_id,'business_id',v_session.business_id,
    'sync_token',v_token,'label',coalesce(nullif(v_label,''),'240Sync desktop'),'expires_at',v_expires);
end;
$$;

revoke all on function cs240_private.desktop_sync_business_id(text) from public, anon, authenticated;
revoke all on function public.cs240_validate_desktop_sync_token(text) from public, authenticated;
grant execute on function public.cs240_validate_desktop_sync_token(text) to anon, service_role;

-- Historial global del panel de control (2027-01-02, orden de Franci):
-- registro de TODAS las actualizaciones: subidas de base de datos de cada
-- negocio/establecimiento, cambios de contrasena (negocio, local,
-- establecimiento/usuario, admin), altas/bajas/renombres, tokens IA y
-- sincronizador, ajustes. Antes el historial solo guardaba acciones del
-- panel en archivos JSON del dataset HF y listarlo descargaba 100 archivos.
-- Ahora: tabla de auditoria en Supabase alimentada por triggers (cubre
-- panel, usuario en Ajustes, alta del sincronizador y Edge) y el historial
-- une esos eventos con business_sync_events (sincronizaciones pasadas y
-- futuras, cada subida con cambio de data.CAB).

create table if not exists cs240_private.platform_audit_events (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  actor_name text not null default 'sistema',
  action text not null,
  chain_id uuid,
  business_id uuid,
  details jsonb not null default '{}'::jsonb
);
create index if not exists platform_audit_events_created_idx
  on cs240_private.platform_audit_events (created_at desc);
alter table cs240_private.platform_audit_events enable row level security;

create or replace function cs240_private.audit_event(
  p_action text, p_chain_id uuid, p_business_id uuid, p_details jsonb)
returns void language sql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
  insert into cs240_private.platform_audit_events(action, chain_id, business_id, details)
  values (p_action, p_chain_id, p_business_id, coalesce(p_details,'{}'::jsonb));
$$;

-- Negocios: alta, renombre, contrasena de negocio, contrasena local, baja.
create or replace function cs240_private.audit_chain()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
begin
  if tg_op = 'INSERT' then
    perform cs240_private.audit_event('chain.create', new.id, null,
      jsonb_build_object('chain_name', new.name, 'code', new.code,
                         'login_username', new.login_username));
    return new;
  elsif tg_op = 'DELETE' then
    perform cs240_private.audit_event('chain.delete', old.id, null,
      jsonb_build_object('chain_name', old.name, 'code', old.code));
    return old;
  end if;
  if new.name is distinct from old.name then
    perform cs240_private.audit_event('chain.rename', new.id, null,
      jsonb_build_object('chain_name', new.name, 'old_name', old.name, 'code', new.code));
  end if;
  if new.password_hash is distinct from old.password_hash then
    perform cs240_private.audit_event('chain.password_reset', new.id, null,
      jsonb_build_object('chain_name', new.name, 'code', new.code));
  end if;
  if new.local_password_version is distinct from old.local_password_version then
    perform cs240_private.audit_event('chain.local_password_reset', new.id, null,
      jsonb_build_object('chain_name', new.name, 'code', new.code,
                         'local_password_version', new.local_password_version));
  end if;
  if new.active is distinct from old.active then
    perform cs240_private.audit_event('chain.active_change', new.id, null,
      jsonb_build_object('chain_name', new.name, 'code', new.code, 'active', new.active));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_chain on public.cs240_chains;
create trigger cs240_audit_chain after insert or update or delete
  on public.cs240_chains for each row execute function cs240_private.audit_chain();

-- Establecimientos del negocio: alta, renombre, baja.
create or replace function cs240_private.audit_business()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
declare v_chain_name text;
begin
  select name into v_chain_name from public.cs240_chains
   where id = coalesce(new.chain_id, old.chain_id);
  if tg_op = 'INSERT' then
    perform cs240_private.audit_event('business.create', new.chain_id, new.id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', new.name, 'code', new.code));
    return new;
  elsif tg_op = 'DELETE' then
    perform cs240_private.audit_event('business.delete', old.chain_id, old.id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', old.name, 'code', old.code));
    return old;
  end if;
  if new.name is distinct from old.name then
    perform cs240_private.audit_event('business.rename', new.chain_id, new.id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', new.name,
                         'old_name', old.name, 'code', new.code));
  end if;
  if new.active is distinct from old.active then
    perform cs240_private.audit_event('business.active_change', new.chain_id, new.id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', new.name,
                         'code', new.code, 'active', new.active));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_business on public.cs240_businesses;
create trigger cs240_audit_business after insert or update or delete
  on public.cs240_businesses for each row execute function cs240_private.audit_business();

-- Credenciales de usuario/establecimiento: alta, contrasena, baja.
create or replace function cs240_private.audit_credential()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
declare v_chain_id uuid; v_chain_name text; v_business_name text;
begin
  select b.chain_id, c.name, b.name into v_chain_id, v_chain_name, v_business_name
    from public.cs240_businesses b
    left join public.cs240_chains c on c.id = b.chain_id
   where b.id = coalesce(new.business_id, old.business_id);
  if tg_op = 'INSERT' then
    perform cs240_private.audit_event('business.user_create', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'username', new.username, 'role', new.role));
    return new;
  elsif tg_op = 'DELETE' then
    perform cs240_private.audit_event('business.user_delete', v_chain_id, old.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'username', old.username));
    return old;
  end if;
  if new.password_hash is distinct from old.password_hash then
    perform cs240_private.audit_event('business.password_reset', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'username', new.username));
  end if;
  if new.username is distinct from old.username or new.active is distinct from old.active then
    perform cs240_private.audit_event('business.user_update', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'username', new.username, 'old_username', old.username,
                         'active', new.active));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_credential on cs240_private.user_credentials;
create trigger cs240_audit_credential after insert or update or delete
  on cs240_private.user_credentials for each row execute function cs240_private.audit_credential();

-- Contrasena del administrador del panel.
create or replace function cs240_private.audit_platform_admin()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
begin
  if new.password_hash is distinct from old.password_hash then
    perform cs240_private.audit_event('platform.password_change', null, null,
      jsonb_build_object('username', new.username));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_platform_admin on cs240_private.platform_admins;
create trigger cs240_audit_platform_admin after update
  on cs240_private.platform_admins for each row execute function cs240_private.audit_platform_admin();

-- Tokens de IA y de sincronizador: emision y revocacion.
create or replace function cs240_private.audit_token()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
declare v_chain_id uuid; v_chain_name text; v_business_name text; v_kind text;
begin
  v_kind := case when tg_table_name = 'ai_access_tokens' then 'ai_token' else 'desktop_sync' end;
  select b.chain_id, c.name, b.name into v_chain_id, v_chain_name, v_business_name
    from public.cs240_businesses b
    left join public.cs240_chains c on c.id = b.chain_id
   where b.id = coalesce(new.business_id, old.business_id);
  if tg_op = 'INSERT' then
    perform cs240_private.audit_event(v_kind || '.token_issue', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'label', new.label));
    return new;
  end if;
  if new.revoked_at is distinct from old.revoked_at and new.revoked_at is not null then
    perform cs240_private.audit_event(v_kind || '.token_revoke', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                         'label', new.label));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_ai_token on cs240_private.ai_access_tokens;
create trigger cs240_audit_ai_token after insert or update
  on cs240_private.ai_access_tokens for each row execute function cs240_private.audit_token();
drop trigger if exists cs240_audit_desktop_token on cs240_private.desktop_sync_tokens;
create trigger cs240_audit_desktop_token after insert or update
  on cs240_private.desktop_sync_tokens for each row execute function cs240_private.audit_token();

-- Alta del sincronizador: activacion vinculada a un establecimiento.
create or replace function cs240_private.audit_activation()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
declare v_chain_id uuid; v_chain_name text; v_business_name text;
begin
  if new.business_id is not null
     and (tg_op = 'INSERT' or old.business_id is distinct from new.business_id) then
    select b.chain_id, c.name, b.name into v_chain_id, v_chain_name, v_business_name
      from public.cs240_businesses b
      left join public.cs240_chains c on c.id = b.chain_id
     where b.id = new.business_id;
    perform cs240_private.audit_event('desktop_sync.onboard', v_chain_id, new.business_id,
      jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name));
  end if;
  return new;
end $$;
drop trigger if exists cs240_audit_activation on cs240_private.desktop_install_activations;
create trigger cs240_audit_activation after insert or update
  on cs240_private.desktop_install_activations for each row execute function cs240_private.audit_activation();

-- Ajustes (tasas/interfaz) de negocio y establecimiento.
create or replace function cs240_private.audit_settings()
returns trigger language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private' as $$
declare v_chain_id uuid; v_chain_name text; v_business_name text; v_business_id uuid;
begin
  if tg_table_name = 'chain_settings' then
    v_chain_id := new.chain_id;
    select name into v_chain_name from public.cs240_chains where id = v_chain_id;
  else
    v_business_id := new.business_id;
    select b.chain_id, c.name, b.name into v_chain_id, v_chain_name, v_business_name
      from public.cs240_businesses b
      left join public.cs240_chains c on c.id = b.chain_id
     where b.id = v_business_id;
  end if;
  perform cs240_private.audit_event('settings.update', v_chain_id, v_business_id,
    jsonb_build_object('chain_name', v_chain_name, 'business_name', v_business_name,
                       'updated_by', new.updated_by));
  return new;
end $$;
drop trigger if exists cs240_audit_chain_settings on cs240_private.chain_settings;
create trigger cs240_audit_chain_settings after insert or update
  on cs240_private.chain_settings for each row execute function cs240_private.audit_settings();
drop trigger if exists cs240_audit_business_settings on cs240_private.business_settings;
create trigger cs240_audit_business_settings after insert or update
  on cs240_private.business_settings for each row execute function cs240_private.audit_settings();

-- Backfill con lo ya ocurrido y fechado: altas y contrasena local vigente.
insert into cs240_private.platform_audit_events(created_at, actor_name, action, chain_id, details)
select c.created_at, 'sistema', 'chain.create', c.id,
       jsonb_build_object('chain_name', c.name, 'code', c.code, 'login_username', c.login_username)
  from public.cs240_chains c
 where not exists (select 1 from cs240_private.platform_audit_events e
                    where e.action = 'chain.create' and e.chain_id = c.id
                      and e.created_at = c.created_at);
insert into cs240_private.platform_audit_events(created_at, actor_name, action, chain_id, business_id, details)
select b.created_at, 'sistema', 'business.create', b.chain_id, b.id,
       jsonb_build_object('chain_name', c.name, 'business_name', b.name, 'code', b.code)
  from public.cs240_businesses b
  left join public.cs240_chains c on c.id = b.chain_id
 where not exists (select 1 from cs240_private.platform_audit_events e
                    where e.action = 'business.create' and e.business_id = b.id
                      and e.created_at = b.created_at);
insert into cs240_private.platform_audit_events(created_at, actor_name, action, chain_id, details)
select c.local_password_updated_at, 'sistema', 'chain.local_password_reset', c.id,
       jsonb_build_object('chain_name', c.name, 'code', c.code,
                          'local_password_version', c.local_password_version)
  from public.cs240_chains c
 where c.local_password_version > 0 and c.local_password_updated_at is not null
   and not exists (select 1 from cs240_private.platform_audit_events e
                    where e.action = 'chain.local_password_reset' and e.chain_id = c.id
                      and e.created_at = c.local_password_updated_at);

-- Registro explicito (login del panel) con sesion admin valida.
create or replace function public.cs240_record_platform_audit(
  p_token text, p_action text, p_details jsonb default '{}'::jsonb)
returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare v_admin_id uuid; v_username text;
begin
  v_admin_id := cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;
  select username into v_username from cs240_private.platform_admins where id = v_admin_id;
  insert into cs240_private.platform_audit_events(actor_name, action, details)
  values (coalesce(v_username, 'panel de control'),
          regexp_replace(lower(coalesce(p_action, '')), '[^a-z0-9_.-]', '', 'g'),
          coalesce(p_details, '{}'::jsonb));
  return jsonb_build_object('success', true, 'persisted', true);
end $$;

-- Historial global: auditoria + cada subida de base de datos registrada.
create or replace function public.cs240_platform_audit_history(
  p_token text, p_limit integer default 200, p_offset integer default 0)
returns jsonb language plpgsql security definer
set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare v_limit integer := greatest(1, least(coalesce(p_limit, 200), 500));
        v_offset integer := greatest(0, coalesce(p_offset, 0));
        v_items jsonb; v_total bigint;
begin
  if cs240_private.platform_admin_id(p_token) is null then
    return jsonb_build_object('error', 'platform_admin_required');
  end if;
  with sync as (
    select e.synced_at as created_at, 'sincronizador'::text as actor_name,
           'database.sync'::text as action, b.chain_id, e.business_id,
           jsonb_build_object(
             'chain_name', c.name, 'business_name', b.name, 'code', b.code,
             'sync_version', row_number() over (partition by e.business_id
                                                order by e.synced_at, e.id),
             'size_bytes', e.size_bytes, 'sha256', left(e.sha256, 12),
             'source', e.source) as details
      from cs240_private.business_sync_events e
      left join public.cs240_businesses b on b.id = e.business_id
      left join public.cs240_chains c on c.id = b.chain_id
  ), all_events as (
    select created_at, actor_name, action, chain_id, business_id, details
      from cs240_private.platform_audit_events
    union all
    select created_at, actor_name, action, chain_id, business_id, details from sync
  ), page as (
    select * from all_events order by created_at desc
     limit v_limit offset v_offset
  )
  select (select count(*) from all_events),
         coalesce(jsonb_agg(jsonb_build_object(
           'created_at', p.created_at, 'actor_name', p.actor_name,
           'action', p.action,
           'chain_name', coalesce(c.name, p.details->>'chain_name'),
           'business_name', coalesce(b.name, p.details->>'business_name'),
           'details', p.details) order by p.created_at desc), '[]'::jsonb)
    into v_total, v_items
    from page p
    left join public.cs240_chains c on c.id = p.chain_id
    left join public.cs240_businesses b on b.id = p.business_id;
  return jsonb_build_object('items', v_items, 'total', v_total,
                            'limit', v_limit, 'offset', v_offset);
end $$;

revoke all on function public.cs240_record_platform_audit(text,text,jsonb) from public;
revoke all on function public.cs240_platform_audit_history(text,integer,integer) from public;
grant execute on function public.cs240_record_platform_audit(text,text,jsonb)
  to anon, authenticated, service_role;
grant execute on function public.cs240_platform_audit_history(text,integer,integer)
  to anon, authenticated, service_role;

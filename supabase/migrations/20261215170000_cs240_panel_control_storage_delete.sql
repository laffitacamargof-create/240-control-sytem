-- Panel de control de cadenas: espacio por cadena/negocio y borrado real.
-- Las funciones publicas exigen sesion de administrador de plataforma.

create or replace function cs240_private.business_storage_bytes(p_business_id uuid)
returns bigint
language sql
stable
security definer
set search_path = pg_catalog, public, cs240_private, storage
as $$
  select
    coalesce((select sum(coalesce(size_bytes,0)) from public.cs240_business_databases where business_id=p_business_id),0)
    + coalesce((select sum(pg_column_size(database_base64)) from cs240_private.database_backups where business_id=p_business_id),0)
    + coalesce((select sum(pg_column_size(payload)) from public.cs240_access_rows where business_id=p_business_id),0)
    + coalesce((select sum(coalesce((metadata->>'size')::bigint,0)) from storage.objects
                 where bucket_id='cs240-business-data' and name like p_business_id::text || '/%'),0)
    + coalesce((select sum(pg_column_size(config)) from public.cs240_business_ui where business_id=p_business_id),0)
    + coalesce((select sum(pg_column_size(config)) from cs240_private.business_settings where business_id=p_business_id),0);
$$;

create or replace function public.cs240_platform_overview(p_token text)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, storage, extensions
as $$
declare
  v_admin_id uuid;
  v_db_bytes bigint;
  v_db_limit bigint := 500000000;
  v_storage_bytes bigint;
  v_storage_limit bigint := 1000000000;
begin
  v_admin_id := cs240_private.platform_admin_id(p_token);
  if v_admin_id is null then return jsonb_build_object('error','platform_admin_required'); end if;
  v_db_bytes := pg_database_size(current_database());
  select coalesce(sum(coalesce((metadata->>'size')::bigint,0)),0) into v_storage_bytes
    from storage.objects where bucket_id='cs240-business-data';
  return jsonb_build_object(
    'success', true,
    'storage', jsonb_build_object(
      'supabase', jsonb_build_object(
        'database_bytes', v_db_bytes,
        'database_limit_bytes', v_db_limit,
        'database_available_bytes', greatest(v_db_limit-v_db_bytes,0),
        'file_storage_bytes', v_storage_bytes,
        'file_storage_limit_bytes', v_storage_limit,
        'file_storage_available_bytes', greatest(v_storage_limit-v_storage_bytes,0),
        'limit_basis', 'Plan gratuito de Supabase: 500 MB de base de datos y 1 GB de archivos por proyecto'
      )
    ),
    'chains', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id',ch.id,'code',ch.code,'name',ch.name,'login_username',ch.login_username,
        'active',ch.active,'created_at',ch.created_at,
        'business_count',(select count(*) from public.cs240_businesses b where b.chain_id=ch.id),
        'active_business_count',(select count(*) from public.cs240_businesses b where b.chain_id=ch.id and b.active),
        'supabase_bytes', coalesce((select sum(cs240_private.business_storage_bytes(b.id))
                                      from public.cs240_businesses b where b.chain_id=ch.id),0)
      ) order by ch.created_at) from public.cs240_chains ch
    ),'[]'::jsonb),
    'businesses', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id',b.id,'code',b.code,'name',b.name,'chain_id',b.chain_id,
        'chain_name',ch.name,'active',b.active,'created_at',b.created_at,
        'database_provider',d.provider,'data_repository',d.repository,'data_path',d.file_path,
        'sha256',d.sha256,'size_bytes',d.size_bytes,'last_synced_at',d.last_synced_at,
        'sync_version',d.sync_version,
        'supabase_bytes',cs240_private.business_storage_bytes(b.id),
        'ui_mode',coalesce(u.ui_mode,'default'),'ui_version',u.interface_version
      ) order by b.created_at)
      from public.cs240_businesses b
      left join public.cs240_chains ch on ch.id=b.chain_id
      left join lateral (
        select bd.* from public.cs240_business_databases bd
        where bd.business_id=b.id and bd.database_name='data.CAB' and bd.active=true
        order by bd.last_synced_at desc nulls last, bd.created_at desc limit 1
      ) d on true
      left join public.cs240_business_ui u on u.business_id=b.id
    ),'[]'::jsonb)
  );
end;
$$;

create or replace function cs240_private.hard_delete_business(p_business_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, storage
as $$
declare v_name text; v_chain_id uuid;
begin
  select name,chain_id into v_name,v_chain_id from public.cs240_businesses where id=p_business_id for update;
  if not found then return jsonb_build_object('error','business_not_found'); end if;
  delete from storage.objects where bucket_id='cs240-business-data' and name like p_business_id::text || '/%';
  delete from cs240_private.business_sync_events where business_id=p_business_id;
  delete from cs240_private.desktop_sync_tokens where business_id=p_business_id;
  update cs240_private.desktop_install_activations set business_id=null,sync_token_id=null where business_id=p_business_id;
  update cs240_private.app_sessions set selected_business_id=null where selected_business_id=p_business_id;
  delete from public.cs240_businesses where id=p_business_id;
  return jsonb_build_object('success',true,'deleted',true,'business_id',p_business_id,
                            'business_name',v_name,'chain_id',v_chain_id);
end;
$$;

create or replace function public.cs240_platform_delete_business(p_token text,p_business_id uuid)
returns jsonb language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, storage
as $$
begin
  if cs240_private.platform_admin_id(p_token) is null then
    return jsonb_build_object('error','platform_admin_required');
  end if;
  return cs240_private.hard_delete_business(p_business_id);
end;
$$;

create or replace function cs240_private.hard_delete_chain(p_chain_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, storage
as $$
declare v_name text; v_business_ids uuid[]; v_id uuid; v_count integer:=0;
begin
  select name into v_name from public.cs240_chains where id=p_chain_id for update;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  select coalesce(array_agg(id order by created_at),'{}') into v_business_ids
    from public.cs240_businesses where chain_id=p_chain_id;
  foreach v_id in array v_business_ids loop
    perform cs240_private.hard_delete_business(v_id);
    v_count:=v_count+1;
  end loop;
  delete from public.cs240_chains where id=p_chain_id;
  return jsonb_build_object('success',true,'deleted',true,'chain_id',p_chain_id,
                            'chain_name',v_name,'businesses_deleted',v_count,
                            'business_ids',to_jsonb(v_business_ids));
end;
$$;

create or replace function public.cs240_platform_delete_chain(p_token text,p_chain_id uuid)
returns jsonb language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, storage
as $$
begin
  if cs240_private.platform_admin_id(p_token) is null then
    return jsonb_build_object('error','platform_admin_required');
  end if;
  return cs240_private.hard_delete_chain(p_chain_id);
end;
$$;

-- El propietario puede restablecer una clave corta si el cliente la olvida;
-- el panel exige sesion administrativa y la operacion queda auditada.
create or replace function public.cs240_platform_reset_chain_password(
  p_token text,p_chain_id uuid,p_new_password text)
returns jsonb language plpgsql security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare v_login text; v_count integer; v_hash text;
begin
  if cs240_private.platform_admin_id(p_token) is null then
    return jsonb_build_object('error','platform_admin_required');
  end if;
  if p_new_password is null or length(p_new_password)<3 or length(p_new_password)>128 then
    return jsonb_build_object('error','password_policy');
  end if;
  select login_username into v_login from public.cs240_chains where id=p_chain_id;
  if not found then return jsonb_build_object('error','chain_not_found'); end if;
  v_hash:=extensions.crypt(p_new_password,extensions.gen_salt('bf',12));
  update cs240_private.user_credentials set password_hash=v_hash,active=true
   where lower(username)=lower(v_login)
     and business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  get diagnostics v_count=row_count;
  update public.cs240_chains set password_hash=v_hash where id=p_chain_id;
  delete from cs240_private.app_sessions
   where business_id in (select id from public.cs240_businesses where chain_id=p_chain_id);
  return jsonb_build_object('success',true,'updated_credentials',v_count);
end;
$$;

revoke all on function cs240_private.business_storage_bytes(uuid) from public, anon, authenticated;
revoke all on function cs240_private.hard_delete_business(uuid) from public, anon, authenticated;
revoke all on function cs240_private.hard_delete_chain(uuid) from public, anon, authenticated;
grant execute on function public.cs240_platform_overview(text) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_delete_business(text,uuid) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_delete_chain(text,uuid) to anon, authenticated, service_role;
grant execute on function public.cs240_platform_reset_chain_password(text,uuid,text) to anon, authenticated, service_role;
notify pgrst, 'reload schema';

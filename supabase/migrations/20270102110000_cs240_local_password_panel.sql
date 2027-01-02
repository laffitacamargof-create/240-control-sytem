alter table public.cs240_chains add column if not exists local_password_salt text;
alter table public.cs240_chains add column if not exists local_password_hash text;
alter table public.cs240_chains add column if not exists local_password_iterations integer;
alter table public.cs240_chains add column if not exists local_password_version bigint not null default 0;
alter table public.cs240_chains add column if not exists local_password_updated_at timestamptz;

create or replace function public.cs240_platform_set_local_password(p_token text,p_chain_id uuid,p_salt text,p_hash text,p_iterations integer)
returns jsonb language plpgsql security definer set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare v_version bigint;
begin
 if cs240_private.platform_admin_id(p_token) is null then return jsonb_build_object('error','platform_admin_required'); end if;
 if p_salt !~ '^[0-9a-f]{32}$' or p_hash !~ '^[0-9a-f]{64}$' or p_iterations<100000 or p_iterations>1000000 then return jsonb_build_object('error','invalid_local_password_hash'); end if;
 update public.cs240_chains set local_password_salt=p_salt,local_password_hash=p_hash,local_password_iterations=p_iterations,local_password_version=local_password_version+1,local_password_updated_at=now() where id=p_chain_id returning local_password_version into v_version;
 if not found then return jsonb_build_object('error','chain_not_found'); end if;
 return jsonb_build_object('success',true,'local_password_version',v_version);
end $$;

create or replace function public.cs240_desktop_get_local_password(p_token text,p_activation_token text)
returns jsonb language plpgsql security definer set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare v jsonb; v_chain public.cs240_chains%rowtype;
begin
 v:=public.cs240_validate_desktop_sync_token(p_token,p_activation_token);
 if v->>'error' is not null then return v; end if;
 select c.* into v_chain from public.cs240_chains c join public.cs240_businesses b on b.chain_id=c.id where b.id=(v->>'business_id')::uuid;
 return jsonb_build_object('success',true,'chain_id',v_chain.id,'local_password_salt',v_chain.local_password_salt,'local_password_hash',v_chain.local_password_hash,'local_password_iterations',v_chain.local_password_iterations,'local_password_version',v_chain.local_password_version);
end $$;

create or replace function public.cs240_desktop_set_local_password_if_missing(p_token text,p_activation_token text,p_salt text,p_hash text,p_iterations integer)
returns jsonb language plpgsql security definer set search_path to 'pg_catalog','public','cs240_private','extensions' as $$
declare v jsonb; v_chain_id uuid; v_version bigint;
begin
 if p_salt !~ '^[0-9a-f]{32}$' or p_hash !~ '^[0-9a-f]{64}$' or p_iterations<100000 or p_iterations>1000000 then return jsonb_build_object('error','invalid_local_password_hash'); end if;
 v:=public.cs240_validate_desktop_sync_token(p_token,p_activation_token);
 if v->>'error' is not null then return v; end if;
 select chain_id into v_chain_id from public.cs240_businesses where id=(v->>'business_id')::uuid;
 update public.cs240_chains set local_password_salt=p_salt,local_password_hash=p_hash,local_password_iterations=p_iterations,local_password_version=1,local_password_updated_at=now() where id=v_chain_id and local_password_version=0 returning local_password_version into v_version;
 if v_version is null then select local_password_version into v_version from public.cs240_chains where id=v_chain_id; end if;
 return jsonb_build_object('success',true,'local_password_version',v_version);
end $$;
revoke all on function public.cs240_platform_set_local_password(text,uuid,text,text,integer) from public;
revoke all on function public.cs240_desktop_get_local_password(text,text) from public;
revoke all on function public.cs240_desktop_set_local_password_if_missing(text,text,text,text,integer) from public;
grant execute on function public.cs240_platform_set_local_password(text,uuid,text,text,integer) to anon, authenticated, service_role;
grant execute on function public.cs240_desktop_get_local_password(text,text) to anon, authenticated, service_role;
grant execute on function public.cs240_desktop_set_local_password_if_missing(text,text,text,text,integer) to anon, authenticated, service_role;

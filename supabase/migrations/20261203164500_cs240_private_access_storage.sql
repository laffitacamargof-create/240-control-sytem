-- Durable private source storage for each business' original Access database.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values ('cs240-business-data','cs240-business-data',false,67108864,array['application/octet-stream'])
on conflict (id) do update set public=false,file_size_limit=67108864,allowed_mime_types=array['application/octet-stream'];

create or replace function public.cs240_current_business_id()
returns uuid
language plpgsql
security definer
set search_path = pg_catalog, public, cs240_private, extensions
as $$
declare v_token text; v_business uuid;
begin
  v_token := (coalesce(current_setting('request.headers', true), '{}')::jsonb)->>'x-cs240-session';
  select business_id into v_business from cs240_private.app_sessions
   where token_hash=encode(extensions.digest(coalesce(v_token,''),'sha256'),'hex')
     and expires_at>now();
  return v_business;
end;
$$;
revoke all on function public.cs240_current_business_id() from public, anon, authenticated;
grant execute on function public.cs240_current_business_id() to service_role;

-- Register an independent raw Access source for every existing and future business.
insert into public.cs240_business_databases
  (business_id,database_name,provider,repository,file_path,format,active)
select id,'data.CAB','supabase_storage','cs240-business-data',id::text||'/data.CAB','access_jet',true
from public.cs240_businesses
on conflict (business_id,database_name) do update
set provider=excluded.provider,repository=excluded.repository,
    file_path=excluded.file_path,format=excluded.format,active=true;

create or replace function public.cs240_register_business_access_source()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog, public
as $$
begin
  insert into public.cs240_business_databases
    (business_id,database_name,provider,repository,file_path,format,active)
  values (new.id,'data.CAB','supabase_storage','cs240-business-data',
          new.id::text||'/data.CAB','access_jet',true)
  on conflict (business_id,database_name) do nothing;
  return new;
end;
$$;
revoke all on function public.cs240_register_business_access_source() from public, anon, authenticated;
drop trigger if exists cs240_register_business_access_source on public.cs240_businesses;
create trigger cs240_register_business_access_source
after insert on public.cs240_businesses
for each row execute function public.cs240_register_business_access_source();
-- Control System 240: chain -> business -> source database registry.
-- The original Access file remains private in the Hugging Face Space.
create table if not exists public.cs240_chains (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  name text not null,
  login_username text not null unique,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.cs240_businesses
  add column if not exists chain_id uuid references public.cs240_chains(id) on delete restrict;
create table if not exists public.cs240_business_databases (
  id uuid primary key default gen_random_uuid(),
  business_id uuid not null references public.cs240_businesses(id) on delete cascade,
  database_name text not null,
  provider text not null,
  repository text not null,
  file_path text not null,
  format text not null default 'access_jet',
  active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (business_id, database_name),
  unique (business_id, provider, repository, file_path)
);
create index if not exists cs240_businesses_chain_id_idx on public.cs240_businesses(chain_id);
alter table public.cs240_chains enable row level security;
alter table public.cs240_business_databases enable row level security;

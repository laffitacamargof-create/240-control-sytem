-- Disable the legacy per-session SQLite snapshot API.
-- Business data is ingested only by the business-scoped desktop sync replacement.
revoke execute on function public.cs240_db_save(text, text) from public, anon, authenticated, service_role;
revoke execute on function public.cs240_db_load() from public, anon, authenticated, service_role;

comment on function public.cs240_db_save(text, text) is
  'Disabled: tenant databases may only be replaced by the authenticated desktop synchronizer.';
comment on function public.cs240_db_load() is
  'Disabled: tenant databases are restored only from the desktop-sync-managed business snapshot.';

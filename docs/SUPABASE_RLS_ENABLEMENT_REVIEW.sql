-- REVIEW ONLY — NOT APPLIED TO THE HOSTED SUPABASE PROJECT.
-- Project: mpejkdzuofwsbdjitonr
--
-- Verified before drafting:
--   * cs240_private has eight ordinary tables and no policies.
--   * RLS and FORCE RLS are currently disabled on all eight.
--   * anon and authenticated have no USAGE on cs240_private.
--   * service_role has USAGE; its direct table privileges vary.
--   * the public cs240_* functions that reference cs240_private are
--     SECURITY DEFINER functions owned by postgres.
--
-- This enables RLS as defense in depth without FORCE ROW LEVEL SECURITY.
-- Do not add FORCE: the SECURITY DEFINER RPCs rely on their postgres owner
-- context. Do not grant cs240_private schema USAGE to anon/authenticated.
-- Re-run the preflight and integration checks before executing this script.

begin;

alter table cs240_private.ai_access_audit enable row level security;
alter table cs240_private.ai_access_tokens enable row level security;
alter table cs240_private.app_keys enable row level security;
alter table cs240_private.app_sessions enable row level security;
alter table cs240_private.database_backups enable row level security;
alter table cs240_private.login_attempts enable row level security;
alter table cs240_private.seed_tokens enable row level security;
alter table cs240_private.user_credentials enable row level security;

commit;

-- Verification after an explicitly approved execution:
select c.relname as table_name,
       c.relrowsecurity as rls_enabled,
       c.relforcerowsecurity as force_rls
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'cs240_private'
  and c.relkind = 'r'
order by c.relname;

-- Expected: all eight tables report rls_enabled=true and force_rls=false.
-- Also re-test login, session validation, business selection, snapshot
-- load/save, user management, AI token issue/list/revoke, and audit logging.

-- Defense in depth for the private tenant/authentication schema.
-- API roles have no USAGE on cs240_private and no direct table grants.
-- Keep FORCE ROW LEVEL SECURITY disabled so trusted postgres-owned
-- SECURITY DEFINER RPCs can continue to access their private tables.
ALTER TABLE cs240_private.user_credentials ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.app_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.database_backups ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.login_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.seed_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.app_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.ai_access_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.ai_access_audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.login_throttle ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.platform_admins ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.platform_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.desktop_sync_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE cs240_private.business_sync_events ENABLE ROW LEVEL SECURITY;

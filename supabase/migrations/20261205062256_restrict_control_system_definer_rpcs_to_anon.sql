-- FastAPI currently calls Supabase with the publishable key and no Supabase
-- Auth bearer token, so PostgREST executes as anon. Do not expose these
-- custom-session/token-guarded SECURITY DEFINER RPCs to authenticated JWTs.
DO $$
DECLARE
  fn record;
BEGIN
  FOR fn IN
    SELECT p.oid::regprocedure AS signature
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.prosecdef
      AND p.proname LIKE 'cs240_%'
      AND p.proname NOT IN (
        'cs240_current_business_id',
        'cs240_get_user_credential',
        'cs240_login',
        'cs240_seed_credentials',
        'cs240_register_business_access_source'
      )
  LOOP
    EXECUTE format('REVOKE EXECUTE ON FUNCTION %s FROM PUBLIC, authenticated', fn.signature);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO anon', fn.signature);
  END LOOP;
END
$$;

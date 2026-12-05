-- These RPCs are not called by the current web/API client.
-- Trigger-driven execution of the trigger function remains unaffected.
REVOKE ALL ON FUNCTION public.cs240_current_business_id() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.cs240_get_user_credential(text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.cs240_login(text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.cs240_seed_credentials(text, jsonb) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.cs240_register_business_access_source() FROM PUBLIC, anon, authenticated;

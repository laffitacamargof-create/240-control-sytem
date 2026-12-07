-- Only the Supabase Edge Function may verify the installation license.
-- This prevents direct anon RPC calls from choosing arbitrary rate-limit keys.
revoke all on function public.cs240_activate_desktop_install_license(text, text)
  from public, anon, authenticated, service_role;
grant execute on function public.cs240_activate_desktop_install_license(text, text)
  to service_role;

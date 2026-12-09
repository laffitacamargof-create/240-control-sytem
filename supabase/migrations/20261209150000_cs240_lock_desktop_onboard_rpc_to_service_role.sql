-- The platform desktop onboarding RPC is a privileged server-only operation.
-- Explicitly revoke earlier grants to anon/authenticated as well as PUBLIC.
revoke all on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) from public;
revoke all on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) from anon;
revoke all on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) from authenticated;
grant execute on function public.cs240_platform_desktop_onboard(text,text,uuid,text,text,text,text,text) to service_role;

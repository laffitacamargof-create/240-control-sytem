import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Content-Type": "application/json",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return new Response(JSON.stringify({ error: "method_not_allowed" }), { status: 405, headers: cors });
  try {
    const body = await req.json();
    const license = typeof body.license === "string" ? body.license.trim() : "";
    const clientHash = typeof body.client_hash === "string" ? body.client_hash.trim() : "";
    if (license.length < 8 || license.length > 256 || !/^[a-f0-9]{64}$/i.test(clientHash)) {
      return new Response(JSON.stringify({ error: "invalid_activation_request" }), { status: 400, headers: cors });
    }
    const url = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !serviceKey) return new Response(JSON.stringify({ error: "activation_service_unavailable" }), { status: 503, headers: cors });
    const rpc = await fetch(`${url.replace(/\/$/, "")}/rest/v1/rpc/cs240_activate_desktop_install_license`, {
      method: "POST",
      headers: { "apikey": serviceKey, "Authorization": `Bearer ${serviceKey}`, "Content-Type": "application/json" },
      body: JSON.stringify({ p_license: license, p_client_hash: clientHash }),
    });
    const result = await rpc.json().catch(() => ({}));
    if (!rpc.ok || result.error || !result.activation_token) {
      return new Response(JSON.stringify({ error: "license_invalid_or_activation_denied" }), { status: 403, headers: cors });
    }
    return new Response(JSON.stringify(result), { status: 200, headers: cors });
  } catch {
    return new Response(JSON.stringify({ error: "invalid_request" }), { status: 400, headers: cors });
  }
});
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") {
    return Response.json({ error: "method_not_allowed" }, { status: 405, headers: cors });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!supabaseUrl || !serviceKey) {
    return Response.json({ error: "activation_service_not_configured" }, { status: 503, headers: cors });
  }

  try {
    const body = await req.json();
    const license = String(body.license || "").trim();
    const clientHash = String(body.client_hash || "").toLowerCase();
    if (!license || license.length > 128 || !/^[0-9a-f]{64}$/.test(clientHash)) {
      return Response.json({ error: "invalid_activation_request" }, { status: 400, headers: cors });
    }

    const rpc = await fetch(supabaseUrl + "/rest/v1/rpc/cs240_activate_desktop_install_license", {
      method: "POST",
      headers: {
        "apikey": serviceKey,
        "Authorization": "Bearer " + serviceKey,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ p_license: license, p_client_hash: clientHash })
    });
    if (!rpc.ok) {
      return Response.json({ error: "activation_service_unavailable" }, { status: 503, headers: cors });
    }

    const result = await rpc.json();
    if (!result?.success || !result?.activation_token) {
      return Response.json({ error: result?.error || "license_invalid" }, { status: 403, headers: cors });
    }
    return Response.json({
      success: true,
      activation_token: result.activation_token,
      expires_at: result.expires_at
    }, { headers: { ...cors, "Cache-Control": "no-store" } });
  } catch {
    return Response.json({ error: "invalid_request" }, { status: 400, headers: cors });
  }
});

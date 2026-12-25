// OAuth 2.0 authorization-code + PKCE + DCR for 240 Control System AI access.
// Separate from cs240-api and from the app interface. The issued access token is
// the existing permanent, read-only ai_access_tokens credential (revocable in
// Ajustes). Secrets are generated here and only hashes reach the database RPCs.

const ALLOWED_SCOPES = [
  "read:dashboard", "read:catalog", "read:inventory", "read:sales",
  "read:purchases", "read:finance", "read:operations",
];
const ALLOWED_RESOURCES = new Set([
  "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp",
  "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=/mcp",
  "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api",
]);

function esc(value: unknown): string {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c] as string));
}
function hex(bytes: Uint8Array): string {
  return Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("");
}
async function sha256Hex(value: string): Promise<string> {
  return hex(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value))));
}
async function pkceChallenge(verifier: string): Promise<string> {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...digest)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function randomHex(bytes = 32): string {
  return hex(crypto.getRandomValues(new Uint8Array(bytes)));
}
function parseScopes(raw: unknown): string[] {
  const values = Array.isArray(raw) ? raw.map(String) : String(raw ?? "").split(/\s+/);
  const scopes = [...new Set(values.map((s) => s.trim()).filter(Boolean))];
  return scopes.length ? scopes : [...ALLOWED_SCOPES];
}
function validScopes(scopes: string[]): boolean {
  return scopes.length > 0 && scopes.every((s) => ALLOWED_SCOPES.includes(s));
}
function validRedirect(uri: string): boolean {
  try {
    const u = new URL(uri);
    return u.protocol === "https:" ||
      (u.protocol === "http:" && ["localhost", "127.0.0.1"].includes(u.hostname));
  } catch { return false; }
}

async function rpc(name: string, body: Record<string, unknown>): Promise<any> {
  const url = Deno.env.get("SUPABASE_URL");
  const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!url || !key) throw new Error("oauth_not_configured");
  const response = await fetch(`${url}/rest/v1/rpc/${name}`, {
    method: "POST",
    headers: { apikey: key, Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`rpc_${name}_${response.status}`);
  return await response.json();
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store", "Pragma": "no-cache" },
  });
}
function oauthError(error: string, status = 400): Response {
  return json({ error }, status);
}
function page(title: string, body: string, status = 200): Response {
  return new Response(`<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title>
<style>body{font-family:system-ui,sans-serif;margin:0;background:#0f172a;color:#e2e8f0;display:grid;place-items:center;min-height:100vh}
main{background:#1e293b;max-width:480px;width:calc(100% - 32px);padding:28px;border-radius:16px;box-sizing:border-box}
label{display:block;margin:16px 0 6px}input,select{width:100%;padding:12px;border-radius:8px;border:1px solid #475569;box-sizing:border-box}
button{width:100%;padding:13px;margin-top:20px;border:0;border-radius:8px;background:#2563eb;color:white;font-weight:700;cursor:pointer}
.error{color:#fca5a5}.muted{color:#94a3b8}</style></head><body><main>${body}</main></body></html>`, {
    status,
    headers: {
      "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
      "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
      "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
    },
  });
}

type AuthParams = {
  client_id: string; redirect_uri: string; state: string; code_challenge: string;
  resource: string; scopes: string[];
};
function authParams(source: URLSearchParams | FormData): AuthParams {
  const get = (name: string) => String(source.get(name) ?? "");
  return {
    client_id: get("client_id"), redirect_uri: get("redirect_uri"), state: get("state"),
    code_challenge: get("code_challenge"), resource: get("resource"),
    scopes: parseScopes(get("scope")),
  };
}
async function validateAuth(p: AuthParams): Promise<string | null> {
  if (!p.client_id || !validRedirect(p.redirect_uri) || !/^[A-Za-z0-9_-]{43,128}$/.test(p.code_challenge)) {
    return "invalid_request";
  }
  if (p.resource && !ALLOWED_RESOURCES.has(p.resource)) return "invalid_target";
  if (!validScopes(p.scopes)) return "invalid_scope";
  const client = await rpc("cs240_oauth_get_client", { p_client_id: p.client_id });
  if (!client?.success || !(client.redirect_uris ?? []).includes(p.redirect_uri)) return "invalid_client";
  return null;
}
function hiddenAuth(p: AuthParams): string {
  return [
    ["client_id", p.client_id], ["redirect_uri", p.redirect_uri], ["state", p.state],
    ["code_challenge", p.code_challenge], ["resource", p.resource], ["scope", p.scopes.join(" ")],
  ].map(([name, value]) => `<input type="hidden" name="${name}" value="${esc(value)}">`).join("");
}
function loginPage(p: AuthParams, error = ""): Response {
  return page("Autorizar IA · 240 Control System", `
    <h1>Autorizar acceso IA</h1>
    <p class="muted">Acceso permanente de solo consulta, revocable en Ajustes. Entra con tu negocio ficticio o real y escoge el establecimiento.</p>
    ${error ? `<p class="error">${esc(error)}</p>` : ""}
    <form method="post">${hiddenAuth(p)}<input type="hidden" name="step" value="login">
      <label>Negocio</label><input name="username" autocomplete="username" required>
      <label>Contraseña</label><input name="password" type="password" autocomplete="current-password" required>
      <button type="submit">Continuar</button></form>`, error ? 401 : 200);
}

Deno.serve(async (req: Request) => {
  const url = new URL(req.url);
  const route = url.pathname.split("/").filter(Boolean).at(-1) ?? "";
  try {
    if (route === "register" && req.method === "POST") {
      const body = await req.json().catch(() => null);
      if (!body || !Array.isArray(body.redirect_uris)) return oauthError("invalid_client_metadata");
      const redirectUris = body.redirect_uris.map(String);
      const scopes = parseScopes(body.scope);
      if (!redirectUris.length || redirectUris.length > 5 || !redirectUris.every(validRedirect) || !validScopes(scopes)) {
        return oauthError("invalid_client_metadata");
      }
      if (body.grant_types && !(body.grant_types as string[]).includes("authorization_code")) {
        return oauthError("invalid_client_metadata");
      }
      if (body.token_endpoint_auth_method && body.token_endpoint_auth_method !== "none") {
        return oauthError("invalid_client_metadata");
      }
      const clientId = `cs240_${randomHex(24)}`;
      const result = await rpc("cs240_oauth_register_client", {
        p_client_id: clientId, p_client_name: String(body.client_name ?? "Cliente IA"),
        p_redirect_uris: redirectUris, p_scopes: scopes,
      });
      if (!result?.success) return oauthError("invalid_client_metadata");
      return json({
        client_id: clientId, client_name: String(body.client_name ?? "Cliente IA"),
        redirect_uris: redirectUris, grant_types: ["authorization_code"],
        response_types: ["code"], token_endpoint_auth_method: "none", scope: scopes.join(" "),
      }, 201);
    }

    if (route === "authorize" && req.method === "GET") {
      if (url.searchParams.get("response_type") !== "code" ||
          (url.searchParams.get("code_challenge_method") ?? "S256") !== "S256") {
        return oauthError("unsupported_response_type");
      }
      const p = authParams(url.searchParams);
      const invalid = await validateAuth(p);
      if (invalid) return oauthError(invalid);
      // Supabase rewrites GET text/html to text/plain on the project hostname,
      // so the login form lives on GitHub Pages and posts back here.
      const login = new URL("https://laffitacamargof-create.github.io/240-control-sytem/oauth.html");
      login.search = url.search;
      return new Response(null, {
        status: 302,
        headers: { Location: login.toString(), "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" },
      });
    }

    if (route === "authorize" && req.method === "POST") {
      const form = await req.formData();
      const step = String(form.get("step") ?? "");
      if (step === "login") {
        const p = authParams(form);
        const invalid = await validateAuth(p);
        if (invalid) return oauthError(invalid);
        const login = await rpc("cs240_login_with_password", {
          p_username: String(form.get("username") ?? ""),
          p_password: String(form.get("password") ?? ""),
        });
        if (!login?.access_token) return loginPage(p, "Negocio o contraseña incorrectos.");
        const begun = await rpc("cs240_oauth_begin", {
          p_session_token: login.access_token, p_client_id: p.client_id,
          p_redirect_uri: p.redirect_uri, p_state: p.state,
          p_code_challenge: p.code_challenge, p_resource: p.resource, p_scopes: p.scopes,
        });
        if (!begun?.success) return loginPage(p, "Esa cuenta no puede autorizar una IA.");
        const options = (begun.businesses ?? []).map((b: any) =>
          `<option value="${esc(b.id)}">${esc(b.name)} (${esc(b.code)})</option>`).join("");
        return page("Confirmar IA · 240 Control System", `
          <h1>Confirmar acceso IA</h1>
          <p>${esc(begun.client_name)} podrá consultar, sin editar, el establecimiento escogido. La autorización es permanente hasta revocarla en Ajustes.</p>
          <form method="post"><input type="hidden" name="step" value="consent">
            <input type="hidden" name="pending_id" value="${esc(begun.pending_id)}">
            <label>Establecimiento del negocio</label><select name="business_id" required>${options}</select>
            <button type="submit">Autorizar IA</button></form>`);
      }
      if (step === "consent") {
        const code = randomHex(32);
        const result = await rpc("cs240_oauth_consent", {
          p_pending_id: String(form.get("pending_id") ?? ""),
          p_business_id: String(form.get("business_id") ?? ""),
          p_code_hash: await sha256Hex(code),
        });
        if (!result?.success) return oauthError("invalid_grant");
        const redirect = new URL(result.redirect_uri);
        redirect.searchParams.set("code", code);
        if (result.state) redirect.searchParams.set("state", result.state);
        return new Response(null, {
          status: 302,
          headers: { Location: redirect.toString(), "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" },
        });
      }
      return oauthError("invalid_request");
    }

    if (route === "token" && req.method === "POST") {
      const contentType = req.headers.get("content-type") ?? "";
      const body: Record<string, string> = contentType.includes("application/json")
        ? await req.json().catch(() => ({}))
        : Object.fromEntries([...(await req.formData()).entries()].map(([k, v]) => [k, String(v)]));
      if (body.grant_type !== "authorization_code" || !body.code || !body.client_id ||
          !body.redirect_uri || !body.code_verifier) return oauthError("invalid_request");
      const accessToken = `cs240_ai_${randomHex(32)}`;
      const result = await rpc("cs240_oauth_exchange", {
        p_code_hash: await sha256Hex(body.code), p_client_id: body.client_id,
        p_redirect_uri: body.redirect_uri, p_code_challenge: await pkceChallenge(body.code_verifier),
        p_resource: body.resource ?? "", p_access_token_hash: await sha256Hex(accessToken),
      });
      if (!result?.success) return oauthError("invalid_grant");
      return json({
        access_token: accessToken, token_type: "Bearer",
        scope: (result.scopes ?? []).join(" "),
      });
    }

    if (route === "revoke" && req.method === "POST") {
      const contentType = req.headers.get("content-type") ?? "";
      const body: Record<string, string> = contentType.includes("application/json")
        ? await req.json().catch(() => ({}))
        : Object.fromEntries([...(await req.formData()).entries()].map(([k, v]) => [k, String(v)]));
      if (body.token) {
        await rpc("cs240_oauth_revoke", { p_access_token_hash: await sha256Hex(body.token) });
      }
      return json({});
    }

    return oauthError("not_found", 404);
  } catch {
    return oauthError("server_error", 500);
  }
});

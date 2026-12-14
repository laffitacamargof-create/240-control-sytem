const HF_ORIGIN = "https://francilaffita1027-controlsystem240.hf.space";
const ALLOWED_GITHUB_ORIGIN = "https://laffitacamargof-create.github.io";
const ALLOWED_HF_ORIGIN = "https://francilaffita1027-controlsystem240.hf.space";
function allowedOrigin(origin: string | null): boolean {
  if (!origin) return true;
  try {
    const u = new URL(origin);
    return origin === ALLOWED_GITHUB_ORIGIN ||
      origin === ALLOWED_HF_ORIGIN ||
      (u.protocol === "https:" && (u.hostname === "vercel.app" || u.hostname.endsWith(".vercel.app")));
  } catch { return false; }
}
function cors(origin: string | null): Headers {
  const h = new Headers({
    "Vary": "Origin",
    "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
    "Access-Control-Allow-Headers": "Authorization,Content-Type,apikey,x-client-info,X-CS240-Install-Activation,MCP-Protocol-Version,Mcp-Method,Mcp-Name",
    "Access-Control-Max-Age": "600",
  });
  if (origin && allowedOrigin(origin)) h.set("Access-Control-Allow-Origin", origin);
  return h;
}
Deno.serve(async (req: Request) => {
  const origin = req.headers.get("Origin"), ch = cors(origin);
  const json = (body: unknown, status: number) =>
    new Response(JSON.stringify(body), { status, headers: { ...Object.fromEntries(ch), "Content-Type": "application/json", "Cache-Control": "no-store" } });
  if (!allowedOrigin(origin)) return json({ detail: "Origen no autorizado." }, 403);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: ch });
  const incoming = new URL(req.url);
  const path = incoming.searchParams.get("path") ?? "";
  if (!(path.startsWith("/api/") || path === "/mcp") || path.includes("..") || path.includes("\\") || path.length > 1024) return json({ detail: "Ruta API no permitida." }, 404);
  const method = req.method.toUpperCase();
  if (!["GET","POST","PUT","PATCH","DELETE"].includes(method)) return json({ detail: "Método no permitido." }, 405);

  // License activation is handled directly by Supabase with the service-role
  // credential. The plaintext license never reaches the private HF Space.
  const isLicense = path.split("?")[0] === "/api/desktop/license/activate" && method === "POST";
  if (isLicense) {
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    if (!serviceRoleKey || !supabaseUrl) return json({ detail: "El servicio de licencias no está configurado." }, 503);
    let payload: { license?: unknown };
    try { payload = await req.json(); }
    catch { return json({ detail: "Solicitud de licencia no válida." }, 400); }
    const license = typeof payload?.license === "string" ? payload.license : "";
    const forwardedFor = req.headers.get("x-forwarded-for") ?? "";
    const forwardedIp = forwardedFor.split(",").map(value => value.trim()).filter(Boolean).at(-1);
    const clientIp = req.headers.get("cf-connecting-ip") ?? req.headers.get("x-real-ip") ?? forwardedIp ?? "unknown";
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(clientIp));
    const clientHash = Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, "0")).join("");
    try {
      const verification = await fetch(supabaseUrl + "/rest/v1/rpc/cs240_activate_desktop_install_license", {
        method: "POST",
        headers: {
          "apikey": serviceRoleKey,
          "Authorization": "Bearer " + serviceRoleKey,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ p_license: license, p_client_hash: clientHash }),
      });
      if (!verification.ok) return json({ detail: "No se pudo verificar la licencia en la nube." }, 502);
      const result = await verification.json();
      if (!result.success) {
        const status = result.error === "license_rate_limited" ? 429 : 403;
        return json({ detail: result.error === "license_rate_limited"
          ? "Demasiados intentos. Espera 15 minutos antes de volver a activar."
          : "Licencia de instalación incorrecta o no disponible." }, status);
      }
      return json(result, 200);
    } catch {
      return json({ detail: "No se pudo conectar con el servicio de licencias." }, 502);
    }
  }

  const hfToken = Deno.env.get("HF_SPACE_TOKEN");
  if (!hfToken) return json({ detail: "Falta configurar el secreto HF_SPACE_TOKEN en Supabase." }, 503);

  const cleanPath = path.split("?")[0];
  const isLogin = ["/api/auth/login","/api/platform/login"].includes(cleanPath) && method === "POST";
  const isInstallerProvisioning = [
    "/api/desktop/provision/chains",
    "/api/desktop/provision/chains/verify",
    "/api/desktop/provision/business",
    "/api/desktop/provision/recover-password",
    // Alta automatica del sincronizador: la autoriza la licencia general
    // (token de activacion), sin sesion de plataforma. Generico y
    // reutilizable para cualquier cadena/negocio futuro.
    "/api/desktop/onboard/chains",
    "/api/desktop/onboard",
  ].includes(cleanPath) && ["GET","POST"].includes(method);
  const isDesktopSync = cleanPath === "/api/desktop/sync" && method === "POST";
  if ((isInstallerProvisioning || isDesktopSync) && !req.headers.get("X-CS240-Install-Activation")) {
    return json({ detail: "Se requiere una licencia de instalación verificada." }, 401);
  }
  const isHealth = path.split("?")[0] === "/api/health" && method === "GET";
  const userBearer = req.headers.get("Authorization") ?? "";
  if (!isLogin && !isHealth && !isInstallerProvisioning && !/^Bearer\s+\S+$/i.test(userBearer)) return json({ detail: "Se requiere una sesión válida." }, 401);

  const target = new URL(HF_ORIGIN + path);
  const headers = new Headers({ "Authorization": "Bearer " + hfToken, "Accept": req.headers.get("Accept") ?? "application/json" });
  const contentType = req.headers.get("Content-Type");
  if (contentType) headers.set("Content-Type", contentType);
  for (const name of ["MCP-Protocol-Version","Mcp-Method","Mcp-Name","X-Content-SHA256"]) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  if (isDesktopSync || (!isLogin && !isHealth && !isInstallerProvisioning)) headers.set("X-CS240-User-Authorization", userBearer);
  const installActivation = req.headers.get("X-CS240-Install-Activation");
  if (installActivation) headers.set("X-CS240-Install-Activation", installActivation);

  try {
    const body = ["GET","DELETE"].includes(method) ? undefined : await req.arrayBuffer();
    const upstream = await fetch(target, { method, headers, body, redirect: "manual" });
    const out = new Headers(ch);
    out.set("Content-Type", upstream.headers.get("Content-Type") ?? "application/json");
    out.set("Cache-Control", "no-store");
    return new Response(upstream.body, { status: upstream.status, headers: out });
  } catch {
    return json({ detail: "No se pudo conectar con el backend privado." }, 502);
  }
});

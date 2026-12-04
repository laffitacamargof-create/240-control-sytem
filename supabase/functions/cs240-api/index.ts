const HF_ORIGIN = "https://francilaffita1027-controlsystem240.hf.space";
const ALLOWED_GITHUB_ORIGIN = "https://laffitacamargof-create.github.io";
function allowedOrigin(origin: string | null): boolean {
  if (!origin) return true;
  try {
    const u = new URL(origin);
    return origin === ALLOWED_GITHUB_ORIGIN ||
      (u.protocol === "https:" && (u.hostname === "vercel.app" || u.hostname.endsWith(".vercel.app")));
  } catch { return false; }
}
function cors(origin: string | null): Headers {
  const h = new Headers({
    "Vary": "Origin",
    "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
    "Access-Control-Allow-Headers": "Authorization,Content-Type,x-cs240-integration-key,x-cs240-business-id",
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
  const hfToken = Deno.env.get("HF_SPACE_TOKEN");
  if (!hfToken) return json({ detail: "Falta configurar el secreto HF_SPACE_TOKEN en Supabase." }, 503);

  const incoming = new URL(req.url);
  const path = incoming.searchParams.get("path") ?? "";
  const integrationPath = path === "/mcp" || path.startsWith("/external/v1/read/");
  if (!(path.startsWith("/api/") || integrationPath) || path.includes("..") || path.includes("\\") || path.length > 1024) return json({ detail: "Ruta API no permitida." }, 404);
  const method = req.method.toUpperCase();
  if (!["GET", "POST", "PUT", "PATCH", "DELETE"].includes(method)) return json({ detail: "Método no permitido." }, 405);

  const isLogin = path.split("?")[0] === "/api/auth/login" && method === "POST";
  const isHealth = path.split("?")[0] === "/api/health" && method === "GET";
  const isIntegration = integrationPath;
  const userBearer = req.headers.get("Authorization") ?? "";
  if (!isLogin && !isHealth && !isIntegration && !/^Bearer\s+\S+$/i.test(userBearer)) return json({ detail: "Se requiere una sesión válida." }, 401);

  const target = new URL(HF_ORIGIN + path);
  const headers = new Headers({ "Authorization": "Bearer " + hfToken, "Accept": req.headers.get("Accept") ?? "application/json" });
  const contentType = req.headers.get("Content-Type");
  if (contentType) headers.set("Content-Type", contentType);
  if (!isLogin && !isHealth && !isIntegration) {
    headers.set("X-CS240-User-Authorization", userBearer);
    const requestedBusiness = req.headers.get("x-cs240-business-id");
    if (requestedBusiness) headers.set("x-cs240-business-id", requestedBusiness);
  }
  if (isIntegration) {
    const integrationKey = req.headers.get("x-cs240-integration-key");
    const businessId = req.headers.get("x-cs240-business-id");
    if (!integrationKey || !businessId) return json({ detail: "Faltan las credenciales de integración autorizadas." }, 401);
    headers.set("x-cs240-integration-key", integrationKey);
    headers.set("x-cs240-business-id", businessId);
  }

  try {
    const body = ["GET", "DELETE"].includes(method) ? undefined : await req.arrayBuffer();
    const upstream = await fetch(target, { method, headers, body, redirect: "manual" });

    // Persist the original Access file in a private, per-business Supabase Storage path.
    // The backend first validates/imports it and saves the SQLite snapshot; only then
    // is the raw source file promoted to durable private storage.
    if (method === "POST" && path.split("?")[0] === "/api/local/database/import" && upstream.ok) {
      const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
      const supabaseUrl = (Deno.env.get("SUPABASE_URL") ?? "https://mpejkdzuofwsbdjitonr.supabase.co").replace(/\/$/, "");
      const sessionToken = userBearer.replace(/^Bearer\s+/i, "").trim();
      if (!serviceKey || !sessionToken || !body) {
        return json({ detail: "Falta configurar el almacenamiento privado para la sincronización local." }, 503);
      }
      const businessResponse = await fetch(supabaseUrl + "/rest/v1/rpc/cs240_current_business_id", {
        method: "POST",
        headers: {
          "apikey": serviceKey,
          "Authorization": "Bearer " + serviceKey,
          "Content-Type": "application/json",
          "x-cs240-session": sessionToken
        },
        body: "{}"
      });
      if (!businessResponse.ok) return json({ detail: "No se pudo resolver el negocio autorizado para almacenar su base de datos." }, 502);
      const businessId = await businessResponse.json();
      if (typeof businessId !== "string" || !businessId) return json({ detail: "La sesión no tiene un negocio seleccionado." }, 409);
      const storageResponse = await fetch(
        supabaseUrl + "/storage/v1/object/cs240-business-data/" + businessId + "/data.CAB",
        {
          method: "POST",
          headers: {
            "apikey": serviceKey,
            "Authorization": "Bearer " + serviceKey,
            "Content-Type": "application/octet-stream",
            "x-upsert": "true"
          },
          body
        }
      );
      if (!storageResponse.ok) {
        const detail = (await storageResponse.text()).slice(0, 400);
        return json({ detail: "La importación funcionó, pero no se pudo guardar el data.CAB privado: " + detail }, 502);
      }
    }

    const out = new Headers(ch);
    out.set("Content-Type", upstream.headers.get("Content-Type") ?? "application/json");
    out.set("Cache-Control", "no-store");
    return new Response(upstream.body, { status: upstream.status, headers: out });
  } catch {
    return json({ detail: "No se pudo conectar con el backend privado." }, 502);
  }
});
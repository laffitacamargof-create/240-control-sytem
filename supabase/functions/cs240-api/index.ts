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


  // Alta automatica del sincronizador, directa contra Supabase: la licencia
  // general (token de activacion) autoriza listar negocios y la transaccion
  // atomica que crea negocio/establecimiento/token. Generico y reutilizable para
  // cualquier alta futura, sin migraciones por usuario.
  const cleanPath = path.split("?")[0];
  const isOnboardChains = cleanPath === "/api/desktop/onboard/chains" && method === "GET";
  const isOnboard = cleanPath === "/api/desktop/onboard" && method === "POST";
  if (isOnboardChains || isOnboard) {
    const activation = req.headers.get("X-CS240-Install-Activation") ?? "";
    if (activation.length < 32) return json({ detail: "Falta la activación de la licencia general." }, 401);
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    if (!serviceRoleKey || !supabaseUrl) return json({ detail: "El servicio de alta no está configurado." }, 503);
    let rpcBody: Record<string, unknown> = { p_activation_token: activation };
    let rpcName = "cs240_desktop_list_chains";
    if (isOnboard) {
      let payload: Record<string, unknown>;
      try { payload = await req.json(); }
      catch { return json({ detail: "Solicitud de alta no válida." }, 400); }
      const mode = String(payload?.mode ?? "");
      if (mode !== "existing" && mode !== "new") return json({ detail: "Modo de alta no válido." }, 400);
      if (mode === "existing" && !payload?.chain_id) return json({ detail: "Escoge el negocio existente." }, 400);
      if (mode === "new" && String(payload?.chain_name ?? "").trim().length < 2) return json({ detail: "Escribe el nombre del negocio nuevo." }, 400);
      rpcName = "cs240_desktop_onboard_license";
      rpcBody = {
        p_activation_token: activation,
        p_mode: mode,
        p_chain_id: payload?.chain_id ?? null,
        p_chain_name: String(payload?.chain_name ?? "").trim(),
        p_business_name: String(payload?.business_name ?? "").trim(),
        p_business_code: String(payload?.business_code ?? "").trim(),
        p_label: String(payload?.label ?? "240Sync desktop"),
        p_chain_password: String(payload?.chain_password ?? ""),
      };
    }
    try {
      const rpc = await fetch(supabaseUrl + "/rest/v1/rpc/" + rpcName, {
        method: "POST",
        headers: {
          "apikey": serviceRoleKey,
          "Authorization": "Bearer " + serviceRoleKey,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(rpcBody),
      });
      if (!rpc.ok) return json({ detail: "No se pudo completar el alta en el servidor." }, 502);
      const result = await rpc.json();
      if (result?.error) {
        // No enmascarar todo como licencia: la licencia ya se verifico en la
        // pantalla 1; un error aqui suele ser la contrasena del negocio o un
        // nombre ya creado, y decir "licencia no valida" hace reintentar mal.
        const errors: Record<string, [string, number]> = {
          desktop_install_license_invalid: ["Licencia o activación no válida. Vuelve a la pantalla 1 y verifica la licencia general.", 403],
          chain_password_invalid: ["Contraseña del negocio incorrecta. La licencia sí es válida: escribe la contraseña con la que se creó ese negocio existente.", 403],
          chain_name_already_exists: ["Ese negocio ya existe y la contraseña no coincide con la suya. Escógelo en «Escoger un negocio existente» con su contraseña original, o crea el negocio con otro nombre.", 409],
          invalid_chain_password: ["La contraseña del negocio debe tener al menos 8 caracteres.", 400],
          invalid_chain_name: ["Escribe el nombre del negocio nuevo.", 400],
          invalid_business_fields: ["Revisa el nombre del establecimiento del negocio.", 400],
          chain_required: ["Escoge el negocio existente de la lista.", 400],
          chain_not_found: ["El negocio escogido ya no existe. Actualiza la lista y escoge otro.", 404],
          invalid_onboarding_mode: ["Modo de alta no válido.", 400],
          duplicate_chain_or_business_identifier: ["Ya existe un negocio o establecimiento con ese identificador. Prueba con otro nombre.", 409],
          desktop_activation_business_missing: ["La activación anterior quedó incompleta. Vuelve a verificar la licencia en la pantalla 1.", 409],
          desktop_activation_chain_missing: ["La activación anterior quedó incompleta. Vuelve a verificar la licencia en la pantalla 1.", 409],
        };
        const [detail, status] = errors[String(result.error)] ??
          ["No se pudo completar el alta en el servidor (" + String(result.error) + ").", 400];
        return json({ detail, error: String(result.error) }, status);
      }
      return json(result, 200);
    } catch {
      return json({ detail: "No se pudo conectar con el servicio de alta." }, 502);
    }
  }

  // Contrasena local del negocio: el residente (token de sincronizacion
  // + activacion de licencia) recoge la version vigente o sube la suya si
  // el negocio aun no tiene. Solo viajan salt/hash PBKDF2, nunca texto.
  const isLocalPassword = ["/api/desktop/local-password/get", "/api/desktop/local-password/set-if-missing"].includes(cleanPath) && method === "POST";
  if (isLocalPassword) {
    const activation = req.headers.get("X-CS240-Install-Activation") ?? "";
    const syncToken = (req.headers.get("Authorization") ?? "").replace(/^Bearer\s+/i, "");
    if (activation.length < 32 || syncToken.length < 32) return json({ detail: "Falta la activación o el token de sincronización." }, 401);
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    if (!serviceRoleKey || !supabaseUrl) return json({ detail: "El servicio no está configurado." }, 503);
    let payload: Record<string, unknown> = {};
    try { payload = await req.json(); } catch { payload = {}; }
    const rpcName = cleanPath.endsWith("get") ? "cs240_desktop_get_local_password" : "cs240_desktop_set_local_password_if_missing";
    const rpcBody: Record<string, unknown> = { p_token: syncToken, p_activation_token: activation };
    if (rpcName.endsWith("if_missing")) {
      rpcBody.p_salt = String(payload?.salt ?? "");
      rpcBody.p_hash = String(payload?.hash ?? "");
      rpcBody.p_iterations = Number(payload?.iterations ?? 0);
    }
    try {
      const rpc = await fetch(supabaseUrl + "/rest/v1/rpc/" + rpcName, {
        method: "POST",
        headers: { "apikey": serviceRoleKey, "Authorization": "Bearer " + serviceRoleKey, "Content-Type": "application/json" },
        body: JSON.stringify(rpcBody),
      });
      if (!rpc.ok) return json({ detail: "No se pudo consultar la contraseña local." }, 502);
      const result = await rpc.json();
      if (result?.error) return json({ detail: "Token o activación no válidos.", error: String(result.error) }, 403);
      return json(result, 200);
    } catch {
      return json({ detail: "No se pudo conectar con el servicio." }, 502);
    }
  }

  // Continuidad por token (0.3.9): pegar el token del establecimiento ya
  // creado en otra computadora, sin crear negocio/establecimiento nuevos.
  if (cleanPath === "/api/desktop/adopt-token" && method === "POST") {
    const activation = req.headers.get("X-CS240-Install-Activation") ?? "";
    if (activation.length < 32) return json({ detail: "Falta la activación de la licencia general." }, 401);
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    if (!serviceRoleKey || !supabaseUrl) return json({ detail: "El servicio no está configurado." }, 503);
    let payload: Record<string, unknown>;
    try { payload = await req.json(); }
    catch { return json({ detail: "Solicitud no válida." }, 400); }
    try {
      const rpc = await fetch(supabaseUrl + "/rest/v1/rpc/cs240_desktop_adopt_token", {
        method: "POST",
        headers: { "apikey": serviceRoleKey, "Authorization": "Bearer " + serviceRoleKey, "Content-Type": "application/json" },
        body: JSON.stringify({ p_activation_token: activation, p_sync_token: String(payload?.sync_token ?? "").trim() }),
      });
      if (!rpc.ok) return json({ detail: "No se pudo verificar el token en el servidor." }, 502);
      const result = await rpc.json();
      if (result?.error) {
        const errors: Record<string, [string, number]> = {
          desktop_sync_token_invalid: ["Ese token no es válido o fue revocado. Cópialo completo desde el administrador de escritorio (debajo de la dirección) o genera uno en el panel de control.", 403],
          desktop_install_license_invalid: ["Licencia o activación no válida. Vuelve a la pantalla 1 y verifica la licencia general.", 403],
          desktop_install_license_wrong_business: ["Esta activación ya quedó vinculada a otro establecimiento. Verifica la licencia otra vez en la pantalla 1.", 409],
          business_inactive: ["Ese establecimiento está desactivado en el panel de control.", 409],
          chain_inactive: ["Ese negocio está desactivado en el panel de control.", 409],
        };
        const [detail, status] = errors[String(result.error)] ?? ["No se pudo continuar con ese token.", 400];
        return json({ detail, error: String(result.error) }, status);
      }
      return json(result, 200);
    } catch {
      return json({ detail: "No se pudo conectar con el servicio." }, 502);
    }
  }

  const hfToken = Deno.env.get("HF_SPACE_TOKEN");
  if (!hfToken) return json({ detail: "Falta configurar el secreto HF_SPACE_TOKEN en Supabase." }, 503);

  const isLogin = ["/api/auth/login","/api/platform/login"].includes(cleanPath) && method === "POST";
  const isInstallerProvisioning = [
    "/api/desktop/provision/chains",
    "/api/desktop/provision/chains/verify",
    "/api/desktop/provision/business",
    "/api/desktop/provision/recover-password",
    // Alta automatica del sincronizador: la autoriza la licencia general
    // (token de activacion), sin sesion de plataforma. Generico y
    // reutilizable para cualquier negocio/establecimiento futuro.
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

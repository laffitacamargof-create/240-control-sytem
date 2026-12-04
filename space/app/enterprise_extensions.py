"""Per-business UI extensions, read-only API keys and MCP transport.

The business database and its UI package are separate files under the same
business directory. UI packages are versioned and never execute arbitrary code.
"""
from __future__ import annotations
import gzip, hashlib, json, os, secrets, sqlite3, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

router = APIRouter()
DATA_DIR = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data"))
SAFE_TABLES = {
    "Productos": "legacy__Productos",
    "Departamentos": "legacy__Departamentos",
    "Ventas": "legacy__Ventas",
    "Ventas_Detalle": "legacy__Ventas_Detalle",
    "Compras": "legacy__Compras",
    "Compras_Detalle": "legacy__Compras_Detalle",
    "CartasTecnicas": "legacy__CartasTecnicas",
    "POS": "legacy__POS",
}
SENSITIVE = {"Usuarios", "Config", "app_sessions", "web_sessions"}

def _business_id(request: Request) -> str:
    user = getattr(request.state, "current_user", None) or {}
    value = str(user.get("selected_business_id") or "")
    if not value or any(x in value for x in ("/", "\\", "..")):
        raise HTTPException(409, "Seleccione un negocio válido.")
    return value

def _db_path(request: Request) -> Path:
    return DATA_DIR / "businesses" / _business_id(request) / "controlsystem240.sqlite3"

def _open(request: Request):
    path = _db_path(request)
    if not path.is_file():
        raise HTTPException(404, "Base de datos del negocio no inicializada.")
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con

def _init_keys(con):
    con.execute("""CREATE TABLE IF NOT EXISTS cs240_external_clients(
      token_hash TEXT PRIMARY KEY, client_name TEXT NOT NULL,
      scopes TEXT NOT NULL, created_at TEXT NOT NULL,
      expires_at TEXT, last_used_at TEXT,
      revoked INTEGER NOT NULL DEFAULT 0)""")
    columns = {row[1] for row in con.execute("PRAGMA table_info(cs240_external_clients)")}
    if "expires_at" not in columns:
        con.execute("ALTER TABLE cs240_external_clients ADD COLUMN expires_at TEXT")
        con.execute("UPDATE cs240_external_clients SET expires_at=datetime(created_at, '+90 days') WHERE expires_at IS NULL")
    if "last_used_at" not in columns:
        con.execute("ALTER TABLE cs240_external_clients ADD COLUMN last_used_at TEXT")
    con.execute("""CREATE TABLE IF NOT EXISTS cs240_integration_audit(
      id INTEGER PRIMARY KEY AUTOINCREMENT, client_id TEXT NOT NULL,
      resource TEXT NOT NULL, requested_at TEXT NOT NULL)""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_cs240_integration_audit_time ON cs240_integration_audit(client_id,requested_at)")
    con.commit()

class UIConfig(BaseModel):
    name: str = Field(default="Interfaz personalizada", min_length=1, max_length=80)
    version: str = Field(default="1.0.0", max_length=30)
    theme: dict[str, str] = Field(default_factory=dict)
    layout: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    enabled_modules: list[str] = Field(default_factory=list, max_length=100)
    custom_fields: list[dict[str, Any]] = Field(default_factory=list, max_length=100)

class ClientGrant(BaseModel):
    client_name: str = Field(min_length=2, max_length=100)
    scopes: list[str] = Field(default_factory=lambda: ["read:catalog","read:sales"])
    expires_in_days: int = Field(default=90, ge=1, le=365)

def _save_hf(path: Path, relpath: str):
    token = os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_CUSTOM_UI_REPO", "")
    if not token or not repo:
        return {"persisted": False, "storage": "local", "warning": "Configura HF_TOKEN y CS240_CUSTOM_UI_REPO para persistencia duradera."}
    try:
        from huggingface_hub import HfApi
        HfApi(token=token).upload_file(
            path_or_fileobj=str(path), path_in_repo=relpath,
            repo_id=repo, repo_type="dataset",
            commit_message="Save per-business custom interface"
        )
        return {"persisted": True, "storage": "huggingface-private-dataset"}
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la interfaz en el almacenamiento privado: " + type(exc).__name__)

def archive_business_file_to_hf(business_id: str, source: Path):
    """Store the raw Access file in the same private per-business HF dataset as its UI."""
    token = os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_CUSTOM_UI_REPO", "")
    if not token or not repo:
        return {"persisted": False, "storage": "not-configured",
                "warning": "Falta HF_TOKEN o CS240_CUSTOM_UI_REPO en los secretos/variables del Space."}
    try:
        from huggingface_hub import HfApi
        HfApi(token=token).upload_file(
            path_or_fileobj=str(source),
            path_in_repo=f"businesses/{business_id}/data.CAB",
            repo_id=repo, repo_type="dataset",
            commit_message=f"Archive Access database for business {business_id}"
        )
        return {"persisted": True, "storage": "huggingface-private-dataset"}
    except Exception as exc:
        return {"persisted": False, "storage": "upload-failed", "warning": type(exc).__name__}

def _load_hf(relpath: str, target: Path):
    token = os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_CUSTOM_UI_REPO", "")
    if not token or not repo:
        return False
    try:
        from huggingface_hub import hf_hub_download
        source = hf_hub_download(repo_id=repo, repo_type="dataset", filename=relpath, token=token)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(source).read_bytes())
        return True
    except Exception:
        return False

def restore_business_file_from_hf(business_id: str, target: Path) -> bool:
    return _load_hf(f"businesses/{business_id}/data.CAB", target)

def archive_business_database_to_hf(business_id: str, source: Path):
    """Publish a consistent, scrubbed, compressed SQLite snapshot per business.

    Versioned objects are uploaded before the manifest; an interrupted upload leaves
    the previous manifest valid. Authentication sessions and Access user/config
    tables are never included in the cloud business snapshot.
    """
    token = os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_CUSTOM_UI_REPO", "")
    if not token or not repo:
        return {"persisted": False, "storage": "not-configured"}
    if not business_id or any(x in business_id for x in ("/", "\\\\", "..")):
        raise ValueError("Identificador de negocio no válido.")
    source = Path(source)
    if not source.is_file():
        return {"persisted": False, "storage": "missing-source"}
    work = Path(tempfile.mkdtemp(prefix="cs240-snapshot-"))
    try:
        clean_db = work / "snapshot.sqlite3"
        src = sqlite3.connect(source)
        dst = sqlite3.connect(clean_db)
        try:
            src.backup(dst)
            for table in ("web_sessions", "legacy__Usuarios", "legacy__Config"):
                exists = dst.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
                if exists:
                    quoted = '"' + table.replace('"', '""') + '"'
                    dst.execute(f"DROP TABLE {quoted}")
            dst.commit()
        finally:
            dst.close()
            src.close()
        compressed = work / "snapshot.sqlite3.gz"
        with clean_db.open("rb") as input_file, compressed.open("wb") as output_file:
            with gzip.GzipFile(fileobj=output_file, mode="wb", compresslevel=6, mtime=0) as gz:
                while True:
                    chunk = input_file.read(1024 * 1024)
                    if not chunk:
                        break
                    gz.write(chunk)
        digest = hashlib.sha256(compressed.read_bytes()).hexdigest()
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        object_path = f"businesses/{business_id}/database/{stamp}-{digest[:16]}.sqlite3.gz"
        manifest = {
            "business_id": business_id, "path": object_path, "sha256": digest,
            "size_bytes": compressed.stat().st_size, "created_at": datetime.now(timezone.utc).isoformat(),
            "format": "sqlite3+gzip", "version": 1
        }
        from huggingface_hub import HfApi
        api = HfApi(token=token)
        api.upload_file(path_or_fileobj=str(compressed), path_in_repo=object_path,
                        repo_id=repo, repo_type="dataset",
                        commit_message=f"Save isolated database snapshot for {business_id}")
        manifest_file = work / "snapshot-manifest.json"
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        api.upload_file(path_or_fileobj=str(manifest_file),
                        path_in_repo=f"businesses/{business_id}/database/manifest.json",
                        repo_id=repo, repo_type="dataset",
                        commit_message=f"Publish database snapshot manifest for {business_id}")
        return {"persisted": True, "storage": "huggingface-private-dataset",
                "sha256": digest, "size_bytes": manifest["size_bytes"], "path": object_path}
    except Exception as exc:
        return {"persisted": False, "storage": "upload-failed", "warning": type(exc).__name__}
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)


def restore_business_database_from_hf(business_id: str, target: Path) -> bool:
    """Restore only the selected business' last verified SQLite snapshot."""
    token = os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_CUSTOM_UI_REPO", "")
    if not token or not repo or not business_id:
        return False
    if any(x in business_id for x in ("/", "\\\\", "..")):
        return False
    work = Path(tempfile.mkdtemp(prefix="cs240-restore-"))
    try:
        from huggingface_hub import hf_hub_download
        manifest_path = hf_hub_download(
            repo_id=repo, repo_type="dataset",
            filename=f"businesses/{business_id}/database/manifest.json", token=token
        )
        manifest = json.loads(Path(manifest_path).read_text("utf-8"))
        expected_prefix = f"businesses/{business_id}/database/"
        object_path = str(manifest.get("path", ""))
        if manifest.get("business_id") != business_id or not object_path.startswith(expected_prefix):
            return False
        compressed_path = hf_hub_download(repo_id=repo, repo_type="dataset",
                                           filename=object_path, token=token)
        compressed = Path(compressed_path).read_bytes()
        if hashlib.sha256(compressed).hexdigest() != manifest.get("sha256"):
            raise ValueError("El snapshot no supera la verificación SHA-256.")
        raw = gzip.decompress(compressed)
        candidate = work / "restored.sqlite3"
        candidate.write_bytes(raw)
        check = sqlite3.connect(candidate)
        try:
            check.execute("PRAGMA quick_check").fetchone()
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("La base restaurada no supera integrity_check.")
        finally:
            check.close()
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_target = target.with_suffix(".restore.tmp")
        temp_target.write_bytes(raw)
        temp_target.replace(target)
        return True
    except Exception:
        return False
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)

def _ui_path(request: Request) -> Path:
    return DATA_DIR / "businesses" / _business_id(request) / "interface" / "manifest.json"

@router.get("/api/business/interface")
def get_interface(request: Request):
    path = _ui_path(request)
    if not path.exists():
        _load_hf(f"businesses/{_business_id(request)}/interface/manifest.json", path)
    if path.exists():
        try:
            config = json.loads(path.read_text("utf-8"))
            if config.get("disabled") is True:
                return {"mode":"default","source":"github"}
            return {"mode":"custom","config":config}
        except Exception:
            raise HTTPException(409, "La interfaz personalizada está dañada; desactívela para volver a la interfaz estándar.")
    return {"mode":"default","source":"github"}

@router.put("/api/business/interface")
def put_interface(payload: UIConfig, request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador autorizado del negocio puede personalizar la interfaz.")
    path = _ui_path(request)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = payload.model_dump()
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(content, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
    temp.replace(path)
    result = _save_hf(path, f"businesses/{_business_id(request)}/interface/manifest.json")
    return {"success":True,"mode":"custom","business_id":_business_id(request),**result}

@router.delete("/api/business/interface")
def delete_interface(request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador autorizado puede restaurar la interfaz estándar.")
    path = _ui_path(request)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"disabled":True,"version":"1"}), encoding="utf-8")
    result = _save_hf(path, f"businesses/{_business_id(request)}/interface/manifest.json")
    return {"success":True,"mode":"default","source":"github",**result}

@router.post("/api/integrations/clients")
def create_client_grant(payload: ClientGrant, request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "La autorización de integraciones requiere administrador.")
    allowed = {"read:catalog","read:sales","read:inventory","read:reports","read:legacy"}
    if not payload.scopes or not set(payload.scopes).issubset(allowed):
        raise HTTPException(400, "Permisos no válidos. Solo se admiten permisos de lectura.")
    token = "cs240_ro_" + secrets.token_urlsafe(36)
    digest = hashlib.sha256(token.encode()).hexdigest()
    con = _open(request)
    try:
        _init_keys(con)
        created = datetime.now(timezone.utc)
        from datetime import timedelta
        expires = created + timedelta(days=payload.expires_in_days)
        con.execute("""INSERT INTO cs240_external_clients
          (token_hash,client_name,scopes,created_at,expires_at)
          VALUES(?,?,?,?,?)""",
          (digest,payload.client_name,json.dumps(payload.scopes),
           created.isoformat(),expires.isoformat()))
        con.commit()
    finally:
        con.close()
    return {"client_name":payload.client_name,"access_token":token,"scopes":payload.scopes,
            "created_at":created.isoformat(),"expires_at":expires.isoformat(),
            "warning":"Copia esta clave ahora; no volverá a mostrarse."}

def _external_auth(request: Request, required: str | None):
    token = request.headers.get("x-cs240-integration-key", "").strip()
    if not token.startswith("cs240_ro_"):
        raise HTTPException(401,"Se requiere una clave de integración autorizada.")
    con = _open(request)
    try:
        _init_keys(con)
        digest = hashlib.sha256(token.encode()).hexdigest()
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        row = con.execute("""SELECT * FROM cs240_external_clients
          WHERE token_hash=? AND revoked=0 AND (expires_at IS NULL OR expires_at>?)""",
          (digest,now)).fetchone()
        if not row:
            raise HTTPException(401,"Clave revocada, caducada o inválida.")
        scopes = set(json.loads(row["scopes"]))
        if required and required not in scopes and "read:legacy" not in scopes:
            raise HTTPException(403,"El cliente no tiene autorización para esta lectura.")
        from datetime import timedelta
        client_id = digest[:16]
        recent = con.execute("""SELECT COUNT(*) FROM cs240_integration_audit
          WHERE client_id=? AND requested_at>?""",
          (client_id,(now_dt-timedelta(minutes=1)).isoformat())).fetchone()[0]
        if recent >= 120:
            raise HTTPException(429,"Límite de 120 solicitudes por minuto alcanzado.")
        con.execute("UPDATE cs240_external_clients SET last_used_at=? WHERE token_hash=?",(now,digest))
        con.execute("INSERT INTO cs240_integration_audit(client_id,resource,requested_at) VALUES(?,?,?)",
                    (client_id,request.url.path,now))
        con.commit()
        return con, row["client_name"]
    except Exception:
        con.close()
        raise

@router.get("/external/v1/read/{resource}")
@router.get("/api/integrations/read/{resource}")
def general_read(resource: str, request: Request, limit: int = 100, offset: int = 0):
    if not getattr(request.state, "current_user", None):
        business_id = request.headers.get("x-cs240-business-id", "").strip()
        if not business_id or any(x in business_id for x in ("/", "\\\\", "..")):
            raise HTTPException(400, "Falta x-cs240-business-id válido.")
        request.state.current_user = {"selected_business_id": business_id, "admin": False}
    scope_map = {"catalog":"read:catalog","sales":"read:sales","inventory":"read:inventory","reports":"read:reports"}
    if resource not in scope_map:
        raise HTTPException(404,"Recurso de lectura no disponible.")
    con, client = _external_auth(request, scope_map[resource])
    try:
        table_map = {
          "catalog": ("legacy__Productos", "Codigo"),
          "sales": ("legacy__Ventas", "IdVenta"),
          "inventory": ("legacy__Productos", "Codigo"),
          "reports": ("legacy__POS", "IdVenta"),
        }
        table, order_col = table_map[resource]
        exists = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
        if not exists:
            return {"resource":resource,"items":[],"total":0,"client":client}
        safe_limit=max(1,min(limit,250)); safe_offset=max(0,offset)
        quoted='"'+table.replace('"','""')+'"'
        rows=con.execute(f'SELECT * FROM {quoted} ORDER BY "{order_col}" DESC LIMIT ? OFFSET ?',
                         (safe_limit,safe_offset)).fetchall()
        total=con.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
        return {"resource":resource,"items":[dict(x) for x in rows],"total":total,
                "limit":safe_limit,"offset":safe_offset,"client":client,"read_only":True}
    finally:
        con.close()

def _mcp_tools():
    return [
      {"name":"list_resources","description":"Lista recursos empresariales de solo lectura autorizados para este negocio.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
      {"name":"read_resource","description":"Lee catálogo, ventas, inventario o informes dentro de los permisos concedidos.","inputSchema":{"type":"object","properties":{"resource":{"type":"string","enum":["catalog","sales","inventory","reports"]},"limit":{"type":"integer","minimum":1,"maximum":250},"offset":{"type":"integer","minimum":0}},"required":["resource"],"additionalProperties":False}}
    ]

@router.post("/mcp")
async def mcp_endpoint(request: Request):
    body = await request.json()
    method = body.get("method")
    if method == "tools/call":
        business_id = request.headers.get("x-cs240-business-id", "").strip()
        if not business_id or "/" in business_id or "\\\\" in business_id or ".." in business_id:
            raise HTTPException(400, "Falta x-cs240-business-id válido.")
        request.state.current_user = {"selected_business_id": business_id, "admin": False}
    request_id = body.get("id")
    def ok(result): return {"jsonrpc":"2.0","id":request_id,"result":result}
    def error(code, message): return {"jsonrpc":"2.0","id":request_id,"error":{"code":code,"message":message}}
    if method == "initialize":
        return ok({"protocolVersion":"2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"240 Control System","version":"1.0.0"}})
    if method == "notifications/initialized":
        return {}
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools":_mcp_tools()})
    if method == "tools/call":
        params=body.get("params",{}); name=params.get("name"); args=params.get("arguments",{})
        if name == "list_resources":
            con, _client = _external_auth(request, None)
            con.close()
            return ok({"content":[{"type":"text","text":json.dumps({"resources":["catalog","sales","inventory","reports"],"read_only":True},ensure_ascii=False)}]})
        if name == "read_resource":
            resource=args.get("resource")
            if resource not in {"catalog","sales","inventory","reports"}:
                return error(-32602,"Recurso no válido.")
            # Call the same authenticated read-only handler.
            from starlette.datastructures import QueryParams
            request.scope["query_string"]=f"limit={max(1,min(int(args.get('limit',100)),250))}&offset={max(0,int(args.get('offset',0)))}".encode()
            try:
                data=general_read(resource,request,max(1,min(int(args.get("limit",100)),250)),max(0,int(args.get("offset",0))))
                return ok({"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False,default=str)}]})
            except HTTPException as exc:
                return error(-32000,exc.detail)
        return error(-32601,"Herramienta MCP no encontrada.")
    return error(-32601,"Método MCP no soportado.")


@router.get("/api/integrations/clients")
def list_client_grants(request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador puede consultar integraciones.")
    con = _open(request)
    try:
        _init_keys(con)
        rows = con.execute("""SELECT substr(token_hash,1,16) AS id,client_name,scopes,
          created_at,expires_at,last_used_at,revoked
          FROM cs240_external_clients ORDER BY created_at DESC""").fetchall()
        return [{"id":r["id"],"client_name":r["client_name"],"scopes":json.loads(r["scopes"]),
          "created_at":r["created_at"],"expires_at":r["expires_at"],
          "last_used_at":r["last_used_at"],
          "expired":bool(r["expires_at"] and r["expires_at"]<=datetime.now(timezone.utc).isoformat()),
          "revoked":bool(r["revoked"])} for r in rows]
    finally:
        con.close()

@router.delete("/api/integrations/clients/{client_id}")
def revoke_client_grant(client_id: str, request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador puede revocar integraciones.")
    if len(client_id) < 12 or not all(ch in "0123456789abcdef" for ch in client_id.lower()):
        raise HTTPException(400, "Identificador de integración no válido.")
    con = _open(request)
    try:
        _init_keys(con)
        result = con.execute("UPDATE cs240_external_clients SET revoked=1 WHERE substr(token_hash,1,16)=?",(client_id[:16],))
        con.commit()
        if result.rowcount == 0:
            raise HTTPException(404, "Integración no encontrada.")
        return {"success":True,"revoked":True,"client_id":client_id[:16]}
    finally:
        con.close()

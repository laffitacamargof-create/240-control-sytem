"""Per-business UI extensions, read-only API keys and MCP transport.

The business database and its UI package are separate files under the same
business directory. UI packages are versioned and never execute arbitrary code.
"""
from __future__ import annotations
import gzip, hashlib, json, os, secrets, sqlite3, tempfile, re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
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
        raise HTTPException(409, "Seleccione un establecimiento del negocio válido.")
    return value

def _db_path(request: Request) -> Path:
    return DATA_DIR / "businesses" / _business_id(request) / "controlsystem240.sqlite3"

def _open(request: Request):
    path = _db_path(request)
    if not path.is_file():
        raise HTTPException(404, "Base de datos del establecimiento del negocio no inicializada.")
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def _log_business_admin_action(request: Request, action: str, details: dict | None = None):
    path = _db_path(request)
    if not path.is_file():
        return
    con = sqlite3.connect(path)
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS cs240_business_admin_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id TEXT NOT NULL,
            actor_name TEXT NOT NULL,
            action TEXT NOT NULL,
            details_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        user = getattr(request.state, "current_user", {}) or {}
        con.execute(
            "INSERT INTO cs240_business_admin_audit(actor_id,actor_name,action,details_json,created_at) VALUES(?,?,?,?,?)",
            (str(user.get("id", "")), str(user.get("username", "")), action,
             json.dumps(details or {}, ensure_ascii=False, separators=(",", ":")),
             datetime.now(timezone.utc).isoformat())
        )
        con.commit()
    finally:
        con.close()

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
    con.execute("""CREATE TABLE IF NOT EXISTS cs240_mcp_sessions(
      session_id TEXT PRIMARY KEY, token_hash TEXT NOT NULL, business_id TEXT NOT NULL,
      protocol_version TEXT NOT NULL, created_at TEXT NOT NULL,
      last_seen_at TEXT NOT NULL, expires_at TEXT NOT NULL)""")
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
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", ""))
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", ""))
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
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", ""))
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", ""))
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
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", ""))
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", ""))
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
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", ""))
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", ""))
    if not token or not repo:
        return {"persisted": False, "storage": "not-configured"}
    if not business_id or any(x in business_id for x in ("/", "\\\\", "..")):
        raise ValueError("Identificador de establecimiento del negocio no válido.")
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
            for table in ("web_sessions", "legacy__Usuarios", "legacy__Config", "cs240_mcp_sessions"):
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
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", ""))
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", ""))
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
        raise HTTPException(403, "Solo el administrador autorizado del establecimiento del negocio puede personalizar la interfaz.")
    path = _ui_path(request)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = payload.model_dump()
    business_id = _business_id(request)
    version = str(content.get("version", "1.0.0"))
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,30}", version):
        raise HTTPException(400, "La versión debe contener solo letras, números, punto, guion o guion bajo.")
    version_dir = path.parent / "versions"
    version_dir.mkdir(parents=True, exist_ok=True)
    version_path = version_dir / f"{version}.json"
    serialized = json.dumps(content, ensure_ascii=False, separators=(",",":"))
    if version_path.exists() and version_path.read_text("utf-8") != serialized:
        raise HTTPException(409, "Esa versión ya fue publicada con otro contenido. Incrementa el número de versión.")
    if not version_path.exists():
        version_temp = version_path.with_suffix(".tmp")
        version_temp.write_text(serialized, encoding="utf-8")
        version_temp.replace(version_path)
        _save_hf(version_path, f"businesses/{business_id}/interface/versions/{version}.json")
    temp = path.with_suffix(".tmp")
    temp.write_text(serialized, encoding="utf-8")
    temp.replace(path)
    result = _save_hf(path, f"businesses/{business_id}/interface/manifest.json")
    _log_business_admin_action(request, "interface.publish", {"version": version, "persisted": bool(result.get("persisted"))})
    return {"success":True,"mode":"custom","business_id":business_id,"version":version,**result}

@router.delete("/api/business/interface")
def delete_interface(request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador autorizado puede restaurar la interfaz estándar.")
    path = _ui_path(request)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"disabled":True,"version":"1"}), encoding="utf-8")
    result = _save_hf(path, f"businesses/{_business_id(request)}/interface/manifest.json")
    _log_business_admin_action(request, "interface.reset", {"persisted": bool(result.get("persisted"))})
    return {"success":True,"mode":"default","source":"github",**result}

@router.get("/api/business/admin-audit")
def list_business_admin_audit(request: Request, limit: int = 100, offset: int = 0):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador puede consultar el historial.")
    path = _db_path(request)
    if not path.is_file():
        raise HTTPException(404, "Base de datos del establecimiento del negocio no inicializada.")
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        exists = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cs240_business_admin_audit'").fetchone()
        if not exists:
            return {"items": [], "total": 0, "limit": max(1, min(limit, 500)), "offset": max(0, offset)}
        safe_limit, safe_offset = max(1, min(int(limit), 500)), max(0, int(offset))
        total = con.execute("SELECT COUNT(*) FROM cs240_business_admin_audit").fetchone()[0]
        rows = con.execute("SELECT id,actor_id,actor_name,action,details_json,created_at FROM cs240_business_admin_audit ORDER BY id DESC LIMIT ? OFFSET ?", (safe_limit, safe_offset)).fetchall()
        return {"items": [dict(row) for row in rows], "total": total, "limit": safe_limit, "offset": safe_offset}
    finally:
        con.close()


@router.get("/api/business/interface/versions")
def list_interface_versions(request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador puede consultar versiones de interfaz.")
    business_id = _business_id(request)
    directory = DATA_DIR / "businesses" / business_id / "interface" / "versions"
    versions = {}
    if directory.is_dir():
        for item in directory.glob("*.json"):
            if re.fullmatch(r"[A-Za-z0-9._-]{1,30}", item.stem):
                try:
                    data = json.loads(item.read_text("utf-8"))
                    versions[item.stem] = {"version": item.stem, "name": data.get("name", ""),
                                           "created_at": datetime.fromtimestamp(item.stat().st_mtime, timezone.utc).isoformat(),
                                           "source": "local"}
                except Exception:
                    continue
    token = os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", "")
    repo = os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", "")
    if token and repo:
        try:
            from huggingface_hub import HfApi
            prefix = f"businesses/{business_id}/interface/versions/"
            for path in HfApi(token=token).list_repo_files(repo_id=repo, repo_type="dataset"):
                if path.startswith(prefix) and path.endswith(".json"):
                    version = path[len(prefix):-5]
                    if re.fullmatch(r"[A-Za-z0-9._-]{1,30}", version):
                        versions.setdefault(version, {"version": version, "source": "private-dataset"})
        except Exception:
            pass
    return {"versions": sorted(versions.values(), key=lambda item: item["version"], reverse=True)}


@router.post("/api/business/interface/rollback/{version}")
def rollback_interface_version(version: str, request: Request):
    user = getattr(request.state, "current_user", {}) or {}
    if not user.get("admin"):
        raise HTTPException(403, "Solo el administrador puede restaurar versiones.")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,30}", version):
        raise HTTPException(400, "Identificador de versión no válido.")
    business_id = _business_id(request)
    directory = DATA_DIR / "businesses" / business_id / "interface"
    source = directory / "versions" / f"{version}.json"
    if not source.is_file():
        if not _load_hf(f"businesses/{business_id}/interface/versions/{version}.json", source):
            raise HTTPException(404, "La versión solicitada no existe.")
    try:
        config = json.loads(source.read_text("utf-8"))
        UIConfig.model_validate(config)
    except Exception as exc:
        raise HTTPException(409, "La versión guardada está dañada o no es compatible.") from exc
    target = _ui_path(request)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".rollback.tmp")
    temp.write_text(json.dumps(config, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(target)
    result = _save_hf(target, f"businesses/{business_id}/interface/manifest.json")
    _log_business_admin_action(request, "interface.rollback", {"version": version, "persisted": bool(result.get("persisted"))})
    return {"success": True, "mode": "custom", "version": version, **result}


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
      {"name":"list_resources","description":"Lista recursos empresariales de solo lectura autorizados para este establecimiento del negocio.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}},
      {"name":"read_resource","description":"Lee catálogo, ventas, inventario o informes dentro de los permisos concedidos.","inputSchema":{"type":"object","properties":{"resource":{"type":"string","enum":["catalog","sales","inventory","reports"]},"limit":{"type":"integer","minimum":1,"maximum":250},"offset":{"type":"integer","minimum":0}},"required":["resource"],"additionalProperties":False}}
    ]

# MCP sessions are tenant-bound, refreshed per request, and deliberately ephemeral.
# The persistent integration grant and audit rows remain in the tenant database.
MCP_PROTOCOL_VERSION = "2025-03-26"
MCP_SESSION_TTL_SECONDS = 3600


def _mcp_error(request: Request, request_id, code: int, message: str, status: int = 200):
    payload={"jsonrpc":"2.0","id":request_id,"error":{"code":code,"message":message}}
    return _mcp_response(request,payload,status=status)


def _mcp_response(request: Request, payload: dict, status: int = 200, headers: dict | None = None):
    accept=request.headers.get("accept","application/json")
    response_headers=headers or {}
    if accept=="*/*" or not accept:
        accept="application/json"
    if "application/json" not in accept and "text/event-stream" not in accept:
        raise HTTPException(406,"MCP requiere Accept application/json o text/event-stream.")
    if "text/event-stream" in accept and "application/json" not in accept:
        encoded=json.dumps(payload,ensure_ascii=False,separators=(",",":"),default=str)
        return StreamingResponse(iter([f"event: message\ndata: {encoded}\n\n"]),
                                 media_type="text/event-stream",status_code=status,headers=response_headers)
    return JSONResponse(payload,status_code=status,headers=response_headers)


def _mcp_business_id(request: Request) -> str:
    business_id=request.headers.get("x-cs240-business-id","").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",business_id):
        raise HTTPException(400,"Falta x-cs240-business-id válido.")
    request.state.current_user={"selected_business_id":business_id,"admin":False}
    return business_id


def _mcp_auth(request: Request, required_scope: str | None = None, require_session: bool = True):
    business_id=_mcp_business_id(request)
    con,client_name=_external_auth(request,required_scope)
    token=request.headers.get("x-cs240-integration-key","").strip()
    digest=hashlib.sha256(token.encode()).hexdigest()
    session_id=request.headers.get("mcp-session-id","").strip()
    if require_session:
        protocol=request.headers.get("mcp-protocol-version","").strip()
        if protocol!=MCP_PROTOCOL_VERSION:
            con.close()
            raise HTTPException(400,"MCP-Protocol-Version ausente o no compatible.")
        if not session_id:
            con.close()
            raise HTTPException(400,"Falta el encabezado Mcp-Session-Id.")
        now=datetime.now(timezone.utc).isoformat()
        row=con.execute("""SELECT 1 FROM cs240_mcp_sessions
          WHERE session_id=? AND token_hash=? AND business_id=? AND protocol_version=? AND expires_at>?""",
          (session_id,digest,business_id,MCP_PROTOCOL_VERSION,now)).fetchone()
        if not row:
            con.close()
            raise HTTPException(404,"Sesión MCP inexistente, caducada o perteneciente a otro establecimiento del negocio.")
        from datetime import timedelta
        expires=(datetime.now(timezone.utc)+timedelta(seconds=MCP_SESSION_TTL_SECONDS)).isoformat()
        con.execute("UPDATE cs240_mcp_sessions SET last_seen_at=?,expires_at=? WHERE session_id=?",
                    (now,expires,session_id))
        con.commit()
    return con,client_name,business_id,digest,session_id


def _mcp_read_resource(con, resource: str, limit: int, offset: int, client: str):
    table_map={
        "catalog":("legacy__Productos","Codigo"),
        "sales":("legacy__Ventas","IdVenta"),
        "inventory":("legacy__Productos","Codigo"),
        "reports":("legacy__POS","IdVenta")
    }
    if resource not in table_map:
        raise ValueError("Recurso no válido.")
    table,order_col=table_map[resource]
    exists=con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
    if not exists:
        return {"resource":resource,"items":[],"total":0,"client":client}
    safe_limit=max(1,min(int(limit),250));safe_offset=max(0,int(offset))
    quoted='"'+table.replace('"','""')+'"'
    rows=con.execute(f'SELECT * FROM {quoted} ORDER BY "{order_col}" DESC LIMIT ? OFFSET ?',
                     (safe_limit,safe_offset)).fetchall()
    total=con.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
    return {"resource":resource,"items":[dict(row) for row in rows],"total":total,"client":client}


@router.post("/mcp")
async def mcp_endpoint(request: Request):
    try:
        body=await request.json()
    except Exception:
        raise HTTPException(400,"El cuerpo MCP debe ser JSON válido.")
    request_id=body.get("id")
    if body.get("jsonrpc")!="2.0" or not isinstance(body.get("method"),str):
        return _mcp_error(request,request_id,-32600,"Solicitud JSON-RPC no válida.")
    method=body["method"]
    params=body.get("params") or {}
    if not isinstance(params,dict):
        return _mcp_error(request,request_id,-32602,"Los parámetros deben ser un objeto.")
    if method=="initialize":
        if request_id is None:
            return _mcp_error(request,None,-32600,"initialize requiere un identificador.")
        try:
            con,client,business_id,digest,_=_mcp_auth(request,None,require_session=False)
            from datetime import timedelta
            now=datetime.now(timezone.utc)
            session_id=secrets.token_urlsafe(32)
            expires=(now+timedelta(seconds=MCP_SESSION_TTL_SECONDS)).isoformat()
            con.execute("""INSERT INTO cs240_mcp_sessions
              (session_id,token_hash,business_id,protocol_version,created_at,last_seen_at,expires_at)
              VALUES(?,?,?,?,?,?,?)""",
              (session_id,digest,business_id,MCP_PROTOCOL_VERSION,now.isoformat(),now.isoformat(),expires))
            con.commit();con.close()
            result={"protocolVersion":MCP_PROTOCOL_VERSION,"capabilities":{"tools":{"listChanged":False}},
                    "serverInfo":{"name":"240 Control System","version":"1.0.0"}}
            return _mcp_response(request,{"jsonrpc":"2.0","id":request_id,"result":result},
                headers={"Mcp-Session-Id":session_id,"MCP-Protocol-Version":MCP_PROTOCOL_VERSION})
        except HTTPException as exc:
            return _mcp_error(request,request_id,-32000,str(exc.detail),exc.status_code)
    if method=="notifications/initialized":
        try:
            con,*_=_mcp_auth(request,None,require_session=True);con.close()
            return Response(status_code=202,headers={"MCP-Protocol-Version":MCP_PROTOCOL_VERSION})
        except HTTPException as exc:
            return _mcp_error(request,request_id,-32000,str(exc.detail),exc.status_code)
    if method=="ping":
        try:
            con,*_=_mcp_auth(request,None,require_session=True);con.close()
            return _mcp_response(request,{"jsonrpc":"2.0","id":request_id,"result":{}})
        except HTTPException as exc:
            return _mcp_error(request,request_id,-32000,str(exc.detail),exc.status_code)
    required_scope=None
    if method=="tools/call":
        tool_params=params
        name=tool_params.get("name")
        args=tool_params.get("arguments") or {}
        if not isinstance(args,dict):
            return _mcp_error(request,request_id,-32602,"arguments debe ser un objeto.")
        if name=="read_resource":
            scope_map={"catalog":"read:catalog","sales":"read:sales","inventory":"read:inventory","reports":"read:reports"}
            required_scope=scope_map.get(args.get("resource"))
            if not required_scope:
                return _mcp_error(request,request_id,-32602,"Recurso no válido.")
        elif name!="list_resources":
            return _mcp_error(request,request_id,-32601,"Herramienta MCP no encontrada.")
    elif method not in {"tools/list"}:
        return _mcp_error(request,request_id,-32601,"Método MCP no soportado.")
    try:
        con,client_name,business_id,digest,session_id=_mcp_auth(request,required_scope,require_session=True)
        try:
            if method=="tools/list":
                result={"tools":_mcp_tools()}
            else:
                name=params.get("name");args=params.get("arguments") or {}
                if name=="list_resources":
                    data={"resources":["catalog","sales","inventory","reports"],"read_only":True}
                else:
                    limit=max(1,min(int(args.get("limit",100)),250))
                    offset=max(0,int(args.get("offset",0)))
                    data=_mcp_read_resource(con,args["resource"],limit,offset,client_name)
                result={"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False,default=str)}]}
            return _mcp_response(request,{"jsonrpc":"2.0","id":request_id,"result":result},
                headers={"MCP-Protocol-Version":MCP_PROTOCOL_VERSION})
        finally:
            con.close()
    except HTTPException as exc:
        return _mcp_error(request,request_id,-32000,str(exc.detail),exc.status_code)
    except (ValueError,TypeError) as exc:
        return _mcp_error(request,request_id,-32602,str(exc))


@router.get("/mcp")
def mcp_get_not_supported():
    return Response(status_code=405,headers={"Allow":"POST, DELETE"})


@router.delete("/mcp")
def mcp_delete_session(request: Request):
    try:
        con,client_name,business_id,digest,session_id=_mcp_auth(request,None,require_session=True)
        try:
            con.execute("DELETE FROM cs240_mcp_sessions WHERE session_id=?",(session_id,))
            con.commit()
        finally:
            con.close()
        return Response(status_code=204,headers={"MCP-Protocol-Version":MCP_PROTOCOL_VERSION})
    except HTTPException as exc:
        raise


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

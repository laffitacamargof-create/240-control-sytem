import os, sqlite3, hashlib, hmac, secrets, base64, gzip, json, uuid, subprocess, re, io, zipfile, tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from contextvars import ContextVar
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import httpx
from .legacy_access import inspect_access, import_access, read_legacy_tables
from .module_catalog import get_modules, get_module
from .original_logic import calculate_stock, list_original_products
from .original_reports import sales_period, purchases_period, top_sales, inventory_value, inventory_ledger, ipv_report, sales_period_summary
from .original_cash import cash_register_reconciliation, save_cash_count
from .original_operations import create_product as create_original_product, update_product as update_original_product, delete_product as delete_original_product, create_receipt, post_receipt, create_sale, post_sale, list_recipes, create_stock_doc, post_stock_doc, create_recipe_consumption_doc, post_recipe_consumption_doc, create_elaboration, post_elaboration, create_expense, create_expense_reason, create_pos_sale, return_pos_sale, list_pos_sales, pos_sale_detail, create_recipe, update_recipe, delete_recipe, update_sale, delete_sale, sale_stock_check, as_true, replace_classifier_catalogs
from .platform_audit import write_platform_audit, list_platform_audit
from .enterprise_extensions import UIConfig
from .schema_adapter import build_database_playbook, inspect_business_schema, quote_identifier, resolve_master_entity

DATA_DIR = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "controlsystem240.sqlite3"
_REQUEST_DB_PATH = ContextVar("cs240_request_db_path", default=None)
_RESTORED_BUSINESSES = set()
def active_db_path():
    return _REQUEST_DB_PATH.get() or DB_PATH
APP_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = APP_ROOT / "static"
_configured_access = os.getenv("CS240_ACCESS_DB")
ACCESS_DB_PATH = Path(_configured_access) if _configured_access else (
    DATA_DIR / "data.CAB" if (DATA_DIR / "data.CAB").is_file() else APP_ROOT / "data.CAB"
)
LEGACY_IMPORT_STATUS = {"available": False, "reason": "not_checked"}
_ELTOQUE_CACHE = {"rates": None, "fetched_at": None, "expires_at": 0.0}

def _parse_eltoque_rates(payload):
    """Parse the documented TRMI response shape without changing provider values."""
    if not isinstance(payload, dict):
        raise ValueError("Respuesta de elTOQUE no válida.")
    source = payload.get("tasas") or payload.get("rates") or payload.get("data")
    if isinstance(source, dict) and isinstance(source.get("tasas"), dict):
        source = source["tasas"]
    if not isinstance(source, dict):
        raise ValueError("La respuesta de elTOQUE no contiene el objeto de tasas.")
    usd = source.get("USD")
    eur = source.get("ECU", source.get("EUR"))
    try:
        usd, eur = float(usd), float(eur)
    except (TypeError, ValueError) as exc:
        raise ValueError("elTOQUE no devolvió valores numéricos para USD y EUR.") from exc
    if not (0 < usd < 1000000 and 0 < eur < 1000000):
        raise ValueError("Las tasas recibidas de elTOQUE están fuera del rango válido.")
    return {"USD": usd, "EUR": eur}


def _download_business_cab(business_id: str):
    """Resolve only this business' CAB from the private Hugging Face dataset."""
    try:
        business_id = str(uuid.UUID(str(business_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Identificador de negocio no válido.") from exc

    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    demo_id = os.getenv("CS240_DEMO_BUSINESS_ID", "").strip()
    if not repo_id or not token:
        return ACCESS_DB_PATH if business_id == demo_id and ACCESS_DB_PATH.is_file() else None

    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import EntryNotFoundError
    path_in_repo = f"businesses/{business_id}/data.CAB"
    try:
        return Path(hf_hub_download(
            repo_id=repo_id, repo_type="dataset", filename=path_in_repo, token=token
        ))
    except EntryNotFoundError:
        # Only the designated demo business may use the legacy root CAB fallback.
        if business_id == demo_id and ACCESS_DB_PATH.is_file():
            return ACCESS_DB_PATH
        return None
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://mpejkdzuofwsbdjitonr.supabase.co").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d")
PERSISTENCE_STATUS = {"provider": "Supabase", "enabled": bool(SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY), "restored": False, "saved": False}
import gradio as gr
app = gr.Server()
# Disable the optional FastAPI native log exporter: its current OpenTelemetry
# Logs API call is incompatible with the installed provider signature.
try:
    app._telemetry["logs"] = False
except (AttributeError, TypeError):
    pass
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@contextmanager
def db():
    con = sqlite3.connect(active_db_path())
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    with db() as c:
        c.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, name TEXT NOT NULL,
          category TEXT DEFAULT '', unit TEXT DEFAULT 'unidad',
          price REAL NOT NULL DEFAULT 0 CHECK(price>=0), stock REAL NOT NULL DEFAULT 0,
          active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sales(
          id INTEGER PRIMARY KEY AUTOINCREMENT, total REAL NOT NULL,
          payment_method TEXT NOT NULL DEFAULT 'cash', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sale_items(
          id INTEGER PRIMARY KEY AUTOINCREMENT, sale_id INTEGER NOT NULL REFERENCES sales(id),
          product_id INTEGER NOT NULL REFERENCES products(id), quantity REAL NOT NULL,
          unit_price REAL NOT NULL, line_total REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_sales_created ON sales(created_at);
        CREATE TABLE IF NOT EXISTS legacy__POS(
          IdVenta TEXT, Fecha TEXT, TotalEfectivo TEXT, TotalTransferencia TEXT);
        CREATE TABLE IF NOT EXISTS legacy__POS_Detalle(
          IdVenta TEXT, Codigo TEXT, PVenta TEXT, Cantidad TEXT);
        CREATE TABLE IF NOT EXISTS legacy__POS_Devolucion(
          IdVenta TEXT, Fecha TEXT, TotalEfectivo TEXT, TotalTransferencia TEXT);
        CREATE TABLE IF NOT EXISTS web_sessions(
          token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, username TEXT NOT NULL,
          admin INTEGER NOT NULL DEFAULT 0, expires_at TEXT NOT NULL, supabase_token TEXT,
          selected_business_id TEXT);
        CREATE TABLE IF NOT EXISTS desktop_bridge_commands(
          id TEXT PRIMARY KEY, business_id TEXT NOT NULL, command_type TEXT NOT NULL,
          payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          result_json TEXT, error_text TEXT, created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL, lease_until TEXT, attempts INTEGER NOT NULL DEFAULT 0);
        CREATE INDEX IF NOT EXISTS idx_desktop_bridge_queue
          ON desktop_bridge_commands(status, lease_until, created_at);
        """)
        columns = {r[1] for r in c.execute("PRAGMA table_info(web_sessions)")}
        if "supabase_token" not in columns:
            c.execute("ALTER TABLE web_sessions ADD COLUMN supabase_token TEXT")
        if "selected_business_id" not in columns:
            c.execute("ALTER TABLE web_sessions ADD COLUMN selected_business_id TEXT")

def supabase_rpc(function_name: str, payload: dict, session_token: str | None = None):
    headers = {"apikey": SUPABASE_PUBLISHABLE_KEY, "Content-Type": "application/json"}
    if session_token:
        headers["x-cs240-session"] = session_token
    response = httpx.post(
        f"{SUPABASE_URL}/rest/v1/rpc/{function_name}",
        headers=headers, json=payload, timeout=45.0
    )
    response.raise_for_status()
    return response.json()

def restore_database_from_supabase(session_token: str) -> bool:
    if os.getenv("CS240_SUPABASE_SYNC", "1") == "0":
        return False
    try:
        result = supabase_rpc("cs240_db_load", {}, session_token)
        if not result.get("available"):
            PERSISTENCE_STATUS["restored"] = False
            return False
        compressed = base64.b64decode(result["database_base64"])
        digest = hashlib.sha256(compressed).hexdigest()
        if digest != result.get("sha256"):
            raise ValueError("El respaldo remoto no supera la comprobación SHA-256.")
        raw = gzip.decompress(compressed)
        target_db = active_db_path()
        target_db.parent.mkdir(parents=True, exist_ok=True)
        temp_path = target_db.with_suffix(".restore.tmp")
        temp_path.write_bytes(raw)
        temp_path.replace(target_db)
        PERSISTENCE_STATUS["restored"] = True
        PERSISTENCE_STATUS["sha256"] = digest
        return True
    except Exception as exc:
        PERSISTENCE_STATUS["restore_error"] = str(exc)[:300]
        return False

def persist_database(session_token: str | None, force: bool = False) -> bool:
    if os.getenv("CS240_SUPABASE_SYNC", "1") == "0":
        return False
    if not force and os.getenv("CS240_SYNC_WRITES", "1") == "0":
        return False
    if not session_token or not active_db_path().exists():
        PERSISTENCE_STATUS["saved"] = False
        return False
    try:
        target_db = active_db_path()
        backup_path = target_db.with_suffix(".backup.tmp")
        source_db = sqlite3.connect(target_db)
        backup_db = sqlite3.connect(backup_path)
        try:
            source_db.backup(backup_db)
            backup_db.execute("DELETE FROM web_sessions")
            backup_db.execute('DROP TABLE IF EXISTS "legacy__Usuarios"')
            backup_db.execute('DROP TABLE IF EXISTS "legacy__Config"')
            backup_db.commit()
        finally:
            backup_db.close()
            source_db.close()
        raw_backup = backup_path.read_bytes()
        backup_path.unlink(missing_ok=True)
        compressed = gzip.compress(raw_backup, compresslevel=6)
        digest = hashlib.sha256(compressed).hexdigest()
        result = supabase_rpc(
            "cs240_db_save",
            {"p_database_base64": base64.b64encode(compressed).decode("ascii"), "p_sha256": digest},
            session_token
        )
        if not result.get("success"):
            raise RuntimeError(result.get("error", "No se pudo guardar el respaldo remoto."))
        PERSISTENCE_STATUS["saved"] = True
        PERSISTENCE_STATUS["sha256"] = digest
        PERSISTENCE_STATUS.pop("save_error", None)
        return True
    except Exception as exc:
        PERSISTENCE_STATUS["saved"] = False
        PERSISTENCE_STATUS["save_error"] = str(exc)[:300]
        return False

@app.on_event("startup")
def startup():
    """Initialize the currently configured SQLite file and import the Access source.

    Do not use a process-wide one-shot flag here: tests, worker reconfiguration and
    recovery can point DB_PATH at a different SQLite file in the same process.
    init_db() is idempotent, and import_access() uses the source fingerprint stored
    in each SQLite database to avoid re-importing unchanged Access data.
    """
    global LEGACY_IMPORT_STATUS
    init_db()
    try:
        with db() as connection:
            LEGACY_IMPORT_STATUS = import_access(ACCESS_DB_PATH, connection)
    except Exception as exc:
        LEGACY_IMPORT_STATUS = {
            "available": ACCESS_DB_PATH.is_file(),
            "path": str(ACCESS_DB_PATH),
            "imported": False,
            "error": str(exc),
        }

class OriginalProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    unit_id: int
    unit_cost: float = Field(gt=0)
    stock_min: float = Field(ge=0)
    family_id: int
    active: bool = True

class ReceiptItemIn(BaseModel):
    code: int
    quantity: float = Field(gt=0)
    unit_cost: float = Field(ge=0)

class RecipeComponentIn(BaseModel):
    code: int
    department_id: int
    quantity: float = Field(gt=0)

class RecipeUpsertIn(BaseModel):
    code: str = Field(min_length=1,max_length=30)
    name: str = Field(min_length=1,max_length=100)
    department_id: int
    family_id: int
    price: float = Field(gt=0)
    printer: int = Field(ge=0,le=2)
    salary_unit: float = Field(ge=0)
    salary_percent: float = Field(ge=0)
    active: bool = True
    kitchen: bool = False
    components: list[RecipeComponentIn] = Field(min_length=1)

class MasterDataIn(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    number: str = ""
    ip: str = ""
    kind: str = ""
    department_id: int | None = None

class UserUpsertIn(BaseModel):
    user_id: str | None = None
    username: str = Field(min_length=3,max_length=50)
    password: str | None = None
    admin: bool = False
    active: bool = True

class POSItemIn(BaseModel):
    code: str = Field(min_length=1,max_length=30)
    quantity: float = Field(gt=0)
    unit_price: float | None = Field(default=None,ge=0)

class POSCreateIn(BaseModel):
    date: str | None = None
    total_cash: float = Field(ge=0)
    total_transfer: float = Field(ge=0)
    account_house: bool = False
    items: list[POSItemIn] = Field(min_length=1)

class POSReturnIn(BaseModel):
    date: str | None = None
    total_cash: float = Field(ge=0)
    total_transfer: float = Field(ge=0)
    items: list[POSItemIn] = Field(min_length=1)

class ExpenseCreateIn(BaseModel):
    reason_id: int
    amount: float = Field(ge=0)
    notes: str = ""
    date: str | None = None
    auto: bool = False

class ExpenseReasonIn(BaseModel):
    reason: str = Field(min_length=1,max_length=50)

class ElaborationItemIn(BaseModel):
    code: int
    department_id: int
    quantity: float = Field(gt=0)

class ElaborationCreateIn(BaseModel):
    output_code: int
    department_id: int
    output_quantity: float = Field(gt=0)
    date: str | None = None
    notes: str = ""
    items: list[ElaborationItemIn] = Field(min_length=1)

class RecipeDocItemIn(BaseModel):
    recipe_id: int
    quantity: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)

class RecipeDocCreateIn(BaseModel):
    department_id: int
    date: str | None = None
    notes: str = ""
    items: list[RecipeDocItemIn] = Field(min_length=1)

class StockDocItemIn(BaseModel):
    code: int
    quantity: float = Field(gt=0)

class StockDocCreateIn(BaseModel):
    department_id: int
    origin_department_id: int | None = None
    client: str = ""
    notes: str = ""
    date: str | None = None
    items: list[StockDocItemIn] = Field(min_length=1)

class SaleItemOriginalIn(BaseModel):
    recipe_id: int
    quantity: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)

class SaleExtractionIn(BaseModel):
    type: str = ""
    amount: float = Field(ge=0)
    notes: str = ""

class SaleCreateOriginalIn(BaseModel):
    department_id: int
    date: str | None = None
    notes: str = ""
    total_cash: float | None = Field(default=None, ge=0)
    total_transfer: float | None = Field(default=None, ge=0)
    consignment: bool = False
    client: str = ""
    delivered_to: str = ""
    items: list[SaleItemOriginalIn] = Field(min_length=1)
    extractions: list[SaleExtractionIn] = []

class ReceiptCreateIn(BaseModel):
    department_id: int
    supplier: str = Field(default="", max_length=100)
    notes: str = ""
    date: str | None = None
    items: list[ReceiptItemIn] = Field(min_length=1)

def require_admin(request: Request):
    if os.getenv("CS240_AUTH_REQUIRED", "1") == "1":
        user = getattr(request.state, "current_user", None)
        if not user or not user.get("admin"):
            raise HTTPException(403, "Esta operación requiere permisos de administrador.")

class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=100)

class SettingsPayload(BaseModel):
    config: dict = Field(default_factory=dict)

class PlatformNameIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)

class PlatformPasswordIn(BaseModel):
    new_password: str = Field(min_length=11, max_length=128)

class DesktopSyncTokenIn(BaseModel):
    label: str = Field(default="240Sync desktop", min_length=1, max_length=80)

class DesktopBridgeCommandIn(BaseModel):
    command_type: str = Field(default="pull_pos_sales", min_length=1, max_length=40)
    department_id: int = Field(ge=0)
    caja_ids: list[int] = Field(default_factory=list, max_length=100)

class DesktopBridgeResultIn(BaseModel):
    status: str = Field(min_length=1, max_length=20)
    result: dict = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=2000)

class PlatformChainCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    login_username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=12, max_length=128)
    business_name: str = Field(min_length=2, max_length=120)
    business_code: str = Field(min_length=3, max_length=40)

class PlatformBusinessCreateIn(BaseModel):
    chain_id: uuid.UUID
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=3, max_length=40)
    owner_username: str = Field(min_length=3, max_length=80)
    owner_password: str = Field(min_length=12, max_length=128)


@app.middleware("http")
async def require_original_user(request: Request, call_next):
    protected = (
        (request.url.path.startswith("/api/") and request.url.path not in {
            "/api/health", "/api/auth/login", "/api/platform/login"
        })
    )
    # Browser and mobile clients are read-only for original business data.
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and (
        request.url.path.startswith("/api/original/")
        or request.url.path in {"/api/products", "/api/sales"}
    ):
        return JSONResponse(
            {"detail": "La web y la aplicación móvil son de solo lectura. Use 240 Control System Desktop para modificar data.CAB."},
            status_code=405,
            headers={"Allow": "GET"}
        )
    path = request.url.path
    header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
    bearer = header[7:].strip() if header.lower().startswith("bearer ") else ""

    # Platform administrator sessions are separate from business-user sessions.
    if path.startswith("/api/platform/") and path != "/api/platform/login":
        if not bearer:
            return JSONResponse({"detail":"Se requiere una sesión de administración."}, status_code=401)
        try:
            platform_access = supabase_rpc("cs240_platform_validate_session", {"p_token": bearer})
        except Exception:
            return JSONResponse({"detail":"No se pudo validar la sesión administrativa."}, status_code=503)
        if not platform_access.get("success"):
            return JSONResponse({"detail":"Sesión administrativa inválida o expirada."}, status_code=401)
        request.state.platform_token = bearer
        request.state.platform_admin = platform_access
        return await call_next(request)

    # Desktop sync credentials are scoped to exactly one business and cannot be used as web sessions.
    if path == "/api/desktop/sync" or path.startswith("/api/desktop/bridge/agent/"):
        if not bearer:
            return JSONResponse({"detail":"Se requiere el token de sincronización del escritorio."}, status_code=401)
        try:
            sync_access = supabase_rpc("cs240_validate_desktop_sync_token", {"p_token": bearer})
        except Exception:
            return JSONResponse({"detail":"No se pudo validar el token de escritorio."}, status_code=503)
        if not sync_access.get("success"):
            return JSONResponse({"detail":"Token de escritorio inválido o revocado."}, status_code=401)
        business_id = str(sync_access["business_id"])
        request.state.desktop_sync_token = bearer
        request.state.desktop_sync_business_id = business_id
        _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / business_id / "controlsystem240.sqlite3")
        return await call_next(request)

    if protected and os.getenv("CS240_AUTH_REQUIRED", "1") == "1":
        header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        token_hash = hashlib.sha256(token.encode()).hexdigest() if token else ""
        user = None
        if token_hash:
            with db() as c:
                user = c.execute(
                    "SELECT user_id,username,admin,expires_at,supabase_token,selected_business_id FROM web_sessions WHERE token_hash=?",
                    (token_hash,)
                ).fetchone()
        if not user or user["expires_at"] <= datetime.now(timezone.utc).isoformat():
            # External AI clients use a separate business-scoped token issued by the owner.
            if request.url.path == "/mcp" or request.url.path.startswith("/api/v1/"):
                try:
                    ai_hash = hashlib.sha256(token.encode()).hexdigest()
                    ai_access = supabase_rpc("cs240_validate_ai_token", {"p_token_hash": ai_hash})
                except Exception:
                    ai_access = {"valid": False}
                if not ai_access.get("valid"):
                    return JSONResponse({"detail":"Sesión o autorización de IA no válida o expirada."}, status_code=401)
                request.state.ai_access = {
                    "token_hash": ai_hash,
                    "token_id": ai_access.get("token_id"),
                    "business_id": ai_access.get("business_id"),
                    "scopes": ai_access.get("scopes") or [],
                    "label": ai_access.get("label", "AI client")
                }
                request.state.current_user = {
                    "id": "ai:" + str(ai_access.get("token_id")),
                    "username": ai_access.get("label", "AI client"),
                    "admin": False,
                    "selected_business_id": ai_access.get("business_id")
                }
                request.state.supabase_token = None
                _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / str(ai_access["business_id"]) / "controlsystem240.sqlite3")
            else:
                return JSONResponse({"detail":"Sesión no válida o expirada."}, status_code=401)
        else:
            request.state.current_user = {
                "id": user["user_id"], "username": user["username"], "admin": bool(user["admin"]),
                "selected_business_id": user["selected_business_id"]
            }
            request.state.supabase_token = user["supabase_token"]
            if user["selected_business_id"]:
                _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / str(user["selected_business_id"]) / "controlsystem240.sqlite3")
            elif request.url.path not in {"/api/auth/me", "/api/auth/businesses", "/api/auth/select-business", "/api/auth/logout"}:
                return JSONResponse({"detail":"Seleccione un negocio para continuar."}, status_code=409)
    return await call_next(request)

@app.post("/api/auth/login")
def login(credentials: LoginIn):
    try:
        # Password verification happens inside the private database function.
        # The web application never retrieves password hashes or embeds a shared app key.
        result = supabase_rpc("cs240_login_with_password", {
            "p_username": credentials.username.strip(),
            "p_password": credentials.password
        })
    except Exception as exc:
        raise HTTPException(503, "No se pudo contactar el servicio de autenticación persistente.") from exc
    if result.get("error") or not result.get("access_token"):
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    token = result["access_token"]
    user = result["user"]
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires = (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()
    with db() as c:
        c.execute("INSERT OR REPLACE INTO web_sessions(token_hash,user_id,username,admin,expires_at,supabase_token,selected_business_id) VALUES(?,?,?,?,?,?,NULL)",
                  (token_hash, str(user["id"]), user["username"], int(bool(user["admin"])), expires, token))
    try:
        businesses = supabase_rpc("cs240_list_chain_businesses", {}, token)
        if isinstance(businesses, dict) and businesses.get("error"):
            raise RuntimeError(businesses["error"])
    except Exception as exc:
        raise HTTPException(503, "No se pudo cargar la lista de negocios de la cuenta.") from exc
    return {"access_token":token,"token_type":"bearer","user":user,"businesses":businesses,
            "business_required":True}

class SelectBusinessIn(BaseModel):
    business_id: str = Field(min_length=1, max_length=64)

@app.get("/api/auth/businesses")
def list_account_businesses(request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Sesión no válida.")
    result = supabase_rpc("cs240_list_chain_businesses", {}, token)
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(403, "No se pudieron consultar los negocios autorizados.")
    return {"businesses":result}

@app.post("/api/auth/select-business")
def select_business(payload: SelectBusinessIn, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Sesión no válida.")
    # The session registry lives in the default control database, not the
    # selected business cache. Ensure it exists before updating the session.
    init_db()
    try:
        selected = supabase_rpc("cs240_select_business", {"p_business_id":payload.business_id}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo seleccionar el negocio.") from exc
    if not selected.get("success"):
        raise HTTPException(403, "El negocio no pertenece a esta cuenta o está inactivo.")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with db() as c:
        c.execute("UPDATE web_sessions SET selected_business_id=? WHERE token_hash=?", (payload.business_id, token_hash))
    db_path = DATA_DIR / "businesses" / payload.business_id / "controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _REQUEST_DB_PATH.set(db_path)
    init_db()

    data_ready = False
    data_source = "awaiting_desktop_sync"
    if payload.business_id in _RESTORED_BUSINESSES and db_path.is_file():
        with db() as connection:
            count = int(connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'"
            ).fetchone()[0])
        data_ready = count > 0
        data_source = "local_business_database" if data_ready else "awaiting_desktop_sync"
    else:
        # Restore the latest tenant snapshot first. It contains the web read model,
        # the last POS bridge result and any imported drafts, not just the raw CAB.
        # Falling back to CAB is only for businesses without a verified DB snapshot.
        from app.enterprise_extensions import restore_business_database_from_hf
        restored = restore_business_database_from_hf(payload.business_id, db_path)
        if restored:
            with db() as connection:
                count = int(connection.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'"
                ).fetchone()[0])
            data_ready = count > 0
            data_source = "huggingface_database_snapshot" if data_ready else "awaiting_desktop_sync"
        if not data_ready:
            cab_path = _download_business_cab(payload.business_id)
            if cab_path is not None:
                try:
                    with db() as connection:
                        import_status = import_access(cab_path, connection)
                    global LEGACY_IMPORT_STATUS
                    LEGACY_IMPORT_STATUS = import_status if isinstance(import_status, dict) else {
                        "available": True, "source": "huggingface_dataset"
                    }
                    data_ready = bool(LEGACY_IMPORT_STATUS.get("available", True))
                    data_source = "huggingface_dataset" if cab_path != ACCESS_DB_PATH else "demo_fallback"
                except Exception as exc:
                    LEGACY_IMPORT_STATUS = {"available": False, "reason": "cab_import_failed",
                                            "business_id": payload.business_id, "detail": str(exc)[:240]}
                    raise HTTPException(503, "No se pudo importar el data.CAB privado de este negocio.") from exc
            elif not restored:
                restored = restore_database_from_supabase(token)
                if restored:
                    with db() as connection:
                        count = int(connection.execute(
                            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'"
                        ).fetchone()[0])
                    data_ready = count > 0
                    data_source = "snapshot_cache" if data_ready else "awaiting_desktop_sync"
                else:
                    LEGACY_IMPORT_STATUS = {"available": False, "reason": "awaiting_desktop_sync",
                                            "business_id": payload.business_id}
        _RESTORED_BUSINESSES.add(payload.business_id)

    return {"success":True,"business":selected["business"],
            "database_restored":PERSISTENCE_STATUS.get("restored",False),
            "data_ready":data_ready,"data_source":data_source}

@app.get("/api/auth/me")
def auth_me(request: Request):
    user = getattr(request.state, "current_user", None)
    if user is None:
        return {"authenticated": os.getenv("CS240_AUTH_REQUIRED", "1") != "1", "user": None}
    return {"authenticated": True, "user": user, "business_selected": bool(user.get("selected_business_id")), "selected_business_id": user.get("selected_business_id")}

def _settings_session_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not token:
        raise HTTPException(401, "Sesión requerida.")
    return token


def _validate_settings_config(config: dict) -> dict:
    if not isinstance(config, dict) or len(json.dumps(config, ensure_ascii=False)) > 32768:
        raise HTTPException(400, "Configuración no válida o demasiado grande.")
    allowed = {"theme", "module_themes", "exchange_rates", "currency_mode", "interface"}
    if set(config) - allowed:
        raise HTTPException(400, "La configuración contiene campos no permitidos.")
    themes = {"original", "dark", "blue", "green", "midnight", "arctic", "emerald", "sandstone", "aurora", "forest"}
    if "theme" in config and config["theme"] not in themes:
        raise HTTPException(400, "Tema no válido.")
    if "module_themes" in config:
        values = config["module_themes"]
        if not isinstance(values, dict) or len(values) > 100 or any(v not in themes for v in values.values()):
            raise HTTPException(400, "Temas por módulo no válidos.")
    if "exchange_rates" in config:
        rates = config["exchange_rates"]
        if not isinstance(rates, dict):
            raise HTTPException(400, "Tasas de cambio no válidas.")
        for key in ("USD", "EUR"):
            value = rates.get(key)
            if value is not None and (not isinstance(value, (int, float)) or value <= 0 or value > 1000000):
                raise HTTPException(400, "Las tasas manuales deben ser numéricas y mayores que cero.")
    if "currency_mode" in config and config["currency_mode"] not in {"auto", "manual"}:
        raise HTTPException(400, "Modo de moneda no válido.")
    if "interface" in config:
        interface = config["interface"]
        if not isinstance(interface, dict) or interface.get("mode") not in {"custom", "default"}:
            raise HTTPException(400, "Configuración de interfaz de cadena no válida.")
        if interface.get("mode") == "custom":
            ui = interface.get("config")
            if not isinstance(ui, dict) or len(json.dumps(ui, ensure_ascii=False)) > 20000:
                raise HTTPException(400, "La interfaz personalizada de cadena no es válida o excede el tamaño permitido.")
            try:
                validated_ui = UIConfig(**ui)
                if not re.fullmatch(r"[A-Za-z0-9._-]{1,30}", validated_ui.version):
                    raise ValueError("invalid version")
            except Exception as exc:
                raise HTTPException(400, "La estructura de la interfaz personalizada de cadena no es válida.") from exc
            interface = {**interface, "config": validated_ui.model_dump()}
    return config


@app.get("/api/settings/context")
def get_context_settings(request: Request):
    token = _settings_session_token(request)
    try:
        result = supabase_rpc("cs240_get_context_settings", {}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo cargar la configuración de cadena y negocio.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error"):
        raise HTTPException(404, "No se encontró la cadena o el negocio activo.")
    return result


@app.put("/api/settings/business")
def save_business_settings(payload: SettingsPayload, request: Request):
    token = _settings_session_token(request)
    config = _validate_settings_config(payload.config)
    try:
        result = supabase_rpc("cs240_save_business_settings", {"p_config": config}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la configuración del negocio.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error") == "forbidden":
        raise HTTPException(403, "Solo el administrador del negocio puede guardar esta configuración.")
    if result.get("error"):
        raise HTTPException(400, "Configuración de negocio no válida.")
    return result


@app.put("/api/settings/chain")
def save_chain_settings(payload: SettingsPayload, request: Request):
    token = _settings_session_token(request)
    config = _validate_settings_config(payload.config)
    try:
        result = supabase_rpc("cs240_save_chain_settings", {"p_config": config}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la configuración de la cadena.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error") == "forbidden":
        raise HTTPException(403, "Solo el administrador principal de la cadena puede guardar la configuración compartida.")
    if result.get("error"):
        raise HTTPException(400, "Configuración de cadena no válida.")
    return result


@app.post("/api/auth/logout")
def auth_logout(request: Request):
    header = request.headers.get("authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if token:
        try:
            supabase_rpc("cs240_logout", {}, token)
        except Exception:
            pass
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        db_context = _REQUEST_DB_PATH.set(None)
        try:
            with db() as c:
                c.execute("DELETE FROM web_sessions WHERE token_hash=?", (token_hash,))
        finally:
            _REQUEST_DB_PATH.reset(db_context)
    return {"success": True}

@app.post("/api/platform/login")
def platform_login(credentials: LoginIn):
    try:
        result = supabase_rpc("cs240_platform_admin_login", {
            "p_username": credentials.username.strip(),
            "p_password": credentials.password
        })
    except Exception as exc:
        raise HTTPException(503, "No se pudo contactar el servicio de administración.") from exc
    if result.get("error") or not result.get("access_token"):
        raise HTTPException(401, "Credenciales administrativas incorrectas.")
    try:
        write_platform_audit(str(result.get("admin_id", "")), str(result.get("username", "")),
                             "platform.login", {})
    except Exception as audit_error:
        print("Platform audit persistence failed:", str(audit_error)[:240])
    return result

def _platform_call(request: Request, function_name: str, params: dict | None = None):
    token = getattr(request.state, "platform_token", None)
    if not token:
        raise HTTPException(401, "Sesión administrativa requerida.")
    result = supabase_rpc(function_name, {"p_token": token, **(params or {})})
    if result.get("error"):
        raise HTTPException(403, "Operación administrativa no autorizada.")
    admin = getattr(request.state, "platform_admin", {}) or {}
    action_map = {
        "cs240_platform_create_chain": "chain.create",
        "cs240_platform_create_business": "business.create",
        "cs240_platform_rename_chain": "chain.rename",
        "cs240_platform_rename_business": "business.rename",
        "cs240_platform_delete_chain": "chain.deactivate",
        "cs240_platform_delete_business": "business.deactivate",
        "cs240_platform_reset_chain_password": "chain.password_reset",
        "cs240_platform_change_password": "platform.password_change",
        "cs240_platform_logout": "platform.logout",
    }
    action = action_map.get(function_name)
    audit_result = {"persisted": False}
    if action:
        try:
            audit_result = write_platform_audit(
                str(admin.get("admin_id", "")), str(admin.get("username", "")),
                action, params or {}
            )
        except Exception as audit_error:
            print("Platform audit persistence failed:", str(audit_error)[:240])
    if isinstance(result, dict):
        result = {**result, "audit_persisted": bool(audit_result.get("persisted"))}
    return result

@app.get("/api/platform/audit")
def platform_audit_history(request: Request, limit: int = 100, offset: int = 0):
    try:
        return list_platform_audit(limit=limit, offset=offset)
    except Exception as exc:
        raise HTTPException(503, "No se pudo consultar el historial global de auditoría.") from exc

@app.get("/api/platform/overview")
def platform_overview(request: Request):
    return _platform_call(request, "cs240_platform_overview")

@app.post("/api/platform/chains")
def platform_create_chain(payload: PlatformChainCreateIn, request: Request):
    return _platform_call(request, "cs240_platform_create_chain", {
        "p_name": payload.name,
        "p_login_username": payload.login_username,
        "p_password": payload.password,
        "p_business_name": payload.business_name,
        "p_business_code": payload.business_code
    })

@app.post("/api/platform/businesses")
def platform_create_business(payload: PlatformBusinessCreateIn, request: Request):
    return _platform_call(request, "cs240_platform_create_business", {
        "p_chain_id": str(payload.chain_id),
        "p_name": payload.name,
        "p_code": payload.code,
        "p_owner_username": payload.owner_username,
        "p_owner_password": payload.owner_password
    })


@app.patch("/api/platform/chains/{chain_id}")
def platform_rename_chain(chain_id: uuid.UUID, payload: PlatformNameIn, request: Request):
    return _platform_call(request, "cs240_platform_rename_chain",
                          {"p_chain_id": str(chain_id), "p_name": payload.name})

@app.post("/api/platform/chains/{chain_id}/password")
def platform_reset_chain_password(chain_id: uuid.UUID, payload: PlatformPasswordIn, request: Request):
    return _platform_call(request, "cs240_platform_reset_chain_password",
                          {"p_chain_id": str(chain_id), "p_new_password": payload.new_password})

@app.patch("/api/platform/businesses/{business_id}")
def platform_rename_business(business_id: uuid.UUID, payload: PlatformNameIn, request: Request):
    return _platform_call(request, "cs240_platform_rename_business",
                          {"p_business_id": str(business_id), "p_name": payload.name})

@app.delete("/api/platform/businesses/{business_id}")
def platform_delete_business(business_id: uuid.UUID, request: Request):
    return _platform_call(request, "cs240_platform_delete_business", {"p_business_id": str(business_id)})

@app.delete("/api/platform/chains/{chain_id}")
def platform_delete_chain(chain_id: uuid.UUID, request: Request):
    return _platform_call(request, "cs240_platform_delete_chain", {"p_chain_id": str(chain_id)})

@app.post("/api/platform/password")
def platform_change_password(payload: PlatformPasswordIn, request: Request):
    return _platform_call(request, "cs240_platform_change_password",
                          {"p_new_password": payload.new_password})

@app.post("/api/platform/logout")
def platform_logout(request: Request):
    return _platform_call(request, "cs240_platform_logout")

@app.post("/api/desktop/sync-token")
def issue_desktop_sync_token(payload: DesktopSyncTokenIn, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Inicie sesión como propietario o administrador del negocio.")
    result = supabase_rpc("cs240_issue_desktop_sync_token", {"p_label": payload.label}, token)
    if result.get("error"):
        raise HTTPException(403, "Solo el propietario o administrador puede emitir tokens de escritorio.")
    return result

@app.post("/api/desktop/sync-token/{token_id}/revoke")
def revoke_desktop_sync_token(token_id: uuid.UUID, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Inicie sesión como propietario o administrador del negocio.")
    result = supabase_rpc("cs240_revoke_desktop_sync_token", {"p_token_id": str(token_id)}, token)
    if result.get("error"):
        raise HTTPException(403, "No se pudo revocar el token.")
    return result

def _bridge_business_id(request: Request) -> str:
    value = getattr(request.state, "desktop_sync_business_id", None)
    if not value:
        user = getattr(request.state, "current_user", None) or {}
        value = user.get("selected_business_id")
    if not value:
        raise HTTPException(409, "Seleccione un negocio antes de usar la sincronización de escritorio.")
    return str(uuid.UUID(str(value)))


@app.post("/api/desktop/bridge/commands", status_code=202)
def create_desktop_bridge_command(payload: DesktopBridgeCommandIn, request: Request):
    require_admin(request)
    if payload.command_type != "pull_pos_sales":
        raise HTTPException(400, "Tipo de operación de escritorio no permitido.")
    if payload.department_id <= 0:
        raise HTTPException(400, "Seleccione un departamento válido.")
    if not payload.caja_ids or len(payload.caja_ids) > 100 or any(x <= 0 for x in payload.caja_ids):
        raise HTTPException(400, "Seleccione al menos una caja válida.")
    business_id = _bridge_business_id(request)
    command_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    command_payload = {"department_id": payload.department_id, "caja_ids": sorted(set(payload.caja_ids))}
    with db() as c:
        c.execute("""INSERT INTO desktop_bridge_commands
          (id,business_id,command_type,payload_json,status,created_at,updated_at)
          VALUES(?,?,?,?,'pending',?,?)""",
          (command_id,business_id,payload.command_type,json.dumps(command_payload),now,now))
    persisted = persist_database(getattr(request.state,"supabase_token",None))
    return {"id":command_id,"status":"pending","business_id":business_id,"created_at":now,
            "persisted":persisted}


@app.get("/api/desktop/bridge/commands/{command_id}")
def get_desktop_bridge_command(command_id: uuid.UUID, request: Request):
    business_id = _bridge_business_id(request)
    with db() as c:
        row = c.execute("SELECT * FROM desktop_bridge_commands WHERE id=? AND business_id=?",
                        (str(command_id),business_id)).fetchone()
    if not row:
        raise HTTPException(404,"Operación de escritorio no encontrada.")
    return {"id":row["id"],"status":row["status"],"created_at":row["created_at"],
            "updated_at":row["updated_at"],"result":json.loads(row["result_json"] or "{}"),
            "error":row["error_text"],"attempts":row["attempts"]}


@app.get("/api/desktop/bridge/latest")
def get_latest_desktop_bridge_snapshot(request: Request, department_id: int | None = None):
    """Return the last completed POS read saved for this business, even offline."""
    business_id = _bridge_business_id(request)
    from app.desktop_bridge_cache import latest_pos_snapshot
    try:
        with db() as c:
            return latest_pos_snapshot(c, business_id, department_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/desktop/bridge/agent/ping")
def desktop_bridge_agent_ping(request: Request):
    business_id = _bridge_business_id(request)
    return {"ok": True, "business_id": business_id,
            "server_time": datetime.now(timezone.utc).isoformat()}


@app.get("/api/desktop/bridge/agent/commands")
def lease_desktop_bridge_commands(request: Request, limit: int = 3):
    business_id = _bridge_business_id(request)
    now = datetime.now(timezone.utc)
    now_text = now.isoformat()
    lease_text = (now + timedelta(seconds=1800)).isoformat()
    with db() as c:
        rows = c.execute("""SELECT id,command_type,payload_json,attempts
          FROM desktop_bridge_commands
          WHERE business_id=? AND (status='pending' OR (status='leased' AND lease_until<?))
          ORDER BY created_at LIMIT ?""",(business_id,now_text,max(1,min(limit,10)))).fetchall()
        leased=[]
        for row in rows:
            c.execute("""UPDATE desktop_bridge_commands SET status='leased',lease_until=?,
              attempts=attempts+1,updated_at=? WHERE id=? AND business_id=?""",
              (lease_text,now_text,row["id"],business_id))
            leased.append({"id":row["id"],"type":row["command_type"],
                           "payload":json.loads(row["payload_json"]),"attempt":int(row["attempts"] or 0)+1})
    return {"commands":leased,"server_time":now_text}


@app.post("/api/desktop/bridge/agent/commands/{command_id}/result")
def finish_desktop_bridge_command(command_id: uuid.UUID, payload: DesktopBridgeResultIn, request: Request):
    business_id = _bridge_business_id(request)
    if payload.status not in {"completed","failed"}:
        raise HTTPException(400,"Estado de resultado no válido.")
    encoded=json.dumps(payload.result,ensure_ascii=False,default=str)
    if len(encoded)>2_000_000:
        raise HTTPException(413,"El resultado excede el tamaño permitido.")
    now=datetime.now(timezone.utc).isoformat()
    with db() as c:
        row=c.execute("SELECT status FROM desktop_bridge_commands WHERE id=? AND business_id=?",
                      (str(command_id),business_id)).fetchone()
        if not row:
            raise HTTPException(404,"Operación de escritorio no encontrada.")
        if row["status"] in {"completed","failed"}:
            raise HTTPException(409,"La operación ya fue finalizada.")
        c.execute("""UPDATE desktop_bridge_commands SET status=?,result_json=?,error_text=?,
          lease_until=NULL,updated_at=? WHERE id=? AND business_id=?""",
          (payload.status,encoded,payload.error,now,str(command_id),business_id))
    # Publish a verified, tenant-scoped snapshot. The completed command itself
    # is the durable cached read model returned by /latest, so no POS computer
    # needs to remain online after this point.
    snapshot = {"persisted": False, "storage": "not-attempted"}
    if payload.status == "completed":
        try:
            from app.enterprise_extensions import archive_business_database_to_hf
            snapshot = archive_business_database_to_hf(business_id, active_db_path())
        except Exception as exc:
            snapshot = {"persisted": False, "storage": "snapshot-error", "warning": type(exc).__name__}
    return {"id":str(command_id),"status":payload.status,"updated_at":now,"snapshot":snapshot}


@app.post("/api/desktop/bridge/commands/{command_id}/import")
def import_desktop_bridge_sale(command_id: uuid.UUID, request: Request):
    require_admin(request)
    business_id=_bridge_business_id(request)
    with db() as c:
        command=c.execute("SELECT * FROM desktop_bridge_commands WHERE id=? AND business_id=?",
                          (str(command_id),business_id)).fetchone()
        if not command:
            raise HTTPException(404,"Operación de escritorio no encontrada.")
        if command["status"]!="completed":
            raise HTTPException(409,"La caja todavía no ha devuelto una lectura completada.")
        result=json.loads(command["result_json"] or "{}")
        if result.get("imported_sale_id"):
            return {"id":result["imported_sale_id"],"status":"already_imported"}
        payload=json.loads(command["payload_json"])
        rows=result.get("items") or []
        if not rows:
            raise HTTPException(409,"La lectura no contiene artículos para importar.")
        recipes={}
        for row in c.execute("SELECT IdCartaTecnica,Codigo,Activa FROM legacy__CartasTecnicas").fetchall():
            recipes[str(row["Codigo"]).strip()]=row
        items=[]
        missing=[]
        for row in rows:
            recipe=recipes.get(str(row.get("code","")).strip())
            if not recipe or not as_true(recipe["Activa"]):
                missing.append(str(row.get("code","")))
                continue
            items.append({"recipe_id":int(recipe["IdCartaTecnica"]),"quantity":float(row.get("quantity",0)),
                          "unit_price":float(row.get("unit_price",0))})
        if missing:
            raise HTTPException(409,"Códigos sin carta técnica activa: "+", ".join(missing[:30]))
        if len(items)!=len(rows):
            raise HTTPException(409,"No se pudieron relacionar todos los códigos de caja.")
        user=getattr(request.state,"current_user",None) or {}
        sale_id=create_sale(c,department_id=int(payload["department_id"]),doc_date=str(result.get("date") or date.today().isoformat()),
            notes="Importada desde cajas mediante 240 Control System Desktop",total_cash=float(result.get("total_cash",0)),
            total_transfer=float(result.get("total_transfer",0)),consignment=False,client="",delivered_to="",
            cashier=str(result.get("cashier") or user.get("username","desktop")),items=items,extractions=[])
        result["imported_sale_id"]=sale_id
        now=datetime.now(timezone.utc).isoformat()
        c.execute("UPDATE desktop_bridge_commands SET result_json=?,updated_at=? WHERE id=? AND business_id=?",
                  (json.dumps(result,ensure_ascii=False),now,str(command_id),business_id))
    snapshot = {"persisted": False, "storage": "not-attempted"}
    try:
        from app.enterprise_extensions import archive_business_database_to_hf
        snapshot = archive_business_database_to_hf(business_id, active_db_path())
    except Exception as exc:
        snapshot = {"persisted": False, "storage": "snapshot-error", "warning": type(exc).__name__}
    return {"id":sale_id,"status":"draft","source":"desktop_pos_bridge","snapshot":snapshot}


def _general_license_valid(presented: str, configured: str) -> bool:
    return bool(presented and configured and hmac.compare_digest(presented, configured))


@app.post("/api/desktop/sync")
async def desktop_sync(request: Request):
    configured_license = os.getenv("CS240_GENERAL_LICENSE", "").strip()
    require_license = os.getenv("CS240_REQUIRE_GENERAL_LICENSE", "0").strip().lower() in {"1", "true", "yes"}
    presented_license = request.headers.get("X-CS240-License", "").strip()
    if require_license and not configured_license:
        raise HTTPException(503, "La licencia general todavía no está configurada en el servidor.")
    if configured_license and not _general_license_valid(presented_license, configured_license):
        raise HTTPException(403, "Licencia general no válida.")
    if require_license and not presented_license:
        raise HTTPException(403, "Falta la licencia general del sincronizador.")
    business_id = str(uuid.UUID(str(request.state.desktop_sync_business_id)))
    sync_token = request.state.desktop_sync_token
    body = await request.body()
    if not body or len(body) > 104857600:
        raise HTTPException(413, "El archivo data.CAB está vacío o supera 100 MB.")
    hf_token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    if not hf_token or not repo_id:
        raise HTTPException(503, "El almacenamiento privado de negocios no está configurado.")

    business_dir = DATA_DIR / "businesses" / business_id
    staging_dir = business_dir / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    cab_path = staging_dir / (secrets.token_hex(12) + ".CAB")
    staging_db = staging_dir / (secrets.token_hex(12) + ".sqlite3")
    cab_path.write_bytes(body)
    try:
        info = inspect_access(cab_path)
        if not info.get("available") or not info.get("table_count"):
            raise HTTPException(400, "El archivo recibido no es un data.CAB Access válido.")
        context_token = _REQUEST_DB_PATH.set(staging_db)
        try:
            init_db()
            with db() as connection:
                import_status = import_access(cab_path, connection)
            if not import_status.get("available") or not import_status.get("table_count"):
                raise HTTPException(400, "No se pudo importar el contenido del data.CAB.")
        finally:
            _REQUEST_DB_PATH.reset(context_token)

        from huggingface_hub import HfApi
        api = HfApi(token=hf_token)
        path_in_repo = f"businesses/{business_id}/data.CAB"
        api.upload_file(path_or_fileobj=str(cab_path), path_in_repo=path_in_repo,
                        repo_id=repo_id, repo_type="dataset",
                        commit_message=f"Sync data.CAB for business {business_id}")
        if not api.file_exists(repo_id=repo_id, repo_type="dataset", filename=path_in_repo):
            raise HTTPException(502, "No se pudo verificar el data.CAB en el repositorio privado.")

        registered = supabase_rpc("cs240_register_business_database", {
            "p_sync_token": sync_token,
            "p_sha256": info["sha256"],
            "p_size_bytes": info["size_bytes"]
        })
        if registered.get("error"):
            raise HTTPException(503, "El archivo se publicó, pero no se pudo registrar su versión.")

        business_db = business_dir / "controlsystem240.sqlite3"
        os.replace(staging_db, business_db)
        # Persist a tenant-isolated, scrubbed SQLite snapshot as well as the raw
        # Access file. The raw CAB remains the authoritative desktop source;
        # this snapshot restores the web read model after an ephemeral Space restart.
        from app.enterprise_extensions import archive_business_database_to_hf
        snapshot_status = archive_business_database_to_hf(business_id, business_db)
        global LEGACY_IMPORT_STATUS
        LEGACY_IMPORT_STATUS = import_status
        _RESTORED_BUSINESSES.add(business_id)
        return {"success": True, "business_id": business_id, "sha256": info["sha256"],
                "size_bytes": info["size_bytes"], "table_count": import_status.get("table_count"),
                "sync_version": registered.get("sync_version"), "repository": repo_id,
                "file_path": path_in_repo, "database_snapshot": snapshot_status}
    finally:
        for path in (cab_path, staging_db):
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass

class ProductIn(BaseModel):
    code: str | None = None
    name: str = Field(min_length=1, max_length=180)
    category: str = ""
    unit: str = "unidad"
    price: float = Field(ge=0)
    stock: float = 0

class SaleLine(BaseModel):
    product_id: int
    quantity: float = Field(gt=0)

class SaleIn(BaseModel):
    items: list[SaleLine] = Field(min_length=1)
    payment_method: str = "cash"

@app.get("/api/exchange-rates")
async def exchange_rates(request: Request):
    """Server-side proxy for elTOQUE TRMI; the provider token never reaches clients."""
    now = datetime.now(timezone.utc)
    cached = _ELTOQUE_CACHE
    if cached["rates"] and cached["expires_at"] > now.timestamp():
        return {"rates": cached["rates"], "source": "elTOQUE", "fetched_at": cached["fetched_at"], "cached": True}
    token = os.getenv("ELTOQUE_API_TOKEN", "").strip()
    if not token:
        if cached["rates"]:
            return {"rates": cached["rates"], "source": "elTOQUE", "fetched_at": cached["fetched_at"], "cached": True, "stale": True}
        raise HTTPException(503, "Falta configurar ELTOQUE_API_TOKEN como secreto del servidor.")
    try:
        date_to = now.replace(microsecond=0)
        date_from = date_to - timedelta(hours=48)
        params = {
            "date_from": date_from.strftime("%Y-%m-%d %H:%M:%S"),
            "date_to": date_to.strftime("%Y-%m-%d %H:%M:%S"),
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0), follow_redirects=False) as client:
            response = await client.get(
                "https://tasas.eltoque.com/v1/trmi",
                params=params,
                headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            )
        response.raise_for_status()
        payload = response.json()
        rates = _parse_eltoque_rates(payload)
        rate_date = str(payload.get("date") or "")
        rate_time = ":".join(str(payload.get(k) or "00").zfill(2) for k in ("hour", "minutes", "seconds"))
        rate_timestamp = (rate_date + " " + rate_time).strip() if rate_date else None
    except httpx.HTTPStatusError as exc:
        if cached["rates"]:
            return {"rates": cached["rates"], "source": "elTOQUE", "fetched_at": cached["fetched_at"], "cached": True, "stale": True}
        if exc.response.status_code == 401:
            raise HTTPException(503, "El token de la API de elTOQUE no es válido o no está autorizado.") from exc
        if exc.response.status_code == 429:
            raise HTTPException(503, "elTOQUE limitó temporalmente las consultas. Se conservará la última tasa válida.") from exc
        raise HTTPException(502, "No se pudo consultar la API de elTOQUE.") from exc
    except (httpx.HTTPError, ValueError, TypeError):
        if cached["rates"]:
            return {"rates": cached["rates"], "source": "elTOQUE", "fetched_at": cached["fetched_at"], "cached": True, "stale": True}
        raise HTTPException(502, "No se pudo obtener una tasa válida de elTOQUE.")
    fetched_at = now.isoformat()
    _ELTOQUE_CACHE.update({"rates": rates, "fetched_at": fetched_at, "expires_at": now.timestamp() + 900})
    return {"rates": rates, "source": "elTOQUE", "fetched_at": fetched_at, "rate_timestamp": rate_timestamp, "cached": False}

@app.get("/api/health")
def health():
    with db() as c:
        tables=int(c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'").fetchone()[0])
        has_products=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Productos'").fetchone()
        products=int(c.execute("SELECT COUNT(*) FROM legacy__Productos").fetchone()[0]) if has_products else 0
    ready=tables>0 and products>0
    return {"ok":ready,"status":"ok" if ready else "degraded","service":"240 Control System",
            "version":app.version,"database":"sqlite","source":ACCESS_DB_PATH.name if ACCESS_DB_PATH.exists() else None,
            "tables":tables,"products":products,"import":LEGACY_IMPORT_STATUS,"persistence":dict(PERSISTENCE_STATUS)}

@app.get("/api/products")
def list_products(q: str = ""):
    with db() as c:
        rows=c.execute("""SELECT * FROM products WHERE active=1 AND
        (name LIKE ? OR code LIKE ? OR category LIKE ?) ORDER BY name""",
        (f"%{q}%",f"%{q}%",f"%{q}%")).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/products",status_code=201)
def add_product(p: ProductIn, request: Request):
    try:
        with db() as c:
            cur=c.execute("""INSERT INTO products(code,name,category,unit,price,stock,created_at)
            VALUES(?,?,?,?,?,?,?)""",(p.code or None,p.name.strip(),p.category,p.unit,p.price,p.stock,
            datetime.now(timezone.utc).isoformat()))
            row=c.execute("SELECT * FROM products WHERE id=?",(cur.lastrowid,)).fetchone()
        persist_database(getattr(request.state, "supabase_token", None))
        return dict(row)
    except sqlite3.IntegrityError as e:
        raise HTTPException(409,"El código de producto ya existe o los datos no son válidos.") from e

@app.get("/api/sales")
def list_sales(limit: int=50):
    with db() as c:
        rows=c.execute("SELECT * FROM sales ORDER BY id DESC LIMIT ?",(max(1,min(limit,200)),)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/sales",status_code=201)
def add_sale(s: SaleIn, request: Request):
    now=datetime.now(timezone.utc).isoformat()
    with db() as c:
        resolved=[]; total=0.0
        for item in s.items:
            p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(item.product_id,)).fetchone()
            if not p: raise HTTPException(404,f"Producto {item.product_id} no encontrado.")
            if p["stock"] < item.quantity: raise HTTPException(409,f"Existencia insuficiente: {p['name']}.")
            line=round(float(p["price"])*item.quantity,2); total+=line
            resolved.append((p,item.quantity,line))
        cur=c.execute("INSERT INTO sales(total,payment_method,created_at) VALUES(?,?,?)",
                      (round(total,2),s.payment_method,now))
        sale_id=cur.lastrowid
        for p,qty,line in resolved:
            c.execute("INSERT INTO sale_items(sale_id,product_id,quantity,unit_price,line_total) VALUES(?,?,?,?,?)",
                      (sale_id,p["id"],qty,p["price"],line))
            c.execute("UPDATE products SET stock=stock-? WHERE id=?",(qty,p["id"]))
    persist_database(getattr(request.state, "supabase_token", None))
    return {"id":sale_id,"total":round(total,2),"payment_method":s.payment_method,
            "created_at":now,"items":len(resolved)}

@app.get("/api/sales/{sale_id}")
def sale_detail(sale_id:int):
    with db() as c:
        sale=c.execute("SELECT * FROM sales WHERE id=?",(sale_id,)).fetchone()
        if not sale: raise HTTPException(404,"Venta no encontrada.")
        items=c.execute("""SELECT si.*,p.name,p.code FROM sale_items si JOIN products p
        ON p.id=si.product_id WHERE si.sale_id=?""",(sale_id,)).fetchall()
    return {"sale":dict(sale),"items":[dict(x) for x in items]}

@app.get("/api/dashboard")
def dashboard():
    with db() as c:
        original = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Productos'").fetchone()
        if original:
            products = list_original_products(c)
            sales_count = c.execute("SELECT COUNT(*) FROM legacy__Ventas").fetchone()[0]
            sales_total = c.execute("SELECT COALESCE(SUM(CAST(PVenta AS REAL)*CAST(Cantidad AS REAL)),0) FROM legacy__Ventas_Detalle").fetchone()[0]
            stock_units = sum(x["stock"] for x in calculate_stock(c))
            return {"products":sum(1 for p in products if p["active"]), "sales_count":sales_count,
                    "sales_total":round(float(sales_total or 0),2), "stock_units":round(stock_units,3),
                    "source":"data.CAB"}
        pc=c.execute("SELECT COUNT(*) n FROM products WHERE active=1").fetchone()["n"]
        s=c.execute("SELECT COUNT(*) n,COALESCE(SUM(total),0) total FROM sales").fetchone()
        stock=c.execute("SELECT COALESCE(SUM(stock),0) n FROM products WHERE active=1").fetchone()["n"]
    return {"products":pc,"sales_count":s["n"],"sales_total":round(s["total"],2),"stock_units":stock,"source":"demo"}

APP_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = APP_ROOT / "static"
@app.get("/api/modules")
def modules():
    return get_modules()

@app.get("/api/modules/{module_id}")
def module_detail(module_id: str):
    module = get_module(module_id)
    if not module:
        raise HTTPException(404, "Módulo no encontrado.")
    if module_id in {"existencias", "stock-productos"}:
        module["virtual_view"] = "stock"
        module["available_tables"] = []
        module["pending_tables"] = []
        return module
    available = {t["name"] for t in legacy_tables()}
    module["available_tables"] = [t for t in module["tables"] if t in available]
    module["pending_tables"] = [t for t in module["tables"] if t not in available]
    # Resolve the two primary nomenclators by semantic schema, so equivalent
    # CAB variants still expose the same module even when table names differ.
    semantic_by_module = {"departamentos":"departments","familias":"families",
                          "unidades":"units","productos":"products"}
    semantic = semantic_by_module.get(module_id)
    if semantic:
        with db() as connection:
            entity = inspect_business_schema(connection)["entities"].get(semantic)
            if entity:
                physical_name = entity["table"].removeprefix("legacy__")
                if physical_name not in module["available_tables"]:
                    module["available_tables"].append(physical_name)
                module["pending_tables"] = [t for t in module["pending_tables"] if t not in module["available_tables"]]
    return module

@app.get("/api/original/products")
def original_products(q: str = "", active: bool | None = None):
    with db() as c:
        rows = list_original_products(c)
    if q:
        term=q.casefold()
        rows=[r for r in rows if term in str(r["name"] or "").casefold() or term in str(r["code"])]
    if active is not None:
        rows=[r for r in rows if r["active"] is active]
    return rows

@app.post("/api/original/classifier/import")
async def original_classifier_import(request: Request, confirm: bool = False, filename: str = "clasificador.zip"):
    """Import the original ZIP/CAB classifier, replacing only UM, Familias and Productos."""
    require_admin(request)
    if not confirm:
        raise HTTPException(400, "Confirme expresamente la sustitución del clasificador.")
    body = await request.body()
    if not body or len(body) > 100 * 1024 * 1024:
        raise HTTPException(413, "El paquete está vacío o supera 100 MB.")
    cab_bytes = body
    if filename.casefold().endswith(".zip") or body[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                candidates = [item for item in archive.infolist()
                              if not item.is_dir() and item.filename.casefold().endswith(".cab")]
                if len(candidates) != 1:
                    raise HTTPException(400, "El ZIP debe contener exactamente un archivo CAB.")
                if candidates[0].file_size > 100 * 1024 * 1024:
                    raise HTTPException(413, "El archivo CAB interno supera 100 MB.")
                cab_bytes = archive.read(candidates[0])
        except zipfile.BadZipFile as exc:
            raise HTTPException(400, "El paquete ZIP no es válido.") from exc
    staging = DATA_DIR / "classifier-staging"
    staging.mkdir(parents=True, exist_ok=True)
    temp_path = staging / (secrets.token_hex(12) + ".CAB")
    source = None
    try:
        temp_path.write_bytes(cab_bytes)
        info = inspect_access(temp_path)
        if not info.get("available") or not info.get("table_count"):
            raise HTTPException(400, "El archivo no es un CAB de Access válido o el servidor no puede leerlo.")
        source = sqlite3.connect(":memory:")
        source.row_factory = sqlite3.Row
        imported = import_access(temp_path, source)
        if not imported.get("available") or not imported.get("table_count"):
            raise HTTPException(400, "No se pudieron leer las tablas del clasificador.")
        with db() as target:
            result = replace_classifier_catalogs(target, source)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    finally:
        if source is not None:
            source.close()
        temp_path.unlink(missing_ok=True)
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {**result, "persisted": persisted}


@app.post("/api/original/products", status_code=201)
def original_product_create(payload: OriginalProductIn, request: Request):
    require_admin(request)
    try:
        with db() as c:
            product = create_original_product(c, name=payload.name, unit_id=payload.unit_id,
                cost=payload.unit_cost, stock_min=payload.stock_min,
                family_id=payload.family_id, active=payload.active)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    persist_database(getattr(request.state, "supabase_token", None))
    return {"product":product,"persisted":PERSISTENCE_STATUS.get("saved",False)}

@app.put("/api/original/products/{code}")
def original_product_update(code: int, payload: OriginalProductIn, request: Request):
    require_admin(request)
    try:
        with db() as c:
            product = update_original_product(c, code, name=payload.name, unit_id=payload.unit_id,
                cost=payload.unit_cost, stock_min=payload.stock_min,
                family_id=payload.family_id, active=payload.active)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    persist_database(getattr(request.state, "supabase_token", None))
    return {"product":product,"persisted":PERSISTENCE_STATUS.get("saved",False)}

@app.delete("/api/original/products/{code}")
def original_product_delete(code: int, request: Request):
    require_admin(request)
    try:
        with db() as c:
            delete_original_product(c, code)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    persist_database(getattr(request.state, "supabase_token", None))
    return {"success":True,"persisted":PERSISTENCE_STATUS.get("saved",False)}

def _master_schema_entity(connection, master_type: str):
    if master_type == "red-cajas":
        from .schema_adapter import _columns
        for candidate in ("RedCajas","RedCaja","CashRegisters"):
            table = "legacy__" + candidate
            if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                columns = _columns(connection, table)
                id_col = next((columns.get(re.sub(r"[^a-z0-9]", "", x.casefold())) for x in ("IdCaja","RegisterId","Id") if columns.get(re.sub(r"[^a-z0-9]", "", x.casefold()))), None)
                label_col = next((columns.get(re.sub(r"[^a-z0-9]", "", x.casefold())) for x in ("Nombre","Name") if columns.get(re.sub(r"[^a-z0-9]", "", x.casefold()))), None)
                if id_col and label_col:
                    return table, id_col, label_col
        return None
    if master_type not in {"departamentos","familias","unidades","razones-gastos"}:
        raise HTTPException(404, "Clasificador no encontrado.")
    return resolve_master_entity(connection, master_type)

@app.get("/api/original/master/{master_type}")
def original_master_list(master_type: str):
    with db() as c:
        resolved = _master_schema_entity(c, master_type)
        if not resolved:
            return []
        table, id_col, label_col = resolved
        canonical = {
            "departamentos": ("IdDpto", "Departamento"),
            "familias": ("IdFamilia", "Familia"),
            "unidades": ("IdUM", "UM"),
            "razones-gastos": ("IdRazon", "Razon"),
            "red-cajas": ("IdCaja", "Nombre"),
        }[master_type]
        rows = []
        for record in c.execute(
            f"SELECT * FROM {quote_identifier(table)} ORDER BY CAST({quote_identifier(id_col)} AS INTEGER)"
        ):
            item = dict(record)
            # Always expose stable keys for the browser, regardless of the
            # physical CAB column names discovered above.
            item[canonical[0]] = item.get(id_col)
            item[canonical[1]] = item.get(label_col)
            rows.append(item)
        return rows

@app.post("/api/original/master/{master_type}",status_code=201)
def original_master_create(master_type: str,payload: MasterDataIn,request: Request):
    require_admin(request)
    try:
        with db() as c:
            resolved = _master_schema_entity(c, master_type)
            if not resolved:
                raise ValueError("La tabla o sus campos principales no existen en esta base.")
            table, id_col, label_col = resolved
            if master_type == "red-cajas":
                if table != "legacy__RedCajas":
                    raise ValueError("La estructura alternativa de red de cajas requiere adaptación específica.")
                if not payload.ip.strip() or payload.department_id is None:
                    raise ValueError("La caja requiere IP y departamento.")
                if c.execute("SELECT 1 FROM legacy__RedCajas WHERE IP=?", (payload.ip.strip(),)).fetchone():
                    raise ValueError("La IP ya está en uso.")
                new_id = int(c.execute("SELECT COALESCE(MAX(CAST(IdCaja AS INTEGER)),0)+1 FROM legacy__RedCajas").fetchone()[0])
                c.execute("INSERT INTO legacy__RedCajas(IdCaja,Nombre,No,IP,Tipo,Departamento) VALUES(?,?,?,?,?,?)",
                    (new_id,payload.name.strip(),payload.number,payload.ip.strip(),payload.kind,str(payload.department_id)))
            else:
                if c.execute(
                    f"SELECT 1 FROM {quote_identifier(table)} WHERE lower(CAST({quote_identifier(label_col)} AS TEXT))=lower(?)",
                    (payload.name.strip(),)
                ).fetchone():
                    raise ValueError("Ya existe un registro con ese nombre.")
                new_id = int(c.execute(
                    f"SELECT COALESCE(MAX(CAST({quote_identifier(id_col)} AS INTEGER)),0)+1 FROM {quote_identifier(table)}"
                ).fetchone()[0])
                c.execute(
                    f"INSERT INTO {quote_identifier(table)}({quote_identifier(id_col)},{quote_identifier(label_col)}) VALUES(?,?)",
                    (new_id, payload.name.strip())
                )
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":new_id,"persisted":persisted}

@app.put("/api/original/master/{master_type}/{record_id}")
def original_master_update(master_type: str,record_id: int,payload: MasterDataIn,request: Request):
    require_admin(request)
    try:
        with db() as c:
            resolved = _master_schema_entity(c, master_type)
            if not resolved:
                raise LookupError("La tabla o sus campos principales no existen en esta base.")
            table, id_col, label_col = resolved
            if master_type == "red-cajas":
                if table != "legacy__RedCajas":
                    raise ValueError("La estructura alternativa de red de cajas requiere adaptación específica.")
                if payload.department_id is None or not payload.ip.strip():
                    raise ValueError("La caja requiere IP y departamento.")
                if c.execute("SELECT 1 FROM legacy__RedCajas WHERE IP=? AND CAST(IdCaja AS INTEGER)<>?",
                             (payload.ip.strip(),record_id)).fetchone():
                    raise ValueError("La IP ya está en uso.")
                c.execute("UPDATE legacy__RedCajas SET Nombre=?,No=?,IP=?,Tipo=?,Departamento=? WHERE CAST(IdCaja AS INTEGER)=?",
                    (payload.name.strip(),payload.number,payload.ip.strip(),payload.kind,str(payload.department_id),record_id))
            else:
                if not c.execute(
                    f"SELECT 1 FROM {quote_identifier(table)} WHERE CAST({quote_identifier(id_col)} AS INTEGER)=?",
                    (record_id,)
                ).fetchone():
                    raise LookupError("Registro no encontrado.")
                if c.execute(
                    f"SELECT 1 FROM {quote_identifier(table)} WHERE lower(CAST({quote_identifier(label_col)} AS TEXT))=lower(?) AND CAST({quote_identifier(id_col)} AS INTEGER)<>?",
                    (payload.name.strip(),record_id)
                ).fetchone():
                    raise ValueError("Ya existe otro registro con ese nombre.")
                c.execute(
                    f"UPDATE {quote_identifier(table)} SET {quote_identifier(label_col)}=? WHERE CAST({quote_identifier(id_col)} AS INTEGER)=?",
                    (payload.name.strip(),record_id)
                )
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":record_id,"persisted":persisted}

@app.delete("/api/original/master/{master_type}/{record_id}")
def original_master_delete(master_type: str,record_id: int,request: Request):
    require_admin(request)
    semantic_for_master = {
        "departamentos": ("departments", ("department_id","origin_department_id")),
        "familias": ("families", ("product_family_id",)),
        "unidades": ("units", ("unit_id",)),
        "razones-gastos": ("expense_reasons", ("reason_id",)),
        "red-cajas": (None, ()),
    }
    if master_type not in semantic_for_master:
        raise HTTPException(404,"Clasificador no encontrado.")
    try:
        with db() as c:
            resolved = _master_schema_entity(c, master_type)
            if not resolved:
                raise LookupError("La tabla original no existe en esta base.")
            table, id_col, _label_col = resolved
            row = c.execute(
                f"SELECT 1 FROM {quote_identifier(table)} WHERE CAST({quote_identifier(id_col)} AS INTEGER)=?",
                (record_id,)
            ).fetchone()
            if not row:
                raise LookupError("Registro no encontrado.")
            semantic, reference_fields = semantic_for_master[master_type]
            if semantic:
                entities = inspect_business_schema(c)["entities"]
                for entity_name, entity in entities.items():
                    if entity_name == semantic:
                        continue
                    for field in reference_fields:
                        column = resolve_column(entity, field)
                        if column and c.execute(
                            f"SELECT 1 FROM {quote_identifier(entity['table'])} WHERE CAST({quote_identifier(column)} AS INTEGER)=? LIMIT 1",
                            (record_id,)
                        ).fetchone():
                            raise ValueError(
                                "No se puede eliminar: el registro está utilizado en " +
                                entity_name + "."
                            )
            c.execute(
                f"DELETE FROM {quote_identifier(table)} WHERE CAST({quote_identifier(id_col)} AS INTEGER)=?",
                (record_id,)
            )
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"success":True,"persisted":persisted}

@app.get("/api/admin/users")
def admin_users(request: Request):
    require_admin(request)
    token=getattr(request.state,"supabase_token",None)
    result=supabase_rpc("cs240_list_users",{},token)
    if isinstance(result,dict) and result.get("error"):
        raise HTTPException(403,"No tienes permiso para administrar usuarios.")
    return result

@app.post("/api/admin/users",status_code=201)
def admin_user_upsert(payload: UserUpsertIn,request: Request):
    require_admin(request)
    token=getattr(request.state,"supabase_token",None)
    password_hash=None
    if payload.password:
        if len(payload.password)<8:
            raise HTTPException(400,"La contraseña nueva debe tener al menos 8 caracteres.")
        import bcrypt
        password_hash=bcrypt.hashpw(payload.password.encode("utf-8"),bcrypt.gensalt(rounds=12)).decode("ascii")
    elif not payload.user_id:
        raise HTTPException(400,"La contraseña es obligatoria para un usuario nuevo.")
    result=supabase_rpc("cs240_user_upsert",{
        "p_user_id":payload.user_id,
        "p_username":payload.username,
        "p_password_hash":password_hash,
        "p_admin":payload.admin,
        "p_active":payload.active
    },token)
    if isinstance(result,dict) and result.get("error"):
        raise HTTPException(400,result["error"])
    return result

@app.delete("/api/admin/users/{user_id}")
def admin_user_disable(user_id: str,request: Request):
    require_admin(request)
    token=getattr(request.state,"supabase_token",None)
    users=supabase_rpc("cs240_list_users",{},token)
    user=next((x for x in users if x.get("user_id")==user_id),None) if isinstance(users,list) else None
    if not user:
        raise HTTPException(404,"Usuario no encontrado.")
    result=supabase_rpc("cs240_user_upsert",{
        "p_user_id":user_id,"p_username":user["username"],"p_password_hash":None,
        "p_admin":user["admin"],"p_active":False
    },token)
    if isinstance(result,dict) and result.get("error"):
        raise HTTPException(400,result["error"])
    return {"success":True,"user_id":user_id,"active":False}

@app.get("/api/admin/database/status")
def database_status(request: Request):
    require_admin(request)
    return dict(PERSISTENCE_STATUS)

@app.post("/api/admin/database/backup")
def database_backup(request: Request):
    require_admin(request)
    token=getattr(request.state,"supabase_token",None)
    saved=persist_database(token,force=True)
    if not saved:
        raise HTTPException(503,"No se pudo confirmar el respaldo remoto. Comprueba la conexión con Supabase.")
    return {"success":True,"sha256":PERSISTENCE_STATUS.get("sha256"),"saved":True}

@app.post("/api/admin/database/restore")
def database_restore(request: Request):
    require_admin(request)
    token=getattr(request.state,"supabase_token",None)
    if not token:
        raise HTTPException(401,"Sesión no válida.")
    restored=restore_database_from_supabase(token)
    if not restored:
        raise HTTPException(503,"No existe un respaldo remoto disponible o no se pudo restaurar.")
    init_db()
    user=getattr(request.state,"current_user",None) or {}
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    with db() as c:
        c.execute('''INSERT OR REPLACE INTO web_sessions(token_hash,user_id,username,admin,expires_at,supabase_token)
          VALUES(?,?,?,?,?,?)''',(token_hash,str(user.get("id","1")),user.get("username","admin"),
          1 if user.get("admin") else 0,(datetime.now(timezone.utc)+timedelta(hours=12)).isoformat(),token))
    return {"success":True,"restored":True,"sha256":PERSISTENCE_STATUS.get("sha256")}

def _filter_report_date_range(rows, date_from=None, date_to=None):
    if not date_from and not date_to:
        return rows
    filtered = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        period = row.get("Periodo")
        if period is not None and len(str(period)) == 7 and str(period)[4] == "-":
            # Monthly aggregates represent the whole month, not its first day.
            month_start = datetime.strptime(str(period) + "-01", "%Y-%m-%d").date()
            month_end = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if date_from and month_end.isoformat() < str(date_from):
                continue
            if date_to and month_start.isoformat() > str(date_to):
                continue
            filtered.append(row)
            continue
        raw = row.get("Fecha") or row.get("date") or row.get("fecha")
        if raw is None:
            # Keep non-dated snapshots; a date interval cannot be applied to them.
            filtered.append(row)
            continue
        stamp = str(raw)[:10]
        if date_from and stamp < str(date_from):
            continue
        if date_to and stamp > str(date_to):
            continue
        filtered.append(row)
    return filtered


@app.get("/api/original/reports/{report_type}")
def original_report(report_type: str, year: int | None = None, month: int | None = None,
                    department_id: int | None = None, code: int | None = None, limit: int = 100,
                    date_from: str | None = None, date_to: str | None = None,
                    product_id: int | None = None):
    with db() as c:
        if report_type=="ventas-periodo":
            return _filter_report_date_range(sales_period(c,year,month,department_id,product_id,date_from,date_to),date_from,date_to)
        if report_type=="compras-periodo":
            return _filter_report_date_range(purchases_period(c,year,month,department_id,code,date_from,date_to),date_from,date_to)
        if report_type=="top-ventas":
            return top_sales(c,limit,date_from,date_to,department_id,code)
        if report_type == "ipv":
            return ipv_report(c)
        if report_type in {"stock-productos","existencias"}:
            return inventory_value(c,department_id)
        if report_type=="submayor":
            if code is None or department_id is None:
                raise HTTPException(400,"El submayor requiere código de producto y departamento.")
            return inventory_ledger(c,code,department_id,date_from,date_to)
        if report_type=="ventas-periodo-detallado":
            where = ["lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')"]
            params = []
            if department_id not in (None, 0):
                where.append("CAST(x.Departamento AS INTEGER)=?")
                params.append(int(department_id))
            if date_from:
                where.append("substr(v.Fecha,1,10)>=?")
                params.append(str(date_from))
            if date_to:
                where.append("substr(v.Fecha,1,10)<=?")
                params.append(str(date_to))
            if year is not None:
                where.append("substr(v.Fecha,1,4)=?")
                params.append(str(year))
            if month is not None:
                where.append("CAST(substr(v.Fecha,6,2) AS INTEGER)=?")
                params.append(int(month))
            rows=c.execute('''SELECT d.Departamento AS Departamento,f.Familia AS Familia,
              p.Codigo AS Codigo,p.Nombre AS Nombre,p.PCosto AS PCosto,vd.PVenta AS PVenta,
              SUM(CAST(vd.Cantidad AS REAL)*CAST(x.Cantidad AS REAL)) AS Cantidad,
              SUM(CAST(vd.Cantidad AS REAL)*CAST(x.Cantidad AS REAL))*CAST(vd.PVenta AS REAL) AS Importe
              FROM legacy__Ventas v
              JOIN legacy__Ventas_Detalle vd ON CAST(vd.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
              JOIN legacy__Ventas_Detalle_Codigos x ON CAST(x.IdVenta AS INTEGER)=CAST(vd.IdVenta AS INTEGER)
                AND CAST(x.IdCartaTecnica AS INTEGER)=CAST(vd.IdCartaTecnica AS INTEGER)
              LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(x.Departamento AS TEXT)
              LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS INTEGER)=CAST(x.Codigo AS INTEGER)
              LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.IdFamilia AS TEXT)
              WHERE '''+" AND ".join(where)+'''
              GROUP BY d.Departamento,f.Familia,p.Codigo,p.Nombre,p.PCosto,vd.PVenta
              ORDER BY Departamento,Familia,Codigo LIMIT ?''',
              params+[max(1,min(limit,100000))]).fetchall()
            return [dict(x) for x in rows]
        if report_type=="salidas-periodo":
            where = ["lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')"]
            params = []
            if department_id not in (None, 0):
                where.append("CAST(h.Departamento AS INTEGER)=?")
                params.append(int(department_id))
            if code not in (None, 0):
                where.append("CAST(x.Codigo AS INTEGER)=?")
                params.append(int(code))
            if date_from:
                where.append("substr(CAST(h.Fecha AS TEXT),1,10)>=?")
                params.append(str(date_from))
            if date_to:
                where.append("substr(CAST(h.Fecha AS TEXT),1,10)<=?")
                params.append(str(date_to))
            if year is not None:
                where.append("substr(CAST(h.Fecha AS TEXT),1,4)=?")
                params.append(str(year))
            if month is not None:
                where.append("CAST(substr(CAST(h.Fecha AS TEXT),6,2) AS INTEGER)=?")
                params.append(int(month))
            rows=c.execute('''SELECT substr(h.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
              COUNT(DISTINCT h.IdSalida) AS Documentos,
              SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Valor,
              SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS ImporteCoste,
              SUM(CAST(x.Cantidad AS REAL)) AS Unidades,
              SUM(CAST(x.Cantidad AS REAL)) AS SumaDeCantidad,
              CASE WHEN SUM(CAST(x.Cantidad AS REAL))=0 THEN 0
                   ELSE SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL))/SUM(CAST(x.Cantidad AS REAL)) END AS PromedioDePCosto
              FROM legacy__Salidas h LEFT JOIN legacy__Departamentos d
              ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
              LEFT JOIN legacy__Salidas_Detalle x ON CAST(x.IdSalida AS INTEGER)=CAST(h.IdSalida AS INTEGER)
              WHERE '''+" AND ".join(where)+'''
              GROUP BY substr(h.Fecha,1,7),d.Departamento ORDER BY Periodo DESC''',params).fetchall()
            selected=[dict(x) for x in rows if (year is None or str(x["Periodo"])[:4]==str(year)) and
                    (month is None or int(str(x["Periodo"])[5:7] or 0)==month)]
            return _filter_report_date_range(selected,date_from,date_to)
    raise HTTPException(404,"Informe no encontrado.")

@app.get("/api/original/cash/reconciliation")
def original_cash_reconciliation(date_from: str | None = None, date_to: str | None = None):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "El inicio del período no puede ser posterior al final.")
    with db() as c:
        return cash_register_reconciliation(c, date_from, date_to)



@app.put("/api/original/cash/count")
def original_cash_count_save(payload: dict, request: Request):
    """Save the single legacy ArqueoCUP record (IdVenta=0) in the detected CAB table."""
    denominations = payload.get("denominations") or {}
    if not isinstance(denominations, dict):
        raise HTTPException(400, "El desglose de denominaciones no es válido.")
    try:
        with db() as c:
            result = save_cash_count(c, denominations, payload.get("usd_quantity", 0),
                                     payload.get("exchange_rate", 0))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {**result, "persisted": persisted}


@app.get("/api/original/database/playbook")
def original_database_playbook():
    """Describe how the original business procedures map to the selected database."""
    with db() as c:
        return build_database_playbook(c)


@app.get("/api/original/pos")
def original_pos_sales(limit: int=200):
    with db() as c:
        return list_pos_sales(c,limit)

@app.get("/api/original/pos/{sale_id}")
def original_pos_detail(sale_id: int):
    with db() as c:
        result=pos_sale_detail(c,sale_id)
        if result is None: raise HTTPException(404,"Vale POS no encontrado.")
        return result

@app.post("/api/original/pos",status_code=201)
def original_pos_create(payload: POSCreateIn,request: Request):
    try:
        with db() as c:
            sale_id=create_pos_sale(c,doc_date=payload.date or "",total_cash=payload.total_cash,
                total_transfer=payload.total_transfer,account_house=payload.account_house,
                items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"persisted":persisted}

@app.post("/api/original/pos/{sale_id}/return")
def original_pos_return(sale_id: int,payload: POSReturnIn,request: Request):
    try:
        with db() as c:
            return_pos_sale(c,sale_id,doc_date=payload.date or "",total_cash=payload.total_cash,
                total_transfer=payload.total_transfer,items=[x.model_dump() for x in payload.items])
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"returned":True,"persisted":persisted}

@app.get("/api/original/recipes/{recipe_id}")
def original_recipe_detail(recipe_id: int):
    with db() as c:
        recipe=c.execute("SELECT * FROM legacy__CartasTecnicas WHERE CAST(IdCartaTecnica AS INTEGER)=?",(recipe_id,)).fetchone()
        if not recipe: raise HTTPException(404,"Carta técnica no encontrada.")
        rows=c.execute('''SELECT d.Departamento AS department_id,d.Codigo AS code,p.Nombre AS name,
          d.Cantidad AS quantity,u.UM AS unit,dp.Departamento AS department_name,p.PCosto AS unit_cost
          FROM legacy__CartasTecnicas_Detalle d
          LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(d.Codigo AS TEXT)
          LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.UM AS TEXT)
          LEFT JOIN legacy__Departamentos dp ON CAST(dp.IdDpto AS TEXT)=CAST(d.Departamento AS TEXT)
          WHERE CAST(d.IdCartaTecnica AS INTEGER)=?''',(recipe_id,)).fetchall()
        return {"recipe":dict(recipe),"components":[dict(x) for x in rows]}

@app.post("/api/original/recipes",status_code=201)
def original_recipe_create(payload: RecipeUpsertIn,request: Request):
    require_admin(request)
    try:
        with db() as c:
            recipe_id=create_recipe(c,code=payload.code,name=payload.name,department_id=payload.department_id,
                family_id=payload.family_id,price=payload.price,printer=payload.printer,
                salary_unit=payload.salary_unit,salary_percent=payload.salary_percent,
                active=payload.active,kitchen=payload.kitchen,components=[x.model_dump() for x in payload.components])
    except ValueError as exc: raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":recipe_id,"persisted":persisted}

@app.put("/api/original/recipes/{recipe_id}")
def original_recipe_update(recipe_id: int,payload: RecipeUpsertIn,request: Request):
    require_admin(request)
    try:
        with db() as c:
            update_recipe(c,recipe_id,code=payload.code,name=payload.name,department_id=payload.department_id,
                family_id=payload.family_id,price=payload.price,printer=payload.printer,
                salary_unit=payload.salary_unit,salary_percent=payload.salary_percent,
                active=payload.active,kitchen=payload.kitchen,components=[x.model_dump() for x in payload.components])
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ValueError as exc: raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":recipe_id,"persisted":persisted}

@app.delete("/api/original/recipes/{recipe_id}")
def original_recipe_delete(recipe_id: int,request: Request):
    require_admin(request)
    try:
        with db() as c: delete_recipe(c,recipe_id)
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ValueError as exc: raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"success":True,"persisted":persisted}

@app.get("/api/original/expense-reasons")
def original_expense_reasons():
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__RazonGastos'").fetchone():
            return []
        return [dict(x) for x in c.execute("SELECT IdRazon,Razon FROM legacy__RazonGastos ORDER BY Razon")]

@app.post("/api/original/expense-reasons",status_code=201)
def original_expense_reason_create(payload: ExpenseReasonIn,request: Request):
    require_admin(request)
    try:
        with db() as c:
            reason_id=create_expense_reason(c,payload.reason)
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":reason_id,"persisted":persisted}

@app.get("/api/original/expenses")
def original_expenses(limit: int=200):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__OtrosGastos'").fetchone():
            return []
        rows=c.execute('''SELECT g.*,r.Razon AS RazonNombre FROM legacy__OtrosGastos g
          LEFT JOIN legacy__RazonGastos r ON CAST(r.IdRazon AS TEXT)=CAST(g.Razon AS TEXT)
          ORDER BY CAST(g.IdGastos AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.post("/api/original/expenses",status_code=201)
def original_expense_create(payload: ExpenseCreateIn,request: Request):
    try:
        with db() as c:
            expense_id=create_expense(c,reason_id=payload.reason_id,amount=payload.amount,
                notes=payload.notes,doc_date=payload.date or "",auto=payload.auto)
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":expense_id,"persisted":persisted}

@app.get("/api/original/elaborations")
def original_elaborations(limit: int = 100):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Elaboraciones_Hechas'").fetchone():
            return []
        rows=c.execute('''SELECT h.*,p.Nombre AS Producto,d.Departamento AS DepartamentoNombre,
          (SELECT COUNT(*) FROM legacy__Elaboraciones_Hechas_Detalle x WHERE CAST(x.IdEH AS INTEGER)=CAST(h.IdEH AS INTEGER)) AS Lineas
          FROM legacy__Elaboraciones_Hechas h
          LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(h.Codigo AS TEXT)
          LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
          ORDER BY CAST(h.IdEH AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/elaborations/{elaboration_id}")
def original_elaboration_detail(elaboration_id: int):
    with db() as c:
        header=c.execute("SELECT * FROM legacy__Elaboraciones_Hechas WHERE CAST(IdEH AS INTEGER)=?",(elaboration_id,)).fetchone()
        if not header: raise HTTPException(404,"Elaboración no encontrada.")
        items=c.execute('''SELECT x.*,p.Nombre,p.PCosto,u.UM AS Unidad,d.Departamento AS DepartamentoNombre
          FROM legacy__Elaboraciones_Hechas_Detalle x
          LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS TEXT)=CAST(x.Codigo AS TEXT)
          LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.UM AS TEXT)
          LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(x.Departamento AS TEXT)
          WHERE CAST(x.IdEH AS INTEGER)=?''',(elaboration_id,)).fetchall()
        return {"header":dict(header),"items":[dict(x) for x in items]}

@app.post("/api/original/elaborations",status_code=201)
def original_elaboration_create(payload: ElaborationCreateIn,request: Request):
    try:
        with db() as c:
            elaboration_id=create_elaboration(c,output_code=payload.output_code,department_id=payload.department_id,
                output_quantity=payload.output_quantity,doc_date=payload.date or "",notes=payload.notes,
                items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":elaboration_id,"status":"draft","persisted":persisted}

@app.post("/api/original/elaborations/{elaboration_id}/post")
def original_elaboration_post(elaboration_id: int,request: Request):
    try:
        with db() as c:
            post_elaboration(c,elaboration_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":elaboration_id,"status":"inventariada","persisted":persisted}

@app.get("/api/original/recipe-docs/{doc_type}")
def original_recipe_docs(doc_type: str, limit: int = 100):
    config={"cuentas-casa":("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle"),
            "mermas-ct":("MermasCT","IdMermaCT","MermasCT_Detalle")}
    if doc_type not in config:
        raise HTTPException(404,"Tipo de documento no encontrado.")
    table,id_col,detail_table=config[doc_type]
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+table,)).fetchone():
            return []
        rows=c.execute(f'''SELECT h.*,d.Departamento AS DepartamentoNombre,
          (SELECT COUNT(*) FROM legacy__{detail_table} x WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER)) AS Lineas
          FROM legacy__{table} h LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
          ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.post("/api/original/recipe-docs/{doc_type}",status_code=201)
def original_recipe_doc_create(doc_type: str,payload: RecipeDocCreateIn,request: Request):
    try:
        with db() as c:
            doc_id=create_recipe_consumption_doc(c,doc_type,department_id=payload.department_id,
                doc_date=payload.date or "",notes=payload.notes,items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":doc_id,"status":"draft","persisted":persisted}

@app.post("/api/original/recipe-docs/{doc_type}/{doc_id}/post")
def original_recipe_doc_post(doc_type: str,doc_id: int,request: Request):
    try:
        with db() as c:
            post_recipe_consumption_doc(c,doc_type,doc_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":doc_id,"status":"inventariada","persisted":persisted}

@app.get("/api/original/stock-docs/{doc_type}")
def original_stock_docs(doc_type: str, limit: int = 100):
    config={"salidas":("Salidas","IdSalida"),"mermas":("Mermas","IdMerma"),"transferencias":("Transferencias","IdTransferencia")}
    if doc_type not in config:
        raise HTTPException(404,"Tipo de movimiento no encontrado.")
    table,id_col=config[doc_type]
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=? ",("legacy__"+table,)).fetchone():
            return []
        if doc_type=="transferencias":
            sql='''SELECT h.*,o.Departamento AS OrigenNombre,d.Departamento AS DestinoNombre,
              (SELECT COUNT(*) FROM legacy__Transferencias_Detalle x WHERE x.IdTransferencia=h.IdTransferencia) AS Lineas
              FROM legacy__Transferencias h
              LEFT JOIN legacy__Departamentos o ON CAST(o.IdDpto AS TEXT)=CAST(h.Origen AS TEXT)
              LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
              ORDER BY CAST(h.IdTransferencia AS INTEGER) DESC LIMIT ?'''
        else:
            sql=f'''SELECT h.*,d.Departamento AS DepartamentoNombre,
              (SELECT COUNT(*) FROM legacy__{table}_Detalle x WHERE x.{id_col}=h.{id_col}) AS Lineas
              FROM legacy__{table} h LEFT JOIN legacy__Departamentos d
              ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
              ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?'''
        return [dict(x) for x in c.execute(sql,(max(1,min(limit,100000)),))]

@app.post("/api/original/stock-docs/{doc_type}",status_code=201)
def original_stock_doc_create(doc_type: str, payload: StockDocCreateIn, request: Request):
    try:
        with db() as c:
            doc_id=create_stock_doc(c,doc_type,department_id=payload.department_id,
                origin_department_id=payload.origin_department_id,client=payload.client,
                notes=payload.notes,doc_date=payload.date or "",
                items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":doc_id,"status":"draft","persisted":persisted}

@app.post("/api/original/stock-docs/{doc_type}/{doc_id}/post")
def original_stock_doc_post(doc_type: str, doc_id: int, request: Request):
    try:
        with db() as c:
            post_stock_doc(c,doc_type,doc_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":doc_id,"status":"inventariada","persisted":persisted}

@app.get("/api/original/recipes")
def original_recipes(department_id: int | None = None, active_only: bool = True):
    with db() as c:
        rows=list_recipes(c,department_id)
    if active_only:
        rows=[r for r in rows if as_true(r["Activa"])]
    return rows

@app.get("/api/original/sales")
def original_sales(year: int | None = None, month: int | None = None, date_from: str | None = None, date_to: str | None = None, department_id: int | None = None, limit: int = 100):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas'").fetchone():
            return []
        rows=c.execute('''SELECT v.*,d.Departamento AS DepartamentoNombre,
          COALESCE((SELECT SUM(CAST(x.PVenta AS REAL)*CAST(x.Cantidad AS REAL))
            FROM legacy__Ventas_Detalle x WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)),0) AS Importe,
          COALESCE((SELECT SUM(CAST(e.Cantidad AS REAL))
            FROM legacy__Ventas_Extracciones e WHERE CAST(e.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)),0) AS Extracciones
          FROM legacy__Ventas v LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
          ORDER BY CAST(v.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            sale_date=str(item.get("Fecha",""))[:10]
            if year is not None and sale_date[:4] != str(year): continue
            if month is not None and int(sale_date[5:7] or 0) != month: continue
            if date_from and sale_date < date_from[:10]: continue
            if date_to and sale_date > date_to[:10]: continue
            if department_id is not None and str(item.get("Departamento","")) != str(department_id): continue
            item["TOTAL"]=float(item["Importe"] or 0)-float(item["Extracciones"] or 0)
            result.append(item)
        return result

@app.get("/api/original/sales/{sale_id}")
def original_sale_detail(sale_id: int):
    with db() as c:
        header=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Venta no encontrada.")
        items=c.execute('''SELECT x.*,r.Codigo,r.Nombre,r.SalarioUnidad,r.SalarioPorciento
          FROM legacy__Ventas_Detalle x LEFT JOIN legacy__CartasTecnicas r
          ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)
          WHERE CAST(x.IdVenta AS INTEGER)=?''',(sale_id,)).fetchall()
        extractions=c.execute("SELECT * FROM legacy__Ventas_Extracciones WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchall()
        return {"header":dict(header),"items":[dict(x) for x in items],"extractions":[dict(x) for x in extractions]}

@app.post("/api/original/sales", status_code=201)
def original_sale_create(payload: SaleCreateOriginalIn, request: Request):
    with db() as c:
        recipes={int(float(x["IdCartaTecnica"])):x for x in list_recipes(c)}
        total=sum(float((payload_item.unit_price if payload_item.unit_price is not None else recipes.get(payload_item.recipe_id,{}).get("PVenta",0)) or 0)*payload_item.quantity for payload_item in payload.items)
        cash=payload.total_cash if payload.total_cash is not None else total
        transfer=payload.total_transfer if payload.total_transfer is not None else max(0,total-cash)
        if cash+transfer>total+0.01:
            raise HTTPException(400,"Los pagos superan el importe de la venta.")
        user=getattr(request.state,"current_user",None) or {}
        try:
            sale_id=create_sale(c,department_id=payload.department_id,doc_date=payload.date or "",
                notes=payload.notes,total_cash=cash,total_transfer=transfer,
                consignment=payload.consignment,client=payload.client,delivered_to=payload.delivered_to,
                cashier=user.get("username","web"),
                items=[x.model_dump() for x in payload.items],
                extractions=[x.model_dump() for x in payload.extractions])
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"status":"draft","amount":round(total,2),"persisted":persisted}



@app.get("/api/original/sales/{sale_id}/stock-check")
def original_sale_stock_check(sale_id: int):
    try:
        with db() as c:
            return sale_stock_check(c,sale_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc


@app.put("/api/original/sales/{sale_id}")
def original_sale_update(sale_id: int, payload: SaleCreateOriginalIn, request: Request):
    with db() as c:
        recipes={int(float(x["IdCartaTecnica"])):x for x in list_recipes(c)}
        total=sum(float((item.unit_price if item.unit_price is not None else recipes.get(item.recipe_id,{}).get("PVenta",0)) or 0)*item.quantity for item in payload.items)
        cash=payload.total_cash if payload.total_cash is not None else total
        transfer=payload.total_transfer if payload.total_transfer is not None else max(0,total-cash)
        if cash+transfer>total+0.01:
            raise HTTPException(400,"Los pagos superan el importe de la venta.")
        user=getattr(request.state,"current_user",None) or {}
        try:
            update_sale(c,sale_id,department_id=payload.department_id,doc_date=payload.date or "",
                notes=payload.notes,total_cash=cash,total_transfer=transfer,
                consignment=payload.consignment,client=payload.client,delivered_to=payload.delivered_to,
                cashier=user.get("username","web"),items=[x.model_dump() for x in payload.items],
                extractions=[x.model_dump() for x in payload.extractions])
        except LookupError as exc:
            raise HTTPException(404,str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"status":"draft","amount":round(total,2),"persisted":persisted}


@app.delete("/api/original/sales/{sale_id}")
def original_sale_delete(sale_id: int, request: Request):
    try:
        with db() as c:
            delete_sale(c,sale_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"deleted":True,"persisted":persisted}

@app.post("/api/original/sales/{sale_id}/post")
def original_sale_post(sale_id: int, request: Request):
    try:
        with db() as c:
            post_sale(c,sale_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"status":"inventariada","persisted":persisted}

@app.post("/api/original/sales/{sale_id}/pay")
def original_sale_pay(sale_id: int, amount: float, request: Request):
    with db() as c:
        header=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Venta no encontrada.")
        if not as_true(header["Consignacion"]):
            raise HTTPException(409,"Solo se pueden registrar pagos de ventas por consignación.")
        total=c.execute("SELECT COALESCE(SUM(CAST(PVenta AS REAL)*CAST(Cantidad AS REAL)),0) FROM legacy__Ventas_Detalle WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()[0]
        if amount<0 or amount>float(total or 0):
            raise HTTPException(400,"El importe pagado no es válido.")
        c.execute("UPDATE legacy__Ventas SET Pagado=? WHERE CAST(IdVenta AS INTEGER)=?",(amount,sale_id))
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":sale_id,"paid":amount,"persisted":persisted}

@app.get("/api/original/receipts")
def original_receipts(limit: int = 100):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Recepciones'").fetchone():
            return []
        rows=c.execute('''SELECT r.*,d.Departamento AS DepartamentoNombre,
          (SELECT COUNT(*) FROM legacy__Recepciones_Detalle x WHERE x.IdRecepcion=r.IdRecepcion) AS Lineas
          FROM legacy__Recepciones r LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT)
          ORDER BY CAST(r.IdRecepcion AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/receipts/{receipt_id}")
def original_receipt_detail(receipt_id: int):
    with db() as c:
        header=c.execute("SELECT * FROM legacy__Recepciones WHERE CAST(IdRecepcion AS INTEGER)=?",(receipt_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Recepción no encontrada.")
        details=c.execute('''SELECT d.*,p.Nombre,p.UM,u.UM AS Unidad
          FROM legacy__Recepciones_Detalle d LEFT JOIN legacy__Productos p
          ON CAST(p.Codigo AS TEXT)=CAST(d.Codigo AS TEXT)
          LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.UM AS TEXT)
          WHERE CAST(d.IdRecepcion AS INTEGER)=?''',(receipt_id,)).fetchall()
        return {"header":dict(header),"items":[dict(x) for x in details]}

@app.post("/api/original/receipts", status_code=201)
def original_receipt_create(payload: ReceiptCreateIn, request: Request):
    try:
        with db() as c:
            receipt_id=create_receipt(c,department_id=payload.department_id,supplier=payload.supplier,
                notes=payload.notes,doc_date=payload.date or "",items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persist_database(getattr(request.state,"supabase_token",None))
    return {"id":receipt_id,"status":"draft","persisted":PERSISTENCE_STATUS.get("saved",False)}

@app.post("/api/original/receipts/{receipt_id}/post")
def original_receipt_post(receipt_id: int, request: Request):
    try:
        with db() as c:
            post_receipt(c,receipt_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    persist_database(getattr(request.state,"supabase_token",None))
    return {"id":receipt_id,"status":"inventariada","persisted":PERSISTENCE_STATUS.get("saved",False)}

@app.get("/api/original/stock")
def original_stock(department: int | None = None, code: int | None = None, active_only: bool = False):
    with db() as c:
        rows = calculate_stock(c, department=department, code=code)
    if active_only:
        rows=[r for r in rows if r["active"]]
    return rows

@app.get("/api/original/departments")
def original_departments():
    with db() as c:
        resolved = _master_schema_entity(c, "departamentos")
        if not resolved:
            return []
        table, id_col, label_col = resolved
        return [dict(r) for r in c.execute(
            f"SELECT {quote_identifier(id_col)} AS id, {quote_identifier(label_col)} AS name "
            f"FROM {quote_identifier(table)} ORDER BY CAST({quote_identifier(id_col)} AS INTEGER)"
        )]

@app.get("/api/legacy/status")
def legacy_status():
    try:
        with db() as connection:
            state = connection.execute(
                "SELECT sha256,source_name,imported_at,table_count FROM _legacy_import_state WHERE id=1"
            ).fetchone()
    except sqlite3.OperationalError:
        state = None
    if not state:
        return {"available": False, "imported": False, "already_current": False,
                "table_count": 0, "reason": "awaiting_desktop_sync"}
    return {"available": True, "imported": True, "already_current": True,
            "sha256": state["sha256"], "path": state["source_name"],
            "imported_at": state["imported_at"], "table_count": int(state["table_count"])}

@app.get("/api/legacy/tables")
def legacy_tables():
    with db() as c:
        return [t for t in read_legacy_tables(c) if t["name"] not in {"Usuarios", "Config"}]

@app.get("/api/legacy/tables/{table_name}")
def legacy_table_rows(table_name: str, q: str = "", offset: int = 0, limit: int = 100,
                      date_from: str | None = None, date_to: str | None = None,
                      department_id: int | None = None):
    with db() as c:
        if table_name in {"Usuarios", "Config"}:
            raise HTTPException(403, "Esta tabla contiene información sensible y no se expone como consulta genérica.")
        tables = [t for t in read_legacy_tables(c) if t["name"] not in {"Usuarios", "Config"}]
        match = next((t for t in tables if t["name"] == table_name), None)
        if not match:
            raise HTTPException(404, "Tabla original no encontrada.")
        actual = "legacy__" + table_name
        quoted = '"' + actual.replace('"', '""') + '"'
        cols = match["columns"]
        clauses = []
        params = []
        if q:
            clauses.append("(" + " OR ".join('CAST("' + col.replace('"','""') + '" AS TEXT) LIKE ?' for col in cols) + ")")
            params.extend([f"%{q}%"] * len(cols))
        if table_name.casefold() == "ventas":
            normalized = {str(col).casefold(): col for col in cols}
            date_col = normalized.get("fecha")
            department_col = normalized.get("departamento")
            if date_col and date_from:
                safe_date_col = '"' + date_col.replace('"','""') + '"'
                clauses.append("substr(CAST(" + safe_date_col + " AS TEXT),1,10)>=?")
                params.append(str(date_from))
            if date_col and date_to:
                safe_date_col = '"' + date_col.replace('"','""') + '"'
                clauses.append("substr(CAST(" + safe_date_col + " AS TEXT),1,10)<=?")
                params.append(str(date_to))
            if department_col and department_id not in (None, 0):
                safe_department_col = '"' + department_col.replace('"','""') + '"'
                clauses.append("CAST(" + safe_department_col + " AS INTEGER)=?")
                params.append(int(department_id))
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        total = c.execute(f"SELECT COUNT(*) FROM {quoted}{where}", params).fetchone()[0]
        safe_limit = max(1, min(limit, 250))
        safe_offset = max(0, offset)
        rows = c.execute(f"SELECT * FROM {quoted}{where} LIMIT ? OFFSET ?",
                         params + [safe_limit, safe_offset]).fetchall()
        return {"table": table_name, "columns": cols, "rows": [dict(r) for r in rows],
                "total": total, "offset": safe_offset, "limit": safe_limit}


# 240 Control System: read-only general API v1 and authenticated MCP server.
MCP_PROTOCOL_VERSION = "2026-07-28"
MCP_LEGACY_PROTOCOL_VERSION = "2025-03-26"
MCP_SERVER_INFO = {"name": "240-control-system", "version": "1.0.0"}

def _mcp_table_catalog():
    with db() as connection:
        return [
            item for item in read_legacy_tables(connection)
            if item["name"] not in {"Usuarios", "Config"}
        ]

def _mcp_query_table(table_name: str, q: str = "", offset: int = 0, limit: int = 100):
    if table_name in {"Usuarios", "Config"}:
        raise ValueError("Esta tabla contiene información sensible.")
    with db() as connection:
        tables = _mcp_table_catalog()
        match = next((item for item in tables if item["name"] == table_name), None)
        if not match:
            raise ValueError("Tabla original no encontrada o no autorizada.")
        actual = "legacy__" + table_name
        quoted = '"' + actual.replace('"', '""') + '"'
        columns = match["columns"]
        where = ""
        params = []
        if q:
            where = " WHERE " + " OR ".join(
                'CAST("' + column.replace('"', '""') + '" AS TEXT) LIKE ?'
                for column in columns
            )
            params = [f"%{q}%"] * len(columns)
        total = int(connection.execute(
            f"SELECT COUNT(*) FROM {quoted}{where}", params
        ).fetchone()[0])
        safe_limit = max(1, min(int(limit), 250))
        safe_offset = max(0, int(offset))
        rows = connection.execute(
            f"SELECT * FROM {quoted}{where} LIMIT ? OFFSET ?",
            params + [safe_limit, safe_offset]
        ).fetchall()
        return {
            "table": table_name, "columns": columns,
            "rows": [dict(row) for row in rows],
            "total": total, "offset": safe_offset, "limit": safe_limit,
            "has_more": safe_offset + len(rows) < total
        }

def _mcp_tools():
    return [
        {
            "name": "get_dashboard",
            "description": "Obtiene los indicadores generales del negocio seleccionado.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
        },
        {
            "name": "list_business_data_tables",
            "description": "Enumera las tablas empresariales disponibles, sus columnas y cantidades de registros. Excluye tablas sensibles de autenticación.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
        },
        {
            "name": "query_business_table",
            "description": "Consulta una tabla empresarial con búsqueda y paginación. Solo lectura; máximo 250 filas por llamada. Repite usando offset hasta has_more=false.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "table_name": {"type": "string"},
                    "q": {"type": "string", "default": ""},
                    "offset": {"type": "integer", "minimum": 0, "default": 0},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100}
                },
                "required": ["table_name"], "additionalProperties": False
            }
        },
        {
            "name": "get_original_business_report",
            "description": "Ejecuta un informe empresarial implementado a partir de la lógica original. Solo lectura.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "report_type": {"type": "string", "enum": [
                        "ventas-periodo", "compras-periodo", "top-ventas",
                        "ipv", "stock-productos", "existencias", "submayor",
                        "ventas-periodo-detallado", "salidas-periodo"
                    ]},
                    "year": {"type": "integer"},
                    "month": {"type": "integer", "minimum": 1, "maximum": 12},
                    "department_id": {"type": "integer"},
                    "code": {"type": "integer"},
                    "offset": {"type": "integer", "minimum": 0, "default": 0},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}
                },
                "required": ["report_type"], "additionalProperties": False
            }
        }
    ]

def _require_ai_scope(request: Request | None, scope: str):
    # Ordinary signed-in users retain the normal UI permissions. External AI
    # tokens, however, must explicitly carry every requested read scope; an
    # empty scope list is not an unrestricted grant.
    user = getattr(request.state, "current_user", None) if request is not None else None
    is_ai_client = bool(
        (isinstance(user, dict) and str(user.get("id", "")).startswith("ai:"))
        or (request is not None and hasattr(request.state, "ai_access"))
    )
    access = getattr(request.state, "ai_access", None) if request is not None else None
    if is_ai_client and (not isinstance(access, dict) or scope not in access.get("scopes", [])):
        raise ValueError("La autorización de esta IA no incluye el permiso " + scope + ".")

def _table_scope(table_name: str) -> str:
    name = table_name.lower()
    if any(term in name for term in ("producto", "existencia", "stock", "familia", "um", "departamento", "carta")):
        return "read:inventory"
    if any(term in name for term in ("venta", "pos", "devolucion", "caja")):
        return "read:sales"
    if any(term in name for term in ("compra", "recepcion", "proveedor")):
        return "read:purchases"
    if any(term in name for term in ("gasto", "ingreso", "pago", "efectivo", "transferencia", "cuenta")):
        return "read:finance"
    return "read:operations"

def _report_scope(report_type: str) -> str:
    if report_type in {"ventas-periodo", "top-ventas", "ventas-periodo-detallado"}:
        return "read:sales"
    if report_type == "compras-periodo":
        return "read:purchases"
    if report_type in {"ipv", "stock-productos", "existencias", "submayor"}:
        return "read:inventory"
    if report_type == "salidas-periodo":
        return "read:operations"
    return "read:operations"

def _mcp_tool_call(name: str, arguments: dict, request: Request | None = None):
    arguments = arguments or {}
    if name == "get_dashboard":
        _require_ai_scope(request, "read:dashboard")
        return dashboard()
    if name == "list_business_data_tables":
        _require_ai_scope(request, "read:catalog")
        return _mcp_table_catalog()
    if name == "query_business_table":
        table_name = str(arguments.get("table_name", ""))
        _require_ai_scope(request, _table_scope(table_name))
        return _mcp_query_table(
            table_name, str(arguments.get("q", "")),
            int(arguments.get("offset", 0)), int(arguments.get("limit", 100))
        )
    if name == "get_original_business_report":
        report_type = str(arguments.get("report_type", ""))
        allowed = {
            "ventas-periodo", "compras-periodo", "top-ventas",
            "ipv", "stock-productos", "existencias", "submayor",
            "ventas-periodo-detallado", "salidas-periodo"
        }
        if report_type not in allowed:
            raise ValueError("Tipo de informe no permitido.")
        _require_ai_scope(request, _report_scope(report_type))
        return _original_report_page(
            report_type, arguments.get("year"), arguments.get("month"),
            arguments.get("department_id"), arguments.get("code"),
            int(arguments.get("offset", 0)), int(arguments.get("limit", 100))
        )
    raise ValueError("Herramienta MCP desconocida.")

class BusinessUiUpdateIn(BaseModel):
    ui_mode: str = "default"
    interface_path: str | None = None
    interface_version: str | None = None
    config: dict = Field(default_factory=dict)

@app.get("/api/business/ui")
def get_business_ui(request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión de negocio.")
    try:
        result = supabase_rpc("cs240_get_business_ui", {}, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo consultar la configuración de interfaz.") from exc
    if result.get("error"):
        raise HTTPException(401, "La sesión no tiene acceso a la configuración del negocio.")
    return result

@app.put("/api/business/ui")
def set_business_ui(payload: BusinessUiUpdateIn, request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión de propietario o administrador.")
    if payload.ui_mode not in {"default", "custom"}:
        raise HTTPException(400, "Modo de interfaz no válido.")
    if payload.ui_mode == "custom" and not payload.interface_path:
        raise HTTPException(400, "La interfaz personalizada requiere una ruta publicada.")
    try:
        result = supabase_rpc("cs240_set_business_ui", {
            "p_ui_mode": payload.ui_mode,
            "p_interface_path": payload.interface_path,
            "p_interface_version": payload.interface_version,
            "p_config": payload.config
        }, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la configuración de interfaz.") from exc
    if result.get("error") == "admin_required":
        raise HTTPException(403, "Solo el propietario o administrador del negocio puede personalizar su interfaz.")
    if result.get("error"):
        raise HTTPException(400, "La configuración de interfaz no es válida.")
    return result

class AiTokenCreateIn(BaseModel):
    label: str = Field(min_length=2, max_length=80)
    scopes: list[str] = Field(min_length=1)
    expires_days: int = Field(default=30, ge=1, le=90)
    permanent: bool = False

@app.post("/api/admin/ai-tokens")
def admin_issue_ai_token(payload: AiTokenCreateIn, request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión administrativa.")
    raw_token = "240ai_" + secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    allowed = {"read:dashboard", "read:catalog", "read:inventory", "read:sales",
               "read:purchases", "read:finance", "read:operations"}
    if not set(payload.scopes).issubset(allowed):
        raise HTTPException(400, "Uno o más permisos no están permitidos.")
    expires_at = None if payload.permanent else (datetime.now(timezone.utc) + timedelta(days=payload.expires_days)).isoformat()
    try:
        result = supabase_rpc("cs240_issue_ai_token", {
            "p_token_hash": token_hash, "p_label": payload.label,
            "p_scopes": payload.scopes, "p_expires_at": expires_at
        }, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo registrar la autorización de IA.") from exc
    if not result.get("success"):
        raise HTTPException(403, "El usuario no tiene permisos para emitir autorizaciones de IA.")
    return {**result, "token": raw_token, "warning": "Guarde este token ahora. No volverá a mostrarse."}

@app.get("/api/admin/ai-tokens")
def admin_list_ai_tokens(request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión administrativa.")
    try:
        result = supabase_rpc("cs240_list_ai_tokens", {}, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudieron consultar las autorizaciones de IA.") from exc
    if result.get("error"):
        raise HTTPException(403, "Se requieren permisos de propietario o administrador.")
    return result

@app.delete("/api/admin/ai-tokens/{token_id}")
def admin_revoke_ai_token(token_id: str, request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión administrativa.")
    try:
        result = supabase_rpc("cs240_revoke_ai_token", {"p_token_id": token_id}, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo revocar la autorización de IA.") from exc
    if result.get("error"):
        raise HTTPException(403, "Se requieren permisos de propietario o administrador.")
    return result

@app.get("/api/v1/catalog")
def api_v1_catalog(request: Request):
    _require_ai_scope(request, "read:catalog")
    return {
        "service": "240 Control System",
        "mode": "read-only",
        "tables": _mcp_table_catalog(),
        "reports": ["ventas-periodo", "compras-periodo", "top-ventas", "ipv",
                    "stock-productos", "existencias", "submayor",
                    "ventas-periodo-detallado", "salidas-periodo"]
    }

@app.get("/api/v1/reports/{report_type}")
def _original_report_page(report_type: str, year: int | None = None,
                         month: int | None = None, department_id: int | None = None,
                         code: int | None = None, offset: int = 0, limit: int = 100,
                         date_from: str | None = None, date_to: str | None = None,
                         product_id: int | None = None):
    safe_offset = max(0, int(offset))
    safe_limit = max(1, min(int(limit), 100000))
    if report_type == "ventas-periodo-detallado":
        with db() as connection:
            where = ["lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')"]
            params = []
            if year is not None:
                where.append("substr(v.Fecha,1,4)=?")
                params.append(str(year))
            if month is not None:
                where.append("CAST(substr(v.Fecha,6,2) AS INTEGER)=?")
                params.append(int(month))
            if date_from is not None:
                where.append("substr(v.Fecha,1,10)>=?")
                params.append(str(date_from))
            if date_to is not None:
                where.append("substr(v.Fecha,1,10)<=?")
                params.append(str(date_to))
            if department_id not in (None, 0):
                where.append("CAST(x.Departamento AS INTEGER)=?")
                params.append(int(department_id))
            joins = """
                FROM legacy__Ventas v
                JOIN legacy__Ventas_Detalle vd ON CAST(vd.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
                JOIN legacy__Ventas_Detalle_Codigos x ON CAST(x.IdVenta AS INTEGER)=CAST(vd.IdVenta AS INTEGER)
                  AND CAST(x.IdCartaTecnica AS INTEGER)=CAST(vd.IdCartaTecnica AS INTEGER)
                LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(x.Departamento AS TEXT)
                LEFT JOIN legacy__Productos p ON CAST(p.Codigo AS INTEGER)=CAST(x.Codigo AS INTEGER)
                LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.IdFamilia AS TEXT)
            """
            where_sql = " AND ".join(where)
            group_sql = " GROUP BY d.Departamento,f.Familia,p.Codigo,p.Nombre,p.PCosto,vd.PVenta"
            total = int(connection.execute(
                "SELECT COUNT(*) FROM (SELECT d.Departamento,f.Familia,p.Codigo,p.Nombre,p.PCosto,vd.PVenta " +
                joins + " WHERE " + where_sql + group_sql + ")",
                params
            ).fetchone()[0])
            rows = connection.execute(
                """SELECT d.Departamento AS Departamento,f.Familia AS Familia,
                   p.Codigo AS Codigo,p.Nombre AS Nombre,p.PCosto AS PCosto,vd.PVenta AS PVenta,
                   SUM(CAST(vd.Cantidad AS REAL)*CAST(x.Cantidad AS REAL)) AS Cantidad,
                   SUM(CAST(vd.Cantidad AS REAL)*CAST(x.Cantidad AS REAL))*CAST(vd.PVenta AS REAL) AS Importe
                   """ + joins + " WHERE " + where_sql + group_sql +
                " ORDER BY Departamento,Familia,Codigo LIMIT ? OFFSET ?",
                params + [safe_limit, safe_offset]
            ).fetchall()
            page = [dict(row) for row in rows]
    else:
        # Materialize the complete report before slicing the requested page.
        # Passing safe_offset + safe_limit here made the first response report
        # its truncated length as `total`, disabling the Next button at row 100.
        result = original_report(
            report_type, year, month, department_id, code,
            100000, date_from, date_to, product_id
        )
        if not isinstance(result, list):
            return {"rows": result, "total": 1, "offset": 0, "limit": 1, "has_more": False}
        total = len(result)
        page = result[safe_offset:safe_offset + safe_limit]
        summary = None
        if report_type == "ventas-periodo":
            with db() as connection:
                summary = sales_period_summary(connection, result, date_from, date_to, year, month)
    response = {
        "rows": page, "total": total, "offset": safe_offset,
        "limit": safe_limit, "has_more": safe_offset + len(page) < total
    }
    if report_type == "ventas-periodo" and summary is not None:
        response["summary"] = summary
    return response

def api_v1_report(report_type: str, request: Request, year: int | None = None,
                  month: int | None = None, department_id: int | None = None,
                  code: int | None = None, offset: int = 0, limit: int = 100,
                  date_from: str | None = None, date_to: str | None = None,
                  product_id: int | None = None):
    try:
        _require_ai_scope(request, _report_scope(report_type))
        return _original_report_page(report_type, year, month, department_id, code, offset, limit, date_from, date_to, product_id)
    except ValueError as exc:
        raise HTTPException(403, str(exc)) from exc

@app.get("/api/v1/tables/{table_name}")
def api_v1_table(table_name: str, request: Request, q: str = "", offset: int = 0, limit: int = 100):
    try:
        _require_ai_scope(request, _table_scope(table_name))
        return _mcp_query_table(table_name, q, offset, limit)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc

@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """Stateless MCP 2026-07-28 endpoint with a 2025-03-26 compatibility path."""
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({
            "jsonrpc": "2.0", "id": None,
            "error": {"code": -32700, "message": "Invalid JSON"}
        }, status_code=400)
    if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0":
        return JSONResponse({
            "jsonrpc": "2.0", "id": payload.get("id") if isinstance(payload, dict) else None,
            "error": {"code": -32600, "message": "Invalid JSON-RPC request"}
        }, status_code=400)

    request_id = payload.get("id")
    method = payload.get("method")
    params = payload.get("params") or {}
    if not isinstance(params, dict):
        params = {}
    protocol_header = request.headers.get("mcp-protocol-version")
    method_header = request.headers.get("mcp-method")
    name_header = request.headers.get("mcp-name")
    meta = params.get("_meta") or {}
    body_version = meta.get("io.modelcontextprotocol/protocolVersion") if isinstance(meta, dict) else None

    modern = protocol_header == MCP_PROTOCOL_VERSION
    legacy = protocol_header in (None, MCP_LEGACY_PROTOCOL_VERSION)

    def protocol_error(code: int, message: str):
        return JSONResponse({
            "jsonrpc": "2.0", "id": request_id,
            "error": {"code": code, "message": message,
                      "data": {"supportedVersions": [MCP_PROTOCOL_VERSION]}}
        }, status_code=400)

    def success(result: dict, cache_scope: str | None = None, ttl_ms: int | None = None):
        if modern:
            result.setdefault("resultType", "complete")
            result.setdefault("_meta", {"io.modelcontextprotocol/serverInfo": MCP_SERVER_INFO})
            if cache_scope is not None:
                result["cacheScope"] = cache_scope
            if ttl_ms is not None:
                result["ttlMs"] = ttl_ms
        return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result})

    if not modern and not legacy:
        return protocol_error(-32022, "Unsupported protocol version. Supported: 2026-07-28.")
    if modern:
        if not body_version or body_version != protocol_header:
            return protocol_error(-32020, "MCP-Protocol-Version header does not match params._meta protocolVersion.")
        if not method_header or method_header != method:
            return protocol_error(-32020, "Mcp-Method header is missing or does not match the JSON-RPC method.")
        if method == "tools/call":
            expected_name = str(params.get("name", ""))
            if not name_header or name_header != expected_name:
                return protocol_error(-32020, "Mcp-Name header is missing or does not match params.name.")

    # The 2026-07-28 core is stateless: no initialize handshake and no ping.
    if modern and request_id is None:
        return Response(status_code=202)
    if method == "server/discover" and modern:
        return success({
            "supportedVersions": [MCP_PROTOCOL_VERSION],
            "capabilities": {"tools": {"listChanged": False}},
            "instructions": (
                "240 Control System exposes read-only business data for the business "
                "bound to the authenticated AI token. Business tables and reports are "
                "paged with offset/limit. No tool can modify data.CAB."
            )
        }, cache_scope="public", ttl_ms=3600000)
    if legacy and method == "initialize":
        return JSONResponse({
            "jsonrpc": "2.0", "id": request_id,
            "result": {
                "protocolVersion": MCP_LEGACY_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": MCP_SERVER_INFO,
                "instructions": "Legacy read-only compatibility mode for 240 Control System."
            }
        })
    if legacy and method == "notifications/initialized":
        return Response(status_code=202)
    if legacy and method == "ping":
        return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": {}})
    if method == "tools/list":
        return success({"tools": _mcp_tools()}, cache_scope="private", ttl_ms=60000)
    if method == "tools/call":
        try:
            # Resolve external AI grants again at the MCP boundary. Some ASGI
            # middleware stacks do not preserve request.state across mounted
            # applications; the bearer token must never become an unscoped user.
            ai_access = getattr(request.state, "ai_access", None)
            current_user = getattr(request.state, "current_user", None)
            if not ai_access and (not current_user or str(current_user.get("id", "")).startswith("ai:")):
                # The Supabase gateway authenticates to the private Space with
                # its own HF token and forwards the owner's AI grant separately.
                # Prefer that forwarded end-user credential, falling back to a
                # direct Bearer token for clients that call the Space themselves.
                authorization = request.headers.get(
                    "x-cs240-user-authorization", request.headers.get("authorization", "")
                )
                bearer = authorization[7:].strip() if authorization.lower().startswith("bearer ") else ""
                if bearer:
                    token_hash = hashlib.sha256(bearer.encode()).hexdigest()
                    validated = supabase_rpc("cs240_validate_ai_token", {"p_token_hash": token_hash})
                    if validated.get("valid"):
                        ai_access = {
                            "token_hash": token_hash,
                            "token_id": validated.get("token_id"),
                            "business_id": validated.get("business_id"),
                            "scopes": validated.get("scopes") or [],
                            "label": validated.get("label", "AI client")
                        }
                        request.state.ai_access = ai_access
                        request.state.current_user = {
                            "id": "ai:" + str(validated.get("token_id")),
                            "username": ai_access["label"], "admin": False,
                            "selected_business_id": validated.get("business_id")
                        }
            result = _mcp_tool_call(str(params.get("name", "")), params.get("arguments") or {}, request)
            structured_result = result if isinstance(result, dict) else {"items": result}
            ai_access = getattr(request.state, "ai_access", None)
            if ai_access:
                row_count = len(result.get("rows", [])) if isinstance(result, dict) else (len(result) if isinstance(result, list) else 1)
                try:
                    supabase_rpc("cs240_log_ai_access", {
                        "p_token_hash": ai_access["token_hash"],
                        "p_resource": str(params.get("name", "mcp")),
                        "p_rows": row_count
                    })
                except Exception:
                    pass
            return success({
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, default=str)}],
                "structuredContent": structured_result,
                "isError": False
            })
        except (ValueError, LookupError) as exc:
            return success({
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True
            })
        except Exception:
            return success({
                "content": [{"type": "text", "text": "Error interno al ejecutar la consulta."}],
                "isError": True
            })
    return JSONResponse({
        "jsonrpc": "2.0", "id": request_id,
        "error": {"code": -32601, "message": "Method not found"}
    }, status_code=404)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
def home():
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))

# Gradio Server registers its own root handler. Put the business UI route first
# so "/" serves the reconstructed Control System interface, not Gradio's shell.
for _route_index, _route in enumerate(app.router.routes):
    if getattr(_route, "path", None) == "/" and getattr(_route, "name", None) == "home":
        app.router.routes.insert(0, app.router.routes.pop(_route_index))
        break


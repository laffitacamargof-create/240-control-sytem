import asyncio, os, sqlite3, hashlib, secrets, base64, gzip, json, uuid, subprocess, hmac, unicodedata
from pathlib import Path
import shutil
from threading import Lock
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from io import BytesIO
from contextvars import ContextVar
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import httpx
from .legacy_access import inspect_access, import_access, read_legacy_tables
from .module_catalog import get_modules, get_module
from .original_logic import calculate_stock, glob_contains_pattern, list_original_products, sql_search_text_expr
from .original_reports import sales_period, purchases_period, outputs_period, top_sales, sales_detail, sales_quantity_timeseries, inventory_value, inventory_ledger, general_report
from .original_cash import cash_register_reconciliation, save_cash_count
from .schema_adapter import build_database_playbook
from .original_operations import create_product as create_original_product, update_product as update_original_product, delete_product as delete_original_product, create_receipt, post_receipt, create_sale, post_sale, list_recipes, create_stock_doc, post_stock_doc, create_recipe_consumption_doc, post_recipe_consumption_doc, create_elaboration, post_elaboration, create_expense, create_expense_reason, create_pos_sale, return_pos_sale, list_pos_sales, pos_sale_detail, create_recipe, update_recipe, delete_recipe, update_sale, delete_sale, sale_stock_check, as_true
from .platform_audit import write_platform_audit, list_platform_audit
from .enterprise_extensions import UIConfig
from .exchange_rates import get_rates as get_exchange_rates, load_cache as load_exchange_rate_cache, refresh_once as refresh_exchange_rates, start_daily_scheduler as start_exchange_rate_scheduler

def _search_norm(value):
    """Lowercase without accents, for multiword product search."""
    return "".join(ch for ch in unicodedata.normalize("NFD", str(value or "")) if not unicodedata.combining(ch)).casefold()

def _search_tokens(q):
    return [token for token in _search_norm(q).split() if token]

def _multiword_match(text, q):
    haystack = _search_norm(text)
    return all(token in haystack for token in _search_tokens(q))

def _legacy_cols(c, table):
    return {r[1] for r in c.execute(f'PRAGMA table_info("legacy__{table}")')}

def _legacy_has(c, table):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                     ("legacy__" + table,)).fetchone() is not None

def _prod_ref(c, table):
    """Columna de producto de una tabla de detalle y su pareja en Productos.

    Variante clasica: el detalle referencia Codigo y Productos.Codigo es la
    clave. Variante gastronomica (venta directa, sin cartas tecnicas): el
    detalle referencia IdProducto y Productos.IdProducto es la clave (su
    Codigo es solo el codigo visible con ceros). Devuelve (None, None) si
    la tabla no referencia productos de ninguna de las dos formas."""
    cols = _legacy_cols(c, table)
    prod_cols = _legacy_cols(c, "Productos")
    if "Codigo" in cols and "Codigo" in prod_cols:
        return "Codigo", "Codigo"
    if "IdProducto" in cols and "IdProducto" in prod_cols:
        return "IdProducto", "IdProducto"
    if "IdProducto" in cols and "Codigo" in prod_cols:
        return "IdProducto", "Codigo"
    return None, None

def _prod_cost_expr(c, alias="p"):
    """Expresion SQL del costo unitario en Productos, o 0 si la variante
    no trae columna de costo (p. ej. Productos solo Codigo/Nombre)."""
    prod_cols = _legacy_cols(c, "Productos")
    col = next((x for x in ("PCosto", "PrecioCosto", "Costo", "PVenta")
                if x in prod_cols), None)
    return f"{alias}.{col}" if col else "0"

def _prod_fam_um(c):
    prod_cols = _legacy_cols(c, "Productos")
    fam = "IdFamilia" if "IdFamilia" in prod_cols else ("Familia" if "Familia" in prod_cols else None)
    um = "UM" if "UM" in prod_cols else ("IdUM" if "IdUM" in prod_cols else None)
    return fam, um

def _like_token_params(columns, q):
    """SQL fragment: every word must match some column (any order).

    Sin acentos (cafe/café encuentran CAFÉ) y con %, _ y demás signos
    literales: GLOB con clases por letra, no LIKE con comodines."""
    tokens = str(q or "").split()
    if not tokens or not columns:
        return "", []
    groups, params = [], []
    for token in tokens:
        groups.append("(" + " OR ".join(
            sql_search_text_expr('"' + str(col).replace('"', '""') + '"') + " GLOB ?"
            for col in columns) + ")")
        params.extend([glob_contains_pattern(token)] * len(columns))
    return " AND ".join(groups), params

DATA_DIR = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "controlsystem240.sqlite3"
_REQUEST_DB_PATH = ContextVar("cs240_request_db_path", default=None)
_RESTORED_BUSINESSES = set()
_BUSINESS_RESTORE_LOCKS = {}
_BUSINESS_RESTORE_LOCKS_GUARD = Lock()
_BUSINESS_DATA_SOURCES = {}
def active_db_path():
    return _REQUEST_DB_PATH.get() or DB_PATH
APP_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = APP_ROOT / "static"
_configured_access = os.getenv("CS240_ACCESS_DB")
ACCESS_DB_PATH = Path(_configured_access) if _configured_access else (
    DATA_DIR / "data.CAB" if (DATA_DIR / "data.CAB").is_file() else APP_ROOT / "data.CAB"
)
LEGACY_IMPORT_STATUS = {"available": False, "reason": "not_checked"}

def _download_business_cab(business_id: str):
    """Resolve only this business' CAB from the private Hugging Face dataset."""
    try:
        business_id = str(uuid.UUID(str(business_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Identificador de establecimiento del negocio no válido.") from exc

    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    demo_id = os.getenv("CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0").strip()
    if not repo_id or not token:
        return None

    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import EntryNotFoundError
    path_in_repo = f"businesses/{business_id}/data.CAB"
    try:
        return Path(hf_hub_download(
            repo_id=repo_id, repo_type="dataset", filename=path_in_repo, token=token
        ))
    except EntryNotFoundError:
        # No shared/demo CAB fallback: every tenant must upload its own source.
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
    _path = active_db_path(); _path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(_path, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

@contextmanager
def control_db():
    """Web sessions live in the control database, never in a per-business
    cache file. Looking them up through db() made valid sessions vanish
    whenever a request context pointed at a business database."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS web_sessions(
          token_hash TEXT PRIMARY KEY, user_id TEXT, username TEXT, admin INTEGER,
          expires_at TEXT, supabase_token TEXT, selected_business_id TEXT)""")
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
        headers=headers, json=payload, timeout=20.0
    )
    response.raise_for_status()
    return response.json()

def restore_database_from_supabase(session_token: str) -> bool:
    """Disabled by design: tenant data may only enter through a complete desktop sync."""
    PERSISTENCE_STATUS["restored"] = False
    PERSISTENCE_STATUS["restore_error"] = "La restauración desde Supabase está deshabilitada; use el sincronizador del establecimiento del negocio."
    return False


def persist_database(session_token: str | None, force: bool = False) -> bool:
    """Disabled by design: web/API writes and per-row snapshots are not an ingestion path."""
    PERSISTENCE_STATUS["saved"] = False
    PERSISTENCE_STATUS["save_error"] = "La escritura web está bloqueada. Solo se acepta reemplazo completo mediante el sincronizador."
    return False


@app.on_event("startup")
def startup():
    """Initialize the platform DB and automatically prepare only the demo tenant.

    The Access CAB is tenant data. Import it into the designated demo business
    database, never into the central platform database or another tenant.
    The per-business loader is idempotent and restores from the private HF
    snapshot first, then the mounted CAB when the local business copy is absent.
    """
    global LEGACY_IMPORT_STATUS
    init_db()
    load_exchange_rate_cache()
    start_exchange_rate_scheduler()
    demo_id = str(uuid.UUID(os.getenv(
        "CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0"
    )))
    demo_db_path = DATA_DIR / "businesses" / demo_id / "controlsystem240.sqlite3"
    demo_db_path.parent.mkdir(parents=True, exist_ok=True)
    request_db_token = _REQUEST_DB_PATH.set(demo_db_path)
    try:
        init_db()
        if not _business_legacy_data_ready():
            ensure_business_database_loaded(demo_id)
        else:
            _RESTORED_BUSINESSES.add(demo_id)
            _BUSINESS_DATA_SOURCES[demo_id] = "local_business_database"
    except Exception as exc:
        LEGACY_IMPORT_STATUS = {
            "available": ACCESS_DB_PATH.is_file(),
            "reason": "automatic_demo_restore_failed",
            "detail": str(exc)[:300],
        }
    finally:
        _REQUEST_DB_PATH.reset(request_db_token)


class SettingsPayload(BaseModel):
    config: dict = Field(default_factory=dict)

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

class PlatformNameIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)

class AccountNameIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)

class AccountPasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)

class PlatformPasswordIn(BaseModel):
    new_password: str = Field(min_length=3, max_length=128)

class DesktopOnboardIn(BaseModel):
    mode: str
    chain_id: uuid.UUID | None = None
    chain_name: str = ""
    business_name: str
    business_code: str = ""
    label: str = "240Sync desktop"
    chain_password: str = ""

class DesktopSyncTokenIn(BaseModel):
    label: str = Field(default="240Sync desktop", min_length=1, max_length=80)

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
    # El panel no pide usuario al crear establecimiento: manda "" y el negocio aporta el suyo.
    owner_username: str = Field(default="", max_length=80)
    owner_password: str = Field(min_length=12, max_length=128)


def _business_legacy_data_ready() -> bool:
    """A tenant is ready only when the complete recorded Access import is present."""
    with db() as connection:
        product_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Productos'"
        ).fetchone()
        if not product_table or int(connection.execute(
            "SELECT COUNT(*) FROM legacy__Productos"
        ).fetchone()[0]) <= 0:
            return False
        state_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='_legacy_import_state'"
        ).fetchone()
        if not state_table:
            return False
        state = connection.execute(
            "SELECT table_count FROM _legacy_import_state WHERE id=1"
        ).fetchone()
        if not state or int(state["table_count"] or 0) <= 0:
            return False
        actual_tables = int(connection.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'"
        ).fetchone()[0])
        # Snapshots intentionally omit the two sensitive Access tables Usuarios and Config.
        expected_public_tables = max(1, int(state["table_count"]) - 2)
        return actual_tables >= expected_public_tables


def _ensure_business_database_loaded_unlocked(business_id: str, session_token: str | None = None):
    """Restore the selected tenant automatically whenever its local data is absent or incomplete."""
    global LEGACY_IMPORT_STATUS
    business_id = str(uuid.UUID(str(business_id)))
    db_path = DATA_DIR / "businesses" / business_id / "controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _REQUEST_DB_PATH.set(db_path)
    init_db()

    # Never trust only the process cache: a local file may have been removed,
    # replaced, or left incomplete while the server remained running.
    if _business_legacy_data_ready():
        _RESTORED_BUSINESSES.add(business_id)
        _BUSINESS_DATA_SOURCES[business_id] = "local_business_database"
        PERSISTENCE_STATUS["restored"] = True
        return True
    _RESTORED_BUSINESSES.discard(business_id)

    from app.enterprise_extensions import restore_business_database_from_hf, archive_business_database_to_hf
    restored = restore_business_database_from_hf(business_id, db_path)
    ready = _business_legacy_data_ready()
    if ready:
        _BUSINESS_DATA_SOURCES[business_id] = "huggingface_database_snapshot"

    # A manifest can exist while its snapshot is incomplete or stale. Validate
    # the actual imported business tables before deciding restoration succeeded.
    if not ready:
        cab_path = _download_business_cab(business_id)
        if cab_path is not None:
            try:
                with db() as connection:
                    # Force a complete re-import if a snapshot was only partially restored.
                    state_exists = connection.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='_legacy_import_state'"
                    ).fetchone()
                    if state_exists:
                        connection.execute("DELETE FROM _legacy_import_state WHERE id=1")
                    status = import_access(cab_path, connection)
                LEGACY_IMPORT_STATUS = status if isinstance(status, dict) else {"available": True}
                ready = _business_legacy_data_ready()
                if ready:
                    _BUSINESS_DATA_SOURCES[business_id] = (
                        "demo_fallback" if cab_path == ACCESS_DB_PATH else "huggingface_dataset"
                    )
                    archive_business_database_to_hf(business_id, db_path)
            except Exception as exc:
                LEGACY_IMPORT_STATUS = {
                    "available": False, "reason": "cab_import_failed",
                    "business_id": business_id, "detail": str(exc)[:240]
                }
                raise
        else:
            # No demo/shared CAB and no Supabase row-level snapshot fallback:
            # a tenant becomes available only after its own desktop sync upload.
            LEGACY_IMPORT_STATUS = {
                "available": False, "reason": "awaiting_desktop_sync",
                "business_id": business_id
            }

    if ready:
        _RESTORED_BUSINESSES.add(business_id)
        PERSISTENCE_STATUS["restored"] = True
    else:
        _RESTORED_BUSINESSES.discard(business_id)
        _BUSINESS_DATA_SOURCES.pop(business_id, None)
        if LEGACY_IMPORT_STATUS.get("reason") != "cab_import_failed":
            LEGACY_IMPORT_STATUS = {
                "available": False, "reason": "awaiting_desktop_sync",
                "business_id": business_id
            }
        PERSISTENCE_STATUS["restored"] = False
    return ready


def ensure_business_database_loaded(business_id: str, session_token: str | None = None):
    """Serialize recovery attempts so startup and the one-minute recovery check cannot race."""
    normalized_id = str(uuid.UUID(str(business_id)))
    with _BUSINESS_RESTORE_LOCKS_GUARD:
        restore_lock = _BUSINESS_RESTORE_LOCKS.setdefault(normalized_id, Lock())
    with restore_lock:
        return _ensure_business_database_loaded_unlocked(normalized_id, session_token)


@app.middleware("http")
async def require_original_user(request: Request, call_next):
    # Never inherit a business database chosen by an earlier request.
    _REQUEST_DB_PATH.set(None)
    path = request.url.path
    # Business records are immutable through the web, REST, MCP and AI APIs.
    # Only a complete data.CAB replacement by the business-scoped desktop
    # synchronizer may ingest tenant data. Account/chain/token administration
    # remains available because it does not write business records.
    method = request.method.upper()
    if method in {"POST", "PUT", "PATCH", "DELETE"}:
        control_plane_exact = {
            "/api/auth/login", "/api/auth/select-business", "/api/auth/logout",
            "/api/platform/login", "/api/platform/password", "/api/platform/logout",
            "/api/desktop/sync-token", "/api/desktop/sync", "/api/desktop/onboard", "/api/desktop/provision/chains", "/api/desktop/provision/chains/verify", "/api/desktop/provision/business", "/api/desktop/provision/recover-password", "/mcp",
            "/api/admin/users", "/api/admin/ai-tokens",
            "/api/account/rename-chain", "/api/account/rename-business",
            "/api/account/change-chain-password", "/api/settings/business",
            "/api/exchange-rates/trigger",
        }
        control_plane_prefixes = (
            "/api/platform/chains", "/api/platform/businesses",
            "/api/platform/ai-tokens/", "/api/platform/desktop-sync-token/",
            "/api/desktop/sync-token/", "/api/admin/users/",
            "/api/admin/ai-tokens/", "/api/business/interface",
            "/api/integrations/clients",
        )
        is_control_plane = path in control_plane_exact or any(path.startswith(prefix) for prefix in control_plane_prefixes)
        if not is_control_plane:
            return JSONResponse(
                {"detail": "Base empresarial de solo lectura. La única actualización permitida es reemplazar la base completa mediante el sincronizador local autorizado."},
                status_code=403,
            )
    # MCP uses POST for both read-only discovery and read-only tool calls.
    # The MCP tool registry contains queries only; business-data writes remain
    # blocked by the API route guard above and the MCP dispatcher allowlist.
    # In unauthenticated smoke-test/development mode, use an isolated demo
    # tenant database. Never route demo CAB data into the global control DB.
    if os.getenv("CS240_AUTH_REQUIRED", "1") == "0":
        default_control_path = DATA_DIR / "controlsystem240.sqlite3"
        if DB_PATH != default_control_path:
            # Tests may explicitly replace DB_PATH with a temporary database.
            _REQUEST_DB_PATH.set(DB_PATH)
        else:
            demo_id = os.getenv("CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0")
            demo_path = DATA_DIR / "businesses" / demo_id / "controlsystem240.sqlite3"
            _REQUEST_DB_PATH.set(demo_path)
            if (path.startswith("/api/") and path not in {"/api/health", "/api/auth/login"}
                    and not path.startswith("/api/platform/")
                    and path != "/api/desktop/sync"
                    and not path.startswith("/api/desktop/provision/")):
                try:
                    if not await asyncio.to_thread(ensure_business_database_loaded, demo_id):
                        return JSONResponse({"detail":"Los datos de demostración aún se están restaurando."}, status_code=503)
                except Exception:
                    return JSONResponse({"detail":"No se pudo restaurar la base de demostración. Se reintentará."}, status_code=503)
    protected = (
        path == "/mcp"
        or (path.startswith("/api/") and path not in {
            "/api/health", "/api/auth/login", "/api/platform/login", "/api/exchange-rates", "/api/exchange-rates/trigger",
            "/api/desktop/onboard", "/api/desktop/onboard/chains"
        })
    )
    # Web/mobile business mutations are enabled for authenticated sessions.
    # Administrative master-data changes remain protected by require_admin.
    header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
    bearer = header[7:].strip() if header.lower().startswith("bearer ") else ""

    # Platform administrator sessions are separate from business-user sessions.
    if path.startswith("/api/platform/") and path != "/api/platform/login":
        if not bearer:
            return JSONResponse({"detail":"Se requiere una sesión de administración."}, status_code=401)
        try:
            platform_access = await asyncio.to_thread(supabase_rpc, "cs240_platform_validate_session", {"p_token": bearer})
        except Exception:
            return JSONResponse({"detail":"No se pudo validar la sesión administrativa."}, status_code=503)
        if not platform_access.get("success"):
            return JSONResponse({"detail":"Sesión administrativa inválida o expirada."}, status_code=401)
        request.state.platform_token = bearer
        request.state.platform_admin = platform_access
        return await call_next(request)

    # Installer provisioning is authorized only by the cloud-verified, short-lived license activation.
    if path.startswith("/api/desktop/provision/") or path in {"/api/desktop/onboard", "/api/desktop/onboard/chains"}:
        activation_token = request.headers.get("x-cs240-install-activation", "").strip()
        if not activation_token:
            return JSONResponse({"detail":"Se requiere la licencia de instalación verificada."}, status_code=401)
        request.state.desktop_install_activation = activation_token
        return await call_next(request)

    # Desktop sync credentials are scoped to exactly one business and cannot be used as web sessions.
    if path == "/api/desktop/sync":
        if not bearer:
            return JSONResponse({"detail":"Se requiere el token de sincronización del escritorio."}, status_code=401)
        activation_token = request.headers.get("x-cs240-install-activation", "").strip()
        if not activation_token:
            return JSONResponse({"detail":"Se requiere la activación de licencia de esta instalación."}, status_code=401)
        try:
            sync_access = await asyncio.to_thread(supabase_rpc, "cs240_validate_desktop_sync_token", {
                "p_token": bearer,
                "p_activation_token": activation_token,
            })
        except Exception:
            return JSONResponse({"detail":"No se pudo validar la licencia y el token de escritorio."}, status_code=503)
        if not sync_access.get("success"):
            return JSONResponse({"detail":"Token de escritorio o licencia inválidos, revocados o no vinculados a este establecimiento del negocio."}, status_code=401)
        business_id = str(sync_access["business_id"])
        request.state.desktop_sync_token = bearer
        request.state.desktop_sync_activation_token = activation_token
        request.state.desktop_sync_business_id = business_id
        _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / business_id / "controlsystem240.sqlite3")
        return await call_next(request)

    if protected and os.getenv("CS240_AUTH_REQUIRED", "1") == "1":
        header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""

        # External AI clients use a separate business-scoped token.
        if request.url.path == "/mcp" or request.url.path.startswith("/api/v1/"):
            try:
                ai_hash = hashlib.sha256(token.encode()).hexdigest() if token else ""
                ai_access = await asyncio.to_thread(supabase_rpc, "cs240_validate_ai_token", {"p_token_hash": ai_hash}) if token else {"valid": False}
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
            try:
                tenant_ready = await asyncio.to_thread(
                    ensure_business_database_loaded, str(ai_access["business_id"])
                )
            except Exception:
                tenant_ready = False
            if not tenant_ready:
                return JSONResponse(
                    {"detail": "Los datos de este establecimiento del negocio aún no están restaurados. Se seguirá intentando automáticamente."},
                    status_code=503,
                )
            # ensure_* runs in a worker thread; pin the path again in this
            # request context so the MCP tool thread inherits this business.
            _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / str(ai_access["business_id"]) / "controlsystem240.sqlite3")
        else:
            if not token:
                return JSONResponse({"detail":"Se requiere una sesión válida. Inicie sesión nuevamente."}, status_code=401)
            # Validate every browser request against Supabase's persistent app_sessions.
            # The old web_sessions SQLite cache is process-local and can disappear or
            # differ between Space workers/restarts, causing the business picker to
            # lose the session immediately after a successful login.
            try:
                remote_session = await asyncio.to_thread(supabase_rpc, "cs240_get_web_session_context", {}, token)
            except Exception:
                return JSONResponse({"detail":"No se pudo validar la sesión con el servidor. Compruebe la conexión e inténtelo de nuevo."}, status_code=503)
            if not remote_session or not remote_session.get("valid"):
                return JSONResponse({"detail":"La sesión ha caducado o ya no es válida. Inicie sesión nuevamente."}, status_code=401)

            user = {
                "user_id": remote_session.get("user_id"),
                "username": remote_session.get("username"),
                "admin": bool(remote_session.get("admin")),
                "selected_business_id": remote_session.get("selected_business_id"),
            }
            request.state.current_user = {
                "id": user["user_id"],
                "username": user["username"],
                "admin": user["admin"],
                "selected_business_id": user["selected_business_id"],
            }
            request.state.supabase_token = token

            if user["selected_business_id"]:
                selected_business_id = str(user["selected_business_id"])
                _REQUEST_DB_PATH.set(DATA_DIR / "businesses" / selected_business_id / "controlsystem240.sqlite3")
                tenant_independent_exact = {
                    "/api/auth/me", "/api/auth/businesses", "/api/auth/select-business",
                    "/api/auth/logout", "/api/desktop/sync-token",
                    "/api/admin/users", "/api/admin/ai-tokens", "/api/account",
                    "/api/account/rename-chain", "/api/account/rename-business",
                    "/api/account/change-chain-password", "/api/settings/context",
                }
                tenant_independent_prefixes = (
                    "/api/desktop/sync-token/", "/api/admin/users/",
                    "/api/admin/ai-tokens/",
                )
                tenant_independent = (
                    request.url.path in tenant_independent_exact
                    or any(request.url.path.startswith(prefix) for prefix in tenant_independent_prefixes)
                )
                if not tenant_independent:
                    try:
                        tenant_ready = await asyncio.to_thread(ensure_business_database_loaded, selected_business_id, token)
                        if not tenant_ready:
                            return JSONResponse({"detail":"Los datos de este establecimiento del negocio aún no están restaurados. La aplicación seguirá intentando recuperarlos automáticamente."}, status_code=503)
                    except Exception:
                        return JSONResponse({"detail":"No se pudo restaurar automáticamente la base de datos de este establecimiento del negocio. Se reintentará al recuperar el servicio."}, status_code=503)
            elif request.url.path not in {"/api/auth/me", "/api/auth/businesses", "/api/auth/select-business", "/api/auth/logout"}:
                return JSONResponse({"detail":"Seleccione un establecimiento del negocio para continuar."}, status_code=409)
    return await call_next(request)

def _settings_session_token(request: Request) -> str:
    # La pasarela puede reenviar la sesión en x-cs240-user-authorization y
    # reservar Authorization para otro fin; el middleware ya validó la
    # sesión y guardó el token correcto en request.state.
    token = str(getattr(request.state, "supabase_token", "") or "").strip()
    if not token:
        header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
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
        for key in ("USD", "EUR", "CUC", "MLC"):
            value = rates.get(key)
            if value is not None and (not isinstance(value, (int, float)) or value <= 0 or value > 1000000):
                raise HTTPException(400, "Las tasas manuales deben ser numéricas y mayores que cero.")
    if "currency_mode" in config and config["currency_mode"] not in {"auto", "manual"}:
        raise HTTPException(400, "Modo de moneda no válido.")
    if "interface" in config:
        interface = config["interface"]
        if not isinstance(interface, dict) or interface.get("mode") not in {"custom", "default"}:
            raise HTTPException(400, "Configuración de interfaz de negocio no válida.")
        if interface.get("mode") == "custom":
            ui = interface.get("config")
            if not isinstance(ui, dict) or len(json.dumps(ui, ensure_ascii=False)) > 20000:
                raise HTTPException(400, "La interfaz personalizada de negocio no es válida o excede el tamaño permitido.")
            try:
                validated_ui = UIConfig(**ui)
                if not re.fullmatch(r"[A-Za-z0-9._-]{1,30}", validated_ui.version):
                    raise ValueError("invalid version")
            except Exception as exc:
                raise HTTPException(400, "La estructura de la interfaz personalizada de negocio no es válida.") from exc
            interface = {**interface, "config": validated_ui.model_dump()}
    return config


@app.get("/api/settings/context")
def get_context_settings(request: Request):
    token = _settings_session_token(request)
    try:
        result = supabase_rpc("cs240_get_context_settings", {}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo cargar la configuración de negocio y establecimiento.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error"):
        raise HTTPException(404, "No se encontró el negocio o el establecimiento del negocio activo.")
    return result


@app.put("/api/settings/business")
def save_business_settings(payload: SettingsPayload, request: Request):
    token = _settings_session_token(request)
    config = _validate_settings_config(payload.config)
    try:
        result = supabase_rpc("cs240_save_business_settings", {"p_config": config}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la configuración del establecimiento del negocio.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error") == "forbidden":
        raise HTTPException(403, "Solo el administrador del establecimiento del negocio puede guardar esta configuración.")
    if result.get("error"):
        raise HTTPException(400, "Configuración de establecimiento del negocio no válida.")
    return result


@app.put("/api/settings/chain")
def save_chain_settings(payload: SettingsPayload, request: Request):
    token = _settings_session_token(request)
    config = _validate_settings_config(payload.config)
    try:
        result = supabase_rpc("cs240_save_chain_settings", {"p_config": config}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo guardar la configuración del negocio.") from exc
    if result.get("error") == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if result.get("error") == "forbidden":
        raise HTTPException(403, "Solo el administrador principal del negocio puede guardar la configuración compartida.")
    if result.get("error"):
        raise HTTPException(400, "Configuración de negocio no válida.")
    return result



@app.get("/api/exchange-rates")
def exchange_rates_status():
    return get_exchange_rates()


@app.post("/api/exchange-rates/trigger")
def trigger_daily_exchange_rates(request: Request):
    expected = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    supplied = request.headers.get("x-cs240-scheduler-token", "").strip()
    if not expected or not supplied or not hmac.compare_digest(expected, supplied):
        raise HTTPException(401, "Autorización del programador requerida.")
    from zoneinfo import ZoneInfo
    cuba_now = datetime.now(ZoneInfo("America/Havana"))
    if cuba_now.hour != 6:
        return {"triggered": False, "local_time": cuba_now.isoformat(), "message": "Fuera de la ventana diaria de las 06:00 de Cuba."}
    result = refresh_exchange_rates()
    return {
        "triggered": result.get("status") == "ok",
        "usd_cup": result.get("usd_cup"), "eur_cup": result.get("eur_cup"), "mlc_cup": result.get("mlc_cup"),
        "updated_at": result.get("updated_at"), "status": result.get("status"),
        "message": result.get("message")
    }


def _normalized_panel_username(username: str) -> str:
    return " ".join(str(username or "").strip().casefold().split())

def _panel_password_candidates(password: str) -> list[str]:
    raw = str(password or "")
    candidates: list[str] = []
    for value in (raw, raw.rstrip()):
        if value and value not in candidates:
            candidates.append(value)
        if value and value[0].isalpha():
            swapped = value[0].swapcase() + value[1:]
            if swapped not in candidates:
                candidates.append(swapped)
    return candidates or [raw]

@app.post("/api/auth/login")
def login(credentials: LoginIn):
    if _normalized_panel_username(credentials.username) == "panel de control":
        result = platform_login(credentials)
        return {**result, "mode": "panel_control", "business_required": False, "businesses": []}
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
    with control_db() as c:
        c.execute("INSERT OR REPLACE INTO web_sessions(token_hash,user_id,username,admin,expires_at,supabase_token,selected_business_id) VALUES(?,?,?,?,?,?,NULL)",
                  (token_hash, str(user["id"]), user["username"], int(bool(user["admin"])), expires, token))
    try:
        businesses = supabase_rpc("cs240_list_chain_businesses", {}, token)
        if isinstance(businesses, dict) and businesses.get("error"):
            raise RuntimeError(businesses["error"])
    except Exception as exc:
        raise HTTPException(503, "No se pudo cargar la lista de establecimientos del negocio de la cuenta.") from exc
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
        raise HTTPException(403, "No se pudieron consultar los establecimientos del negocio autorizados.")
    return {"businesses":result}

@app.post("/api/auth/select-business")
def select_business(payload: SelectBusinessIn, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Sesión no válida.")
    # The session registry is global control-plane data. Update it before
    # switching the request context to the selected tenant database.
    init_db()
    try:
        selected = supabase_rpc("cs240_select_business", {"p_business_id":payload.business_id}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo seleccionar el establecimiento del negocio.") from exc
    if not selected.get("success"):
        raise HTTPException(403, "El establecimiento del negocio no pertenece a esta cuenta o está inactivo.")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with control_db() as c:
        c.execute("UPDATE web_sessions SET selected_business_id=? WHERE token_hash=?", (payload.business_id, token_hash))
    business_id = str(uuid.UUID(str(payload.business_id)))
    db_path = DATA_DIR / "businesses" / business_id / "controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _REQUEST_DB_PATH.set(db_path)
    ready = ensure_business_database_loaded(business_id, token)
    return {
        "success": True,
        "business": selected["business"],
        "database_restored": bool(ready),
        "data_ready": bool(ready),
        "data_source": _BUSINESS_DATA_SOURCES.get(
            business_id, "local_business_database" if ready else "awaiting_desktop_sync"
        )
    }

@app.get("/api/auth/me")
def auth_me(request: Request):
    user = getattr(request.state, "current_user", None)
    if user is None:
        return {"authenticated": os.getenv("CS240_AUTH_REQUIRED", "1") != "1", "user": None}
    return {"authenticated": True, "user": user, "business_selected": bool(user.get("selected_business_id")), "selected_business_id": user.get("selected_business_id")}

def _account_session_token(request: Request) -> str:
    token = str(getattr(request.state, "supabase_token", "") or "").strip()
    if token:
        return token
    header = request.headers.get("x-cs240-user-authorization", request.headers.get("authorization", ""))
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not token:
        raise HTTPException(401, "Sesión requerida.")
    return token


def _account_call(request: Request, action: str, params: dict | None = None):
    """Administrar cuenta: nombre de negocio/establecimiento y contraseña de negocio.

    La sesión web autoriza en Supabase (cs240_manage_account); solo el
    dueño/admin, y para el negocio la cuenta principal, puede cambiar datos.
    La data de ventas sigue siendo solo de consulta."""
    token = _account_session_token(request)
    try:
        result = supabase_rpc("cs240_manage_account", {"p_action": action, **(params or {})}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo contactar el servicio de cuentas.") from exc
    if not isinstance(result, dict):
        raise HTTPException(503, "Respuesta no válida del servicio de cuentas.")
    error = result.get("error")
    if error == "unauthorized":
        raise HTTPException(401, "La sesión expiró.")
    if error == "forbidden":
        raise HTTPException(403, "Solo el dueño o administrador del negocio puede hacer este cambio.")
    if error == "current_password_invalid":
        raise HTTPException(403, "La contraseña actual del negocio no es correcta.")
    if error in ("business_not_found", "chain_not_found"):
        raise HTTPException(404, "No se encontró tu negocio o establecimiento del negocio activo.")
    if error == "invalid_name":
        raise HTTPException(400, "Escribe un nombre válido (2 a 120 caracteres).")
    if error == "password_policy":
        raise HTTPException(400, "La nueva contraseña debe tener entre 10 y 128 caracteres.")
    if error:
        raise HTTPException(400, "No se pudo completar el cambio en tu cuenta.")
    return result


@app.get("/api/account")
def get_account(request: Request):
    return _account_call(request, "get")


@app.post("/api/account/rename-chain")
def rename_account_chain(payload: AccountNameIn, request: Request):
    return _account_call(request, "rename_chain", {"p_name": payload.name.strip()})


@app.post("/api/account/rename-business")
def rename_account_business(payload: AccountNameIn, request: Request):
    return _account_call(request, "rename_business", {"p_name": payload.name.strip()})


@app.post("/api/account/change-chain-password")
def change_account_chain_password(payload: AccountPasswordIn, request: Request):
    return _account_call(request, "change_chain_password", {
        "p_current_password": payload.current_password,
        "p_new_password": payload.new_password,
    })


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
    is_panel = _normalized_panel_username(credentials.username) == "panel de control"
    username = "panel de control" if is_panel else credentials.username.strip()
    passwords = _panel_password_candidates(credentials.password) if is_panel else [credentials.password]
    result = {}
    try:
        for password in passwords:
            result = supabase_rpc("cs240_platform_admin_login", {
                "p_username": username,
                "p_password": password
            })
            if not result.get("error") and result.get("access_token"):
                break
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
        known = {
            "platform_admin_required": (401, "Sesión administrativa caducada: vuelve a entrar en el panel de control."),
            "password_policy": (400, "La contraseña no cumple la longitud permitida."),
            "chain_not_found": (404, "Negocio no encontrado."),
            "business_not_found": (404, "Establecimiento del negocio no encontrado."),
            "login_username_missing": (400, "El negocio no tiene usuario de acceso."),
            "username_already_exists": (409, "Ese nombre ya lo usa otro negocio."),
            "invalid_name": (400, "Nombre no válido."),
        }
        status, detail = known.get(str(result.get("error")), (403, "Operación administrativa no autorizada."))
        raise HTTPException(status, detail)
    admin = getattr(request.state, "platform_admin", {}) or {}
    action_map = {
        "cs240_platform_create_chain": "chain.create",
        "cs240_platform_create_business": "business.create",
        "cs240_platform_rename_chain": "chain.rename",
        "cs240_platform_rename_business": "business.rename",
        "cs240_platform_delete_chain": "chain.delete",
        "cs240_platform_delete_business": "business.delete",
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


def _dir_size(path: Path) -> int:
    total = 0
    if path.is_dir():
        for item in path.rglob("*"):
            try:
                if item.is_file() and not item.is_symlink():
                    total += item.stat().st_size
            except OSError:
                pass
    return total

def _hf_api_and_repo():
    token = (os.getenv("CS240_HF_DATA_TOKEN") or os.getenv("HF_TOKEN", "")).strip()
    repo = (os.getenv("CS240_DATA_REPO_ID") or os.getenv("CS240_CUSTOM_UI_REPO", "")).strip()
    if not token or not repo:
        return None, repo
    from huggingface_hub import HfApi
    return HfApi(token=token), repo

def _huggingface_storage(business_ids):
    per_business = {str(b): 0 for b in business_ids}
    dataset_bytes = 0
    dataset_error = ""
    api, repo = _hf_api_and_repo()
    if api is None:
        dataset_error = "Almacenamiento privado de Hugging Face no configurado."
    else:
        try:
            for item in api.list_repo_tree(repo_id=repo, repo_type="dataset", recursive=True):
                size = int(getattr(item, "size", 0) or 0)
                path = str(getattr(item, "path", "") or "")
                dataset_bytes += size
                parts = path.split("/")
                if len(parts) >= 3 and parts[0] == "businesses" and parts[1] in per_business:
                    per_business[parts[1]] += size
        except Exception as exc:
            dataset_error = "No se pudo medir el dataset privado: " + type(exc).__name__
    local = {str(b): _dir_size(DATA_DIR / "businesses" / str(b)) for b in business_ids}
    for b in per_business:
        per_business[b] += local.get(b, 0)
    try:
        usage = shutil.disk_usage(DATA_DIR)
        disk_total, disk_free = int(usage.total), int(usage.free)
    except OSError:
        disk_total, disk_free = 0, 0
    try:
        allocated_gb = float(os.getenv("HF_SPACE_DISK_GB", "50") or 50)
    except ValueError:
        allocated_gb = 50
    try:
        quota = int(os.getenv("CS240_HF_PRIVATE_STORAGE_LIMIT_BYTES", "100000000000"))
    except ValueError:
        quota = 100000000000
    return per_business, {
        "dataset_bytes": dataset_bytes,
        "private_storage_limit_bytes": quota,
        "private_storage_available_bytes": max(quota - dataset_bytes, 0),
        "limit_basis": "Cuota configurada del almacenamiento privado; 100 GB por defecto",
        "space_data_bytes": _dir_size(DATA_DIR),
        "space_disk_total_bytes": disk_total,
        "space_disk_free_bytes": disk_free,
        "space_disk_allocated_bytes": int(allocated_gb * 1000000000),
        "space_disk_note": "Disco del Space no persistente; los datos duraderos están en el dataset privado",
        "error": dataset_error,
    }

def _delete_business_files(business_ids):
    ids = [str(uuid.UUID(str(b))) for b in business_ids]
    api, repo = _hf_api_and_repo()
    deleted_files = 0
    if api is not None:
        paths = []
        for item in api.list_repo_tree(repo_id=repo, repo_type="dataset", recursive=True):
            path = str(getattr(item, "path", "") or "")
            if any(path.startswith(f"businesses/{b}/") for b in ids):
                paths.append(path)
        for path in paths:
            api.delete_file(path_in_repo=path, repo_id=repo, repo_type="dataset",
                            commit_message="Panel de control: borrar establecimiento/negocio")
            deleted_files += 1
    for b in ids:
        shutil.rmtree(DATA_DIR / "businesses" / b, ignore_errors=True)
        _RESTORED_BUSINESSES.discard(b)
    return {"huggingface_files_deleted": deleted_files,
            "huggingface_configured": api is not None}

@app.get("/api/platform/overview")
def platform_overview(request: Request):
    result = _platform_call(request, "cs240_platform_overview")
    businesses = result.get("businesses") or []
    per_business, hf = _huggingface_storage([b.get("id") for b in businesses if b.get("id")])
    for business in businesses:
        business["huggingface_bytes"] = per_business.get(str(business.get("id")), 0)
    for chain in result.get("chains") or []:
        chain["huggingface_bytes"] = sum(
            int(b.get("huggingface_bytes") or 0) for b in businesses
            if str(b.get("chain_id")) == str(chain.get("id")))
    storage = result.get("storage") or {}
    # Permite ajustar la cuota si cambia el plan sin tocar codigo.
    supabase = storage.get("supabase") or {}
    try:
        db_limit = int(os.getenv("CS240_SUPABASE_DATABASE_LIMIT_BYTES", "") or supabase.get("database_limit_bytes") or 500000000)
    except ValueError:
        db_limit = int(supabase.get("database_limit_bytes") or 500000000)
    supabase["database_limit_bytes"] = db_limit
    supabase["database_available_bytes"] = max(db_limit - int(supabase.get("database_bytes") or 0), 0)
    storage["supabase"] = supabase
    storage["huggingface"] = hf
    result["storage"] = storage
    return result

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
    try:
        cleanup = _delete_business_files([business_id])
    except Exception as exc:
        raise HTTPException(502, "No se borró: no se pudieron eliminar los archivos de Hugging Face (" + type(exc).__name__ + ").") from exc
    result = _platform_call(request, "cs240_platform_delete_business", {"p_business_id": str(business_id)})
    return {**result, **cleanup}

@app.delete("/api/platform/chains/{chain_id}")
def platform_delete_chain(chain_id: uuid.UUID, request: Request):
    overview = _platform_call(request, "cs240_platform_overview")
    if not any(str(c.get("id")) == str(chain_id) for c in overview.get("chains") or []):
        raise HTTPException(404, "Negocio no encontrado.")
    business_ids = [b["id"] for b in overview.get("businesses") or []
                    if str(b.get("chain_id")) == str(chain_id)]
    try:
        cleanup = _delete_business_files(business_ids)
    except Exception as exc:
        raise HTTPException(502, "No se borró: no se pudieron eliminar los archivos de Hugging Face (" + type(exc).__name__ + ").") from exc
    result = _platform_call(request, "cs240_platform_delete_chain", {"p_chain_id": str(chain_id)})
    return {**result, **cleanup}

class PlatformAiTokenCreateIn(BaseModel):
    label: str = Field(min_length=2, max_length=80)
    scopes: list[str] = Field(min_length=1)
    expires_days: int = Field(default=30, ge=1, le=90)
    permanent: bool = False

class PlatformDesktopTokenCreateIn(BaseModel):
    label: str = Field(default="240Sync desktop", min_length=1, max_length=80)

@app.get("/api/platform/businesses/{business_id}/ai-tokens")
def platform_list_ai_tokens(business_id: uuid.UUID, request: Request):
    """Conector de IA gestionado desde el panel de control (no Ajustes)."""
    result = _platform_call(request, "cs240_platform_list_ai_tokens",
                            {"p_business_id": str(business_id)})
    for key in ("tokens", "items", "ai_tokens"):
        rows = result.get(key)
        if isinstance(rows, list):
            result[key] = [row for row in rows if not _ai_token_inactive(row)]
    return result

@app.post("/api/platform/businesses/{business_id}/ai-tokens")
def platform_issue_ai_token(business_id: uuid.UUID, payload: PlatformAiTokenCreateIn, request: Request):
    allowed = {"read:dashboard", "read:catalog", "read:inventory", "read:sales",
               "read:purchases", "read:finance", "read:operations"}
    if not set(payload.scopes).issubset(allowed):
        raise HTTPException(400, "Uno o más permisos no están permitidos.")
    raw_token = secrets.token_urlsafe(48)
    expires_at = None if payload.permanent else (
        datetime.now(timezone.utc) + timedelta(days=payload.expires_days)).isoformat()
    result = _platform_call(request, "cs240_platform_issue_ai_token", {
        "p_business_id": str(business_id),
        "p_token_hash": hashlib.sha256(raw_token.encode()).hexdigest(),
        "p_label": payload.label, "p_scopes": payload.scopes,
        "p_expires_at": expires_at})
    if not result.get("success"):
        raise HTTPException(403, "No se pudo emitir la autorización de IA.")
    return {**result, "token": raw_token,
            "warning": "Guarde este token ahora. No volverá a mostrarse."}

@app.post("/api/platform/ai-tokens/{token_id}/revoke")
def platform_revoke_ai_token(token_id: uuid.UUID, request: Request):
    result = _platform_call(request, "cs240_platform_revoke_ai_token",
                            {"p_token_id": str(token_id)})
    if result.get("success") is not True:
        raise HTTPException(409, "La conexión no existe, ya estaba revocada o pertenece a otro establecimiento del negocio.")
    return result

@app.post("/api/platform/businesses/{business_id}/desktop-sync-token")
def platform_issue_desktop_token(business_id: uuid.UUID, payload: PlatformDesktopTokenCreateIn, request: Request):
    """Token del sincronizador de escritorio desde el panel de control."""
    result = _platform_call(request, "cs240_platform_issue_desktop_token", {
        "p_business_id": str(business_id), "p_label": payload.label})
    if not result.get("success") or not result.get("sync_token"):
        raise HTTPException(403, "No se pudo emitir el token del sincronizador.")
    return result

@app.post("/api/platform/desktop-sync-token/{token_id}/revoke")
def platform_revoke_desktop_token(token_id: uuid.UUID, request: Request):
    result = _platform_call(request, "cs240_platform_revoke_desktop_token",
                            {"p_token_id": str(token_id)})
    if result.get("success") is not True:
        raise HTTPException(409, "No se pudo revocar el token: no existe o ya estaba revocado.")
    return result

@app.post("/api/platform/password")
def platform_change_password(payload: PlatformPasswordIn, request: Request):
    if len(payload.new_password) < 10:
        raise HTTPException(400, "La contraseña del panel debe tener al menos 10 caracteres.")
    return _platform_call(request, "cs240_platform_change_password",
                          {"p_new_password": payload.new_password})

@app.post("/api/platform/logout")
def platform_logout(request: Request):
    return _platform_call(request, "cs240_platform_logout")

@app.get("/api/desktop/provision/chains")
def desktop_provision_list_chains(request: Request):
    activation = getattr(request.state, "desktop_install_activation", "")
    result = supabase_rpc("cs240_desktop_list_chains", {"p_activation_token": activation})
    if result.get("error"):
        raise HTTPException(403, "La licencia no permite consultar negocios.")
    return result


@app.post("/api/desktop/provision/chains")
def desktop_provision_create_chain(payload: dict, request: Request):
    activation = getattr(request.state, "desktop_install_activation", "")
    result = supabase_rpc("cs240_desktop_create_chain", {
        "p_activation_token": activation,
        "p_name": str(payload.get("name", "")),
        "p_password": str(payload.get("password", "")),
    })
    if result.get("error"):
        raise HTTPException(400, str(result.get("error")))
    return result


@app.post("/api/desktop/provision/chains/verify")
def desktop_provision_verify_chain(payload: dict, request: Request):
    """Verify an existing chain credential before creating a business in it."""
    activation = getattr(request.state, "desktop_install_activation", "")
    try:
        chain_id = str(uuid.UUID(str(payload.get("chain_id", ""))))
    except ValueError as exc:
        raise HTTPException(400, "Selecciona un negocio válido.") from exc
    result = supabase_rpc("cs240_desktop_verify_chain", {
        "p_activation_token": activation,
        "p_chain_id": chain_id,
        "p_password": str(payload.get("password", "")),
    })
    if result.get("error"):
        raise HTTPException(403, "La contraseña no corresponde a el negocio seleccionado.")
    if result.get("success") is not True:
        raise HTTPException(403, "No se pudo verificar el negocio.")
    return result


@app.post("/api/desktop/provision/recover-password")
def desktop_provision_recover_password(payload: dict, request: Request):
    activation = getattr(request.state, "desktop_install_activation", "")
    result = supabase_rpc("cs240_desktop_recover_business_password", {
        "p_activation_token": activation,
        "p_business_name": str(payload.get("business_name", "")),
        "p_new_password": str(payload.get("new_password", "")),
    })
    if result.get("error"):
        raise HTTPException(400, str(result.get("error")))
    return result


@app.post("/api/desktop/provision/business")
def desktop_provision_create_business(payload: dict, request: Request):
    activation = getattr(request.state, "desktop_install_activation", "")
    try:
        chain_id = str(uuid.UUID(str(payload.get("chain_id", ""))))
    except ValueError as exc:
        raise HTTPException(400, "Selecciona un negocio válido.") from exc
    result = supabase_rpc("cs240_desktop_create_business", {
        "p_activation_token": activation,
        "p_chain_id": chain_id,
        "p_name": str(payload.get("name", "")),
        "p_local_password": str(payload.get("local_password", "")),
    })
    if result.get("error"):
        raise HTTPException(400, str(result.get("error")))
    return result


@app.get("/api/desktop/onboard/chains")
def desktop_onboard_chains(request: Request):
    """Negocios existentes para escoger en el alta; autoriza la licencia."""
    activation = getattr(request.state, "desktop_install_activation", "")
    result = supabase_rpc("cs240_desktop_list_chains", {"p_activation_token": activation})
    if result.get("error"):
        raise HTTPException(403, "Licencia o activación no válida.")
    return result


@app.post("/api/desktop/onboard")
def desktop_onboard(payload: DesktopOnboardIn, request: Request):
    """Alta automatica generica: crea el establecimiento en el negocio escogido o
    nueva y emite su token. Solo autoriza la licencia general; la cuenta
    local nunca llega al servidor. Reutilizable para cualquier alta futura
    sin migraciones por usuario."""
    activation = getattr(request.state, "desktop_install_activation", "")
    if payload.mode not in {"existing", "new"}:
        raise HTTPException(400, "Modo de alta no válido.")
    if payload.mode == "existing" and payload.chain_id is None:
        raise HTTPException(400, "Escoge el negocio existente.")
    if payload.mode == "new" and len(payload.chain_name.strip()) < 2:
        raise HTTPException(400, "Escribe el nombre del negocio nuevo.")
    try:
        result = supabase_rpc("cs240_desktop_onboard_license", {
            "p_activation_token": activation,
            "p_mode": payload.mode,
            "p_chain_id": str(payload.chain_id) if payload.chain_id else None,
            "p_chain_name": payload.chain_name.strip(),
            "p_business_name": payload.business_name.strip(),
            "p_business_code": payload.business_code.strip(),
            "p_label": payload.label,
            "p_chain_password": payload.chain_password,
        })
    except Exception as exc:
        raise HTTPException(503, "No se pudo completar el alta en el servidor.") from exc
    if result.get("error"):
        raise HTTPException(403, "No se pudo crear el establecimiento del negocio: " + str(result["error"]))
    return result


@app.post("/api/desktop/sync-token")
def issue_desktop_sync_token(payload: DesktopSyncTokenIn, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Inicie sesión como propietario o administrador del establecimiento del negocio.")
    result = supabase_rpc("cs240_issue_desktop_sync_token", {"p_label": payload.label}, token)
    if result.get("error"):
        raise HTTPException(403, "Solo el propietario o administrador puede emitir tokens de escritorio.")
    return result

@app.post("/api/desktop/sync-token/{token_id}/revoke")
def revoke_desktop_sync_token(token_id: uuid.UUID, request: Request):
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Inicie sesión como propietario o administrador del establecimiento del negocio.")
    result = supabase_rpc("cs240_revoke_desktop_sync_token", {"p_token_id": str(token_id)}, token)
    if result.get("error") or result.get("success") is False:
        raise HTTPException(409, "No se pudo revocar el token: no existe, ya estaba revocado o pertenece a otro establecimiento del negocio.")
    return {**result, "success": True}

@app.post("/api/desktop/sync")
async def desktop_sync(request: Request):
    business_id = str(uuid.UUID(str(request.state.desktop_sync_business_id)))
    sync_token = request.state.desktop_sync_token
    max_upload_bytes = 100 * 1024 * 1024
    content_length = request.headers.get("content-length", "").strip()
    if content_length:
        try:
            declared_size = int(content_length)
        except ValueError as exc:
            raise HTTPException(400, "El encabezado Content-Length no es válido.") from exc
        if declared_size < 0:
            raise HTTPException(400, "El encabezado Content-Length no es válido.")
        if declared_size > max_upload_bytes:
            raise HTTPException(413, "El archivo data.CAB supera el límite de 100 MB.")
    hf_token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    if not hf_token or not repo_id:
        raise HTTPException(503, "El almacenamiento privado de establecimientos del negocio no está configurado.")

    business_dir = DATA_DIR / "businesses" / business_id
    staging_dir = business_dir / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    cab_path = staging_dir / (secrets.token_hex(12) + ".CAB")
    staging_db = staging_dir / (secrets.token_hex(12) + ".sqlite3")
    try:
        # Stream to disk with a hard cap instead of buffering an untrusted upload
        # entirely in RAM. Content-Length is only an early hint; enforce the cap
        # again while consuming chunked or incorrectly declared requests.
        received_bytes = 0
        with cab_path.open("wb") as destination:
            async for chunk in request.stream():
                received_bytes += len(chunk)
                if received_bytes > max_upload_bytes:
                    raise HTTPException(413, "El archivo data.CAB supera el límite de 100 MB.")
                destination.write(chunk)
        if received_bytes == 0:
            raise HTTPException(413, "El archivo data.CAB está vacío.")
        info = inspect_access(cab_path)
        if not info.get("available") or not info.get("table_count"):
            raise HTTPException(400, "El archivo recibido no es un data.CAB Access válido.")
        declared_sha = (request.headers.get("x-content-sha256") or "").strip().lower()
        if declared_sha and declared_sha != str(info.get("sha256") or "").lower():
            raise HTTPException(400, "El SHA-256 declarado no coincide con el archivo recibido; sincronización rechazada.")
        context_token = _REQUEST_DB_PATH.set(staging_db)
        try:
            init_db()
            with db() as connection:
                import_status = import_access(cab_path, connection)
            if not import_status.get("available") or not import_status.get("table_count"):
                raise HTTPException(400, "No se pudo importar el contenido del data.CAB.")
        finally:
            _REQUEST_DB_PATH.reset(context_token)

        # Publish and verify the durable SQLite snapshot BEFORE changing the current
        # CAB object or the live local database. The manifest is the restore pointer;
        # publishing it last inside archive_business_database_to_hf keeps the previous
        # snapshot usable if any upload step fails.
        from app.enterprise_extensions import archive_business_database_to_hf
        snapshot_status = archive_business_database_to_hf(business_id, staging_db)
        if not snapshot_status.get("persisted"):
            raise HTTPException(
                503,
                "No se pudo publicar y verificar la copia de recuperación. La base actual no se reemplazó; se reintentará."
            )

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
            "p_activation_token": request.state.desktop_sync_activation_token,
            "p_sha256": info["sha256"],
            "p_size_bytes": info["size_bytes"]
        })
        if registered.get("error"):
            raise HTTPException(503, "El archivo se publicó, pero no se pudo registrar su versión.")

        # Switch the live tenant database only after validation, snapshot publication,
        # CAB upload verification and Supabase registration all succeed.
        business_db = business_dir / "controlsystem240.sqlite3"
        os.replace(staging_db, business_db)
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

@app.get("/api/health")
def health():
    # Health checks are observational only. They never import or initialize tenant data.
    with db() as c:
        tables=int(c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'").fetchone()[0])
        has_products=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Productos'").fetchone()
        products=int(c.execute("SELECT COUNT(*) FROM legacy__Productos").fetchone()[0]) if has_products else 0
    ready=tables>0 and products>0
    # Service health is independent of whether a tenant has completed its first data sync.
    return {"ok":True,"status":"ok","service":"240 Control System",
            "version":app.version,"database":"sqlite","source":ACCESS_DB_PATH.name if ACCESS_DB_PATH.exists() else None,
            "data_ready":ready,"tables":tables,"products":products,"import":{k:LEGACY_IMPORT_STATUS.get(k) for k in ("available","table_count","already_current","imported") if k in LEGACY_IMPORT_STATUS},"persistence":{k:PERSISTENCE_STATUS.get(k) for k in ("provider","enabled") if k in PERSISTENCE_STATUS}}

@app.get("/api/products")
def list_products(q: str = ""):
    with db() as c:
        rows=[dict(x) for x in c.execute(
            "SELECT * FROM products WHERE active=1 ORDER BY name").fetchall()]
    if q:
        rows=[r for r in rows if _multiword_match(
            " ".join(str(r.get(k) or "") for k in ("name","code","category")), q)]
    return rows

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
            try:
                products = list_original_products(c)
            except Exception:
                products = []
            tables = {row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            sales_count = c.execute("SELECT COUNT(*) FROM legacy__Ventas").fetchone()[0] if "legacy__Ventas" in tables else 0
            sales_total = 0
            if "legacy__Ventas_Detalle" in tables:
                detail_cols = {row[1] for row in c.execute('PRAGMA table_info("legacy__Ventas_Detalle")')}
                if {"PVenta", "Cantidad"}.issubset(detail_cols):
                    sales_total = c.execute("SELECT COALESCE(SUM(CAST(PVenta AS REAL)*CAST(Cantidad AS REAL)),0) FROM legacy__Ventas_Detalle").fetchone()[0]
            try:
                stock_units = sum(x["stock"] for x in calculate_stock(c))
            except Exception:
                stock_units = 0
            return {"products":sum(1 for p in products if p["active"]), "sales_count":sales_count,
                    "sales_total":round(float(sales_total or 0),2), "stock_units":round(stock_units,3),
                    "source":"data.CAB"}
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='products'").fetchone():
            return {"products":0,"sales_count":0,"sales_total":0,"stock_units":0,"source":"demo"}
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
    with db() as c:
        available = {row[0].removeprefix("legacy__") for row in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'legacy__%'"
        )} - {"Usuarios", "Config"}
    module["available_tables"] = [t for t in module["tables"] if t in available]
    module["pending_tables"] = [t for t in module["tables"] if t not in available]
    return module

@app.get("/api/original/products")
def original_products(q: str = "", active: bool | None = None):
    with db() as c:
        rows = list_original_products(c)
    if q:
        term=str(q).strip()
        rows=[r for r in rows if ((str(r["code"]).strip()==term or int(term)==r["code"]) if term.isdigit() else _multiword_match(" ".join(str(r.get(k) or "") for k in ("name","code","Codigo","family","departments","unit","aliases")), term))]
    if active is not None:
        rows=[r for r in rows if r["active"] is active]
    return rows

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

@app.get("/api/original/master/{master_type}")
def original_master_list(master_type: str):
    config={"departamentos":("Departamentos","IdDpto"),"familias":("Familias","IdFamilia"),
            "unidades":("UM","IdUM"),"razones-gastos":("RazonGastos","IdRazon"),
            "red-cajas":("RedCajas","IdCaja")}
    if master_type not in config: raise HTTPException(404,"Clasificador no encontrado.")
    table,id_col=config[master_type]
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+table,)).fetchone(): return []
        if master_type=="red-cajas" and c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Departamentos'").fetchone():
            return [dict(x) for x in c.execute('SELECT r.*,d.Departamento AS DepartamentoNombre FROM legacy__RedCajas r LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT) ORDER BY CAST(r.IdCaja AS INTEGER)')]
        return [dict(x) for x in c.execute(f'SELECT * FROM legacy__{table} ORDER BY CAST("{id_col}" AS INTEGER)')]

@app.post("/api/original/master/{master_type}",status_code=201)
def original_master_create(master_type: str,payload: MasterDataIn,request: Request):
    require_admin(request)
    config={"departamentos":("Departamentos","IdDpto","Departamento"),
            "familias":("Familias","IdFamilia","Familia"),
            "unidades":("UM","IdUM","UM"),
            "razones-gastos":("RazonGastos","IdRazon","Razon"),
            "red-cajas":("RedCajas","IdCaja","Nombre")}
    if master_type not in config: raise HTTPException(404,"Clasificador no encontrado.")
    table,id_col,label_col=config[master_type]
    try:
        with db() as c:
            if c.execute(f'SELECT 1 FROM legacy__{table} WHERE lower("{label_col}")=lower(?)',(payload.name.strip(),)).fetchone():
                raise ValueError("Ya existe un registro con ese nombre.")
            new_id=int(c.execute(f'SELECT COALESCE(MAX(CAST("{id_col}" AS INTEGER)),0)+1 FROM legacy__{table}').fetchone()[0])
            if master_type=="red-cajas":
                if not payload.ip.strip() or payload.department_id is None: raise ValueError("La caja requiere IP y departamento.")
                if c.execute("SELECT 1 FROM legacy__RedCajas WHERE IP=?",(payload.ip.strip(),)).fetchone(): raise ValueError("La IP ya está en uso.")
                c.execute("INSERT INTO legacy__RedCajas(IdCaja,Nombre,No,IP,Tipo,Departamento) VALUES(?,?,?,?,?,?)",
                    (new_id,payload.name.strip(),payload.number,payload.ip.strip(),payload.kind,str(payload.department_id)))
            else:
                c.execute(f'INSERT INTO legacy__{table}("{id_col}","{label_col}") VALUES(?,?)',(new_id,payload.name.strip()))
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":new_id,"persisted":persisted}

@app.put("/api/original/master/{master_type}/{record_id}")
def original_master_update(master_type: str,record_id: int,payload: MasterDataIn,request: Request):
    require_admin(request)
    config={"departamentos":("Departamentos","IdDpto","Departamento"),
            "familias":("Familias","IdFamilia","Familia"),
            "unidades":("UM","IdUM","UM"),
            "razones-gastos":("RazonGastos","IdRazon","Razon"),
            "red-cajas":("RedCajas","IdCaja","Nombre")}
    if master_type not in config: raise HTTPException(404,"Clasificador no encontrado.")
    table,id_col,label_col=config[master_type]
    try:
        with db() as c:
            if not c.execute(f'SELECT 1 FROM legacy__{table} WHERE CAST("{id_col}" AS INTEGER)=?',(record_id,)).fetchone():
                raise LookupError("Registro no encontrado.")
            if c.execute(f'SELECT 1 FROM legacy__{table} WHERE lower("{label_col}")=lower(?) AND CAST("{id_col}" AS INTEGER)<>?',(payload.name.strip(),record_id)).fetchone():
                raise ValueError("Ya existe otro registro con ese nombre.")
            if master_type=="red-cajas":
                if payload.department_id is None or not payload.ip.strip(): raise ValueError("La caja requiere IP y departamento.")
                if c.execute("SELECT 1 FROM legacy__RedCajas WHERE IP=? AND CAST(IdCaja AS INTEGER)<>?",(payload.ip.strip(),record_id)).fetchone(): raise ValueError("La IP ya está en uso.")
                c.execute("UPDATE legacy__RedCajas SET Nombre=?,No=?,IP=?,Tipo=?,Departamento=? WHERE CAST(IdCaja AS INTEGER)=?",
                    (payload.name.strip(),payload.number,payload.ip.strip(),payload.kind,str(payload.department_id),record_id))
            else:
                c.execute(f'UPDATE legacy__{table} SET "{label_col}"=? WHERE CAST("{id_col}" AS INTEGER)=?',(payload.name.strip(),record_id))
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ValueError as exc: raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":record_id,"persisted":persisted}

@app.delete("/api/original/master/{master_type}/{record_id}")
def original_master_delete(master_type: str,record_id: int,request: Request):
    require_admin(request)
    config={"departamentos":("Departamentos","IdDpto"),"familias":("Familias","IdFamilia"),
            "unidades":("UM","IdUM"),"razones-gastos":("RazonGastos","IdRazon"),
            "red-cajas":("RedCajas","IdCaja")}
    if master_type not in config: raise HTTPException(404,"Clasificador no encontrado.")
    table,id_col=config[master_type]
    try:
        with db() as c:
            row=c.execute(f'SELECT * FROM legacy__{table} WHERE CAST("{id_col}" AS INTEGER)=?',(record_id,)).fetchone()
            if not row: raise LookupError("Registro no encontrado.")
            if master_type=="departamentos" and record_id<=2: raise ValueError("Los dos departamentos base no se pueden eliminar.")
            refs={"departamentos":[("Productos","Departamento"),("Recepciones","Departamento"),("Ventas","Departamento"),("Salidas","Departamento"),("Transferencias","Departamento"),("Transferencias","Origen"),("Mermas","Departamento"),("RedCajas","Departamento"),("CartasTecnicas","Departamento"),("CartasTecnicas_Detalle","Departamento"),("Elaboraciones","Departamento"),("Elaboraciones_Hechas","Departamento"),("CuentasCasa","Departamento"),("MermasCT","Departamento"),("Ventas_Detalle_Codigos","Departamento"),("CuentasCasa_Detalle_Codigos","Departamento"),("MermasCT_Detalle_Codigos","Departamento")],
                  "familias":[("Productos","IdFamilia"),("CartasTecnicas","Familia")],
                  "unidades":[("Productos","UM")],
                  "razones-gastos":[("OtrosGastos","Razon")],
                  "red-cajas":[]}
            for ref_table,ref_col in refs[master_type]:
                if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+ref_table,)).fetchone():
                    cols={x[1] for x in c.execute(f'PRAGMA table_info("legacy__{ref_table}")')}
                    if ref_col in cols and c.execute(f'SELECT 1 FROM legacy__{ref_table} WHERE CAST("{ref_col}" AS INTEGER)=? LIMIT 1',(record_id,)).fetchone():
                        raise ValueError(f"No se puede eliminar: el registro está utilizado en {ref_table}.")
            c.execute(f'DELETE FROM legacy__{table} WHERE CAST("{id_col}" AS INTEGER)=?',(record_id,))
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ValueError as exc: raise HTTPException(409,str(exc)) from exc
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

@app.get("/api/original/sales/series")
def original_sales_quantity_series(
    group_by: str = "product",
    date_from: str | None = None,
    date_to: str | None = None,
    department_ids: list[int] | None = Query(default=None),
    family_ids: list[str] | None = Query(default=None),
    codes: list[int] | None = Query(default=None),
    recipe_ids: list[int] | None = Query(default=None),
    limit: int = 100000,
):
    if group_by not in {"product", "family", "department"}:
        raise HTTPException(400, "Agrupación no válida.")
    try:
        with db() as connection:
            return sales_quantity_timeseries(
                connection,
                group_by=group_by,
                date_from=date_from,
                date_to=date_to,
                department_ids=department_ids,
                family_ids=family_ids,
                codes=codes,
                recipe_ids=recipe_ids,
                limit=limit,
            )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/general-report")
def general_report_endpoint(date: str | None = None):
    """Reporte general de hoy calculado en servidor para app y notificaciones."""
    with db() as c:
        return general_report(c, date)


@app.get("/api/original/reports/{report_type}")
def original_report(report_type: str, year: int | None = None, month: int | None = None,
                    department_id: int | None = None, code: int | None = None,
                    product_id: int | None = None, date_from: str | None = None,
                    date_to: str | None = None, limit: int = 100, q: str = ""):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "El inicio del período no puede ser posterior al final.")
    with db() as c:
        if report_type == "ventas-periodo":
            return sales_period(c, year, month, department_id, product_id, date_from, date_to, code=code, q=q)
        if report_type == "compras-periodo":
            return purchases_period(c, year, month, department_id, code, date_from, date_to, q=q)
        if report_type == "top-ventas":
            return top_sales(c, limit, date_from, date_to, department_id, code)
        if report_type in {"ipv", "stock-productos", "existencias"}:
            return inventory_value(c, department_id, code)
        if report_type == "submayor":
            if code is None or department_id is None:
                raise HTTPException(400, "El submayor requiere código de producto y departamento.")
            return inventory_ledger(c, code, department_id, date_from, date_to)
        if report_type == "ventas-periodo-detallado":
            return sales_detail(
                c, year=year, month=month, department_id=department_id,
                product_id=product_id, code=code, date_from=date_from,
                date_to=date_to, limit=limit
            )
        if report_type == "salidas-periodo":
            return outputs_period(c, year, month, department_id, code, date_from, date_to, q=q)
    raise HTTPException(404, "Informe no encontrado.")


@app.get("/api/original/cash/reconciliation")
def original_cash_reconciliation(date_from: str | None = None, date_to: str | None = None):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "El inicio del período no puede ser posterior al final.")
    with db() as c:
        return cash_register_reconciliation(c, date_from, date_to)


@app.put("/api/original/cash/count")
def original_cash_count_save(payload: dict, request: Request):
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
    with db() as c:
        return build_database_playbook(c)


@app.get("/api/original/pos")
def original_pos_sales(limit: int=200):
    with db() as c:
        if not c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__POS'"
        ).fetchone():
            return []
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
            required = ("legacy__POS", "legacy__POS_Detalle", "legacy__CartasTecnicas")
            missing = [name for name in required if not c.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
            ).fetchone()]
            if missing:
                raise HTTPException(400, "Las tablas originales de punto de venta no están cargadas.")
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
            required = ("legacy__POS", "legacy__POS_Detalle", "legacy__POS_Devolucion")
            missing = [name for name in required if not c.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
            ).fetchone()]
            if missing:
                raise HTTPException(400, "Las tablas originales de devoluciones POS no están cargadas.")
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
        if _legacy_has(c, "CartasTecnicas"):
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
        # Variante gastronomica: el producto vendido es la carta y su
        # composicion vive en Elaboraciones/Elaboraciones_Detalle.
        if not _legacy_has(c, "Productos"):
            raise HTTPException(404,"Carta técnica no encontrada.")
        prod_cols=_legacy_cols(c,"Productos")
        id_col="IdProducto" if "IdProducto" in prod_cols else "Codigo"
        recipe=c.execute(f"SELECT * FROM legacy__Productos WHERE CAST({id_col} AS INTEGER)=?",(recipe_id,)).fetchone()
        if not recipe: raise HTTPException(404,"Carta técnica no encontrada.")
        item=dict(recipe)
        item.setdefault("IdCartaTecnica", recipe_id)
        item.setdefault("Activa", item.get("Activo"))
        components=[]
        if _legacy_has(c,"Elaboraciones") and _legacy_has(c,"Elaboraciones_Detalle"):
            ref, pref = _prod_ref(c, "Elaboraciones_Detalle")
            fam, um = _prod_fam_um(c)
            um_join = f"LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{um} AS TEXT)" if um and _legacy_has(c,"UM") else ""
            um_expr = "u.UM" if um_join else "NULL"
            components=[dict(x) for x in c.execute(f'''SELECT NULL AS department_id,
              CAST(d.{ref} AS INTEGER) AS code,p.Nombre AS name,d.Cantidad AS quantity,
              {um_expr} AS unit,NULL AS department_name,p.PCosto AS unit_cost
              FROM legacy__Elaboraciones e
              JOIN legacy__Elaboraciones_Detalle d ON CAST(d.IdElaboracion AS INTEGER)=CAST(e.IdElaboracion AS INTEGER)
              LEFT JOIN legacy__Productos p ON CAST(p.{pref} AS TEXT)=CAST(d.{ref} AS TEXT)
              {um_join}
              WHERE CAST(e.IdProducto AS INTEGER)=?''',(recipe_id,))]
        return {"recipe":item,"components":components}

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
    raise HTTPException(405, "La eliminación de cartas técnicas se realiza desde el ejecutable de escritorio.")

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
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__RazonGastos'").fetchone():
            rows=c.execute('''SELECT g.*,r.Razon AS RazonNombre FROM legacy__OtrosGastos g
              LEFT JOIN legacy__RazonGastos r ON CAST(r.IdRazon AS TEXT)=CAST(g.Razon AS TEXT)
              ORDER BY CAST(g.IdGastos AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        else:
            rows=c.execute('''SELECT g.*,NULL AS RazonNombre FROM legacy__OtrosGastos g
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
        if not _legacy_has(c, "Elaboraciones_Hechas"):
            return []
        head_ref, head_pref = _prod_ref(c, "Elaboraciones_Hechas")
        # Agregacion unica por documento/producto: las subconsultas
        # correlacionadas por fila agotaban el worker (546) en Club Habana.
        if _legacy_has(c, "Elaboraciones_Hechas_Detalle"):
            det_ref, det_pref = _prod_ref(c, "Elaboraciones_Hechas_Detalle")
            agg=f'''WITH agg AS (
              SELECT CAST(x.IdEH AS INTEGER) AS k, COUNT(*) AS Lineas,
                COALESCE(SUM(CAST(x.Cantidad AS REAL)*CAST({_prod_cost(c,'pp')} AS REAL)),0) AS Importe,
                GROUP_CONCAT(DISTINCT pp.Nombre) AS Productos,
                GROUP_CONCAT(DISTINCT CAST(x.{det_ref} AS INTEGER)) AS CodigosProducto
              FROM legacy__Elaboraciones_Hechas_Detalle x
              LEFT JOIN legacy__Productos pp ON CAST(pp.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT)
              GROUP BY CAST(x.IdEH AS INTEGER))'''
            join_agg="LEFT JOIN agg ON agg.k=CAST(h.IdEH AS INTEGER)"
            importe="COALESCE(agg.Importe,0)"
        elif _legacy_has(c, "Elaboraciones") and _legacy_has(c, "Elaboraciones_Detalle"):
            det_ref, det_pref = _prod_ref(c, "Elaboraciones_Detalle")
            agg=f'''WITH agg AS (
              SELECT CAST(e.IdProducto AS INTEGER) AS k, COUNT(*) AS Lineas,
                COALESCE(SUM(CAST(x.Cantidad AS REAL)*CAST({_prod_cost(c,'pp')} AS REAL)),0) AS Importe,
                GROUP_CONCAT(DISTINCT pp.Nombre) AS Productos,
                GROUP_CONCAT(DISTINCT CAST(x.{det_ref} AS INTEGER)) AS CodigosProducto
              FROM legacy__Elaboraciones e
              JOIN legacy__Elaboraciones_Detalle x ON CAST(x.IdElaboracion AS INTEGER)=CAST(e.IdElaboracion AS INTEGER)
              LEFT JOIN legacy__Productos pp ON CAST(pp.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT)
              GROUP BY CAST(e.IdProducto AS INTEGER))'''
            join_agg="LEFT JOIN agg ON agg.k=CAST(h.IdProducto AS INTEGER)"
            importe="COALESCE(agg.Importe,0)*CAST(h.Cantidad AS REAL)"
        else:
            agg="WITH agg AS (SELECT NULL AS k,0 AS Lineas,0 AS Importe,NULL AS Productos,NULL AS CodigosProducto WHERE 0)"
            join_agg="LEFT JOIN agg ON agg.k=CAST(h.IdEH AS INTEGER)"
            importe="0"
        rows=c.execute(f'''{agg}
          SELECT h.*,p.Nombre AS Producto,d.Departamento AS DepartamentoNombre,
          COALESCE(agg.Lineas,0) AS Lineas,
          {importe} AS Importe,
          agg.Productos AS Productos,
          agg.CodigosProducto AS CodigosProducto
          FROM legacy__Elaboraciones_Hechas h
          {join_agg}
          LEFT JOIN legacy__Productos p ON CAST(p.{head_pref} AS TEXT)=CAST(h.{head_ref} AS TEXT)
          LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
          ORDER BY CAST(h.IdEH AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/elaborations/{elaboration_id}")
def original_elaboration_detail(elaboration_id: int):
    with db() as c:
        head_ref, head_pref = _prod_ref(c, "Elaboraciones_Hechas")
        header=c.execute(f"SELECT h.*,p.Nombre AS Producto,d.Departamento AS DepartamentoNombre FROM legacy__Elaboraciones_Hechas h LEFT JOIN legacy__Productos p ON CAST(p.{head_pref} AS TEXT)=CAST(h.{head_ref} AS TEXT) LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT) WHERE CAST(h.IdEH AS INTEGER)=?",(elaboration_id,)).fetchone()
        if not header: raise HTTPException(404,"Elaboración no encontrada.")
        header=dict(header)
        fam, um = _prod_fam_um(c)
        cost_p = _prod_cost_expr(c)
        fam_join = f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{fam} AS TEXT)" if fam and _legacy_has(c,"Familias") else ""
        fam_expr = "f.Familia" if fam_join else "NULL AS Familia"
        um_join = f"LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{um} AS TEXT)" if um and _legacy_has(c,"UM") else ""
        um_expr = "u.UM AS Unidad" if um_join else "NULL AS Unidad"
        if _legacy_has(c, "Elaboraciones_Hechas_Detalle"):
            det_ref, det_pref = _prod_ref(c, "Elaboraciones_Hechas_Detalle")
            det_cols=_legacy_cols(c,"Elaboraciones_Hechas_Detalle")
            dept_expr = "d.Departamento AS DepartamentoNombre" if "Departamento" in det_cols else "NULL AS DepartamentoNombre"
            dept_join = "LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(x.Departamento AS TEXT)" if "Departamento" in det_cols else ""
            items=c.execute(f'''SELECT x.*,p.Nombre,{fam_expr},CAST(x.{det_ref} AS INTEGER) AS CodigosProducto,{cost_p} AS PCosto,{um_expr},{dept_expr},CAST(x.Cantidad AS REAL)*CAST({cost_p} AS REAL) AS Importe
              FROM legacy__Elaboraciones_Hechas_Detalle x
              LEFT JOIN legacy__Productos p ON CAST(p.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT)
              {um_join} {fam_join} {dept_join}
              WHERE CAST(x.IdEH AS INTEGER)=?''',(elaboration_id,)).fetchall()
            return {"header":header,"items":[dict(x) for x in items]}
        if _legacy_has(c, "Elaboraciones") and _legacy_has(c, "Elaboraciones_Detalle"):
            det_ref, det_pref = _prod_ref(c, "Elaboraciones_Detalle")
            qty=float(header.get("Cantidad") or 0)
            items=[]
            for x in c.execute(f'''SELECT x.*,p.Nombre,{fam_expr},CAST(x.{det_ref} AS INTEGER) AS CodigosProducto,{cost_p} AS PCosto,{um_expr},
                CAST(x.Cantidad AS REAL)*? AS CantidadTotal,
                CAST(x.Cantidad AS REAL)*?*CAST({cost_p} AS REAL) AS Importe
              FROM legacy__Elaboraciones e
              JOIN legacy__Elaboraciones_Detalle x ON CAST(x.IdElaboracion AS INTEGER)=CAST(e.IdElaboracion AS INTEGER)
              LEFT JOIN legacy__Productos p ON CAST(p.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT)
              {um_join} {fam_join}
              WHERE CAST(e.IdProducto AS INTEGER)=?''',(qty,qty,header.get("IdProducto"))):
                item=dict(x)
                item["DepartamentoNombre"]=header.get("DepartamentoNombre")
                items.append(item)
            return {"header":header,"items":items}
        return {"header":header,"items":[]}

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
        if not _legacy_has(c,table):
            return []
        if not _legacy_has(c,detail_table):
            rows=c.execute(f"SELECT h.*,d.Departamento AS DepartamentoNombre,0 AS Lineas,0 AS Cantidad,0 AS Importe,NULL AS Productos,NULL AS CodigosProducto FROM legacy__{table} h LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT) ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?",(max(1,min(limit,100000)),)).fetchall()
            return [dict(x) for x in rows]
        det_cols=_legacy_cols(c,detail_table)
        if "IdCartaTecnica" in det_cols and _legacy_has(c,"CartasTecnicas"):
            ref_table,ref_col,ref_key="CartasTecnicas","IdCartaTecnica","IdCartaTecnica"
        else:
            det_ref,det_pref=_prod_ref(c,detail_table)
            ref_table,ref_col,ref_key="Productos",det_ref,det_pref
        if ref_col and _legacy_has(c,ref_table):
            join_ref=f"LEFT JOIN legacy__{ref_table} r ON CAST(r.{ref_key} AS TEXT)=CAST(x.{ref_col} AS TEXT)"
            name_expr="r.Nombre"
            ref_price="CAST(r.PVenta AS REAL)" if "PVenta" in _legacy_cols(c,ref_table) else "0"
        else:
            join_ref="";name_expr="NULL";ref_price="0"
        price_expr=(f"COALESCE(NULLIF(CAST(x.PVenta AS REAL),0),{ref_price})" if "PVenta" in det_cols else ref_price) if doc_type=="cuentas-casa" else ref_price
        if _legacy_has(c,"CartasTecnicas_Detalle") and "IdCartaTecnica" in det_cols:
            codes_expr=f"(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__{detail_table} x LEFT JOIN legacy__CartasTecnicas_Detalle cd ON CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER) WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER))"
        elif ref_col:
            codes_expr=f"(SELECT GROUP_CONCAT(DISTINCT CAST(x.{ref_col} AS INTEGER)) FROM legacy__{detail_table} x WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER))"
        else:
            codes_expr="NULL"
        rows=c.execute(f'''SELECT h.*,d.Departamento AS DepartamentoNombre,
          (SELECT COUNT(*) FROM legacy__{detail_table} x WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER)) AS Lineas,
          COALESCE((SELECT SUM(CAST(x.Cantidad AS REAL)) FROM legacy__{detail_table} x WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER)),0) AS Cantidad,
          COALESCE((SELECT SUM(CAST(x.Cantidad AS REAL)*({price_expr})) FROM legacy__{detail_table} x {join_ref} WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER)),0) AS Importe,
          (SELECT GROUP_CONCAT(DISTINCT {name_expr}) FROM legacy__{detail_table} x {join_ref} WHERE CAST(x.{id_col} AS INTEGER)=CAST(h.{id_col} AS INTEGER)) AS Productos,
          {codes_expr} AS CodigosProducto
          FROM legacy__{table} h LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
          ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/recipe-docs/{doc_type}/{doc_id}")
def original_recipe_doc_detail(doc_type: str, doc_id: int):
    config={"cuentas-casa":("CuentasCasa","IdCuentaCasa","CuentasCasa_Detalle","CuentasCasa_Detalle_Codigos"),
            "mermas-ct":("MermasCT","IdMermaCT","MermasCT_Detalle","MermasCT_Detalle_Codigos")}
    if doc_type not in config:
        raise HTTPException(404,"Tipo de documento no encontrado.")
    table,id_col,detail_table,codes_table=config[doc_type]
    with db() as c:
        if not _legacy_has(c,table):
            raise HTTPException(404,"Documento no encontrado.")
        header=c.execute(f"SELECT h.*,d.Departamento AS DepartamentoNombre FROM legacy__{table} h LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT) WHERE CAST(h.{id_col} AS INTEGER)=?",(doc_id,)).fetchone()
        if not header: raise HTTPException(404,"Documento no encontrado.")
        items=[]
        if _legacy_has(c,detail_table):
            det_cols=_legacy_cols(c,detail_table)
            if "IdCartaTecnica" in det_cols and _legacy_has(c,"CartasTecnicas"):
                ref_table,ref_col,ref_key,unit="CartasTecnicas","IdCartaTecnica","IdCartaTecnica","carta técnica"
            else:
                det_ref,det_pref=_prod_ref(c,detail_table)
                ref_table,ref_col,ref_key,unit="Productos",det_ref,det_pref,"producto"
            ref_cols=_legacy_cols(c,ref_table) if _legacy_has(c,ref_table) else set()
            if ref_col and ref_cols:
                join_ref=f"LEFT JOIN legacy__{ref_table} r ON CAST(r.{ref_key} AS TEXT)=CAST(x.{ref_col} AS TEXT)"
                code_expr="r.Codigo" if "Codigo" in ref_cols else f"x.{ref_col}"
                name_expr="r.Nombre" if "Nombre" in ref_cols else "NULL"
                ref_price="CAST(r.PVenta AS REAL)" if "PVenta" in ref_cols else "0"
            else:
                join_ref="";code_expr="NULL";name_expr="NULL";ref_price="0"
            fam_col="Familia" if "Familia" in ref_cols else ("IdFamilia" if "IdFamilia" in ref_cols else None)
            fam_join=f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{fam_col} AS TEXT)" if fam_col and _legacy_has(c,"Familias") else ""
            fam_expr="f.Familia" if fam_join else "NULL AS Familia"
            dept_join="LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT)" if "Departamento" in ref_cols and _legacy_has(c,"Departamentos") else ""
            dept_expr="d.Departamento AS DepartamentoNombre" if dept_join else "NULL AS DepartamentoNombre"
            if _legacy_has(c,"CartasTecnicas_Detalle") and "IdCartaTecnica" in det_cols:
                codes_expr="(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__CartasTecnicas_Detalle cd WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER))"
            elif ref_col:
                codes_expr=f"CAST(x.{ref_col} AS INTEGER)"
            else:
                codes_expr="NULL"
            price_expr=(f"COALESCE(NULLIF(CAST(x.PVenta AS REAL),0),{ref_price})" if "PVenta" in det_cols else ref_price) if doc_type=="cuentas-casa" else ref_price
            items=c.execute(f"""SELECT x.*,{code_expr} AS Codigo,{name_expr} AS Nombre,{name_expr} AS CartaTecnicaNombre,{code_expr} AS CartaTecnicaCodigo,{ref_price} AS PVenta,{price_expr} AS PrecioCarta,'{unit}' AS Unidad,{fam_expr},{dept_expr},
              {codes_expr} AS CodigosProducto,
              CAST(x.Cantidad AS REAL)*({price_expr}) AS Importe
              FROM legacy__{detail_table} x
              {join_ref}
              {fam_join}
              {dept_join}
              WHERE CAST(x.{id_col} AS INTEGER)=?""",(doc_id,)).fetchall()
        codes=[]
        if _legacy_has(c,codes_table):
            codes=[dict(x) for x in c.execute(f'SELECT * FROM legacy__{codes_table} WHERE CAST({id_col} AS INTEGER)=?',(doc_id,)).fetchall()]
        return {"header":dict(header),"items":[dict(x) for x in items],"inventory_lines":codes,"type":doc_type}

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
def original_stock_docs(doc_type: str, limit: int = 100, year: int | None = None, month: int | None = None, department_id: int | None = None):
    config={"salidas":("Salidas","IdSalida"),"mermas":("Mermas","IdMerma"),"transferencias":("Transferencias","IdTransferencia")}
    if doc_type not in config: raise HTTPException(404,"Tipo de movimiento no encontrado.")
    table,id_col=config[doc_type]
    clauses=[]; params=[]
    if year is not None: clauses.append("substr(h.Fecha,1,4)=?"); params.append(f"{year:04d}")
    if month is not None:
        if month<1 or month>12: raise HTTPException(400,"El mes debe estar entre 1 y 12.")
        clauses.append("substr(h.Fecha,6,2)=?"); params.append(f"{month:02d}")
    if department_id is not None:
        clauses.append("CAST(h.Departamento AS INTEGER)=?"); params.append(department_id)
    where=(" WHERE "+" AND ".join(clauses)) if clauses else ""
    with db() as c:
        if not _legacy_has(c, table): return []
        det_ref, det_pref = _prod_ref(c, table+"_Detalle")
        det_cols=_legacy_cols(c, table+"_Detalle")
        price_col = next((x for x in ("PCosto","PVenta","Costo","Precio") if x in det_cols), None)
        importe_expr = (f"COALESCE((SELECT SUM(CAST(x.Cantidad AS REAL)*CAST(x.{price_col} AS REAL)) FROM legacy__{table}_Detalle x WHERE x.{id_col}=h.{id_col}),0)"
                        if price_col else "0")
        productos_expr = (f"(SELECT GROUP_CONCAT(DISTINCT p.Nombre) FROM legacy__{table}_Detalle x LEFT JOIN legacy__Productos p ON CAST(p.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT) WHERE x.{id_col}=h.{id_col})"
                          if det_ref else "NULL")
        codigos_expr = (f"(SELECT GROUP_CONCAT(DISTINCT CAST(x.{det_ref} AS INTEGER)) FROM legacy__{table}_Detalle x WHERE x.{id_col}=h.{id_col})"
                        if det_ref else "NULL")
        common = f'''(SELECT COUNT(*) FROM legacy__{table}_Detalle x WHERE x.{id_col}=h.{id_col}) AS Lineas,
              COALESCE((SELECT SUM(CAST(x.Cantidad AS REAL)) FROM legacy__{table}_Detalle x WHERE x.{id_col}=h.{id_col}),0) AS Cantidad,
              {importe_expr} AS Importe,
              {productos_expr} AS Productos,
              {codigos_expr} AS CodigosProducto'''
        if doc_type=="transferencias":
            sql=f'''SELECT h.*,o.Departamento AS OrigenNombre,d.Departamento AS DestinoNombre,
              {common}
              FROM legacy__Transferencias h
              LEFT JOIN legacy__Departamentos o ON CAST(o.IdDpto AS TEXT)=CAST(h.Origen AS TEXT)
              LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT){where}
              ORDER BY CAST(h.IdTransferencia AS INTEGER) DESC LIMIT ?'''
        else:
            sql=f'''SELECT h.*,d.Departamento AS DepartamentoNombre,
              {common}
              FROM legacy__{table} h LEFT JOIN legacy__Departamentos d
              ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT){where}
              ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?'''
        return [dict(x) for x in c.execute(sql,(*params,max(1,min(limit,100000))))]

@app.get("/api/original/stock-docs/{doc_type}/{doc_id}")
def original_stock_doc_detail(doc_type: str, doc_id: int):
    config={"salidas":("Salidas","IdSalida","Salidas_Detalle"),"mermas":("Mermas","IdMerma","Mermas_Detalle"),
            "transferencias":("Transferencias","IdTransferencia","Transferencias_Detalle")}
    if doc_type not in config: raise HTTPException(404,"Tipo de movimiento no encontrado.")
    table,id_col,detail_table=config[doc_type]
    with db() as c:
        if not _legacy_has(c, table):
            raise HTTPException(404,"La tabla original de movimientos no está disponible.")
        header=c.execute(f"SELECT h.*,d.Departamento AS DepartamentoNombre,o.Departamento AS OrigenNombre FROM legacy__{table} h LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT) LEFT JOIN legacy__Departamentos o ON CAST(o.IdDpto AS TEXT)=CAST(h.Origen AS TEXT) WHERE CAST(h.{id_col} AS INTEGER)=?",(doc_id,)).fetchone() if doc_type=="transferencias" else c.execute(f"SELECT h.*,d.Departamento AS DepartamentoNombre FROM legacy__{table} h LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT) WHERE CAST(h.{id_col} AS INTEGER)=?",(doc_id,)).fetchone()
        if not header: raise HTTPException(404,"Movimiento no encontrado.")
        details=[]
        if _legacy_has(c, detail_table):
            det_ref, det_pref = _prod_ref(c, detail_table)
            fam, um = _prod_fam_um(c)
            fam_join = f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{fam} AS TEXT)" if fam and _legacy_has(c,"Familias") else ""
            fam_expr = "f.Familia" if fam_join else "NULL AS Familia"
            um_join = f"LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{um} AS TEXT)" if um and _legacy_has(c,"UM") else ""
            um_expr = "u.UM AS Unidad" if um_join else "NULL AS Unidad"
            det_cols=_legacy_cols(c, detail_table)
            price_col = next((x for x in ("PCosto","PVenta","Costo","Precio") if x in det_cols), None)
            cost_expr = f"x.{price_col}" if price_col else _prod_cost_expr(c)
            header_cols=_legacy_cols(c, table)
            org_expr="org.Departamento AS OrigenNombre" if "Origen" in header_cols else "NULL AS OrigenNombre"
            org_join="LEFT JOIN legacy__Departamentos org ON CAST(org.IdDpto AS TEXT)=CAST(h.Origen AS TEXT)" if "Origen" in header_cols else ""
            details=[dict(x) for x in c.execute(f'''SELECT x.*,p.Nombre,p.Nombre AS ProductoNombre,{fam_expr},CAST(x.{det_ref} AS INTEGER) AS CodigosProducto,{um_expr},
                h.Departamento AS Departamento,dep.Departamento AS DepartamentoNombre,dep.Departamento AS DestinoNombre,{org_expr},
                CAST(x.Cantidad AS REAL)*CAST({cost_expr} AS REAL) AS Importe
                FROM legacy__{detail_table} x LEFT JOIN legacy__Productos p
                ON CAST(p.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT)
                LEFT JOIN legacy__{table} h ON CAST(h.{id_col} AS INTEGER)=CAST(x.{id_col} AS INTEGER)
                LEFT JOIN legacy__Departamentos dep ON CAST(dep.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
                {org_join} {fam_join} {um_join}
                WHERE CAST(x.{id_col} AS INTEGER)=?''',(doc_id,)).fetchall()]
        return {"header":dict(header),"items":details,"type":doc_type}

@app.post("/api/original/stock-docs/{doc_type}",status_code=201)
def original_stock_doc_create(doc_type: str, payload: StockDocCreateIn, request: Request):
    try:
        with db() as c:
            doc_id=create_stock_doc(c,doc_type,department_id=payload.department_id,
                origin_department_id=payload.origin_department_id,client=payload.client,
                notes=payload.notes,doc_date=payload.date or "",
                items=[x.model_dump() for x in payload.items])
    except ValueError as exc:
        message = str(exc)
        status_code = 422 if message.startswith(("Tipo de movimiento no válido", "No están cargadas las tablas")) else 400
        raise HTTPException(status_code,message) from exc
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
def original_sales(year: int | None = None, month: int | None = None, limit: int = 100):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas'").fetchone():
            return []
        codes_expr = ("(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__Ventas_Detalle x "
             "LEFT JOIN legacy__CartasTecnicas_Detalle cd ON CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER) "
             "WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER))") if c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__CartasTecnicas_Detalle'").fetchone() else "NULL"
        extracciones_expr = ("COALESCE((SELECT SUM(CAST(e.Cantidad AS REAL)) FROM legacy__Ventas_Extracciones e WHERE CAST(e.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)),0)"
            if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas_Extracciones'").fetchone() else "0")
        _has_ct = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__CartasTecnicas'").fetchone()
        productos_expr = ("(SELECT GROUP_CONCAT(DISTINCT r.Nombre) FROM legacy__Ventas_Detalle x LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER) WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER))" if _has_ct else
            "(SELECT GROUP_CONCAT(DISTINCT r.Nombre) FROM legacy__Ventas_Detalle x LEFT JOIN legacy__Productos r ON CAST(r.IdProducto AS INTEGER)=CAST(x.IdProducto AS INTEGER) WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER))")
        rows=c.execute(f'''SELECT v.*,d.Departamento AS DepartamentoNombre,
          COALESCE((SELECT SUM(CAST(x.PVenta AS REAL)*CAST(x.Cantidad AS REAL))
            FROM legacy__Ventas_Detalle x WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)),0) AS Importe,
          {extracciones_expr} AS Extracciones,
          (SELECT COUNT(*) FROM legacy__Ventas_Detalle x WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)) AS Lineas,
          COALESCE((SELECT SUM(CAST(x.Cantidad AS REAL)) FROM legacy__Ventas_Detalle x WHERE CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)),0) AS Cantidad,
          {productos_expr} AS Productos,
          {codes_expr} AS CodigosProducto
          FROM legacy__Ventas v LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
          ORDER BY CAST(v.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            if year is not None and str(item.get("Fecha",""))[:4] != str(year): continue
            if month is not None and int(str(item.get("Fecha",""))[5:7] or 0) != month: continue
            # Sin redondear por documento: el TOTAL del conjunto debe
            # coincidir al centavo con dashboard/detallado/período.
            item["Importe"]=float(item["Importe"] or 0)
            item["Extracciones"]=float(item["Extracciones"] or 0)
            item["TOTAL"]=item["Importe"]-item["Extracciones"]
            result.append(item)
        return result

@app.get("/api/original/sales/{sale_id}")
def original_sale_detail(sale_id: int):
    with db() as c:
        header=c.execute("SELECT v.*,d.Departamento AS DepartamentoNombre FROM legacy__Ventas v LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT) WHERE CAST(v.IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Venta no encontrada.")
        _ct_cols={row[1] for row in c.execute("PRAGMA table_info(legacy__CartasTecnicas)")}
        _precio_carta="CAST(r.PVenta AS REAL)" if "PVenta" in _ct_cols else "0"
        _salario_unidad="r.SalarioUnidad" if "SalarioUnidad" in _ct_cols else "NULL AS SalarioUnidad"
        _salario_porciento="r.SalarioPorciento" if "SalarioPorciento" in _ct_cols else "NULL AS SalarioPorciento"
        codes_expr="(SELECT GROUP_CONCAT(DISTINCT CAST(cd.Codigo AS INTEGER)) FROM legacy__CartasTecnicas_Detalle cd WHERE CAST(cd.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER))" if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__CartasTecnicas_Detalle'").fetchone() else "NULL"
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__CartasTecnicas'").fetchone():
            _fam_col = "IdFamilia" if "IdFamilia" in {row[1] for row in c.execute("PRAGMA table_info(legacy__Productos)")} else "Familia"
            _um_col = "UM" if "UM" in {row[1] for row in c.execute("PRAGMA table_info(legacy__Productos)")} else "IdUM"
            items=c.execute(f'''SELECT x.*,r.Codigo,r.Nombre,f.Familia,d.Departamento AS DepartamentoNombre,
              CAST(r.Codigo AS INTEGER) AS CodigosProducto,
              CAST(x.Cantidad AS REAL)*CAST(x.PVenta AS REAL) AS Importe,NULL AS SalarioUnidad,NULL AS SalarioPorciento,u.UM AS Unidad,CAST(x.PVenta AS REAL) AS PrecioCarta
              FROM legacy__Ventas_Detalle x LEFT JOIN legacy__Productos r
              ON CAST(r.IdProducto AS INTEGER)=CAST(x.IdProducto AS INTEGER)
              LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.{_fam_col} AS TEXT)
              LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(r.{_um_col} AS TEXT)
              JOIN legacy__Ventas v ON CAST(v.IdVenta AS INTEGER)=CAST(x.IdVenta AS INTEGER)
              LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
              WHERE CAST(x.IdVenta AS INTEGER)=?''',(sale_id,)).fetchall()
            return {"header":dict(header),"items":[dict(x) for x in items],"extractions":[]}
        items=c.execute(f'''SELECT x.*,r.Codigo,r.Nombre,f.Familia,d.Departamento AS DepartamentoNombre,
          {codes_expr} AS CodigosProducto,
          CAST(x.Cantidad AS REAL)*CAST(x.PVenta AS REAL) AS Importe,{_salario_unidad},{_salario_porciento},'carta técnica' AS Unidad,{_precio_carta} AS PrecioCarta
          FROM legacy__Ventas_Detalle x LEFT JOIN legacy__CartasTecnicas r
          ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)
          LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(r.Familia AS TEXT)
          LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT)
          WHERE CAST(x.IdVenta AS INTEGER)=?''',(sale_id,)).fetchall()
        extractions=[]
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas_Extracciones'").fetchone():
            for row in c.execute("SELECT * FROM legacy__Ventas_Extracciones WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)):
                extraction=dict(row)
                # En Ventas_Extracciones, Cantidad es el importe monetario
                # extraído, no una cantidad de unidades.
                if extraction.get("Cantidad") is not None:
                    extraction["Importe"]=float(extraction["Cantidad"] or 0)
                elif extraction.get("Importe") is not None:
                    extraction["Importe"]=float(extraction["Importe"] or 0)
                extractions.append(extraction)
        return {"header":dict(header),"items":[dict(x) for x in items],"extractions":extractions}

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
            return sale_stock_check(c, sale_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.put("/api/original/sales/{sale_id}")
def original_sale_update(sale_id: int, payload: SaleCreateOriginalIn, request: Request):
    with db() as c:
        recipes = {int(float(x["IdCartaTecnica"])): x for x in list_recipes(c)}
        total = sum(float((item.unit_price if item.unit_price is not None else recipes.get(item.recipe_id, {}).get("PVenta", 0)) or 0) * item.quantity for item in payload.items)
        cash = payload.total_cash if payload.total_cash is not None else total
        transfer = payload.total_transfer if payload.total_transfer is not None else max(0, total - cash)
        if cash + transfer > total + 0.01:
            raise HTTPException(400, "Los pagos superan el importe de la venta.")
        user = getattr(request.state, "current_user", None) or {}
        try:
            update_sale(c, sale_id, department_id=payload.department_id, doc_date=payload.date or "",
                notes=payload.notes, total_cash=cash, total_transfer=transfer,
                consignment=payload.consignment, client=payload.client, delivered_to=payload.delivered_to,
                cashier=user.get("username", "web"), items=[x.model_dump() for x in payload.items],
                extractions=[x.model_dump() for x in payload.extractions])
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {"id": sale_id, "status": "draft", "amount": round(total, 2), "persisted": persisted}


@app.delete("/api/original/sales/{sale_id}")
def original_sale_delete(sale_id: int, request: Request):
    try:
        with db() as c:
            delete_sale(c, sale_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {"id": sale_id, "deleted": True, "persisted": persisted}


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
        if not _legacy_has(c, "Recepciones"):
            return []
        det_ref, det_pref = _prod_ref(c, "Recepciones_Detalle")
        alias_expr = ("(SELECT GROUP_CONCAT(DISTINCT ct.Nombre) FROM legacy__Recepciones_Detalle x "
             "JOIN legacy__CartasTecnicas_Detalle cd ON CAST(cd.Codigo AS INTEGER)=CAST(x.Codigo AS INTEGER) "
             "JOIN legacy__CartasTecnicas ct ON CAST(ct.IdCartaTecnica AS INTEGER)=CAST(cd.IdCartaTecnica AS INTEGER) "
             "WHERE x.IdRecepcion=r.IdRecepcion)") if _legacy_has(c, "CartasTecnicas_Detalle") and det_ref == "Codigo" else "NULL"
        productos_expr = (f"(SELECT GROUP_CONCAT(DISTINCT p.Nombre) FROM legacy__Recepciones_Detalle x LEFT JOIN legacy__Productos p ON CAST(p.{det_pref} AS TEXT)=CAST(x.{det_ref} AS TEXT) WHERE x.IdRecepcion=r.IdRecepcion)"
                          if det_ref else "NULL")
        codigos_expr = (f"(SELECT GROUP_CONCAT(DISTINCT CAST(x.{det_ref} AS INTEGER)) FROM legacy__Recepciones_Detalle x WHERE x.IdRecepcion=r.IdRecepcion)"
                        if det_ref else "NULL")
        rows=c.execute(f'''SELECT r.*,d.Departamento AS DepartamentoNombre,
          (SELECT COUNT(*) FROM legacy__Recepciones_Detalle x WHERE x.IdRecepcion=r.IdRecepcion) AS Lineas,
          (SELECT COALESCE(SUM(CAST(x.Cantidad AS REAL)),0) FROM legacy__Recepciones_Detalle x WHERE x.IdRecepcion=r.IdRecepcion) AS Cantidad,
          (SELECT COALESCE(SUM(CAST(x.Cantidad AS REAL)*CAST(x.PCosto AS REAL)),0) FROM legacy__Recepciones_Detalle x WHERE x.IdRecepcion=r.IdRecepcion) AS Importe,
          {productos_expr} AS Productos,
          {codigos_expr} AS CodigosProducto,
          {alias_expr} AS ProductosAlias
          FROM legacy__Recepciones r LEFT JOIN legacy__Departamentos d
          ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT)
          ORDER BY CAST(r.IdRecepcion AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,100000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/receipts/{receipt_id}")
def original_receipt_detail(receipt_id: int):
    with db() as c:
        header=c.execute("SELECT r.*,d.Departamento AS DepartamentoNombre FROM legacy__Recepciones r LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(r.Departamento AS TEXT) WHERE CAST(r.IdRecepcion AS INTEGER)=?",(receipt_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Recepción no encontrada.")
        det_ref, det_pref = _prod_ref(c, "Recepciones_Detalle")
        fam, um = _prod_fam_um(c)
        fam_join = f"LEFT JOIN legacy__Familias f ON CAST(f.IdFamilia AS TEXT)=CAST(p.{fam} AS TEXT)" if fam and _legacy_has(c,"Familias") else ""
        fam_expr = "f.Familia" if fam_join else "NULL AS Familia"
        um_join = f"LEFT JOIN legacy__UM u ON CAST(u.IdUM AS TEXT)=CAST(p.{um} AS TEXT)" if um and _legacy_has(c,"UM") else ""
        um_expr = "u.UM AS Unidad" if um_join else "NULL AS Unidad"
        details=c.execute(f'''SELECT d.*,p.Nombre,{fam_expr},CAST(d.{det_ref} AS INTEGER) AS CodigosProducto,{um_expr},
          h.Departamento AS Departamento,dep.Departamento AS DepartamentoNombre,
          CAST(d.Cantidad AS REAL)*CAST(d.PCosto AS REAL) AS Importe
          FROM legacy__Recepciones_Detalle d LEFT JOIN legacy__Productos p
          ON CAST(p.{det_pref} AS TEXT)=CAST(d.{det_ref} AS TEXT)
          LEFT JOIN legacy__Recepciones h ON CAST(h.IdRecepcion AS INTEGER)=CAST(d.IdRecepcion AS INTEGER)
          LEFT JOIN legacy__Departamentos dep ON CAST(dep.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
          {fam_join} {um_join}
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

@app.get("/api/original/families")
def original_families():
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Familias'").fetchone():
            return []
        columns = {str(row[1]).lower(): str(row[1]) for row in c.execute('PRAGMA table_info("legacy__Familias")')}
        id_col = columns.get("idfamilia")
        name_col = columns.get("familia") or columns.get("nombre")
        if not id_col or not name_col:
            return []
        sql = 'SELECT "' + id_col + '" AS id, "' + name_col + '" AS name FROM legacy__Familias ORDER BY "' + name_col + '" COLLATE NOCASE'
        return [dict(r) for r in c.execute(sql)]

@app.get("/api/original/departments")
def original_departments():
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Departamentos'").fetchone():
            return []
        return [dict(r) for r in c.execute('SELECT IdDpto AS id, Departamento AS name FROM legacy__Departamentos ORDER BY IdDpto')]

@app.get("/api/legacy/status")
def legacy_status():
    try:
        with db() as connection:
            state = connection.execute(
                "SELECT sha256,source_name,imported_at,table_count FROM _legacy_import_state WHERE id=1"
            ).fetchone()
    except sqlite3.OperationalError:
        state = None
    try:
        stat = active_db_path().stat()
        database_fingerprint = f"{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        database_fingerprint = "missing"
    if not state:
        return {"available": False, "imported": False, "already_current": False,
                "table_count": 0, "reason": "awaiting_desktop_sync",
                "database_fingerprint": database_fingerprint}
    return {"available": True, "imported": True, "already_current": True,
            "sha256": state["sha256"], "path": state["source_name"],
            "imported_at": state["imported_at"], "table_count": int(state["table_count"]),
            "database_fingerprint": database_fingerprint}

@app.get("/api/legacy/tables")
def legacy_tables():
    with db() as c:
        return [t for t in read_legacy_tables(c) if t["name"] not in {"Usuarios", "Config"}]

def _legacy_totals(connection, quoted, columns, where, params):
    """Totales del conjunto filtrado completo para columnas de cantidad/dinero."""
    import re as _re
    fields=[]
    for col in columns:
        low=str(col).lower()
        if low.startswith("id") or low in {"codigo","tc","tceu"} or "porciento" in low:
            continue
        if _re.search(r"cantidad|importe|monto|total|pventa|pcosto|salario|existencia|stock|unidades|lineas|documentos|ventas|efectivo|transferencia|devuelt|extracciones|valor|b\d+cup|usdcantidad|mlccantidad", low):
            fields.append(col)
    if not fields:
        return {}
    expr=", ".join('COALESCE(SUM(CAST("'+str(f).replace('"','""')+'" AS REAL)),0)' for f in fields)
    try:
        row=connection.execute(f"SELECT {expr} FROM {quoted}{where}", params).fetchone()
    except Exception:
        return {}
    return {f: round(float(row[i] or 0),6) for i,f in enumerate(fields)}

@app.get("/api/legacy/tables/{table_name}")
def legacy_table_rows(table_name: str, q: str = "", offset: int = 0, limit: int = 100):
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
        where = ""
        params = []
        if q:
            fragment, params = _like_token_params(cols, q)
            where = " WHERE " + fragment if fragment else ""
        total = c.execute(f"SELECT COUNT(*) FROM {quoted}{where}", params).fetchone()[0]
        safe_limit = max(1, min(limit, 100000))
        safe_offset = max(0, offset)
        rows = c.execute(f"SELECT * FROM {quoted}{where} ORDER BY rowid LIMIT ? OFFSET ?",
                         params + [safe_limit, safe_offset]).fetchall()
        return {"table": table_name, "columns": cols, "rows": [dict(r) for r in rows],
                "total": total, "offset": safe_offset, "limit": safe_limit,
                "totals": _legacy_totals(c, quoted, cols, where, params)}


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
        # Solo esta tabla: contar las 43 del catalogo en cada consulta
        # MCP era trabajo innecesario que sumaba latencia/timeouts.
        actual = "legacy__" + table_name
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (actual,)
        ).fetchone()
        if not exists:
            raise ValueError("Tabla original no encontrada o no autorizada.")
        quoted = '"' + actual.replace('"', '""') + '"'
        columns = [r[1] for r in connection.execute(f"PRAGMA table_info({quoted})")]
        where = ""
        params = []
        if q:
            fragment, params = _like_token_params(columns, q)
            where = " WHERE " + fragment if fragment else ""
        total = int(connection.execute(
            f"SELECT COUNT(*) FROM {quoted}{where}", params
        ).fetchone()[0])
        safe_limit = max(1, min(int(limit), 1000))
        safe_offset = max(0, int(offset))
        rows = connection.execute(
            f"SELECT * FROM {quoted}{where} ORDER BY rowid LIMIT ? OFFSET ?",
            params + [safe_limit, safe_offset]
        ).fetchall()
        return {
            "table": table_name, "columns": columns,
            "rows": [dict(row) for row in rows],
            "total": total, "offset": safe_offset, "limit": safe_limit,
            "has_more": safe_offset + len(rows) < total,
            "totals": _legacy_totals(connection, quoted, columns, where, params)
        }


def _ai_token_inactive(row) -> bool:
    if not isinstance(row, dict):
        return False
    if row.get("revoked") or row.get("revoked_at") or row.get("status") in {"revoked", "expired"}:
        return True
    expires = row.get("expires_at")
    if not expires:
        return False
    try:
        parsed = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed <= datetime.now(timezone.utc)
    except (TypeError, ValueError):
        return False

def _effective_exchange_settings(config: dict, eltoque: dict) -> dict:
    """Modo y tasas efectivas que ve el usuario en Ajustes.

    Automático: USD/EUR/MLC de elTOQUE si hay cotización fresca; si la
    fuente no responde, se conserva el último valor guardado en el
    establecimiento del negocio. El CUC siempre es manual. Manual: valores guardados.
    """
    config = config if isinstance(config, dict) else {}
    saved = config.get("exchange_rates") if isinstance(config.get("exchange_rates"), dict) else {}
    mode = config.get("currency_mode") if config.get("currency_mode") in {"auto", "manual"} else "manual"
    effective = {}
    for currency, key in (("USD", "usd_cup"), ("EUR", "eur_cup"), ("MLC", "mlc_cup")):
        live = eltoque.get(key) if mode == "auto" else None
        effective[currency] = live if live is not None else saved.get(currency)
    effective["CUC"] = saved.get("CUC")
    return {
        "currency_mode": mode,
        "exchange_rates": {currency: saved.get(currency) for currency in ("USD", "EUR", "CUC", "MLC")},
        "effective_rates": effective,
        "cuc_manual": True,
    }


def _mcp_exchange_rates(request: Request | None = None):
    """Tasas que ve el usuario: elTOQUE diario y configuración del establecimiento del negocio.

    La IA con scope read:finance ve exactamente lo mismo que el usuario:
    una RPC acotada valida su token y devuelve solo modo y tasas del
    establecimiento del negocio (negocio fusionado con establecimiento), sin resto de configuración.
    """
    eltoque = get_exchange_rates()
    result = {"eltoque": eltoque, "business_settings": None}
    ai_access = getattr(request.state, "ai_access", None) if request is not None else None
    if isinstance(ai_access, dict) and ai_access.get("token_hash"):
        try:
            settings = supabase_rpc(
                "cs240_get_ai_exchange_settings",
                {"p_token_hash": ai_access["token_hash"]},
            )
            if isinstance(settings, dict) and not settings.get("error"):
                result["business_settings"] = _effective_exchange_settings(settings, eltoque)
        except Exception:
            pass
        return result
    token = getattr(request.state, "supabase_token", None) if request is not None else None
    if token:
        try:
            context = supabase_rpc("cs240_get_context_settings", {}, token)
            if isinstance(context, dict) and not context.get("error"):
                merged = {}
                for part in (context.get("chain_config"), context.get("business_config")):
                    if isinstance(part, dict):
                        merged.update(part)
                result["business_settings"] = _effective_exchange_settings(merged, eltoque)
        except Exception:
            pass
    return result

def _mcp_sales_series(arguments: dict):
    with db() as connection:
        return sales_quantity_timeseries(
            connection,
            group_by=str(arguments.get("group_by") or "product"),
            date_from=arguments.get("date_from"), date_to=arguments.get("date_to"),
            department_id=arguments.get("department_id"), code=arguments.get("code"),
            family_id=arguments.get("family_id"),
            department_ids=arguments.get("department_ids") or [],
            family_ids=arguments.get("family_ids") or [],
            codes=arguments.get("codes") or [],
            recipe_ids=arguments.get("recipe_ids") or [],
            limit=int(arguments.get("limit", 100000)),
        )

def _mcp_general_report(arguments: dict):
    with db() as connection:
        return general_report(connection, arguments.get("date"))

def _mcp_tools():
    return [
        {
            "name": "get_dashboard",
            "description": "Obtiene los indicadores generales del establecimiento del negocio seleccionado.",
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
            "description": "Ejecuta un informe empresarial implementado a partir de la lógica original. Solo lectura. El submayor requiere code (código de producto) y department_id (departamento); sin ambos devuelve un error claro, no datos.",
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
                    "q": {"type": "string", "default": ""},
                    "date_from": {"type": "string"},
                    "date_to": {"type": "string"},
                    "offset": {"type": "integer", "minimum": 0, "default": 0},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}
                },
                "required": ["report_type"], "additionalProperties": False
            }
        },
        {
            "name": "get_exchange_rates",
            "description": "Obtiene las tasas de cambio CUP/USD/EUR/MLC de elTOQUE revisadas a diario a las 06:00 de Cuba y el modo, tasas guardadas y tasas efectivas del establecimiento del negocio, igual que ve el usuario (CUC siempre manual). Solo lectura.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
        },
        {
            "name": "get_sales_quantity_series",
            "description": "Serie diaria de cantidad vendida por producto, familia o departamento, igual que la gráfica dentro de Ventas. Solo lectura.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "group_by": {"type": "string", "enum": ["product", "family", "department"], "default": "product"},
                    "date_from": {"type": "string"}, "date_to": {"type": "string"},
                    "department_id": {"type": "integer"}, "code": {"type": "integer"},
                    "family_id": {"type": "string"},
                    "department_ids": {"type": "array", "items": {"type": "integer"}},
                    "family_ids": {"type": "array", "items": {"type": "string"}},
                    "codes": {"type": "array", "items": {"type": "integer"}},
                    "recipe_ids": {"type": "array", "items": {"type": "integer"}},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100000, "default": 100000}
                },
                "additionalProperties": False
            }
        },
        {
            "name": "get_general_report",
            "description": "Mini informe general del establecimiento del negocio calculado en servidor: ventas, compras, salidas, movimientos, existencias, stock mínimo y agotados. Solo lectura.",
            "inputSchema": {
                "type": "object",
                "properties": {"date": {"type": "string"}},
                "additionalProperties": False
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
    # Mapa explícito: por subcadena, Transferencias y CuentasCasa caían en
    # finanzas aunque son operaciones de inventario/negocio.
    exact = {
        "transferencias": "read:operations", "transferencias_detalle": "read:operations",
        "cuentascasa": "read:operations", "cuentascasa_detalle": "read:operations",
        "cuentascasa_detalle_codigos": "read:operations",
        "ventas_billetesmonedas": "read:finance", "ventas_extracciones": "read:finance",
        "otrosgastos": "read:finance", "razonesgastos": "read:finance",
    }
    name = table_name.lower()
    if name in exact:
        return exact[name]
    if any(term in name for term in ("producto", "existencia", "stock", "familia", "departamento", "carta")) or name == "um":
        return "read:inventory"
    if any(term in name for term in ("venta", "pos", "devolucion", "caja")):
        return "read:sales"
    if any(term in name for term in ("compra", "recepcion", "proveedor")):
        return "read:purchases"
    if any(term in name for term in ("gasto", "ingreso", "pago", "efectivo")):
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
        try:
            return _original_report_page(
                report_type, arguments.get("year"), arguments.get("month"),
                arguments.get("department_id"), arguments.get("code"),
                int(arguments.get("offset", 0)), int(arguments.get("limit", 100)),
                date_from=arguments.get("date_from"), date_to=arguments.get("date_to"),
                q=str(arguments.get("q", ""))
            )
        except HTTPException as exc:
            raise ValueError(str(exc.detail)) from exc
    if name == "get_exchange_rates":
        _require_ai_scope(request, "read:finance")
        return _mcp_exchange_rates(request)
    if name == "get_sales_quantity_series":
        _require_ai_scope(request, "read:sales")
        return _mcp_sales_series(arguments)
    if name == "get_general_report":
        for scope in ("read:dashboard", "read:inventory", "read:sales", "read:purchases", "read:operations"):
            _require_ai_scope(request, scope)
        return _mcp_general_report(arguments)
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
        raise HTTPException(401, "Se requiere una sesión de establecimiento del negocio.")
    try:
        result = supabase_rpc("cs240_get_business_ui", {}, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo consultar la configuración de interfaz.") from exc
    if result.get("error"):
        raise HTTPException(401, "La sesión no tiene acceso a la configuración del establecimiento del negocio.")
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
        raise HTTPException(403, "Solo el propietario o administrador del establecimiento del negocio puede personalizar su interfaz.")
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
    # El menú solo muestra conexiones activas: una autorización revocada
    # desaparece de la lista (sigue revocada en la base y su clave da 401).
    for key in ("tokens", "items", "ai_tokens"):
        rows = result.get(key)
        if isinstance(rows, list):
            result[key] = [
                row for row in rows
                if not _ai_token_inactive(row)
            ]
    return result

def _revoke_ai_token(token_id: str, request: Request):
    session_token = getattr(request.state, "supabase_token", None)
    if not session_token:
        raise HTTPException(401, "Se requiere una sesión administrativa.")
    try:
        result = supabase_rpc("cs240_revoke_ai_token", {"p_token_id": token_id}, session_token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo revocar la autorización de IA.") from exc
    if result.get("error"):
        raise HTTPException(403, "Se requieren permisos de propietario o administrador.")
    if result.get("success") is not True:
        raise HTTPException(409, "La conexión no existe, ya estaba revocada o pertenece a otro establecimiento del negocio.")
    return result

@app.delete("/api/admin/ai-tokens/{token_id}")
def admin_revoke_ai_token(token_id: str, request: Request):
    return _revoke_ai_token(token_id, request)

@app.post("/api/admin/ai-tokens/{token_id}/revoke")
def admin_revoke_ai_token_post(token_id: str, request: Request):
    """Revocación por POST: algunos clientes/pasarelas móviles tratan mal
    DELETE; la interfaz usa esta ruta y DELETE queda por compatibilidad."""
    return _revoke_ai_token(token_id, request)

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

def _filter_report_rows(rows, q):
    """Report search box: exact code or multiword product-name match, before paging."""
    query = str(q or "").strip()
    if not query:
        return rows
    code_fields = ("code", "Código", "Codigo", "CodigosProducto")
    name_fields = ("name", "Producto", "Nombre", "product", "producto", "Productos", "aliases", "ProductosAlias")
    out = []
    for row in rows:
        codes = []
        if query.isdigit():
            for f in code_fields:
                if row.get(f) in (None, ""): continue
                codes.extend(part.strip() for part in str(row[f]).split(","))
            if codes:
                if query in codes: out.append(row)
                continue
        names = [str(row[f]) for f in name_fields if row.get(f) not in (None, "")]
        if names:
            if _multiword_match(" ".join(names + codes), query): out.append(row)
            continue
        if _multiword_match(" ".join(str(v) for v in row.values() if v is not None), query):
            out.append(row)
    return out

def _original_report_page(report_type: str, year: int | None = None,
                         month: int | None = None, department_id: int | None = None,
                         code: int | None = None, offset: int = 0, limit: int = 100,
                         date_from: str | None = None, date_to: str | None = None,
                         q: str = ""):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "El inicio del período no puede ser posterior al final.")
    safe_offset = max(0, int(offset))
    safe_limit = max(1, min(int(limit), 10000))
    if report_type == "ventas-periodo-detallado":
        with db() as connection:
            all_rows = sales_detail(
                connection, year=year, month=month,
                department_id=department_id, code=code,
                date_from=date_from, date_to=date_to,
                limit=100000, offset=0
            )
            all_rows = _filter_report_rows(all_rows, q)
            total = len(all_rows)
            page = all_rows[safe_offset:safe_offset + safe_limit]
            result = all_rows
    else:
        result = original_report(
            report_type, year=year, month=month, department_id=department_id,
            code=code, date_from=date_from, date_to=date_to, limit=100000, q=q
        )
        if not isinstance(result, list):
            rows = result.get("rows") if isinstance(result, dict) else None
            if not isinstance(rows, list):
                rows = [result] if result not in (None, {}) else []
            fields0 = {"ventas-periodo-detallado": ("Cantidad", "Importe"),
              "top-ventas": ("Cantidad", "Importe", "Ventas"),
              "ventas-periodo": ("Documentos", "Importe", "Extracciones", "TOTAL"),
              "compras-periodo": ("Documentos", "Importe", "Unidades"),
              "salidas-periodo": ("Documentos", "Valor", "Unidades"),
              "submayor": ("Cantidad",),
              "existencias": ("stock", "stock_value"),
              "ipv": ("stock", "stock_value"),
              "stock-productos": ("stock", "stock_value")}.get(report_type, ())
            totals0 = {f: round(sum(float(r.get(f) or 0) for r in rows if isinstance(r, dict)), 6) for f in fields0}
            if report_type == "submayor":
                totals0 = {
                    "Cantidad": round(sum(float(r.get("Cantidad") or 0) for r in rows if isinstance(r, dict) and r.get("Tipo") != "Saldo inicial"), 6),
                    "Saldo": round(float(rows[-1].get("Saldo") or 0), 6) if rows and isinstance(rows[-1], dict) else 0.0,
                }
            return {"rows": rows, "total": len(rows), "offset": 0, "limit": max(len(rows),1),
                    "has_more": False, "totals": totals0}
        if report_type == "stock-productos" and isinstance(result, list):
            # Stock de productos es por producto (186), no por departamento
            # (374 como Existencias/IPV): la IA debe ver lo mismo que el usuario.
            grouped = {}
            for row in result:
                key = row.get("code")
                item = grouped.get(key)
                if item is None:
                    item = {**row, "department_id": None, "department": "",
                            "stock": 0.0, "stock_value": 0.0, "_departments": []}
                    grouped[key] = item
                item["stock"] = round(item["stock"] + float(row.get("stock") or 0), 4)
                item["stock_value"] = round(item["stock_value"] + float(row.get("stock_value") or 0), 4)
                item["_departments"].append(
                    f"{row.get('department') or ''}: {float(row.get('stock') or 0):g}")
            for item in grouped.values():
                item["department"] = " · ".join(item.pop("_departments"))
            result = [row for row in grouped.values() if row.get("active", True)]
        if report_type == "existencias" and isinstance(result, list):
            result = [row for row in result if row.get("active", True)]
        if report_type not in {"ventas-periodo", "compras-periodo", "salidas-periodo"}:
            result = _filter_report_rows(result, q)
        if report_type == "top-ventas":
            result = result[:20]
        total = len(result)
        page = result[safe_offset:safe_offset + safe_limit]
    totals = {}
    fields = {"ventas-periodo-detallado": ("Cantidad", "Importe"),
              "top-ventas": ("Cantidad", "Importe", "Ventas"),
              "ventas-periodo": ("Documentos", "Importe", "Extracciones", "TOTAL"),
              "compras-periodo": ("Documentos", "Importe", "Unidades"),
              "salidas-periodo": ("Documentos", "Valor", "Unidades"),
              "submayor": ("Cantidad",),
              "existencias": ("stock", "stock_value"),
              "ipv": ("stock", "stock_value"),
              "stock-productos": ("stock", "stock_value")}.get(report_type, ())
    for field in fields:
        totals[field] = round(sum(float(row.get(field) or 0) for row in result), 6)
    if report_type == "submayor":
        # TOTAL Cantidad = suma de movimientos del período (sin contar el
        # saldo inicial dos veces); Saldo = saldo final del submayor.
        totals = {
            "Cantidad": round(sum(float(row.get("Cantidad") or 0) for row in result if row.get("Tipo") != "Saldo inicial"), 6),
            "Saldo": round(float(result[-1].get("Saldo") or 0), 6) if result else 0.0,
        }
    return {
        "rows": page, "total": total, "offset": safe_offset,
        "limit": safe_limit, "has_more": safe_offset + len(page) < total,
        "totals": totals
    }

@app.get("/api/original/reports/{report_type}/page")
def session_report_page(report_type: str, year: int | None = None,
                        month: int | None = None, department_id: int | None = None,
                        code: int | None = None, offset: int = 0, limit: int = 100,
                        date_from: str | None = None, date_to: str | None = None,
                        q: str = ""):
    """Paginated report for the signed-in web session. The UI must not use
    the /api/v1 AI-token namespace: a user session is not an AI token, and
    routing reports there produced 'Sesión o autorización de IA no válida'
    whenever the session cache had to be recovered."""
    return _original_report_page(report_type, year, month, department_id, code,
                                 offset, limit, date_from, date_to, q=q)

@app.get("/api/v1/reports/{report_type}")
def api_v1_report(report_type: str, request: Request, year: int | None = None,
                  month: int | None = None, department_id: int | None = None,
                  code: int | None = None, offset: int = 0, limit: int = 100,
                  date_from: str | None = None, date_to: str | None = None,
                  q: str = ""):
    try:
        _require_ai_scope(request, _report_scope(report_type))
        return _original_report_page(
            report_type, year, month, department_id, code, offset, limit,
            date_from=date_from, date_to=date_to, q=q
        )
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
                    validated = await asyncio.to_thread(supabase_rpc, "cs240_validate_ai_token", {"p_token_hash": token_hash})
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
                        _REQUEST_DB_PATH.set(
                            DATA_DIR / "businesses" / str(validated.get("business_id")) / "controlsystem240.sqlite3"
                        )
                        try:
                            tenant_ready = await asyncio.to_thread(
                                ensure_business_database_loaded, str(validated.get("business_id"))
                            )
                        except Exception:
                            tenant_ready = False
                        if not tenant_ready:
                            return JSONResponse({
                                "jsonrpc": "2.0", "id": request_id,
                                "error": {"code": -32001, "message": "Los datos de este establecimiento del negocio aún no están restaurados."}
                            }, status_code=503)
                        _REQUEST_DB_PATH.set(
                            DATA_DIR / "businesses" / str(validated.get("business_id")) / "controlsystem240.sqlite3"
                        )
                if (os.getenv("CS240_AUTH_REQUIRED", "1") == "1"
                        and not getattr(request.state, "ai_access", None)
                        and not (current_user and not str(current_user.get("id", "")).startswith("ai:"))):
                    return JSONResponse({
                        "jsonrpc": "2.0", "id": request_id,
                        "error": {"code": -32001, "message": "Sesión o autorización de IA no válida o expirada."}
                    }, status_code=401)
            result = await asyncio.to_thread(_mcp_tool_call, str(params.get("name", "")), params.get("arguments") or {}, request)
            structured_result = result if isinstance(result, dict) else {"items": result}
            ai_access = getattr(request.state, "ai_access", None)
            if ai_access:
                row_count = len(result.get("rows", [])) if isinstance(result, dict) else (len(result) if isinstance(result, list) else 1)
                # Registro en segundo plano: un RPC lento no debe
                # retrasar ni hacer timeout la respuesta MCP ya calculada.
                async def _log_ai_access():
                    try:
                        await asyncio.to_thread(supabase_rpc, "cs240_log_ai_access", {
                            "p_token_hash": ai_access["token_hash"],
                            "p_resource": str(params.get("name", "mcp")),
                            "p_rows": row_count
                        })
                    except Exception:
                        pass
                asyncio.create_task(_log_ai_access())
            return success({
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, default=str)}],
                "structuredContent": structured_result,
                "isError": False
            })
        except HTTPException as exc:
            # Errores de validación del informe (p. ej. submayor sin código
            # o departamento) son del cliente: se devuelve el mensaje claro
            # en vez de disfrazarlos de error interno.
            return success({
                "content": [{"type": "text", "text": str(exc.detail)}],
                "isError": True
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


@app.get("/app.ico", include_in_schema=False)
def app_icon():
    icon_path = STATIC_DIR / "app.ico"
    if not icon_path.is_file():
        raise HTTPException(404, "Icono de la aplicación no disponible.")
    return Response(icon_path.read_bytes(), media_type="image/x-icon",
                    headers={"Cache-Control": "public, max-age=86400"})

@app.get("/platform")
def platform_panel():
    return HTMLResponse((STATIC_DIR / "platform.html").read_text(encoding="utf-8"))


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


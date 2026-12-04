import os, sqlite3, hashlib, secrets, base64, gzip, json, tempfile, zipfile
from pathlib import Path, PurePosixPath
from io import BytesIO
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from contextvars import ContextVar
from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import httpx
from .legacy_access import inspect_access, import_access, read_legacy_tables
from .module_catalog import get_modules, get_module
from .original_logic import calculate_stock, list_original_products
from .original_reports import sales_period, purchases_period, top_sales, inventory_value, inventory_ledger, cash_reconciliation, cash_count_totals, cash_transfer_details, cash_voucher_details, cash_refund_details, cash_inventory_check, stock_products, existencias_report, sale_inventory_check
from .enterprise_extensions import router as enterprise_router, archive_business_file_to_hf, restore_business_file_from_hf, archive_business_database_to_hf, restore_business_database_from_hf
from .original_operations import create_product as create_original_product, update_product as update_original_product, delete_product as delete_original_product, create_receipt, post_receipt, create_sale, post_sale, list_recipes, create_stock_doc, post_stock_doc, create_recipe_consumption_doc, post_recipe_consumption_doc, create_elaboration, post_elaboration, create_expense, create_expense_reason, create_pos_sale, return_pos_sale, list_pos_sales, pos_sale_detail, create_recipe, update_recipe, delete_recipe, save_cash_count, as_true, list_associated_recipe_codes, create_associated_recipe_code, update_associated_recipe_code, delete_associated_recipe_code, get_automatic_expense_config, save_automatic_expense_config, generate_automatic_expenses, update_expense, delete_expense

DATA_DIR = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUTH_DB_PATH = DATA_DIR / "auth" / "sessions.sqlite3"
DB_PATH = AUTH_DB_PATH
DEMO_BUSINESS_ID = os.getenv("CS240_DEMO_BUSINESS_ID", "35f740e3-5d3e-49db-b26e-0fa7ca84b8c0").strip()
DEMO_DB_PATH = DATA_DIR / "businesses" / DEMO_BUSINESS_ID / "controlsystem240.sqlite3"
_REQUEST_DB_PATH = ContextVar("cs240_request_db_path", default=None)
_RESTORED_BUSINESSES = set()
def is_auth_store_path(path: Path) -> bool:
    resolved = path.resolve()
    # The path-shape rule also supports isolated auth-store fixtures in tests.
    return resolved == AUTH_DB_PATH.resolve() or (path.name == "sessions.sqlite3" and path.parent.name == "auth")


def active_db_path():
    selected = _REQUEST_DB_PATH.get()
    if selected is not None:
        return selected
    # In unauthenticated CI/test mode, route legacy calls to the isolated demo
    # tenant. A test that overrides DB_PATH gets its own temporary tenant file.
    if os.getenv("CS240_AUTH_REQUIRED", "1") == "0" and DB_PATH.resolve() == AUTH_DB_PATH.resolve():
        return DEMO_DB_PATH
    return DB_PATH
APP_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = APP_ROOT / "static"
_configured_access = os.getenv("CS240_ACCESS_DB")
ACCESS_DB_PATH = Path(_configured_access) if _configured_access else (
    DATA_DIR / "data.CAB" if (DATA_DIR / "data.CAB").is_file() else APP_ROOT / "data.CAB"
)
LEGACY_IMPORT_STATUS = {"available": False, "reason": "not_checked"}
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://mpejkdzuofwsbdjitonr.supabase.co").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d")
CS240_APP_AUTH_KEY = os.getenv("CS240_APP_AUTH_KEY", "")
PERSISTENCE_STATUS = {"provider": "Supabase", "enabled": bool(SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY), "restored": False, "saved": False}
import gradio as gr
app = gr.Server()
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
    """Create only the schema appropriate to the active database file.

    The shared database stores authentication sessions only. Every business gets
    its own SQLite file with its own operational tables and imported Access schema.
    """
    path = active_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    is_auth_store = is_auth_store_path(path)
    with db() as c:
        c.execute("PRAGMA foreign_keys=ON")
        if is_auth_store:
            c.executescript("""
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
        else:
            c.executescript("""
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
            """)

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

def active_business_id() -> str | None:
    """Resolve tenant ID from the selected per-business database path."""
    path = active_db_path()
    try:
        if path.parent.parent.name == "businesses":
            return path.parent.name
    except Exception:
        pass
    return None


def restore_database_from_supabase(session_token: str) -> bool:
    """Restore the selected business snapshot; never load a shared/global DB."""
    if os.getenv("CS240_SUPABASE_SYNC", "1") == "0":
        return False
    business_id = active_business_id()
    if not business_id:
        return False
    if restore_business_database_from_hf(business_id, active_db_path()):
        PERSISTENCE_STATUS["restored"] = True
        PERSISTENCE_STATUS["provider"] = "Hugging Face private dataset"
        PERSISTENCE_STATUS.pop("restore_error", None)
        return True
    # Backward-compatible restore for older installations that only have the
    # business-keyed Supabase snapshot. This RPC is scoped by app_sessions.business_id.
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
        PERSISTENCE_STATUS["provider"] = "Supabase business backup (legacy)"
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
    target_db = active_db_path()
    business_id = active_business_id()
    if not session_token or not business_id or not target_db.exists():
        PERSISTENCE_STATUS["saved"] = False
        return False
    # Primary persistence: a versioned compressed snapshot in the private HF
    # dataset, isolated under businesses/{business_id}/database/.
    archived = archive_business_database_to_hf(business_id, target_db)
    if archived.get("persisted"):
        PERSISTENCE_STATUS["saved"] = True
        PERSISTENCE_STATUS["provider"] = "Hugging Face private dataset"
        PERSISTENCE_STATUS["sha256"] = archived.get("sha256")
        PERSISTENCE_STATUS["snapshot_path"] = archived.get("path")
        PERSISTENCE_STATUS.pop("save_error", None)
        return True
    # Backward compatibility only. The legacy RPC has a small payload cap and
    # remains a fallback for deployments without HF dataset credentials.
    try:
        backup_path = target_db.with_suffix(".backup.tmp")
        source_db = sqlite3.connect(target_db)
        backup_db = sqlite3.connect(backup_path)
        try:
            source_db.backup(backup_db)
            for table in ("web_sessions", "legacy__Usuarios", "legacy__Config"):
                exists = backup_db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
                if exists:
                    quoted = '"' + table.replace('"', '""') + '"'
                    backup_db.execute(f"DROP TABLE {quoted}")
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
        PERSISTENCE_STATUS["provider"] = "Supabase business backup (legacy)"
        PERSISTENCE_STATUS["sha256"] = digest
        PERSISTENCE_STATUS.pop("save_error", None)
        return True
    except Exception as exc:
        PERSISTENCE_STATUS["saved"] = False
        PERSISTENCE_STATUS["save_error"] = str(exc)[:300]
        if archived.get("warning"):
            PERSISTENCE_STATUS["hf_warning"] = archived["warning"]
        return False

@app.on_event("startup")
def startup():
    """Initialize authentication storage separately from every tenant database.

    A public-repository Access file is demonstration material only. It is imported
    solely into the explicitly configured demonstration business database, never
    into the shared authentication database or into customer databases.
    """
    global LEGACY_IMPORT_STATUS
    # Always initialize the shared authentication/session store explicitly.
    # In CI with CS240_AUTH_REQUIRED=0, active_db_path() intentionally resolves
    # ordinary API requests to the demo tenant, so startup must not rely on it
    # to choose the auth database implicitly.
    auth_context = _REQUEST_DB_PATH.set(AUTH_DB_PATH)
    try:
        init_db()
    finally:
        _REQUEST_DB_PATH.reset(auth_context)
    demo_business_id = os.getenv("CS240_DEMO_BUSINESS_ID", DEMO_BUSINESS_ID).strip()
    if not demo_business_id or any(x in demo_business_id for x in ("/", "\\", "..")):
        LEGACY_IMPORT_STATUS = {"available": False, "reason": "demo_business_not_configured"}
        return
    # When CI overrides DB_PATH, initialize/import into that isolated temporary
    # tenant so the same API contract tests exercise real Access business tables.
    # Production keeps auth sessions and the demo tenant physically separate.
    if not is_auth_store_path(DB_PATH):
        test_context = _REQUEST_DB_PATH.set(DB_PATH)
        try:
            init_db()  # Isolated integration-test tenant: operational + Access schema.
            with db() as test_connection:
                LEGACY_IMPORT_STATUS = import_access(ACCESS_DB_PATH, test_connection)
        except Exception as exc:
            LEGACY_IMPORT_STATUS = {"available": ACCESS_DB_PATH.is_file(), "imported": False, "error": str(exc)[:300]}
        finally:
            _REQUEST_DB_PATH.reset(test_context)
        return
    demo_path = DEMO_DB_PATH
    demo_path.parent.mkdir(parents=True, exist_ok=True)
    context_token = _REQUEST_DB_PATH.set(demo_path)
    try:
        init_db()
        with db() as demo_connection:
            LEGACY_IMPORT_STATUS = import_access(ACCESS_DB_PATH, demo_connection)
    except Exception as exc:
        LEGACY_IMPORT_STATUS = {"available": ACCESS_DB_PATH.is_file(), "imported": False, "error": str(exc)[:300]}
    finally:
        _REQUEST_DB_PATH.reset(context_token)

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

class AutomaticExpenseConfigIn(BaseModel):
    start_date: str = Field(min_length=8, max_length=20)
    reason_id: int
    amount: float = Field(gt=0)
    weekdays: dict[str, bool]
    active: bool = True
    reason2_id: int = 0
    percent2: float = Field(default=0, ge=0, le=100)
    active2: bool = False


class AssociatedRecipeCodeIn(BaseModel):
    code: str = Field(min_length=1, max_length=30)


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

class CashCountIn(BaseModel):
    id_venta: int = Field(default=0, ge=0)
    expected_cash: float = Field(ge=0)
    B5000CUP: int = Field(default=0, ge=0)
    B2000CUP: int = Field(default=0, ge=0)
    B1000CUP: int = Field(default=0, ge=0)
    B500CUP: int = Field(default=0, ge=0)
    B200CUP: int = Field(default=0, ge=0)
    B100CUP: int = Field(default=0, ge=0)
    B50CUP: int = Field(default=0, ge=0)
    B20CUP: int = Field(default=0, ge=0)
    B10CUP: int = Field(default=0, ge=0)
    B5CUP: int = Field(default=0, ge=0)
    B3CUP: int = Field(default=0, ge=0)
    B1CUP: int = Field(default=0, ge=0)
    USDCantidad: float = Field(default=0, ge=0)
    TC: float = Field(default=0, ge=0)

def require_admin(request: Request):
    if os.getenv("CS240_AUTH_REQUIRED", "1") == "1":
        user = getattr(request.state, "current_user", None)
        if not user or not user.get("admin"):
            raise HTTPException(403, "Esta operación requiere permisos de administrador.")

class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=100)

@app.middleware("http")
async def require_original_user(request: Request, call_next):
    db_context_token = None
    protected = request.url.path.startswith("/api/") and request.url.path not in {
        "/api/health", "/api/auth/login"
    }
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
            return JSONResponse({"detail":"Sesión no válida o expirada."}, status_code=401)
        request.state.current_user = {
            "id": user["user_id"], "username": user["username"], "admin": bool(user["admin"]),
            "selected_business_id": user["selected_business_id"]
        }
        request.state.supabase_token = user["supabase_token"]
        if user["selected_business_id"]:
            db_context_token = _REQUEST_DB_PATH.set(
                DATA_DIR / "businesses" / str(user["selected_business_id"]) / "controlsystem240.sqlite3"
            )
        elif request.url.path not in {"/api/auth/me", "/api/auth/businesses", "/api/auth/select-business", "/api/auth/logout"}:
            return JSONResponse({"detail":"Seleccione un negocio para continuar."}, status_code=409)
    try:
        return await call_next(request)
    finally:
        if db_context_token is not None:
            _REQUEST_DB_PATH.reset(db_context_token)

@app.post("/api/auth/login")
def login(credentials: LoginIn):
    if not CS240_APP_AUTH_KEY:
        raise HTTPException(503, "El servicio de autenticación necesita configurar CS240_APP_AUTH_KEY como secreto.")
    try:
        credential = supabase_rpc("cs240_get_user_credential", {
            "p_username": credentials.username.strip(), "p_app_key": CS240_APP_AUTH_KEY
        })
        if credential.get("error") or not credential.get("password_hash"):
            raise HTTPException(401, "Usuario o contraseña incorrectos.")
        import bcrypt
        password_hash = bcrypt.hashpw(credentials.password.encode("utf-8"), credential["password_hash"].encode("ascii")).decode("ascii")
        result = supabase_rpc("cs240_login", {"p_username": credentials.username.strip(), "p_password_hash": password_hash})
    except HTTPException:
        raise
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

class BusinessCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str | None = Field(default=None, min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")

class ChainCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=10, max_length=128)
    business_name: str = Field(min_length=2, max_length=120)
    business_code: str | None = Field(default=None, min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")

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
    try:
        selected = supabase_rpc("cs240_select_business", {"p_business_id":payload.business_id}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo seleccionar el negocio.") from exc
    if not selected.get("success"):
        raise HTTPException(403, "El negocio no pertenece a esta cuenta o está inactivo.")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    # Authentication sessions live in the isolated auth database, never in a tenant DB.
    auth_context_token = _REQUEST_DB_PATH.set(None)
    try:
        with db() as c:
            changed = c.execute(
                "UPDATE web_sessions SET selected_business_id=? WHERE token_hash=?",
                (payload.business_id, token_hash)
            ).rowcount
        if changed != 1:
            raise HTTPException(401, "La sesión ya no está disponible.")
    finally:
        _REQUEST_DB_PATH.reset(auth_context_token)
    db_path = DATA_DIR / "businesses" / payload.business_id / "controlsystem240.sqlite3"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_context_token = _REQUEST_DB_PATH.set(db_path)
    try:
        init_db()
        if payload.business_id not in _RESTORED_BUSINESSES:
            restored = restore_database_from_supabase(token)
            if not restored:
                # Never import a single global Access file into every business.
                # Each business must receive its own source through /api/local/database/import.
                business_access = DATA_DIR / "businesses" / payload.business_id / "data.CAB"
                if not business_access.is_file():
                    restore_business_file_from_hf(payload.business_id, business_access)
                if business_access.is_file():
                    try:
                        with db() as connection:
                            import_access(business_access, connection)
                    except Exception as exc:
                        LEGACY_IMPORT_STATUS["business_import_error"] = str(exc)[:300]
                    persist_database(token, force=True)
            _RESTORED_BUSINESSES.add(payload.business_id)
        return {"success":True,"business":selected["business"],"database_restored":PERSISTENCE_STATUS.get("restored",False)}
    finally:
        _REQUEST_DB_PATH.reset(db_context_token)

@app.post("/api/admin/businesses", status_code=201)
def create_business(payload: BusinessCreateIn, request: Request):
    require_admin(request)
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Sesión no válida.")
    try:
        business_code = (payload.code or ("NEG-" + secrets.token_hex(4).upper())).strip().upper()
        result = supabase_rpc("cs240_create_business",
            {"p_name": payload.name.strip(), "p_code": business_code}, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo crear el negocio en la nube.") from exc
    if not result.get("success"):
        code = result.get("error", "creation_failed")
        raise HTTPException(409, "No se pudo crear el negocio: " + str(code))
    return result

@app.post("/api/admin/chains", status_code=201)
def create_chain(payload: ChainCreateIn, request: Request):
    require_admin(request)
    token = getattr(request.state, "supabase_token", None)
    if not token:
        raise HTTPException(401, "Sesión no válida.")
    import bcrypt
    password_hash = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")
    business_code = (payload.business_code or ("NEG-" + secrets.token_hex(4).upper())).strip().upper()
    try:
        result = supabase_rpc("cs240_create_chain", {
            "p_name": payload.name.strip(),
            "p_login_username": payload.username.strip().lower(),
            "p_password_hash": password_hash,
            "p_business_name": payload.business_name.strip(),
            "p_business_code": business_code
        }, token)
    except Exception as exc:
        raise HTTPException(503, "No se pudo crear la cadena en la nube.") from exc
    if not result.get("success"):
        code = result.get("error", "creation_failed")
        raise HTTPException(409, "No se pudo crear la cadena: " + str(code))
    return result

@app.post("/api/local/database/import")
async def import_local_business_database(request: Request):
    """Import and archive one Access database inside its own isolated business context."""
    user = getattr(request.state, "current_user", None) or {}
    business_id = str(user.get("selected_business_id") or "")
    token = getattr(request.state, "supabase_token", None)
    if not business_id or not token:
        raise HTTPException(409, "Primero debe seleccionar un negocio.")
    requested_business = request.headers.get("x-cs240-business-id", "").strip()
    if requested_business and requested_business != business_id:
        raise HTTPException(409, "La sesión cambió de negocio; no se importó ningún archivo.")
    raw = await request.body()
    if not raw or len(raw) > 64 * 1024 * 1024:
        raise HTTPException(413, "El archivo está vacío o supera el límite de 64 MiB.")
    business_dir = DATA_DIR / "businesses" / business_id
    business_dir.mkdir(parents=True, exist_ok=True)
    staged = business_dir / "data.CAB.uploading"
    source = business_dir / "data.CAB"
    db_path = business_dir / "controlsystem240.sqlite3"
    context_token = _REQUEST_DB_PATH.set(db_path)
    try:
        staged.write_bytes(raw)
        info = inspect_access(staged)
        if not info.get("available"):
            raise HTTPException(422, "No se pudo validar el archivo Access. Compruebe que sea una base Access válida y que mdbtools esté disponible.")
        # Ensure the business database exists and is selected before importing.
        init_db()
        staged.replace(source)
        with db() as connection:
            imported = import_access(source, connection)
        if not imported.get("available"):
            raise HTTPException(422, "No se pudo importar la base de datos.")
        persisted = persist_database(token, force=True)
        huggingface_archive = archive_business_file_to_hf(business_id, source)
        return {
            "success": True,
            "business_id": business_id,
            "sha256": info.get("sha256"),
            "size_bytes": info.get("size_bytes"),
            "tables": info.get("table_count"),
            "imported": imported.get("imported", False),
            "already_current": imported.get("already_current", False),
            "persisted": persisted,
            "huggingface_archive": huggingface_archive
        }
    except HTTPException:
        staged.unlink(missing_ok=True)
        raise
    except Exception as exc:
        staged.unlink(missing_ok=True)
        raise HTTPException(500, "Falló la importación segura de la base de datos.") from exc
    finally:
        _REQUEST_DB_PATH.reset(context_token)

@app.get("/api/auth/me")
def auth_me(request: Request):
    user = getattr(request.state, "current_user", None)
    if user is None:
        return {"authenticated": os.getenv("CS240_AUTH_REQUIRED", "1") != "1", "user": None}
    return {"authenticated": True, "user": user, "business_selected": bool(user.get("selected_business_id")), "selected_business_id": user.get("selected_business_id")}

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
    # This unauthenticated health probe must never inspect tenant business data.
    auth_store_ready = AUTH_DB_PATH.is_file()
    demo_store_ready = DEMO_DB_PATH.is_file() or (not is_auth_store_path(DB_PATH) and DB_PATH.is_file())
    demo_import_ready = bool(LEGACY_IMPORT_STATUS.get("imported") or LEGACY_IMPORT_STATUS.get("already_current"))
    service_ready = auth_store_ready and demo_store_ready and demo_import_ready
    return {"ok":service_ready,"status":"ok" if service_ready else "degraded",
            "service":"240 Control System","version":app.version,
            "database":"isolated-per-business","shared_business_database":False,
            "demo_import":LEGACY_IMPORT_STATUS,"persistence_provider":PERSISTENCE_STATUS.get("provider")}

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

@app.post("/api/original/reports/arqueo-cup")
def save_original_cash_count(payload: CashCountIn, request: Request):
    values = payload.model_dump(exclude={"id_venta", "expected_cash"})
    with db() as c:
        save_cash_count(c, payload.id_venta, values)
        result = cash_count_totals(values, payload.expected_cash)
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {**result, "id_venta": payload.id_venta, "saved": True, "persisted": persisted}


@app.get("/api/original/reports/{report_type}")
def original_report(report_type: str, request: Request, year: int | None = None, month: int | None = None,
                    department_id: int | None = None, code: int | None = None, limit: int = 100,
                    id_venta: int | None = None, show_all: bool = False,
                    show_boxes: bool = False):
    with db() as c:
        if report_type=="ventas-periodo":
            return sales_period(c,year,month)
        if report_type=="compras-periodo":
            return purchases_period(c,year,month)
        if report_type=="top-ventas":
            return top_sales(c,limit)
        if report_type=="cuadre-caja":
            return [cash_reconciliation(c)]
        if report_type=="cuadre-caja-transferencias":
            return cash_transfer_details(c, show_all)
        if report_type=="cuadre-caja-vales":
            return cash_voucher_details(c)
        if report_type=="cuadre-caja-devoluciones":
            return cash_refund_details(c)
        if report_type=="cuadre-caja-inventario":
            return cash_inventory_check(c, department_id or 2)
        if report_type=="arqueo-cup":
            expected_cash = float(request.query_params.get("expected_cash", "0") or 0)
            keys = ("B5000CUP","B2000CUP","B1000CUP","B500CUP","B200CUP","B100CUP",
                    "B50CUP","B20CUP","B10CUP","B5CUP","B3CUP","B1CUP","USDCantidad","TC")
            counts = {key: request.query_params.get(key, "0") for key in keys}
            saved = False
            if id_venta is not None:
                exists_table = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas_BilletesMonedas'").fetchone()
                if exists_table:
                    row = c.execute('SELECT * FROM legacy__Ventas_BilletesMonedas WHERE CAST(IdVenta AS INTEGER)=?', (id_venta,)).fetchone()
                    if row:
                        counts = {key: row[key] for key in keys}
                        saved = True
            return {**cash_count_totals(counts, expected_cash), "id_venta": id_venta,
                    "saved": saved, "counts": counts}
        if report_type=="ipv":
            return inventory_value(c, department_id)
        if report_type=="stock-productos":
            return stock_products(c)
        if report_type=="existencias":
            return existencias_report(c, show_boxes)
        if report_type=="submayor":
            if code is None or department_id is None:
                raise HTTPException(400,"El submayor requiere código de producto y departamento.")
            return inventory_ledger(c,code,department_id)
        if report_type=="ventas-periodo-detallado":
            rows=c.execute('''SELECT v.IdVenta,v.Fecha,d.Departamento AS DepartamentoNombre,
              r.Codigo,r.Nombre,x.Cantidad,x.PVenta,
              CAST(x.Cantidad AS REAL)*CAST(x.PVenta AS REAL) AS Importe
              FROM legacy__Ventas v
              JOIN legacy__Ventas_Detalle x ON CAST(x.IdVenta AS INTEGER)=CAST(v.IdVenta AS INTEGER)
              LEFT JOIN legacy__Departamentos d ON CAST(d.IdDpto AS TEXT)=CAST(v.Departamento AS TEXT)
              LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(x.IdCartaTecnica AS INTEGER)
              WHERE lower(COALESCE(v.Inventariada,'')) IN ('true','1','-1','yes')
              ORDER BY v.Fecha DESC,CAST(v.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,1000)),)).fetchall()
            return [dict(x) for x in rows if (year is None or str(x["Fecha"])[:4]==str(year)) and
                    (month is None or int(str(x["Fecha"])[5:7] or 0)==month)]
        if report_type=="salidas-periodo":
            rows=c.execute('''SELECT substr(h.Fecha,1,7) AS Periodo,d.Departamento AS Departamento,
              COUNT(DISTINCT h.IdSalida) AS Documentos,
              SUM(CAST(x.PCosto AS REAL)*CAST(x.Cantidad AS REAL)) AS Valor,
              SUM(CAST(x.Cantidad AS REAL)) AS Unidades
              FROM legacy__Salidas h LEFT JOIN legacy__Departamentos d
              ON CAST(d.IdDpto AS TEXT)=CAST(h.Departamento AS TEXT)
              LEFT JOIN legacy__Salidas_Detalle x ON CAST(x.IdSalida AS INTEGER)=CAST(h.IdSalida AS INTEGER)
              WHERE lower(COALESCE(h.Inventariada,'')) IN ('true','1','-1','yes')
              GROUP BY substr(h.Fecha,1,7),d.Departamento ORDER BY Periodo DESC''').fetchall()
            return [dict(x) for x in rows if (year is None or str(x["Periodo"])[:4]==str(year)) and
                    (month is None or int(str(x["Periodo"])[5:7] or 0)==month)]
    raise HTTPException(404,"Informe no encontrado.")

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

@app.get("/api/original/recipes/{recipe_id}/associated-codes")
def original_recipe_associated_codes(recipe_id: int):
    try:
        with db() as c:
            return list_associated_recipe_codes(c, recipe_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/original/recipes/{recipe_id}/associated-codes", status_code=201)
def original_recipe_associated_code_create(recipe_id: int, payload: AssociatedRecipeCodeIn, request: Request):
    require_admin(request)
    try:
        with db() as c:
            result = create_associated_recipe_code(c, recipe_id, payload.code)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    result["persisted"] = persist_database(getattr(request.state, "supabase_token", None))
    return result


@app.put("/api/original/recipes/{recipe_id}/associated-codes/{old_code}")
def original_recipe_associated_code_update(recipe_id: int, old_code: str, payload: AssociatedRecipeCodeIn, request: Request):
    require_admin(request)
    try:
        with db() as c:
            result = update_associated_recipe_code(c, recipe_id, old_code, payload.code)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    result["persisted"] = persist_database(getattr(request.state, "supabase_token", None))
    return result


@app.delete("/api/original/recipes/{recipe_id}/associated-codes/{code}")
def original_recipe_associated_code_delete(recipe_id: int, code: str, request: Request):
    require_admin(request)
    try:
        with db() as c:
            result = delete_associated_recipe_code(c, recipe_id, code)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    result["persisted"] = persist_database(getattr(request.state, "supabase_token", None))
    return result


@app.post("/api/original/classifier/import")
async def original_classifier_import(request: Request, file: UploadFile = File(...)):
    require_admin(request)
    filename=Path(file.filename or "classifier.cab").name
    payload=await file.read(50*1024*1024+1)
    if not payload or len(payload)>50*1024*1024:
        raise HTTPException(400,"El clasificador está vacío o supera 50 MB.")
    try:
        with tempfile.TemporaryDirectory(prefix="cs240-classifier-") as temporary:
            root=Path(temporary)
            source_path=None
            if filename.lower().endswith(".zip"):
                try:
                    archive=zipfile.ZipFile(BytesIO(payload))
                except Exception as exc:
                    raise HTTPException(400,"El archivo ZIP no es válido.") from exc
                candidates=[]
                total_uncompressed=0
                for member in archive.infolist():
                    member_path=PurePosixPath(member.filename)
                    if member.is_dir():
                        continue
                    if member_path.is_absolute() or ".." in member_path.parts:
                        raise HTTPException(400,"El ZIP contiene una ruta no permitida.")
                    total_uncompressed+=member.file_size
                    if total_uncompressed>100*1024*1024:
                        raise HTTPException(400,"El clasificador descomprimido supera 100 MB.")
                    if member_path.suffix.lower() in {".cab",".mdb",".accdb"}:
                        candidates.append(member)
                if not candidates:
                    raise HTTPException(400,"El ZIP no contiene una base Access .CAB, .MDB o .ACCDB.")
                member=candidates[0]
                source_path=root/("classifier"+Path(member.filename).suffix.lower())
                source_path.write_bytes(archive.read(member))
            elif Path(filename).suffix.lower() in {".cab",".mdb",".accdb"}:
                source_path=root/("classifier"+Path(filename).suffix.lower())
                source_path.write_bytes(payload)
            else:
                raise HTTPException(400,"Formato no admitido. Selecciona un ZIP o una base Access CAB/MDB/ACCDB.")
            source_db=sqlite3.connect(":memory:")
            source_db.row_factory=sqlite3.Row
            try:
                imported=import_access(source_path,source_db)
                for table in ("UM","Familias"):
                    if not source_db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+table,)).fetchone():
                        raise HTTPException(400,"El clasificador no contiene la tabla "+table+".")
                units=[tuple(row) for row in source_db.execute("SELECT IdUM,UM FROM legacy__UM")]
                families=[tuple(row) for row in source_db.execute("SELECT IdFamilia,Familia FROM legacy__Familias")]
            finally:
                source_db.close()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400,"No se pudo leer el clasificador: "+str(exc)[:300]) from exc
    with db() as target:
        for table in ("UM","Familias"):
            if not target.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("legacy__"+table,)).fetchone():
                raise HTTPException(409,"El negocio no tiene la tabla original "+table+".")
        target.execute("DELETE FROM legacy__UM")
        target.executemany("INSERT INTO legacy__UM(IdUM,UM) VALUES(?,?)",units)
        target.execute("DELETE FROM legacy__Familias")
        target.executemany("INSERT INTO legacy__Familias(IdFamilia,Familia) VALUES(?,?)",families)
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"units_imported":len(units),"families_imported":len(families),
            "source_tables":imported.get("tables",[]),"persisted":persisted}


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

@app.get("/api/original/expenses/automatic-config")
def original_automatic_expense_config():
    with db() as c:
        try:
            return get_automatic_expense_config(c)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc


@app.post("/api/original/expenses/automatic-config")
def original_automatic_expense_config_save(payload: AutomaticExpenseConfigIn, request: Request):
    require_admin(request)
    try:
        with db() as c:
            config = save_automatic_expense_config(
                c, start_date=payload.start_date, reason_id=payload.reason_id,
                amount=payload.amount, weekdays=payload.weekdays, active=payload.active,
                reason2_id=payload.reason2_id, percent2=payload.percent2, active2=payload.active2
            )
            generated = generate_automatic_expenses(c) if payload.active else 0
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    persisted = persist_database(getattr(request.state, "supabase_token", None))
    return {"config": config, "generated": generated, "persisted": persisted}


@app.get("/api/original/expenses")
def original_expenses(limit: int=200):
    with db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__OtrosGastos'").fetchone():
            return []
        rows=c.execute('''SELECT g.*,r.Razon AS RazonNombre FROM legacy__OtrosGastos g
          LEFT JOIN legacy__RazonGastos r ON CAST(r.IdRazon AS TEXT)=CAST(g.Razon AS TEXT)
          ORDER BY CAST(g.IdGastos AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,1000)),)).fetchall()
        return [dict(x) for x in rows]

@app.get("/api/original/expenses/{expense_id}")
def original_expense_detail(expense_id: int):
    with db() as c:
        row=c.execute("SELECT * FROM legacy__OtrosGastos WHERE CAST(IdGastos AS INTEGER)=?",(expense_id,)).fetchone()
        if not row:
            raise HTTPException(404,"Gasto no encontrado.")
        return dict(row)


@app.put("/api/original/expenses/{expense_id}")
def original_expense_update(expense_id: int, payload: ExpenseCreateIn, request: Request):
    try:
        with db() as c:
            update_expense(c, expense_id, reason_id=payload.reason_id, amount=payload.amount,
                           notes=payload.notes, doc_date=payload.date or "")
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    return {"id":expense_id,"persisted":persisted}


@app.delete("/api/original/expenses/{expense_id}")
def original_expense_delete(expense_id: int, request: Request):
    try:
        with db() as c:
            result=delete_expense(c, expense_id)
    except LookupError as exc:
        raise HTTPException(404,str(exc)) from exc
    persisted=persist_database(getattr(request.state,"supabase_token",None))
    result["persisted"]=persisted
    return result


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
          ORDER BY CAST(h.IdEH AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,500)),)).fetchall()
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
          ORDER BY CAST(h.{id_col} AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,500)),)).fetchall()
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
        return [dict(x) for x in c.execute(sql,(max(1,min(limit,500)),))]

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
def original_sales(year: int | None = None, month: int | None = None, limit: int = 100):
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
          ORDER BY CAST(v.IdVenta AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,500)),)).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            if year is not None and str(item.get("Fecha",""))[:4] != str(year): continue
            if month is not None and int(str(item.get("Fecha",""))[5:7] or 0) != month: continue
            item["TOTAL"]=float(item["Importe"] or 0)-float(item["Extracciones"] or 0)
            result.append(item)
        return result

@app.get("/api/original/sales/{sale_id}/pdf")
def original_sale_pdf(sale_id: int):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    with db() as c:
        header=c.execute("SELECT * FROM legacy__Ventas WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()
        if not header:
            raise HTTPException(404,"Venta no encontrada.")
        items=c.execute("""
            SELECT r.Codigo,r.Nombre,d.Cantidad,d.PVenta,
                   CAST(d.Cantidad AS REAL)*CAST(d.PVenta AS REAL) AS Importe
            FROM legacy__Ventas_Detalle d
            LEFT JOIN legacy__CartasTecnicas r ON CAST(r.IdCartaTecnica AS INTEGER)=CAST(d.IdCartaTecnica AS INTEGER)
            WHERE CAST(d.IdVenta AS INTEGER)=?
            ORDER BY CAST(d.IdCartaTecnica AS INTEGER)
        """,(sale_id,)).fetchall()
        extractions=c.execute("""
            SELECT Tipo,Cantidad,Observaciones FROM legacy__Ventas_Extracciones
            WHERE CAST(IdVenta AS INTEGER)=? ORDER BY rowid
        """,(sale_id,)).fetchall() if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Ventas_Extracciones'").fetchone() else []
        department=c.execute("SELECT Departamento FROM legacy__Departamentos WHERE CAST(IdDpto AS TEXT)=CAST(? AS TEXT)",(header["Departamento"],)).fetchone()
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=16*mm,leftMargin=16*mm,topMargin=16*mm,bottomMargin=16*mm)
    styles=getSampleStyleSheet()
    title=ParagraphStyle("SaleTitle",parent=styles["Title"],alignment=TA_CENTER,fontSize=16,spaceAfter=8)
    right=ParagraphStyle("SaleRight",parent=styles["Normal"],alignment=TA_RIGHT)
    story=[Paragraph("COMPROBANTE DE VENTA",title),
           Paragraph("Venta No. "+str(sale_id),styles["Heading2"]),
           Paragraph("Fecha: "+escape(str(header["Fecha"] or "")),styles["Normal"]),
           Paragraph("Departamento: "+escape(str(department["Departamento"] if department else header["Departamento"] or "")),styles["Normal"]),
           Paragraph("Cliente: "+escape(str(header["Cliente"] or "")),styles["Normal"]),
           Paragraph("Entregado a: "+escape(str(header["Entregado"] or "")),styles["Normal"]),
           Paragraph("Consignación: "+("Sí" if as_true(header["Consignacion"]) else "No"),styles["Normal"]),
           Spacer(1,8)]
    data=[["Código","Artículo / carta técnica","Cantidad","Precio","Importe"]]
    gross=0.0
    for item in items:
        amount=float(item["Importe"] or 0);gross+=amount
        data.append([str(item["Codigo"] or ""),Paragraph(escape(str(item["Nombre"] or "")),styles["BodyText"]),
                     str(item["Cantidad"] or ""),f"{float(item['PVenta'] or 0):,.2f}",f"{amount:,.2f}"])
    table=Table(data,colWidths=[22*mm,78*mm,22*mm,25*mm,25*mm],repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#173b5b")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#aeb8c2")),
        ("ALIGN",(2,1),(-1,-1),"RIGHT"),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f4f7")]),
        ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)
    ]))
    story.append(table);story.append(Spacer(1,10))
    extraction_total=0.0
    if extractions:
        story.append(Paragraph("Extracciones",styles["Heading3"]))
        extraction_data=[["Tipo","Observaciones","Importe"]]
        for row in extractions:
            amount=float(row["Cantidad"] or 0);extraction_total+=amount
            extraction_data.append([escape(str(row["Tipo"] or "")),escape(str(row["Observaciones"] or "")),f"{amount:,.2f}"])
        story.append(Table(extraction_data,colWidths=[45*mm,95*mm,32*mm],style=TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce5ed")),
            ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#aeb8c2")),
            ("ALIGN",(-1,1),(-1,-1),"RIGHT")
        ])))
        story.append(Spacer(1,8))
    net=gross-extraction_total
    story.extend([
        Paragraph("Importe bruto: "+f"{gross:,.2f}",right),
        Paragraph("Extracciones: "+f"{extraction_total:,.2f}",right),
        Paragraph("<b>Total neto: "+f"{net:,.2f}"+"</b>",right),
        Paragraph("Efectivo: "+f"{float(header['TotalEfectivo'] or 0):,.2f}",right),
        Paragraph("Transferencia: "+f"{float(header['TotalTransferencia'] or 0):,.2f}",right),
        Paragraph("Pagado: "+f"{float(header['Pagado'] or 0):,.2f}",right),
        Spacer(1,12),
        Paragraph("Observaciones: "+escape(str(header["Observaciones"] or "")),styles["Normal"])
    ])
    doc.build(story)
    return Response(content=buffer.getvalue(),media_type="application/pdf",
                    headers={"Content-Disposition":f'attachment; filename="venta_{sale_id}.pdf"'})

@app.get("/api/original/sales/{sale_id}/inventory-check")
def original_sale_inventory_check(sale_id: int):
    try:
        with db() as c:
            return sale_inventory_check(c, sale_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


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
        total=float(c.execute("SELECT COALESCE(SUM(CAST(PVenta AS REAL)*CAST(Cantidad AS REAL)),0) FROM legacy__Ventas_Detalle WHERE CAST(IdVenta AS INTEGER)=?",(sale_id,)).fetchone()[0] or 0)
        current_paid=float(header["Pagado"] or 0)
        import math
        if not math.isfinite(amount) or amount<0 or amount+1e-8<current_paid or amount>total+0.01:
            raise HTTPException(400,"El importe acumulado pagado debe ser válido, no puede disminuir y no puede superar el total de la venta.")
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
          ORDER BY CAST(r.IdRecepcion AS INTEGER) DESC LIMIT ?''',(max(1,min(limit,500)),)).fetchall()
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
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy__Departamentos'").fetchone():
            return []
        return [dict(r) for r in c.execute('SELECT IdDpto AS id, Departamento AS name FROM legacy__Departamentos ORDER BY IdDpto')]

@app.get("/api/legacy/status")
def legacy_status():
    return LEGACY_IMPORT_STATUS

@app.get("/api/legacy/tables")
def legacy_tables():
    with db() as c:
        return [t for t in read_legacy_tables(c) if t["name"] not in {"Usuarios", "Config"}]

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
            where = " WHERE " + " OR ".join('CAST("' + col.replace('"','""') + '" AS TEXT) LIKE ?' for col in cols)
            params = [f"%{q}%"] * len(cols)
        total = c.execute(f"SELECT COUNT(*) FROM {quoted}{where}", params).fetchone()[0]
        safe_limit = max(1, min(limit, 250))
        safe_offset = max(0, offset)
        rows = c.execute(f"SELECT * FROM {quoted}{where} LIMIT ? OFFSET ?",
                         params + [safe_limit, safe_offset]).fetchall()
        return {"table": table_name, "columns": cols, "rows": [dict(r) for r in rows],
                "total": total, "offset": safe_offset, "limit": safe_limit}

app.include_router(enterprise_router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
def home():
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    extension_bootstrap = """
<script id="cs240-business-interface-loader">
(async()=>{
  const token=sessionStorage.getItem('cs240_access_token')||'';
  if(!token)return;
  try{
    const response=await fetch('/api/business/interface',{headers:{Authorization:'Bearer '+token}});
    if(!response.ok)return;
    const selection=await response.json();
    document.documentElement.dataset.cs240Interface=selection.mode||'default';
    if(selection.mode==='custom'&&selection.config){
      const theme=selection.config.theme||{};
      for(const [key,value] of Object.entries(theme)){
        if(typeof value==='string'&&/^#[0-9a-fA-F]{3,8}$/.test(value))
          document.documentElement.style.setProperty('--cs240-'+key.replace(/[^a-z0-9-]/gi,''),value);
      }
      document.dispatchEvent(new CustomEvent('cs240:business-interface-ready',{detail:selection.config}));
    }else{
      document.dispatchEvent(new CustomEvent('cs240:business-interface-default'));
    }
  }catch(_error){document.documentElement.dataset.cs240Interface='default';}
})();
</script>
"""
    if "</body>" in html:
        html = html.replace("</body>", extension_bootstrap + "</body>", 1)
    return HTMLResponse(html)

# Gradio Server registers its own root handler. Put the business UI route first
# so "/" serves the reconstructed Control System interface, not Gradio's shell.
for _route_index, _route in enumerate(app.router.routes):
    if getattr(_route, "path", None) == "/" and getattr(_route, "name", None) == "home":
        app.router.routes.insert(0, app.router.routes.pop(_route_index))
        break


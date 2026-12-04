"""240 Control System Desktop — local access gate + cloud business workspace.

The local password and recovery key are stored on this Windows profile only.
No cloud credentials, master key, or business database are bundled in the executable.
"""
from __future__ import annotations
import hashlib, json, os, secrets, threading, tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from pathlib import Path
import requests
import keyring
import webview

APP_NAME = "240 Control System"
CLOUD_URL = os.getenv("CS240_CLOUD_URL", "https://laffitacamargof-create.github.io/240-control-sytem/?v=desktop-20261203")
API_GATEWAY = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "ControlSystem240"
AUTH_FILE = APP_DIR / "local-auth.json"
PBKDF2_ROUNDS = 310_000
MAX_DATABASE_BYTES = 64 * 1024 * 1024

def ask_secret(prompt: str):
    root = tk.Tk()
    root.withdraw()
    try:
        return simpledialog.askstring(APP_NAME, prompt, show="*", parent=root)
    finally:
        root.destroy()

def derive(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS).hex()

def load_local_accounts():
    if not AUTH_FILE.exists():
        return {}
    try:
        data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
        if "users" in data:
            return data["users"]
        # Upgrade the initial single-user format.
        return {"administrador": {"salt": data["salt"], "password_hash": data["password_hash"]}}
    except Exception:
        return {}

def save_local_password(username: str, password: str):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    users = load_local_accounts()
    salt = secrets.token_bytes(16)
    users[username] = {"salt": salt.hex(), "password_hash": derive(password, salt)}
    AUTH_FILE.write_text(json.dumps({"version": 2, "users": users}), encoding="utf-8")
    try:
        os.chmod(AUTH_FILE, 0o600)
    except OSError:
        pass

def verify_local_password(username: str, password: str) -> bool:
    try:
        data = load_local_accounts()[username]
        return secrets.compare_digest(derive(password, bytes.fromhex(data["salt"])), data["password_hash"])
    except Exception:
        return False

def gateway(path: str) -> str:
    from urllib.parse import urlencode
    return API_GATEWAY + "?" + urlencode({"path": "/api/" + path.lstrip("/")})

class DesktopBridge:
    def __init__(self):
        self.window = None
        self.local_username = ""

    def _request(self, path, token, method="GET", payload=None, data=None):
        headers = {"Authorization": "Bearer " + token}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        response = requests.request(method, gateway(path), headers=headers,
                                    json=payload, data=data, timeout=180)
        if not response.ok:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text
            raise RuntimeError(str(detail)[:500])
        return response.json()

    def sync_database(self, token, business_id):
        chosen = self.window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=False,
            file_types=("Access database (*.cab;*.mdb;*.accdb)", "All files (*.*)")
        )
        if not chosen:
            return {"cancelled": True}
        path = Path(chosen[0])
        if path.suffix.lower() not in {".cab", ".mdb", ".accdb"}:
            raise RuntimeError("Selecciona un archivo data.CAB, MDB o ACCDB.")
        if path.stat().st_size > MAX_DATABASE_BYTES:
            raise RuntimeError("La base de datos supera el límite de 64 MiB.")
        data = path.read_bytes()
        current = self._request("auth/me", token)
        if str(current.get("selected_business_id") or "") != str(business_id):
            raise RuntimeError("El negocio seleccionado cambió. Vuelve a seleccionarlo antes de sincronizar.")
        result = self._request("local/database/import", token, method="POST", data=data)
        return result

    def configure_sync(self, token, business_id):
        chosen = self.window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=False,
            file_types=("Access database (*.cab;*.mdb;*.accdb)", "All files (*.*)")
        )
        if not chosen:
            return {"cancelled": True}
        path = Path(chosen[0]).resolve()
        if path.suffix.lower() not in {".cab", ".mdb", ".accdb"}:
            return {"success": False, "error": "Selecciona un archivo Access válido."}
        if not path.is_file() or path.stat().st_size <= 0 or path.stat().st_size > MAX_DATABASE_BYTES:
            return {"success": False, "error": "El archivo no existe, está vacío o supera 64 MiB."}
        current = self._request("auth/me", token)
        if str(current.get("selected_business_id") or "") != str(business_id):
            return {"success": False, "error": "El negocio seleccionado cambió. Vuelve a seleccionarlo."}
        keyring.set_password(APP_NAME, "sync-session:" + str(business_id), token)
        APP_DIR.mkdir(parents=True, exist_ok=True)
        config = {"database_path": str(path), "business_id": str(business_id), "version": 1}
        temp = APP_DIR / "sync-config.tmp"
        temp.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        temp.replace(APP_DIR / "sync-config.json")
        return {"success": True, "database": path.name, "business_id": str(business_id),
                "message": "La vigilancia se ejecuta independientemente de la ventana principal."}

    def create_business(self, token, name, code):
        return self._request("admin/businesses", token, method="POST",
                             payload={"name": name, "code": code})

    def create_chain(self, token, chain_name, username, password, business_name, business_code):
        return self._request("admin/chains", token, method="POST", payload={
            "name": chain_name, "username": username, "password": password,
            "business_name": business_name, "business_code": business_code
        })

    def change_local_password(self):
        old = ask_secret("Contraseña local actual:")
        if old is None or not verify_local_password(self.local_username, old):
            return {"success": False, "error": "Contraseña local incorrecta."}
        new = ask_secret("Nueva contraseña local:")
        if not new or len(new) < 10:
            return {"success": False, "error": "Usa al menos 10 caracteres."}
        save_local_password(self.local_username, new)
        return {"success": True}

    def create_local_account(self):
        username = simpledialog.askstring(APP_NAME, "Nombre de la nueva cuenta local:")
        if not username or len(username.strip()) < 3:
            return {"success": False, "error": "El nombre debe tener al menos 3 caracteres."}
        if username.strip() in load_local_accounts():
            return {"success": False, "error": "Ya existe esa cuenta local."}
        password = ask_secret("Contraseña de la nueva cuenta local (mínimo 10 caracteres):")
        if not password or len(password) < 10:
            return {"success": False, "error": "La contraseña debe tener al menos 10 caracteres."}
        save_local_password(username.strip(), password)
        return {"success": True}

    def recover_local_password(self, username=None):
        username = username or self.local_username
        if not username:
            return {"success": False, "error": "Indica la cuenta local que deseas recuperar."}
        entered = ask_secret("Llave maestra de recuperación:")
        if not entered:
            return {"success": False}
        stored = keyring.get_password("ControlSystem240", "master-recovery")
        if not stored or not secrets.compare_digest(entered, stored):
            return {"success": False, "error": "Llave maestra no válida en este equipo."}
        new = ask_secret("Nueva contraseña local:")
        if not new or len(new) < 10:
            return {"success": False, "error": "Usa al menos 10 caracteres."}
        save_local_password(username, new)
        return {"success": True}

def setup_first_run(root):
    messagebox.showinfo(APP_NAME, "Primer inicio: crea la contraseña local y registra la llave maestra de recuperación en el almacén seguro de Windows. No se guarda en el código fuente.")
    username = simpledialog.askstring(APP_NAME, "Nombre de la cuenta local:", parent=root)
    if not username or len(username.strip()) < 3:
        messagebox.showerror(APP_NAME, "El nombre de la cuenta local debe tener al menos 3 caracteres.")
        return False
    password = ask_secret("Crea la contraseña local de esta cuenta:")
    if not password or len(password) < 10:
        messagebox.showerror(APP_NAME, "La contraseña debe tener al menos 10 caracteres.")
        return False
    master = ask_secret("Introduce la llave maestra de recuperación:")
    if not master or len(master) < 10:
        messagebox.showerror(APP_NAME, "La llave maestra no cumple el mínimo de seguridad.")
        return False
    save_local_password(username.strip(), password)
    keyring.set_password("ControlSystem240", "master-recovery", master)
    return True

def unlock():
    root = tk.Tk()
    root.title(APP_NAME + " · Acceso local")
    root.geometry("440x300")
    root.resizable(False, False)
    root.configure(bg="#f3f6fb")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#f3f6fb")
    style.configure("TLabel", background="#f3f6fb", foreground="#15243a", font=("Segoe UI", 10))
    style.configure("Title.TLabel", font=("Segoe UI Semibold", 20), foreground="#132b49")
    style.configure("TButton", font=("Segoe UI", 10), padding=9)
    frame = ttk.Frame(root, padding=28)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="240 CONTROL SYSTEM", style="Title.TLabel").pack(anchor="w")
    ttk.Label(frame, text="Aplicación empresarial local y nube").pack(anchor="w", pady=(4, 22))
    ttk.Label(frame, text="Cuenta local").pack(anchor="w")
    username_entry = ttk.Entry(frame, width=42)
    username_entry.pack(fill="x", pady=(6, 10))
    ttk.Label(frame, text="Contraseña local").pack(anchor="w")
    entry = ttk.Entry(frame, show="*", width=42)
    entry.pack(fill="x", pady=(6, 14))
    state = {"ok": False, "username": ""}
    def accept():
        if not AUTH_FILE.exists():
            if setup_first_run(root):
                state["ok"] = True
                state["username"] = next(iter(load_local_accounts()))
                root.destroy()
            return
        if verify_local_password(username_entry.get().strip(), entry.get()):
            state["ok"] = True
            state["username"] = username_entry.get().strip()
            root.destroy()
        else:
            messagebox.showerror(APP_NAME, "Contraseña incorrecta.")
    def recover():
        bridge = DesktopBridge()
        bridge.local_username = username_entry.get().strip()
        result = bridge.recover_local_password(bridge.local_username)
        if result.get("success"):
            messagebox.showinfo(APP_NAME, "Contraseña local actualizada.")
        elif result.get("error"):
            messagebox.showerror(APP_NAME, result["error"])
    ttk.Button(frame, text="Entrar", command=accept).pack(fill="x")
    ttk.Button(frame, text="Olvidé mi contraseña", command=recover).pack(fill="x", pady=(8, 0))
    entry.bind("<Return>", lambda _e: accept())
    username_entry.focus_set()
    root.mainloop()
    return state if state["ok"] else None

INJECTED_UI = r"""
(() => {
 if (window.__cs240DesktopTools) return;
 window.__cs240DesktopTools = true;
 const css = document.createElement('style');
 css.textContent = '.cs240-deskbar{position:fixed;z-index:999999;right:16px;top:14px;display:flex;gap:7px;flex-wrap:wrap}.cs240-deskbar button{border:0;border-radius:9px;padding:10px 13px;background:#16385c;color:white;font:600 12px Segoe UI;box-shadow:0 4px 14px #10243a30;cursor:pointer}.cs240-deskbar button:hover{background:#245986}';
 document.head.appendChild(css);
 const bar=document.createElement('div');bar.className='cs240-deskbar';
 const add=(label,fn)=>{const b=document.createElement('button');b.textContent=label;b.onclick=fn;bar.appendChild(b)};
 const auth=()=>sessionStorage.getItem('cs240_access_token')||'';
 const api=async(path,body,method='POST')=>{const r=await fetch('https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path='+encodeURIComponent('/api/'+path),{method,headers:{Authorization:'Bearer '+auth(),'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});const j=await r.json();if(!r.ok)throw new Error(j.detail||'Error');return j};
 add('Activar vigilancia automática',async()=>{try{const me=await fetch('https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fauth%2Fme',{headers:{Authorization:'Bearer '+auth()}}).then(r=>r.json());if(!me.selected_business_id)throw new Error('Selecciona primero un negocio');const r=await window.pywebview.api.configure_sync(auth(),me.selected_business_id);if(r.cancelled)return;if(!r.success)throw new Error(r.error||'No se pudo configurar');alert('Vigilancia activada para '+r.database+'. 240Sync comprobará cambios aunque cierres la aplicación.');}catch(e){alert('No se pudo activar la vigilancia: '+e.message)}});
 add('Sincronizar data.CAB',async()=>{try{const me=await fetch('https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fauth%2Fme',{headers:{Authorization:'Bearer '+auth()}}).then(r=>r.json());if(!me.selected_business_id)throw new Error('Selecciona primero un negocio');const result=await window.pywebview.api.sync_database(auth(),me.selected_business_id);if(result.cancelled)return;alert('Sincronización: '+(result.persisted?'guardada en la nube':'importada; revisa el estado de persistencia')+' · '+(result.tables||0)+' tablas');}catch(e){alert('No se pudo sincronizar: '+e.message)}});
 add('Añadir negocio',async()=>{const name=prompt('Nombre del nuevo negocio:');if(!name)return;const code=prompt('Código de identificación (déjalo vacío para generarlo automáticamente):')||'';try{const r=await api('admin/businesses',{name,code});alert('Negocio creado. Identificación: '+r.business_id);location.reload()}catch(e){alert('No se pudo crear: '+e.message)}});
 add('Nueva cadena',async()=>{const name=prompt('Nombre de la cadena:');if(!name)return;const username=prompt('Usuario web de la cadena:');if(!username)return;const password=prompt('Contraseña web de la cadena (mínimo 10 caracteres):');if(!password)return;const business_name=prompt('Nombre del primer negocio:');if(!business_name)return;const business_code=prompt('Identificación del primer negocio (vacío = automática):')||'';try{const r=await api('admin/chains',{name,username,password,business_name,business_code});alert('Cadena creada. Código: '+r.chain_code+' · Negocio: '+r.business_id);location.reload()}catch(e){alert('No se pudo crear: '+e.message)}});
 add('Personalizar interfaz',async()=>{try{const me=await fetch('https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fauth%2Fme',{headers:{Authorization:'Bearer '+auth()}}).then(r=>r.json());if(!me.selected_business_id)throw new Error('Selecciona un negocio');const sample={name:'Interfaz de mi negocio',version:'1.0.0',theme:{primary:'#16385c',accent:'#22a06b'},enabled_modules:['catalog','sales','inventory','reports'],layout:[{type:'metric',title:'Indicador principal',source:'sales'}],custom_fields:[]};const raw=prompt('Edita la configuración JSON de esta interfaz. Se guardará únicamente para el negocio '+me.selected_business_id+'.',JSON.stringify(sample,null,2));if(!raw)return;const config=JSON.parse(raw);const saved=await api('business/interface',config,'PUT');alert(saved.persisted?'Interfaz guardada en Hugging Face privado.':'Interfaz guardada localmente, pero falta configurar HF_TOKEN y CS240_CUSTOM_UI_REPO en el Space.');}catch(e){alert('No se pudo guardar la interfaz: '+e.message)}});
 add('Usar interfaz estándar',async()=>{try{const r=await api('business/interface',undefined,'DELETE');alert(r.persisted?'Se restauró la interfaz estándar de GitHub.':'Se solicitó restaurar la interfaz estándar; falta confirmar persistencia remota.')}catch(e){alert('No se pudo restaurar: '+e.message)}});
 add('Autorizar una IA (MCP)',async()=>{try{const me=await fetch('https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fauth%2Fme',{headers:{Authorization:'Bearer '+auth()}}).then(r=>r.json());if(!me.selected_business_id)throw new Error('Selecciona un negocio');const client_name=prompt('Nombre de la IA o cliente:');if(!client_name)return;const scopes=['read:catalog','read:sales','read:inventory','read:reports'];const grant=await api('integrations/clients',{client_name,scopes});const endpoint='https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fmcp';alert('Guarda esta clave ahora; solo se muestra una vez.\\n\\nMCP: '+endpoint+'\\nNegocio: '+me.selected_business_id+'\\nClave: '+grant.access_token+'\\nPermisos: '+scopes.join(', ')+'\\n\\nLa IA debe enviar x-cs240-business-id y x-cs240-integration-key.');}catch(e){alert('No se pudo autorizar: '+e.message)}});
 add('Añadir cuenta local',async()=>{const r=await window.pywebview.api.create_local_account();alert(r.success?'Cuenta local creada':(r.error||'Operación cancelada'))});
 add('Cambiar contraseña local',async()=>{const r=await window.pywebview.api.change_local_password();alert(r.success?'Contraseña local cambiada':(r.error||'Operación cancelada'))});
 document.body.appendChild(bar);
})();
"""

def main():
    unlocked = unlock()
    if not unlocked:
        return
    bridge = DesktopBridge()
    bridge.local_username = unlocked["username"]
    window = webview.create_window(APP_NAME, CLOUD_URL, js_api=bridge,
                                   width=1440, height=900, min_size=(980, 640))
    bridge.window = window
    def inject():
        try:
            window.evaluate_js(INJECTED_UI)
        except Exception:
            pass
    window.events.loaded += inject
    webview.start(debug=False)

if __name__ == "__main__":
    main()

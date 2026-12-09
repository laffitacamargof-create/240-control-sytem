from __future__ import annotations
import hashlib, json, os, secrets, string, threading, uuid, sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import requests
import sync_client

API_BASE = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path="
SUPABASE_URL = "https://mpejkdzuofwsbdjitonr.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d"
EDGE_ACTIVATE = SUPABASE_URL + "/functions/v1/cs240-desktop-activate"

def password_hash(value: str, salt: bytes | None = None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode("utf-8"), salt, 310000)
    return salt.hex(), digest.hex()

def api(path, method="GET", token=None, payload=None):
    headers = {"Accept":"application/json", "apikey":SUPABASE_PUBLISHABLE_KEY}
    if token: headers["Authorization"] = "Bearer " + token
    api_path = path if path.startswith("/") else "/" + path
    response = requests.request(method, API_BASE + api_path, headers=headers,
                                 json=payload, timeout=(15, 45))
    if not response.ok:
        try: detail = response.json().get("detail", response.text)
        except Exception: detail = response.text
        raise RuntimeError(f"Servidor HTTP {response.status_code}: {str(detail)[:260]}")
    return response.json()

class Onboarding:
    def __init__(self, root):
        self.root = root
        root.title("240 Control System — Configuración previa")
        root.geometry("760x760")
        root.minsize(700, 680)
        root.configure(bg="#f2f5f8")
        self.session = None
        self.pending_activation = sync_client.load_pending_activation()
        self.completed = False
        self.chains = []
        self.mode = tk.StringVar(value="existing")
        self.license = tk.StringVar()
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.chain_id = tk.StringVar()
        self.chain_choice = tk.StringVar()
        self.chain_options = {}
        self.chain_name = tk.StringVar()
        self.business_name = tk.StringVar()
        self.business_code = tk.StringVar()
        self.cab = tk.StringVar()
        self.local_password = tk.StringVar()
        self.local_confirm = tk.StringVar()
        self.status = tk.StringVar(value="Primero valida tu acceso con el servidor.")
        self._ui()

    def _ui(self):
        outer=ttk.Frame(self.root,padding=18); outer.pack(fill="both",expand=True)
        ttk.Label(outer,text="240 CONTROL SYSTEM",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(outer,text="Asistente de alta · La contraseña de plataforma solo se verifica en el servidor.",wraplength=700).pack(anchor="w",pady=(2,12))
        auth=ttk.LabelFrame(outer,text="1. Licencia y acceso a la plataforma",padding=10); auth.pack(fill="x",pady=5)
        self._entry(auth,"Licencia general",self.license,0,True)
        self._entry(auth,"Usuario de plataforma",self.username,1)
        self._entry(auth,"Contraseña de plataforma",self.password,2,True)
        ttk.Button(auth,text="Verificar con el servidor",command=self.verify).grid(row=3,column=1,sticky="w",pady=8)
        self.auth_status=ttk.Label(auth,text="Sin verificar"); self.auth_status.grid(row=3,column=2,sticky="w")
        area=ttk.LabelFrame(outer,text="2. Cadena y negocio",padding=10); area.pack(fill="x",pady=5)
        ttk.Radiobutton(area,text="Incorporar a una cadena existente",variable=self.mode,value="existing",command=self._mode).grid(row=0,column=0,sticky="w")
        ttk.Radiobutton(area,text="Crear una cadena nueva",variable=self.mode,value="new",command=self._mode).grid(row=0,column=1,sticky="w")
        ttk.Label(area,text="Cadena existente").grid(row=1,column=0,sticky="w",pady=5)
        self.chain_combo=ttk.Combobox(area,textvariable=self.chain_choice,state="readonly",width=48)
        self.chain_combo.grid(row=1,column=1,sticky="ew",pady=5)
        self.chain_combo.bind("<<ComboboxSelected>>", self._select_chain)
        self._entry(area,"Nombre de la nueva cadena",self.chain_name,2)
        self._entry(area,"Nombre del negocio",self.business_name,3)
        self._entry(area,"Código del negocio",self.business_code,4)
        area.columnconfigure(1,weight=1)
        data=ttk.LabelFrame(outer,text="3. Archivo local",padding=10); data.pack(fill="x",pady=5)
        self._entry(data,"Archivo data.CAB",self.cab,0)
        ttk.Button(data,text="Examinar…",command=self.browse).grid(row=0,column=2,padx=5)
        local=ttk.LabelFrame(outer,text="4. Contraseña local del administrador",padding=10); local.pack(fill="x",pady=5)
        self._entry(local,"Nueva contraseña local",self.local_password,0,True)
        self._entry(local,"Confirmar contraseña local",self.local_confirm,1,True)
        ttk.Label(local,text="Esta contraseña protege el administrador de este Windows. No se envía al servidor.").grid(row=2,column=0,columnspan=3,sticky="w",pady=5)
        ttk.Label(outer,textvariable=self.status,wraplength=700).pack(fill="x",pady=10)
        self.finish=ttk.Button(outer,text="Completar verificación y preparar instalación",command=self.complete,state="disabled")
        self.finish.pack(anchor="e")
        self._mode()

    def _entry(self,parent,label,var,row,secret=False):
        ttk.Label(parent,text=label).grid(row=row,column=0,sticky="w",pady=4)
        ttk.Entry(parent,textvariable=var,show="*" if secret else "").grid(row=row,column=1,sticky="ew",padx=8,pady=4)
        parent.columnconfigure(1,weight=1)

    def _mode(self):
        new=self.mode.get()=="new"
        self.chain_combo.configure(state="disabled" if new else ("readonly" if self.chains else "disabled"))
        self.finish.configure(state="normal" if self.session else "disabled")

    def _select_chain(self, _event=None):
        selected = self.chain_choice.get()
        self.chain_id.set(self.chain_options.get(selected, ""))

    def browse(self):
        p=filedialog.askopenfilename(title="Seleccionar data.CAB",filetypes=[("Base de datos Access","*.CAB;*.mdb"),("Todos","*.*")])
        if p:self.cab.set(p)

    def verify(self):
        license_key = self.license.get().strip()
        platform_username = self.username.get().strip()
        platform_password = self.password.get()
        pending_activation = self.pending_activation
        if not pending_activation and not license_key:
            messagebox.showerror("Verificación del servidor", "Introduce la licencia general.")
            return
        if pending_activation:
            self.status.set("Recuperada una activación pendiente protegida con DPAPI; se reutilizará para evitar duplicar el negocio.")
        if not platform_username or not platform_password:
            messagebox.showerror("Verificación del servidor", "Introduce el usuario y la contraseña de plataforma.")
            return

        self.auth_status.configure(text="Consultando servidor…")
        self.finish.configure(state="disabled")

        def worker():
            try:
                # License activation is performed server-side. The key and platform
                # password are held only for this request and are never persisted.
                activation = pending_activation
                if not activation:
                    response = requests.post(
                        EDGE_ACTIVATE,
                        headers={"apikey": SUPABASE_PUBLISHABLE_KEY, "Content-Type": "application/json"},
                        json={
                            "license": license_key,
                            "client_hash": hashlib.sha256(
                                (os.environ.get("COMPUTERNAME", "") + "|" + os.environ.get("USERNAME", "")).encode()
                            ).hexdigest()
                        },
                        timeout=(15, 45)
                    )
                    if not response.ok:
                        raise RuntimeError(f"El servidor rechazó la licencia (HTTP {response.status_code}).")
                    activation_data = response.json()
                    activation = activation_data.get("activation_token")
                    if not activation:
                        raise RuntimeError("El servidor no devolvió una activación válida.")
                    sync_client.save_pending_activation(activation, activation_data.get("expires_at"))
                    self.pending_activation = activation

                session = api("/api/platform/login", "POST", payload={
                    "username": platform_username,
                    "password": platform_password
                })
                access = session.get("access_token")
                if not access:
                    raise RuntimeError("El servidor no concedió una sesión administrativa.")
                overview = api("/api/platform/overview", token=access)
                chains = overview.get("chains", [])
                self.session = {"token": access, "activation_token": activation}
                self.chains = chains

                def done():
                    self.chain_options = {
                        f'{x.get("name")} — {x.get("code")} [{x.get("id")}]': str(x.get("id"))
                        for x in chains if x.get("id")
                    }
                    self.chain_combo["values"] = list(self.chain_options)
                    if self.chain_combo["values"]:
                        self.chain_combo.current(0)
                        self._select_chain()
                    else:
                        self.chain_choice.set("")
                        self.chain_id.set("")
                    self.password.set("")
                    self.license.set("")
                    self.auth_status.configure(text="Acceso verificado por el servidor")
                    self.status.set("Sesión autorizada. Selecciona una cadena o crea una nueva.")
                    self._mode()

                self.root.after(0, done)
            except Exception as exc:
                error_message = str(exc)
                def failed(message=error_message):
                    self.auth_status.configure(text="Verificación fallida")
                    self.status.set(message)
                    messagebox.showerror("Verificación del servidor", message)
                    self.finish.configure(state="disabled")
                self.root.after(0, failed)

        threading.Thread(target=worker, daemon=True).start()

    def complete(self):
        try:
            if not self.session:
                raise RuntimeError("Primero verifica la licencia y el acceso en el servidor.")
            cab = Path(self.cab.get().strip()).expanduser().resolve()
            if not cab.is_file() or cab.suffix.lower() not in {".cab", ".mdb"}:
                raise RuntimeError("Selecciona un data.CAB válido.")
            if len(self.business_name.get().strip()) < 2 or len(self.business_code.get().strip()) < 3:
                raise RuntimeError("Completa nombre y código del negocio.")
            local_password = self.local_password.get()
            if len(local_password) < 10 or local_password != self.local_confirm.get():
                raise RuntimeError("La contraseña local debe tener al menos 10 caracteres y ambas entradas deben coincidir.")
            if self.mode.get() == "new" and len(self.chain_name.get().strip()) < 2:
                raise RuntimeError("Escribe el nombre de la cadena nueva.")
            if self.mode.get() == "existing" and not self.chain_id.get().strip():
                raise RuntimeError("Selecciona una cadena existente.")

            chain_summary = self.chain_choice.get().strip() if self.mode.get() == "existing" else self.chain_name.get().strip() + " (nueva)"
            summary = (
                "Revisa los datos antes de registrar el negocio en la nube.\n\n"
                f"Acceso de plataforma: verificado por el servidor\n"
                f"Cadena: {chain_summary}\n"
                f"Negocio: {self.business_name.get().strip()}\n"
                f"Código: {self.business_code.get().strip().upper()}\n"
                f"Archivo local: {cab}\n"
                "Administrador local: contraseña configurada; no se envía al servidor.\n\n"
                "Al continuar, el servidor vinculará la instalación y emitirá el token de sincronización."
            )
            if not messagebox.askokcancel("Confirmar alta de 240 Control System", summary):
                return

            # One server-side transaction creates/reuses the chain and business,
            # binds the activation and issues the sync token. No tenant credentials
            # are invented and neither the platform password nor license is persisted.
            result = api("/api/platform/desktop-onboard", "POST", self.session["token"], {
                "mode": self.mode.get(),
                "chain_id": self.chain_id.get().strip() if self.mode.get() == "existing" else None,
                "chain_name": self.chain_name.get().strip() if self.mode.get() == "new" else "",
                "business_name": self.business_name.get().strip(),
                "business_code": self.business_code.get().strip(),
                "activation_token": self.session["activation_token"],
                "label": "240Sync " + self.business_name.get().strip()
            })
            if result.get("error") or not result.get("business_id") or not result.get("sync_token"):
                raise RuntimeError("El servidor no confirmó el alta y la vinculación completa.")

            salt, digest = password_hash(local_password)
            config = {
                "cab": str(cab),
                "endpoint": sync_client.DEFAULT_ENDPOINT,
                "token": result["sync_token"],
                "activation_token": self.session["activation_token"],
                "last_sha256": "",
                "manager_password_salt": salt,
                "manager_password_hash": digest,
                "business_id": str(result["business_id"]),
                "chain_id": str(result["chain_id"])
            }
            sync_client.save_config(config)
            sync_client.clear_pending_activation()
            self.password.set("")
            self.license.set("")
            self.local_password.set("")
            self.local_confirm.set("")
            self.session = None
            self.pending_activation = None
            self.status.set("Alta remota confirmada. No se generaron credenciales adicionales.")
            messagebox.showinfo(
                "240 Control System",
                "El servidor verificó la licencia y la sesión de plataforma, creó o seleccionó la cadena, registró el negocio, vinculó esta instalación y emitió el token de sincronización.\n\nNo se creó una cuenta ni una contraseña de negocio: no se inventan credenciales ni se duplica la contraseña de plataforma. Los usuarios del negocio se configuran por separado desde la plataforma.\n\nLa configuración local quedó protegida con DPAPI. Ya puedes pulsar Instalar."
            )
            self.completed = True
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("No se pudo preparar la instalación", str(e))

def validate_existing_configuration():
    config = sync_client.load_config()
    cab = Path(str(config.get("cab") or "")).expanduser()
    if not cab.is_file() or cab.suffix.lower() not in {".cab", ".mdb"}:
        raise RuntimeError("La configuración no apunta a un archivo data.CAB válido.")
    if len(str(config.get("token") or "")) < 32 or len(str(config.get("activation_token") or "")) < 32:
        raise RuntimeError("Faltan los tokens protegidos de sincronización y activación.")
    if len(str(config.get("manager_password_salt") or "")) != 32 or len(str(config.get("manager_password_hash") or "")) != 64:
        raise RuntimeError("Falta la contraseña local del administrador.")
    uuid.UUID(str(config.get("business_id") or ""))
    uuid.UUID(str(config.get("chain_id") or ""))
    return True


def main():
    if "--validate-config" in sys.argv:
        try:
            validate_existing_configuration()
            print("Configuración local protegida y válida.")
            return 0
        except Exception as exc:
            print("Configuración local no válida:", str(exc))
            return 2
    root=tk.Tk()
    try: ttk.Style().theme_use("vista")
    except tk.TclError: pass
    app = Onboarding(root)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    if not app.completed:
        raise SystemExit(2)

if __name__=="__main__": raise SystemExit(main())

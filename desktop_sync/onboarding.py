from __future__ import annotations

import hashlib
import json
import secrets
import string
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import requests
import sync_client

API_GATEWAY = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api"
ACTIVATE_URL = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-desktop-activate"
PUBLISHABLE_KEY = "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d"
DEFAULT_ENDPOINT = sync_client.DEFAULT_ENDPOINT


def api(path: str, method: str = "GET", token: str = "", payload: dict | None = None):
    headers = {"apikey": PUBLISHABLE_KEY, "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    response = requests.request(method, API_GATEWAY, params={"path": path}, headers=headers,
                                json=payload, timeout=(15, 45))
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text[:250])
        except Exception:
            detail = response.text[:250]
        raise RuntimeError(f"Servidor HTTP {response.status_code}: {detail}")
    data = response.json()
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError("El servidor rechazó la operación: " + str(data["error"]))
    return data


def random_owner_credentials():
    username = "desk-" + secrets.token_hex(5)
    password = secrets.token_urlsafe(30)
    return username, password


def local_password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310000)
    return "pbkdf2_sha256$310000$" + salt.hex() + "$" + digest.hex()


class Onboarding:
    def __init__(self, root):
        self.root = root
        root.title("240 Control System — Configuración segura")
        root.geometry("760x700")
        root.minsize(700, 640)
        root.configure(bg="#eef3f8")
        root.option_add("*Font", ("Segoe UI", 10))
        self.license = tk.StringVar()
        self.platform_user = tk.StringVar()
        self.platform_password = tk.StringVar()
        self.mode = tk.StringVar(value="existing")
        self.chain = tk.StringVar()
        self.chain_name = tk.StringVar()
        self.business_name = tk.StringVar()
        self.business_code = tk.StringVar()
        self.cab = tk.StringVar()
        self.local_password = tk.StringVar()
        self.local_confirm = tk.StringVar()
        self.chains = []
        try:
            self.existing_config = sync_client.load_config()
        except Exception:
            self.existing_config = {}
        self.current_local_password = tk.StringVar()
        self.completed = False
        self.platform_token = ""
        self.activation_token = ""
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.cancel)

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="240 CONTROL SYSTEM", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Activación del equipo · verificación en el servidor · vinculación del negocio",
                  foreground="#526579").pack(anchor="w", pady=(0, 12))
        auth = ttk.LabelFrame(outer, text="1. Verificación del servidor", padding=12)
        auth.pack(fill="x", pady=5)
        self._entry(auth, "Licencia general", self.license, 0, secret=True)
        self._entry(auth, "Usuario de administración de plataforma", self.platform_user, 1)
        self._entry(auth, "Contraseña de plataforma", self.platform_password, 2, secret=True)
        ttk.Button(auth, text="Verificar licencia y acceso", command=self.verify).grid(row=3, column=1, sticky="w", pady=8)
        auth.columnconfigure(1, weight=1)

        chain = ttk.LabelFrame(outer, text="2. Cadena empresarial", padding=12)
        chain.pack(fill="x", pady=5)
        ttk.Radiobutton(chain, text="Incorporar este negocio a una cadena existente", variable=self.mode,
                        value="existing", command=self._toggle).grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(chain, text="Crear una cadena nueva", variable=self.mode,
                        value="new", command=self._toggle).grid(row=1, column=0, sticky="w")
        ttk.Label(chain, text="Cadena existente").grid(row=2, column=0, sticky="w", pady=5)
        self.chain_combo = ttk.Combobox(chain, textvariable=self.chain, state="readonly", width=48)
        self.chain_combo.grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Label(chain, text="Nombre de la nueva cadena").grid(row=3, column=0, sticky="w", pady=5)
        self.chain_entry = ttk.Entry(chain, textvariable=self.chain_name)
        self.chain_entry.grid(row=3, column=1, sticky="ew", pady=5)
        chain.columnconfigure(1, weight=1)
        self._toggle()

        business = ttk.LabelFrame(outer, text="3. Negocio y archivo local", padding=12)
        business.pack(fill="x", pady=5)
        self._entry(business, "Nombre del negocio", self.business_name, 0)
        self._entry(business, "Código del negocio (único)", self.business_code, 1)
        ttk.Label(business, text="Archivo data.CAB").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Entry(business, textvariable=self.cab).grid(row=2, column=1, sticky="ew", padx=8, pady=5)
        ttk.Button(business, text="Examinar…", command=self.browse).grid(row=2, column=2)
        business.columnconfigure(1, weight=1)

        local = ttk.LabelFrame(outer, text="4. Contraseña local del administrador (no es la contraseña de plataforma)", padding=12)
        local.pack(fill="x", pady=5)
        row_index = 0
        if self.existing_config.get("manager_password_hash"):
            self._entry(local, "Contraseña local actual", self.current_local_password, row_index, secret=True)
            row_index += 1
        self._entry(local, "Nueva contraseña local", self.local_password, row_index, secret=True)
        self._entry(local, "Confirmar contraseña local", self.local_confirm, row_index + 1, secret=True)

        self.status = tk.StringVar(value="Introduce los datos y verifica el acceso con el servidor.")
        ttk.Label(outer, textvariable=self.status, foreground="#17466f", wraplength=700).pack(fill="x", pady=10)
        row = ttk.Frame(outer)
        row.pack(fill="x")
        ttk.Button(row, text="Preparar instalación y vincular negocio", command=self.finish).pack(side="right")

    def _entry(self, parent, label, variable, row, secret=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=5)
        ttk.Entry(parent, textvariable=variable, show="*" if secret else "").grid(
            row=row, column=1, sticky="ew", padx=8, pady=5)
        parent.columnconfigure(1, weight=1)

    def _toggle(self):
        is_new = self.mode.get() == "new"
        self.chain_combo.configure(state="disabled" if is_new else ("readonly" if self.chains else "disabled"))
        self.chain_entry.configure(state="normal" if is_new else "disabled")

    def browse(self):
        path = filedialog.askopenfilename(title="Seleccionar data.CAB",
            filetypes=[("Base de datos Access", "*.CAB;*.mdb"), ("Todos los archivos", "*.*")])
        if path:
            self.cab.set(path)

    def verify(self):
        license_key = self.license.get().strip()
        username = self.platform_user.get().strip()
        password = self.platform_password.get()
        if not license_key or not username or not password:
            messagebox.showerror("240 Control System", "Completa licencia y credenciales de plataforma.")
            return
        try:
            import platform
            import uuid
            fingerprint = hashlib.sha256(
                (platform.node() + "|" + str(uuid.getnode())).encode("utf-8")
            ).hexdigest()
            response = requests.post(ACTIVATE_URL, headers={"apikey": PUBLISHABLE_KEY},
                json={"license": license_key, "client_hash": fingerprint}, timeout=(15, 45))
            if not response.ok:
                raise RuntimeError("El servidor no aceptó la licencia de instalación.")
            activation = response.json()
            self.activation_token = activation.get("activation_token", "")
            if not self.activation_token:
                raise RuntimeError("El servidor no devolvió el comprobante de activación.")
            login = api("/api/platform/login", "POST", payload={"username": username, "password": password})
            self.platform_token = login.get("access_token", "")
            if not self.platform_token:
                raise RuntimeError("El servidor no concedió acceso a la plataforma.")
            overview = api("/api/platform/overview", token=self.platform_token)
            self.chains = overview.get("chains", [])
            self.chain_combo["values"] = [f'{c["name"]} — {c["code"]}' for c in self.chains]
            if self.chains:
                self.chain_combo.current(0)
            self._toggle()
            self.status.set("Licencia y contraseña verificadas por el servidor. El acceso está autorizado.")
            self.platform_password.set("")
            messagebox.showinfo("240 Control System", "El servidor verificó la licencia y autorizó el acceso a la plataforma.")
        except Exception as exc:
            self.platform_token = ""
            self.activation_token = ""
            messagebox.showerror("Verificación no completada", str(exc))

    def cancel(self):
        self.root.destroy()

    def _check_current_local_password(self):
        encoded = str(self.existing_config.get("manager_password_hash") or "")
        if not encoded:
            return True
        try:
            import hmac
            scheme, rounds, salt_hex, digest_hex = encoded.split("$", 3)
            actual = hashlib.pbkdf2_hmac("sha256", self.current_local_password.get().encode("utf-8"),
                                         bytes.fromhex(salt_hex), int(rounds)).hex()
            return scheme == "pbkdf2_sha256" and hmac.compare_digest(actual, digest_hex)
        except Exception:
            return False

    def finish(self):
        if not self._check_current_local_password():
            messagebox.showerror("Acceso denegado", "La contraseña local actual no es correcta.")
            return
        cab = Path(self.cab.get().strip()).expanduser()
        if not self.platform_token or not self.activation_token:
            messagebox.showerror("240 Control System", "Primero verifica licencia y acceso con el servidor.")
            return
        if not cab.is_file() or cab.stat().st_size < 1024:
            messagebox.showerror("240 Control System", "Selecciona un data.CAB válido.")
            return
        if len(self.business_name.get().strip()) < 2 or len(self.business_code.get().strip()) < 3:
            messagebox.showerror("240 Control System", "Indica el nombre y el código del negocio.")
            return
        if len(self.local_password.get()) < 10 or self.local_password.get() != self.local_confirm.get():
            messagebox.showerror("240 Control System", "La contraseña local debe tener al menos 10 caracteres y coincidir.")
            return
        owner_user, owner_password = random_owner_credentials()
        try:
            if self.mode.get() == "new":
                if len(self.chain_name.get().strip()) < 2:
                    raise RuntimeError("Indica el nombre de la nueva cadena.")
                created = api("/api/platform/chains", "POST", self.platform_token, {
                    "name": self.chain_name.get().strip(),
                    "login_username": owner_user, "password": owner_password,
                    "business_name": self.business_name.get().strip(),
                    "business_code": self.business_code.get().strip()
                })
            else:
                index = self.chain_combo.current()
                if index < 0 or index >= len(self.chains):
                    raise RuntimeError("Selecciona una cadena existente.")
                created = api("/api/platform/businesses", "POST", self.platform_token, {
                    "chain_id": self.chains[index]["id"],
                    "name": self.business_name.get().strip(),
                    "code": self.business_code.get().strip(),
                    "owner_username": owner_user, "owner_password": owner_password
                })
            business_id = created.get("business_id")
            if not business_id:
                raise RuntimeError("El servidor no confirmó la creación del negocio.")
            owner_session = api("/api/auth/login", "POST", payload={
                "username": owner_user, "password": owner_password
            })
            owner_token = owner_session.get("access_token", "")
            if not owner_token:
                raise RuntimeError("No se pudo abrir la sesión del nuevo negocio.")
            selected = api("/api/auth/select-business", "POST", owner_token, {"business_id": business_id})
            if not selected.get("success"):
                raise RuntimeError("El servidor no pudo vincular el negocio a la sesión.")
            issued = api("/api/desktop/sync-token", "POST", owner_token, {"label": "240 Control System — Windows"})
            sync_token = issued.get("sync_token", "")
            if not sync_token:
                raise RuntimeError("El servidor no emitió las credenciales de sincronización.")
            config = {
                "cab": str(cab.resolve()), "endpoint": DEFAULT_ENDPOINT,
                "token": sync_token, "activation_token": self.activation_token,
                "last_sha256": "", "manager_password_hash": local_password_hash(self.local_password.get())
            }
            sync_client.save_config(config)
            try:
                api("/api/auth/logout", "POST", owner_token)
            except Exception:
                pass
            try:
                api("/api/platform/logout", "POST", self.platform_token)
            except Exception:
                pass
            self.platform_token = ""
            self.platform_password.set("")
            self.local_password.set("")
            self.local_confirm.set("")
            self.completed = True
            self.status.set("Negocio creado y vinculado. Credenciales de plataforma descartadas; configuración local cifrada.")
            messagebox.showinfo("240 Control System", "Configuración lista. El token de sincronización y el comprobante de activación se guardaron cifrados con DPAPI. Las contraseñas introducidas no se guardaron.")
            self.root.destroy()
        except Exception as exc:
            messagebox.showerror("No se pudo completar el alta", str(exc))


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    wizard = Onboarding(root)
    root.mainloop()
    if not wizard.completed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

"""Alta del sincronizador por pantallas separadas.

1. SOLO licencia general (sin usuario ni contrasena de plataforma).
2. Crear establecimiento del negocio: nombre, contrasena local del
   negocio (cambiable desde el panel de control) y seleccion de data.CAB.
3. Negocio: escoger uno existente o crearlo. El servidor crea el establecimiento del negocio
   dentro de ese negocio y emite su token automaticamente.
La sincronizacion posterior es automatica (tarea programada), no manual.
"""
from __future__ import annotations
import hashlib, os, threading, uuid, sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import requests
import sync_client
from brand_icon import apply_brand_icon

API_BASE = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path="
SUPABASE_URL = "https://mpejkdzuofwsbdjitonr.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_aDCI79qJNnOcMXd9fSXBbg_rYAKYV9d"
EDGE_ACTIVATE = SUPABASE_URL + "/functions/v1/cs240-desktop-activate"


def api(path, method="GET", activation_token=None, payload=None):
    headers = {"Accept": "application/json", "apikey": SUPABASE_PUBLISHABLE_KEY}
    if activation_token:
        headers["X-CS240-Install-Activation"] = activation_token
    api_path = path if path.startswith("/") else "/" + path
    response = requests.request(method, API_BASE + api_path, headers=headers,
                                json=payload, timeout=(15, 45))
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        raise RuntimeError(f"Servidor HTTP {response.status_code}: {str(detail)[:260]}")
    return response.json()


def activate_license(license_key: str):
    response = requests.post(
        EDGE_ACTIVATE,
        headers={"apikey": SUPABASE_PUBLISHABLE_KEY, "Content-Type": "application/json"},
        json={"license": license_key,
              "client_hash": hashlib.sha256(
                  (os.environ.get("COMPUTERNAME", "") + "|" +
                   os.environ.get("USERNAME", "")).encode()).hexdigest()},
        timeout=(15, 45))
    if not response.ok:
        raise RuntimeError(f"El servidor rechazó la licencia (HTTP {response.status_code}).")
    data = response.json()
    if not data.get("activation_token"):
        raise RuntimeError("El servidor no devolvió una activación válida.")
    return data["activation_token"], data.get("expires_at")


class Onboarding:
    def __init__(self, root):
        self.root = root
        root.title("240 Control System — Alta del sincronizador")
        apply_brand_icon(root)
        root.geometry("720x620")
        root.minsize(660, 560)
        root.configure(bg="#f2f5f8")
        self.completed = False
        self.activation_token = sync_client.load_pending_activation()
        self.chains = []
        self.chain_options = {}
        self.license = tk.StringVar()
        self.business_name = tk.StringVar()
        self.local_password = tk.StringVar()
        self.local_password_confirm = tk.StringVar()
        self.cab = tk.StringVar()
        self.mode = tk.StringVar(value="existing")
        self.chain_search = tk.StringVar()
        self.chain_choice = tk.StringVar()
        self.chain_id = tk.StringVar()
        self.chain_name = tk.StringVar()
        self.chain_password = tk.StringVar()
        self.continue_token = tk.StringVar()
        self.status = tk.StringVar(value="")
        self.step = 0
        self._build()
        self._show(0)

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="240 CONTROL SYSTEM",
                  font=("Segoe UI", 19, "bold")).pack(anchor="w")
        self.step_label = ttk.Label(outer, text="", foreground="#526579")
        self.step_label.pack(anchor="w", pady=(2, 12))
        self.screens = [self._screen_license(outer),
                        self._screen_business(outer),
                        self._screen_chain(outer)]
        ttk.Label(outer, textvariable=self.status, wraplength=680).pack(fill="x", pady=10)
        nav = ttk.Frame(outer)
        nav.pack(fill="x", side="bottom")
        self.back_button = ttk.Button(nav, text="Atrás", command=self.back)
        self.back_button.pack(side="left")
        self.next_button = ttk.Button(nav, text="Continuar", command=self.next)
        self.next_button.pack(side="right")

    def _entry(self, parent, label, var, row, secret=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=6)
        entry = ttk.Entry(parent, textvariable=var, show="*" if secret else "")
        entry.grid(row=row, column=1, sticky="ew", padx=8, pady=6)
        parent.columnconfigure(1, weight=1)
        return entry

    def _show(self, step):
        self.step = step
        titles = ["Pantalla 1 de 3 · Licencia general",
                  "Pantalla 2 de 3 · Crear establecimiento del negocio",
                  "Pantalla 3 de 3 · Negocio"]
        self.step_label.configure(text=titles[step])
        for i, screen in enumerate(self.screens):
            screen.pack(fill="both", expand=True) if i == step else screen.pack_forget()
        self.back_button.configure(state="normal" if step > 0 else "disabled")
        self.next_button.configure(
            text="Crear establecimiento del negocio y sincronizar automáticamente" if step == 2 else "Continuar",
            state="normal")

    def _screen_license(self, outer):
        frame = ttk.Frame(outer)
        ttk.Label(frame, text="Licencia general",
                  font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, wraplength=680, text=(
            "Introduce la licencia general. Es lo único que se pide en esta "
            "pantalla: no hace falta usuario ni contraseña de plataforma. "
            "La licencia se verifica en el servidor y no se guarda en este equipo.")
        ).pack(anchor="w", pady=(0, 14))
        box = ttk.Frame(frame)
        box.pack(fill="x")
        self._entry(box, "Licencia general", self.license, 0, secret=True)
        if self.activation_token:
            ttk.Label(frame, wraplength=680, foreground="#17466f", text=(
                "Ya hay una activación válida recuperada en este equipo; "
                "puedes continuar sin escribir la licencia otra vez.")
            ).pack(anchor="w", pady=(14, 0))
        return frame

    def _screen_business(self, outer):
        frame = ttk.Frame(outer)
        ttk.Label(frame, text="Crear establecimiento del negocio",
                  font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, wraplength=680, text=(
            "Nombre del establecimiento, su base data.CAB y la contraseña "
            "local del negocio: protege el administrador de escritorio en "
            "este equipo y, si se olvida, se cambia desde el panel de control. "
            "Si el negocio ya tiene una, se hereda la suya.")
        ).pack(anchor="w", pady=(0, 14))
        box = ttk.Frame(frame)
        box.pack(fill="x")
        self._entry(box, "Nombre del establecimiento del negocio", self.business_name, 0)
        self._entry(box, "Archivo data.CAB", self.cab, 1)
        ttk.Button(box, text="Examinar…", command=self.browse).grid(row=1, column=2, padx=5)
        self._entry(box, "Contraseña local del negocio", self.local_password, 2, secret=True)
        self._entry(box, "Confirmar contraseña local", self.local_password_confirm, 3, secret=True)
        ttk.Label(frame, wraplength=680, foreground="#17466f", text=(
            "Al terminar el alta, la sincronización de esta base será "
            "automática: no hay que pulsar ningún botón para sincronizar.")
        ).pack(anchor="w", pady=(14, 0))
        return frame

    def _screen_chain(self, outer):
        frame = ttk.Frame(outer)
        ttk.Label(frame, text="Negocio",
                  font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, wraplength=680, text=(
            "Si tu negocio ya existe, búscalo entre los que aparecen y escoge "
            "el tuyo. Si no existe, créalo aquí. El establecimiento del negocio se añadirá "
            "automáticamente a ese negocio y su token se emitirá solo.")
        ).pack(anchor="w", pady=(0, 14))
        ttk.Radiobutton(frame, text="Escoger un negocio existente",
                        variable=self.mode, value="existing",
                        command=self._mode).pack(anchor="w")
        box = ttk.Frame(frame)
        box.pack(fill="x", padx=(22, 0))
        self._entry(box, "Buscar negocio", self.chain_search, 0)
        self.chain_search.trace_add("write", lambda *_: self._filter_chains())
        ttk.Label(box, text="Negocios").grid(row=1, column=0, sticky="nw", pady=6)
        self.chain_list = tk.Listbox(box, height=8, exportselection=False)
        self.chain_list.grid(row=1, column=1, sticky="ew", padx=8, pady=6)
        self.chain_list.bind("<<ListboxSelect>>", self._select_chain)
        box.columnconfigure(1, weight=1)
        ttk.Radiobutton(frame, text="Crear un negocio nuevo",
                        variable=self.mode, value="new",
                        command=self._mode).pack(anchor="w", pady=(10, 0))
        box2 = ttk.Frame(frame)
        box2.pack(fill="x", padx=(22, 0))
        self.chain_name_entry = self._entry(
            box2, "Nombre del nuevo negocio", self.chain_name, 0)
        box3 = ttk.Frame(frame)
        box3.pack(fill="x", pady=(14, 0))
        self._entry(box3, "Contraseña del negocio", self.chain_password, 0, secret=True)
        ttk.Radiobutton(frame, text="Continuar con un establecimiento ya creado (cambiar de computadora)",
                        variable=self.mode, value="continue",
                        command=self._mode).pack(anchor="w", pady=(10, 0))
        box4 = ttk.Frame(frame)
        box4.pack(fill="x", padx=(22, 0))
        self.continue_token_entry = self._entry(
            box4, "Token del establecimiento (administrador o panel de control)", self.continue_token, 0)
        ttk.Label(frame, text="Rama del sistema: nombre y contraseña del negocio. "
                  "Si escoges uno existente, escribe su contraseña; si lo creas, "
                  "esta será su contraseña de acceso.", wraplength=620).pack(anchor="w", pady=6)
        return frame

    def _mode(self):
        new = self.mode.get() == "new"
        cont = self.mode.get() == "continue"
        self.chain_list.configure(state="disabled" if (new or cont) else "normal")
        self.chain_name_entry.configure(state="normal" if new else "disabled")
        self.continue_token_entry.configure(state="normal" if cont else "disabled")

    def _filter_chains(self):
        query = self.chain_search.get().strip().lower()
        self.chain_list.delete(0, "end")
        self.chain_options = {}
        for chain in self.chains:
            label = f'{chain.get("name")} — {chain.get("code")}'
            if query and query not in label.lower():
                continue
            self.chain_options[label] = str(chain.get("id"))
            self.chain_list.insert("end", label)
        if self.chain_list.size():
            self.chain_list.selection_set(0)
            self._select_chain()
        else:
            self.chain_choice.set("")
            self.chain_id.set("")
            if not self.chains:
                self.mode.set("new")
        self._mode()

    def _select_chain(self, _event=None):
        selection = self.chain_list.curselection()
        if not selection:
            return
        label = self.chain_list.get(selection[0])
        self.chain_choice.set(label)
        self.chain_id.set(self.chain_options.get(label, ""))

    def browse(self):
        path = filedialog.askopenfilename(
            title="Seleccionar data.CAB",
            filetypes=[("Base de datos Access", "*.CAB;*.mdb"), ("Todos", "*.*")])
        if path:
            self.cab.set(path)

    def back(self):
        if self.step > 0:
            self.status.set("")
            self._show(self.step - 1)

    def next(self):
        if self.step == 0:
            self.verify_license()
        elif self.step == 1:
            if self._validate_business():
                self.status.set("")
                self._show(2)
        else:
            self.complete()

    def verify_license(self):
        license_key = self.license.get().strip()
        pending_activation = self.activation_token
        if not pending_activation and not license_key:
            messagebox.showerror("Licencia general", "Introduce la licencia general.")
            return
        self.next_button.configure(state="disabled")
        self.status.set("Verificando la licencia con el servidor…")

        def worker():
            try:
                activation = pending_activation
                if not activation:
                    activation, expires_at = activate_license(license_key)
                    sync_client.save_pending_activation(activation, expires_at)
                chains = api("/api/desktop/onboard/chains",
                             activation_token=activation).get("chains", [])

                def done():
                    self.activation_token = activation
                    self.chains = chains
                    self.license.set("")
                    self._filter_chains()
                    self.status.set(
                        "Licencia verificada." if chains else
                        "Licencia verificada. Todavía no hay negocios: crearás el primero.")
                    self._show(1)

                self.root.after(0, done)
            except Exception as exc:
                message = str(exc)

                def failed(message=message):
                    self.status.set(message)
                    messagebox.showerror("Licencia general", message)
                    self.next_button.configure(state="normal")

                self.root.after(0, failed)

        threading.Thread(target=worker, daemon=True).start()

    def _validate_business(self) -> bool:
        try:
            cab = Path(self.cab.get().strip()).expanduser()
            if not cab.is_file() or cab.suffix.lower() not in {".cab", ".mdb"}:
                raise RuntimeError("Selecciona un archivo data.CAB válido.")
            # Nombre y contrasena local solo si se crea establecimiento;
            # al continuar con uno ya creado (pantalla 3) se heredan.
            if self.business_name.get().strip() or self.local_password.get():
                if len(self.business_name.get().strip()) < 2:
                    raise RuntimeError("Escribe el nombre del establecimiento del negocio.")
                if len(self.local_password.get()) < 8:
                    raise RuntimeError("La contraseña local del negocio debe tener al menos 8 caracteres.")
                if self.local_password.get() != self.local_password_confirm.get():
                    raise RuntimeError("La contraseña local y su confirmación no coinciden.")
            return True
        except Exception as exc:
            messagebox.showerror("Crear establecimiento del negocio", str(exc))
            return False

    def complete(self):
        business_name = self.business_name.get().strip()
        cab = Path(self.cab.get().strip()).expanduser().resolve()
        mode = self.mode.get()
        chain_id = self.chain_id.get().strip()
        chain_name = self.chain_name.get().strip()
        chain_summary = self.chain_choice.get().strip()
        chain_password = self.chain_password.get()
        local_password = self.local_password.get()
        pasted_token = self.continue_token.get().strip()
        activation = self.activation_token
        try:
            if not activation:
                raise RuntimeError("Primero verifica la licencia general.")
            if not self._validate_business():
                self._show(1)
                return
            if mode == "continue":
                if len(self.continue_token.get().strip()) < 32:
                    raise RuntimeError("Pega el token del establecimiento ya creado.")
            elif len(business_name) < 2 or len(local_password) < 8:
                raise RuntimeError("Vuelve a la pantalla 2: nombre del establecimiento y contraseña local (mínimo 8).")
            if mode == "new" and len(chain_name) < 2:
                raise RuntimeError("Escribe el nombre del negocio nuevo.")
            if mode != "continue" and len(chain_password) < 8:
                raise RuntimeError("La contraseña del negocio debe tener al menos 8 caracteres.")
            if mode == "existing" and not chain_id:
                raise RuntimeError("Escoge tu negocio de la lista o crea uno nuevo.")
        except Exception as exc:
            messagebox.showerror("Negocio", str(exc))
            return
        summary = (
            "Continuarás con el establecimiento ya creado de ese token, sin crear negocio ni establecimiento nuevos.\n\n"
            f"Archivo data.CAB: {cab}\n\n"
            "El servidor verificará el token, mostrará a qué negocio y establecimiento pertenece y la sincronización de esta base empezará sola."
            if mode == "continue" else
            "Revisa los datos antes de crear el establecimiento del negocio.\n\n"
            f"Establecimiento del negocio: {business_name}\n"
            f"Archivo data.CAB: {cab}\n"
            f"Negocio: {chain_summary if mode == 'existing' else chain_name + ' (nuevo)'}\n\n"
            "Al continuar, el servidor creará el establecimiento dentro de ese negocio, "
            "emitirá su token automáticamente y la sincronización de esta base "
            "empezará sola al terminar la instalación.")
        if not messagebox.askokcancel("Confirmar alta de 240 Control System", summary):
            return
        self.next_button.configure(state="disabled")
        self.status.set("Verificando el token del establecimiento…" if mode == "continue" else "Creando el establecimiento en su negocio…")

        def worker():
            try:
                if mode == "continue":
                    pasted = pasted_token
                    result = api("/api/desktop/adopt-token", "POST", activation,
                                 {"sync_token": pasted})
                    if result.get("error") or not result.get("business_id"):
                        raise RuntimeError("El token no corresponde a un establecimiento activo.")
                    config = {
                        "cab": str(cab),
                        "endpoint": sync_client.DEFAULT_ENDPOINT,
                        "token": pasted,
                        "activation_token": activation,
                        "last_sha256": "",
                        "business_id": str(result["business_id"]),
                        "business_name": str(result.get("business_name") or ""),
                        "chain_id": str(result["chain_id"]),
                        "chain_name": str(result.get("chain_name") or ""),
                    }
                    try:
                        sync_client.refresh_local_password(config)
                    except Exception:
                        pass
                    sync_client.save_config(config)
                    sync_client.clear_pending_activation()
                    def done_continue():
                        self.continue_token.set("")
                        self.completed = True
                        messagebox.showinfo(
                            "240 Control System",
                            f"Continuidad lista: {config['business_name']} del negocio {config['chain_name']}.\n\n"
                            "La sincronización de tu data.CAB empezará sola.")
                        self.root.destroy()
                    self.root.after(0, done_continue)
                    return
                result = api("/api/desktop/onboard", "POST", activation, {
                    "mode": mode,
                    "chain_id": chain_id if mode == "existing" else None,
                    "chain_name": chain_name if mode == "new" else "",
                    "business_name": business_name,
                    "business_code": "",
                    "label": "240Sync " + business_name,
                    "chain_password": chain_password,
                })
                if result.get("error") or not result.get("business_id") or not result.get("sync_token"):
                    raise RuntimeError("El servidor no confirmó el alta completa.")
                config = {
                    "cab": str(cab),
                    "endpoint": sync_client.DEFAULT_ENDPOINT,
                    "token": result["sync_token"],
                    "activation_token": activation,
                    "last_sha256": "",
                    "business_id": str(result["business_id"]),
                    "business_name": str(result.get("business_name") or business_name),
                    "chain_id": str(result["chain_id"]),
                    "chain_name": str(result.get("chain_name") or chain_name),
                    **sync_client.make_local_password(local_password),
                }
                # Sube la local si el negocio aun no tiene; si ya tenia una
                # (panel u otro equipo), se hereda la del servidor.
                try:
                    sync_client.refresh_local_password(config)
                except Exception:
                    pass
                sync_client.save_config(config)
                sync_client.clear_pending_activation()

                def done():
                    self.license.set("")
                    self.chain_password.set("")
                    self.local_password.set("")
                    self.local_password_confirm.set("")
                    self.completed = True
                    messagebox.showinfo(
                        "240 Control System",
                        "Establecimiento creado en su negocio y token emitido automáticamente.\n\n"
                        "Al terminar la instalación, la sincronización de tu "
                        "data.CAB empezará sola.")
                    self.root.destroy()

                self.root.after(0, done)
            except Exception as exc:
                message = str(exc)

                def failed(message=message):
                    self.status.set(message)
                    messagebox.showerror("No se pudo completar el alta", message)
                    self.next_button.configure(state="normal")

                self.root.after(0, failed)

        threading.Thread(target=worker, daemon=True).start()


def validate_existing_configuration():
    config = sync_client.load_config()
    cab = Path(str(config.get("cab") or "")).expanduser()
    if not cab.is_file() or cab.suffix.lower() not in {".cab", ".mdb"}:
        raise RuntimeError("La configuración no apunta a un archivo data.CAB válido.")
    if len(str(config.get("token") or "")) < 32 or len(str(config.get("activation_token") or "")) < 32:
        raise RuntimeError("Faltan los tokens protegidos de sincronización y activación.")
    # Contrasena local por negocio: configs con o sin ella se aceptan.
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
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    app = Onboarding(root)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    if not app.completed:
        raise SystemExit(2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

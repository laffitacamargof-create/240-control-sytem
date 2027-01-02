from __future__ import annotations

import logging
import subprocess
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import sync_client
from brand_icon import apply_brand_icon

WEB_URL = "https://laffitacamargof-create.github.io/240-control-sytem/"


class DesktopManager:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("240 Control System — Administrador de escritorio")
        apply_brand_icon(self.root)
        self.root.geometry("760x590")
        self.root.minsize(680, 520)
        self.root.configure(bg="#eef3f8")
        self.root.option_add("*Font", ("Segoe UI", 10))
        self.old_config = {}
        try:
            self.old_config = sync_client.load_config()
        except Exception:
            self.old_config = {}
        if not self._authorize_local_admin():
            self.root.after(0, self.root.destroy)
            return
        self._build()
        self._load_fields()
        log_path = sync_client.config_path().parent / "sync.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            handlers=[logging.FileHandler(log_path, encoding="utf-8")],
        )

    def _authorize_local_admin(self):
        # Contrasena local del negocio: primero se recoge la vigente del
        # servidor (si el panel la cambio por olvido, entra la nueva);
        # sin conexion se usa la cacheada en este equipo.
        if self.old_config.get("token") and self.old_config.get("activation_token"):
            try:
                if sync_client.refresh_local_password(self.old_config):
                    sync_client.save_config(self.old_config)
            except Exception:
                pass
            fields = sync_client.local_password_fields(self.old_config)
            if fields["local_password_hash"]:
                password = simpledialog.askstring(
                    "240 Control System",
                    "Contraseña local del negocio:",
                    show="*", parent=self.root)
                if password is None or not sync_client.verify_local_password(password, self.old_config):
                    messagebox.showerror(
                        "240 Control System",
                        "Contraseña local incorrecta. Si la olvidaste, cámbiala "
                        "desde el panel de control y vuelve a abrir el administrador.")
                    return False
            return True
        onboarding = Path(__file__).resolve().parent / "ControlSystem240Onboarding.exe"
        if onboarding.is_file():
            subprocess.Popen([str(onboarding)], cwd=str(onboarding.parent))
        else:
            messagebox.showerror("240 Control System", "Este equipo no está configurado. Ejecuta el instalador para completar licencia, establecimiento y negocio.")
        return False

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="240 CONTROL SYSTEM", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(header, text="Administrador local · sincronización segura de data.CAB", foreground="#526579").pack(anchor="w")
        self.status = tk.StringVar(value="Comprueba la configuración del equipo.")
        ttk.Label(outer, textvariable=self.status, foreground="#17466f", wraplength=700).pack(fill="x", pady=(0, 12))

        box = ttk.LabelFrame(outer, text="Conexión y base de datos", padding=12)
        box.pack(fill="x", pady=5)
        self.cab = tk.StringVar()
        self.endpoint = tk.StringVar(value=sync_client.DEFAULT_ENDPOINT)
        self._field(box, "Archivo data.CAB", self.cab, 0, browse=True)
        self._field(box, "Endpoint HTTPS", self.endpoint, 1)
        self.sync_token = tk.StringVar(value=str(self.old_config.get("token") or ""))
        ttk.Label(box, text="Token de sincronización").grid(row=2, column=0, sticky="w", pady=5)
        token_entry = ttk.Entry(box, textvariable=self.sync_token, state="readonly")
        token_entry.grid(row=2, column=1, sticky="ew", padx=8, pady=5)
        ttk.Button(box, text="Copiar token", command=self.copy_token).grid(row=2, column=2, pady=5)
        ttk.Label(box, text="Este token da continuidad a este establecimiento en otra computadora: en el instalador escoge «Continuar con un establecimiento ya creado» y pégalo. Guárdalo como una contraseña; para cambiarlo o revocarlo usa el panel de control.", foreground="#526579", wraplength=690).grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 2))

        actions = ttk.LabelFrame(outer, text="Operaciones", padding=12)
        actions.pack(fill="x", pady=10)
        row = ttk.Frame(actions)
        row.pack(fill="x")
        self.save_button = ttk.Button(row, text="Guardar configuración segura", command=self.save)
        self.save_button.pack(side="left", padx=(0, 8))
        ttk.Label(row, text="La sincronización es automática.").pack(side="left", padx=8)
        ttk.Button(row, text="Abrir plataforma web", command=lambda: webbrowser.open(WEB_URL)).pack(side="left", padx=8)

        info = ttk.LabelFrame(outer, text="Protección de datos", padding=12)
        info.pack(fill="both", expand=True)
        ttk.Label(info, text="• El sincronizador solo lee y transmite una copia estable de data.CAB.\n• No modifica, reemplaza ni elimina el archivo original.\n• Si Access mantiene el archivo abierto, la sincronización espera.\n• La web y las aplicaciones de consulta muestran los datos publicados por el servidor.", justify="left").pack(anchor="w")
        ttk.Label(outer, text="240 Control System · Windows Desktop Manager", foreground="#60758a").pack(anchor="e", pady=(8, 0))

    def _field(self, parent, label, variable, row, secret=False, browse=False, browse_exe=False):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=5)
        entry = ttk.Entry(parent, textvariable=variable, show="*" if secret else "")
        entry.grid(row=row, column=1, sticky="ew", padx=8, pady=5)
        if browse or browse_exe:
            ttk.Button(parent, text="Examinar…", command=self.browse_cab if browse else self.browse_exe).grid(row=row, column=2, pady=5)
        parent.columnconfigure(1, weight=1)

    def _load_fields(self):
        self.cab.set(self.old_config.get("cab", ""))
        self.endpoint.set(self.old_config.get("endpoint", sync_client.DEFAULT_ENDPOINT))
        configured = bool(self.old_config.get("token") and self.old_config.get("activation_token"))
        self.status.set("Equipo vinculado y configuración cifrada." if configured else "Este equipo no tiene una vinculación válida.")

    def copy_token(self):
        token = self.sync_token.get().strip()
        if not token:
            messagebox.showerror("240 Control System", "Este equipo no tiene token de sincronización.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(token)
        self.root.update()
        self.status.set("Token copiado. Guárdalo como una contraseña.")

    def browse_cab(self):
        path = filedialog.askopenfilename(title="Seleccionar data.CAB", filetypes=[("Base de datos Access", "*.CAB *.mdb"), ("Todos los archivos", "*.*")])
        if path:
            self.cab.set(path)

    def save(self):
        cab = Path(self.cab.get().strip()).expanduser()
        if not cab.is_file():
            messagebox.showerror("240 Control System", "Selecciona un archivo data.CAB válido.")
            return
        endpoint = self.endpoint.get().strip() or sync_client.DEFAULT_ENDPOINT
        # Preservar todo lo demas (tokens, contrasena local y su version).
        config = {**self.old_config, "cab": str(cab.resolve()), "endpoint": endpoint}
        try:
            sync_client.save_config(config)
            self.old_config = config
            self.status.set("Configuración guardada y cifrada con DPAPI.")
            messagebox.showinfo("240 Control System", "Configuración guardada de forma segura.")
        except Exception as exc:
            messagebox.showerror("240 Control System", str(exc))



def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    DesktopManager(root)
    root.mainloop()


if __name__ == "__main__":
    main()

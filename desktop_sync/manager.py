from __future__ import annotations

import logging
import os
import subprocess
import threading
import webbrowser
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import sync_client

WEB_URL = "https://laffitacamargof-create.github.io/240-control-sytem/"


class DesktopManager:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("240 Control System — Administrador de escritorio")
        self.root.geometry("760x590")
        self.root.minsize(680, 520)
        self.root.configure(bg="#eef3f8")
        self.root.option_add("*Font", ("Segoe UI", 10))
        self.old_config = {}
        try:
            self.old_config = sync_client.load_config()
        except Exception:
            self.old_config = {}
        if not self._authenticate_local_admin():
            self.root.destroy()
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

    def _authenticate_local_admin(self):
        password_hash = str(self.old_config.get("manager_password_hash") or "")
        if not password_hash:
            messagebox.showerror("240 Control System", "No existe contraseña local de administrador. Repite el asistente de instalación.")
            return False
        entered = simpledialog.askstring("Acceso local", "Contraseña local del administrador:", show="*", parent=self.root)
        if entered is None:
            return False
        try:
            import hashlib
            scheme, rounds, salt_hex, digest_hex = password_hash.split("$", 3)
            if scheme != "pbkdf2_sha256":
                raise ValueError("scheme")
            actual = hashlib.pbkdf2_hmac("sha256", entered.encode("utf-8"), bytes.fromhex(salt_hex), int(rounds)).hex()
            if not __import__("hmac").compare_digest(actual, digest_hex):
                messagebox.showerror("Acceso denegado", "La contraseña local no es correcta.")
                return False
            return True
        except Exception:
            messagebox.showerror("Acceso denegado", "No se pudo validar la contraseña local.")
            return False

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="240 CONTROL SYSTEM", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(header, text="Administrador local · sincronización segura de OptimaVentas", foreground="#526579").pack(anchor="w")
        self.status = tk.StringVar(value="Comprueba la configuración del equipo.")
        ttk.Label(outer, textvariable=self.status, foreground="#17466f", wraplength=700).pack(fill="x", pady=(0, 12))

        box = ttk.LabelFrame(outer, text="Conexión y base de datos", padding=12)
        box.pack(fill="x", pady=5)
        self.cab = tk.StringVar()
        self.endpoint = tk.StringVar(value=sync_client.DEFAULT_ENDPOINT)
        self.token = tk.StringVar()
        self.license = tk.StringVar()
        self.access_password = tk.StringVar()
        self.optima = tk.StringVar()
        self._field(box, "Archivo data.CAB", self.cab, 0, browse=True)
        self._field(box, "Endpoint HTTPS", self.endpoint, 1)
        self._field(box, "OptimaVentas.exe (opcional)", self.optima, 2, browse_exe=True)
        ttk.Label(box, text="Las credenciales de sincronización fueron emitidas por el servidor y permanecen cifradas. Para cambiar negocio, cadena o conexión usa Reconfigurar sincronización.", foreground="#526579", wraplength=690).grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 2))

        actions = ttk.LabelFrame(outer, text="Operaciones", padding=12)
        actions.pack(fill="x", pady=10)
        row = ttk.Frame(actions)
        row.pack(fill="x")
        self.save_button = ttk.Button(row, text="Guardar configuración segura", command=self.save)
        self.save_button.pack(side="left", padx=(0, 8))
        self.sync_button = ttk.Button(row, text="Sincronizar ahora", command=self.sync_now)
        self.sync_button.pack(side="left", padx=8)
        ttk.Button(row, text="Abrir plataforma web", command=lambda: webbrowser.open(WEB_URL)).pack(side="left", padx=8)
        ttk.Button(row, text="Abrir OptimaVentas", command=self.open_original).pack(side="left", padx=8)
        ttk.Button(row, text="Ver registro", command=self.show_log).pack(side="left", padx=8)

        info = ttk.LabelFrame(outer, text="Protección de datos", padding=12)
        info.pack(fill="both", expand=True)
        ttk.Label(info, text="• El sincronizador solo lee y transmite una copia estable de data.CAB.\n• No modifica, reemplaza ni elimina el archivo original.\n• Si Access mantiene el archivo abierto, la sincronización espera.\n• La aplicación OptimaVentas conserva la lógica empresarial original.\n• La web y las aplicaciones de consulta muestran los datos publicados por el servidor.", justify="left").pack(anchor="w")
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
        self.optima.set(self.old_config.get("optima_exe", ""))
        configured = bool(self.old_config.get("token") and self.old_config.get("activation_token"))
        self.status.set("Equipo vinculado y configuración cifrada." if configured else "El equipo todavía no está vinculado al servidor.")

    def browse_cab(self):
        path = filedialog.askopenfilename(title="Seleccionar data.CAB", filetypes=[("Base de datos Access", "*.CAB *.mdb"), ("Todos los archivos", "*.*")])
        if path:
            self.cab.set(path)

    def browse_exe(self):
        path = filedialog.askopenfilename(title="Seleccionar OptimaVentas.exe", filetypes=[("Aplicación Windows", "*.exe"), ("Todos los archivos", "*.*")])
        if path:
            self.optima.set(path)

    def save(self):
        cab = Path(self.cab.get().strip()).expanduser()
        if not cab.is_file():
            messagebox.showerror("240 Control System", "Selecciona un archivo data.CAB válido.")
            return
        token = str(self.old_config.get("token") or "")
        activation_token = str(self.old_config.get("activation_token") or "")
        if len(token) < 32 or len(activation_token) < 32:
            messagebox.showerror("240 Control System", "Falta la autorización del servidor. Usa Reconfigurar sincronización.")
            return
        endpoint = self.endpoint.get().strip() or sync_client.DEFAULT_ENDPOINT
        original = self.optima.get().strip()
        if original and not Path(original).is_file():
            messagebox.showerror("240 Control System", "La ruta de OptimaVentas.exe no existe.")
            return
        config = {
            "cab": str(cab.resolve()),
            "endpoint": endpoint,
            "token": token,
            "activation_token": activation_token,
            "manager_password_hash": self.old_config.get("manager_password_hash", ""),
            "optima_exe": original,
            "last_sha256": self.old_config.get("last_sha256", ""),
        }
        try:
            sync_client.save_config(config)
            self.old_config = config
            self.status.set("Configuración guardada y cifrada con DPAPI.")
            messagebox.showinfo("240 Control System", "Configuración guardada de forma segura.")
        except Exception as exc:
            messagebox.showerror("240 Control System", str(exc))

    def sync_now(self):
        if not self.old_config.get("cab"):
            messagebox.showwarning("240 Control System", "Guarda primero la configuración.")
            return
        self.sync_button.configure(state="disabled")
        self.status.set("Sincronizando. No cierres OptimaVentas mientras se crea la copia estable…")
        def worker():
            try:
                sync_client.run(SimpleNamespace(once=True, interval=sync_client.POLL_SECONDS))
                self.root.after(0, self._sync_finished)
            except Exception as exc:
                self.root.after(0, lambda: self._sync_failed(str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _sync_finished(self):
        self.sync_button.configure(state="normal")
        self.status.set("Comprobación finalizada. Abre el registro para confirmar el resultado del servidor.")
        self.show_log()

    def _sync_failed(self, message):
        self.sync_button.configure(state="normal")
        self.status.set("La sincronización no pudo completarse.")
        messagebox.showerror("240 Control System", message)

    def show_log(self):
        path = sync_client.config_path().parent / "sync.log"
        content = path.read_text(encoding="utf-8", errors="replace") if path.exists() else "Todavía no hay registros."
        window = tk.Toplevel(self.root)
        window.title("Registro de sincronización")
        window.geometry("720x380")
        text = tk.Text(window, wrap="word")
        text.pack(fill="both", expand=True)
        text.insert("1.0", content[-30000:])
        text.configure(state="disabled")

    def open_original(self):
        path = self.optima.get().strip() or self.old_config.get("optima_exe", "")
        if not path or not Path(path).is_file():
            messagebox.showinfo("240 Control System", "Selecciona la ruta de OptimaVentas.exe en la configuración.")
            return
        try:
            env = os.environ.copy()
            subprocess.Popen([path], cwd=str(Path(path).parent), env=env)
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

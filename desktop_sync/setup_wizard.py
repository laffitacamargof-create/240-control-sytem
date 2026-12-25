"""Visible, single-window Windows onboarding for Control System 240."""
from __future__ import annotations

import re
import shutil
from pathlib import Path
import requests

PROVISION_BASE = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path="


def _request(path, activation, method="GET", payload=None):
    response = requests.request(
        method, PROVISION_BASE + path, json=payload,
        headers={"X-CS240-Install-Activation": activation,
                 "Content-Type": "application/json"},
        timeout=(10, 45),
    )
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not response.ok:
        raise RuntimeError(
            data.get("detail") or data.get("error")
            or f"Error del servidor ({response.status_code})."
        )
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data


def _safe_folder(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._ -]+", "_", value).strip(" .")
    return cleaned[:80] or "Establecimiento del negocio"


def run_setup_wizard(license_endpoint, activate_license):
    """Run a visible wizard; provision the cloud tenant only after local CAB is ready."""
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    state = {"activation": None, "chains": [], "result": None}
    root = tk.Tk()
    root.title("240 Control System — Configuración inicial")
    root.geometry("760x720")
    root.minsize(680, 650)
    try:
        root.state("zoomed")
    except tk.TclError:
        pass
    root.configure(bg="#f4f6f8")

    style = ttk.Style(root)
    try:
        style.theme_use("vista")
    except tk.TclError:
        pass
    style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"))
    style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
    style.configure("Hint.TLabel", foreground="#526170")
    style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=8)

    outer = ttk.Frame(root, padding=22)
    outer.pack(fill="both", expand=True)
    ttk.Label(outer, text="Configurar Control System 240",
              style="Title.TLabel").pack(anchor="w")
    ttk.Label(
        outer,
        text="La configuración se vincula automáticamente al establecimiento del negocio y a su espacio privado en la nube.",
        style="Hint.TLabel", wraplength=690
    ).pack(anchor="w", pady=(4, 16))

    license_box = ttk.LabelFrame(outer, text="1. Licencia general de instalación", padding=12)
    license_box.pack(fill="x", pady=6)
    license_var = tk.StringVar()
    license_entry = ttk.Entry(license_box, textvariable=license_var, show="*", width=48)
    license_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
    license_button = ttk.Button(license_box, text="Verificar licencia")
    license_button.pack(side="right")
    license_status = ttk.Label(license_box, text="Pendiente de verificación", style="Hint.TLabel")
    license_status.pack(anchor="w", pady=(8, 0))

    details = ttk.LabelFrame(outer, text="2. Datos del establecimiento del negocio", padding=12)
    details.pack(fill="x", pady=6)
    business_var = tk.StringVar()
    password_var = tk.StringVar()
    ttk.Label(details, text="Nombre del establecimiento del negocio").grid(row=0, column=0, sticky="w")
    ttk.Entry(details, textvariable=business_var, width=36).grid(row=1, column=0, sticky="ew", padx=(0, 14), pady=(3, 8))
    ttk.Label(details, text="Contraseña local (mínimo 8 caracteres)").grid(row=0, column=1, sticky="w")
    ttk.Entry(details, textvariable=password_var, show="*", width=32).grid(row=1, column=1, sticky="ew", pady=(3, 8))
    details.columnconfigure(0, weight=1)
    details.columnconfigure(1, weight=1)

    cab_box = ttk.LabelFrame(outer, text="3. Base de datos local data.CAB", padding=12)
    cab_box.pack(fill="x", pady=6)
    cab_mode = tk.StringVar(value="existing")
    cab_path = tk.StringVar()
    candidates = [Path("C:/OptimaVentas/data.CAB"), Path("C:/SistemaVentas/data.CAB"), Path.cwd() / "data.CAB", Path.home() / "Documents" / "OptimaVentas" / "data.CAB"]
    detected = next((item for item in candidates if item.is_file()), None)
    if detected:
        cab_path.set(str(detected))
    ttk.Radiobutton(cab_box, text="Ya tengo data.CAB", variable=cab_mode,
                    value="existing").grid(row=0, column=0, sticky="w")
    ttk.Radiobutton(cab_box, text="Crear data.CAB desde una plantilla válida",
                    variable=cab_mode, value="template").grid(row=1, column=0, sticky="w", pady=(5, 0))
    ttk.Entry(cab_box, textvariable=cab_path).grid(row=2, column=0, sticky="ew", pady=(8, 0))
    def browse_cab():
        title = "Selecciona data.CAB" if cab_mode.get() == "existing" else "Selecciona la plantilla Access de OptimaVentas"
        chosen = filedialog.askopenfilename(
            parent=root, title=title,
            filetypes=[("Bases Access", "*.CAB *.mdb *.accdb"), ("Todos los archivos", "*.*")]
        )
        if chosen:
            cab_path.set(chosen)
    ttk.Button(cab_box, text="Examinar…", command=browse_cab).grid(row=2, column=1, padx=(8, 0), pady=(8, 0))
    ttk.Label(
        cab_box,
        text="Si no existe data.CAB, se crea una copia local desde una plantilla válida de OptimaVentas. No se crea un archivo Access vacío sin tablas.",
        style="Hint.TLabel", wraplength=660
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
    cab_box.columnconfigure(0, weight=1)

    chain_box = ttk.LabelFrame(outer, text="4. Negocio", padding=12)
    chain_box.pack(fill="x", pady=6)
    chain_mode = tk.StringVar(value="existing")
    chain_combo = ttk.Combobox(chain_box, state="readonly", width=42)
    chain_combo.grid(row=1, column=0, sticky="ew", pady=(5, 5))
    chain_password_var = tk.StringVar()
    ttk.Radiobutton(chain_box, text="Añadir el establecimiento a un negocio existente",
                    variable=chain_mode, value="existing").grid(row=0, column=0, sticky="w")
    ttk.Radiobutton(chain_box, text="Crear un negocio nuevo",
                    variable=chain_mode, value="new").grid(row=0, column=1, sticky="w", padx=(16, 0))
    ttk.Label(chain_box, text="Contraseña del negocio").grid(row=2, column=0, sticky="w")
    ttk.Entry(chain_box, textvariable=chain_password_var, show="*").grid(row=3, column=0, sticky="ew", pady=(3, 0))
    chain_name_var = tk.StringVar()
    ttk.Label(chain_box, text="Nombre del nuevo negocio").grid(row=2, column=1, sticky="w", padx=(16, 0))
    ttk.Entry(chain_box, textvariable=chain_name_var).grid(row=3, column=1, sticky="ew", padx=(16, 0), pady=(3, 0))
    chain_box.columnconfigure(0, weight=1)
    chain_box.columnconfigure(1, weight=1)

    status = ttk.Label(outer, text="Primero verifica la licencia general.", style="Hint.TLabel",
                       wraplength=690)
    status.pack(anchor="w", pady=(12, 8))
    finish_button = ttk.Button(outer, text="Vincular establecimiento del negocio y activar sincronización",
                               style="Action.TButton", state="disabled")
    finish_button.pack(anchor="e")

    def verify_license():
        value = license_var.get().strip()
        if not value:
            messagebox.showwarning("Licencia", "Introduce la licencia general.", parent=root)
            return
        license_button.configure(state="disabled")
        license_status.configure(text="Verificando con Supabase…")
        root.update_idletasks()
        try:
            token = activate_license(value, license_endpoint)
            state["activation"] = token
            data = _request("/api/desktop/provision/chains", token)
            state["chains"] = data.get("chains", [])
            chain_combo["values"] = [
                f'{item.get("name", "Negocio")} — {item.get("business_count", 0)} establecimientos del negocio'
                for item in state["chains"]
            ]
            if state["chains"]:
                chain_combo.current(0)
            else:
                chain_mode.set("new")
            license_var.set("")
            license_status.configure(text="Licencia verificada. Conexión con Supabase establecida.")
            status.configure(text="Completa los datos del establecimiento del negocio, prepara data.CAB y selecciona o crea un negocio.")
            finish_button.configure(state="normal")
        except Exception as exc:
            license_status.configure(text="No se pudo verificar la licencia.")
            messagebox.showerror("Error de licencia", str(exc), parent=root)
        finally:
            license_button.configure(state="normal")

    def finish():
        if not state["activation"]:
            messagebox.showwarning("Instalación", "Verifica primero la licencia general.", parent=root)
            return
        name = business_var.get().strip()
        local_password = password_var.get()
        if len(name) < 2:
            messagebox.showwarning("Establecimiento del negocio", "Escribe el nombre del establecimiento del negocio.", parent=root)
            return
        if len(local_password) < 8:
            messagebox.showwarning("Contraseña", "La contraseña local debe tener al menos 8 caracteres.", parent=root)
            return

        selected = Path(cab_path.get()).expanduser() if cab_path.get().strip() else None
        if selected is None or not selected.is_file():
            messagebox.showwarning("data.CAB", "Selecciona un archivo Access existente o una plantilla válida.", parent=root)
            return
        if selected.stat().st_size < 1024:
            messagebox.showerror("data.CAB", "El archivo seleccionado está vacío o es demasiado pequeño.", parent=root)
            return
        with selected.open("rb") as source_file:
            signature = source_file.read(8)
        if signature != bytes.fromhex("D0CF11E0A1B11AE1"):
            messagebox.showerror("data.CAB", "El archivo no tiene la firma de una base Access/Jet válida. Selecciona el data.CAB original o una plantilla Access válida.", parent=root)
            return

        try:
            if cab_mode.get() == "template":
                destination = (Path.home() / "Documents" / "ControlSystem240" /
                               _safe_folder(name) / "data.CAB")
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    if not messagebox.askyesno(
                        "Reemplazar plantilla local",
                        f"Ya existe {destination}. ¿Quieres reemplazarla con la plantilla seleccionada?",
                        parent=root
                    ):
                        return
                shutil.copy2(selected, destination)
                selected = destination
            elif selected.name.lower() not in {"data.cab", "data.mdb", "data.accdb"}:
                if not messagebox.askyesno(
                    "Confirmar archivo",
                    "El archivo no se llama data.CAB. ¿Quieres usarlo como base local de este establecimiento del negocio?",
                    parent=root
                ):
                    return

            activation = state["activation"]
            if chain_mode.get() == "new":
                chain_name = chain_name_var.get().strip()
                chain_password = chain_password_var.get()
                if len(chain_name) < 2 or len(chain_password) < 8:
                    raise RuntimeError("El nuevo negocio necesita un nombre y una contraseña de al menos 8 caracteres.")
                chain_data = _request(
                    "/api/desktop/provision/chains", activation, "POST",
                    {"name": chain_name, "password": chain_password}
                )
                chain = {"id": chain_data["chain_id"], "name": chain_data["chain_name"]}
            else:
                index = chain_combo.current()
                if index < 0 or index >= len(state["chains"]):
                    raise RuntimeError("Selecciona un negocio existente o crea uno nuevo.")
                chain = state["chains"][index]
                if len(chain_password_var.get()) < 8:
                    raise RuntimeError("Introduce la contraseña del negocio.")
                _request(
                    "/api/desktop/provision/chains/verify", activation, "POST",
                    {"chain_id": chain["id"], "password": chain_password_var.get()}
                )

            status.configure(text="Negocio verificado. Registrando el establecimiento del negocio y creando su espacio privado…")
            root.update_idletasks()
            created = _request(
                "/api/desktop/provision/business", activation, "POST",
                {"chain_id": chain["id"], "name": name,
                 "local_password": local_password}
            )
            if not created.get("success") or not created.get("sync_token"):
                raise RuntimeError("El servidor no confirmó el establecimiento del negocio ni emitió el token de sincronización.")
            state["result"] = {
                "cab": str(selected.resolve()),
                "endpoint": "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Fsync",
                "token": created["sync_token"],
                "activation_token": activation,
                "last_sha256": "",
                "business_id": created["business_id"],
                "chain_id": created["chain_id"],
                "business_name": created.get("business_name", name),
                "chain_name": created.get("chain_name", chain.get("name", "")),
            }
            messagebox.showinfo(
                "Configuración completada",
                "Establecimiento del negocio vinculado correctamente.\n\n"
                f"Establecimiento del negocio: {state['result']['business_name']}\n"
                f"Negocio: {state['result']['chain_name']}\n"
                f"Base local: {selected}\n"
                f"Destino privado: businesses/{created['business_id']}/data.CAB\n\n"
                "La sincronización automática se iniciará al finalizar la instalación.",
                parent=root
            )
            root.destroy()
        except Exception as exc:
            status.configure(text="No se completó el alta. No se guardó la configuración local.")
            messagebox.showerror("No se pudo completar la instalación", str(exc), parent=root)

    license_button.configure(command=verify_license)
    finish_button.configure(command=finish)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    if not state["result"]:
        messagebox.showwarning("Instalación cancelada", "No se creó ni vinculó ningún establecimiento del negocio. Vuelve a ejecutar el instalador para continuar.")
        raise RuntimeError("La instalación fue cancelada antes de completar el alta del establecimiento del negocio.")
    return state["result"]

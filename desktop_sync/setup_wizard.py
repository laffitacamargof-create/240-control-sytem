"""Interactive, license-only Windows onboarding wizard for 240 Control System."""
from __future__ import annotations
import requests

PROVISION_BASE = "https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path="

def _request(path, activation, method="GET", payload=None):
    response = requests.request(
        method, PROVISION_BASE + path,
        json=payload,
        headers={"X-CS240-Install-Activation": activation, "Content-Type":"application/json"},
        timeout=(10, 45),
    )
    try:
        data=response.json()
    except ValueError:
        data={}
    if not response.ok:
        raise RuntimeError(data.get("detail") or data.get("error") or f"Error del servidor ({response.status_code}).")
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data

def _choose_chain(root, chains, activation):
    from tkinter import simpledialog, messagebox
    result={"chain":None}
    win=tk.Toplevel(root); win.title("240 Control System — Cadena"); win.geometry("560x430"); win.transient(root); win.grab_set()
    tk.Label(win,text="Selecciona la cadena del negocio",font=("Segoe UI",14,"bold")).pack(pady=(16,8))
    tk.Label(win,text="Busca en las cadenas existentes o crea una nueva. Son operaciones separadas.").pack(pady=(0,10))
    search=tk.StringVar()
    tk.Entry(win,textvariable=search).pack(fill="x",padx=18)
    frame=tk.Frame(win); frame.pack(fill="both",expand=True,padx=18,pady=10)
    listing=tk.Listbox(frame, font=("Segoe UI",11), activestyle="dotbox")
    scroll=tk.Scrollbar(frame,orient="vertical",command=listing.yview); listing.configure(yscrollcommand=scroll.set)
    listing.pack(side="left",fill="both",expand=True); scroll.pack(side="right",fill="y")
    visible=[]
    def refresh(*_):
        listing.delete(0,"end"); visible.clear()
        term=search.get().strip().casefold()
        for chain in chains:
            if term in chain.get("name","").casefold():
                visible.append(chain); listing.insert("end",f'{chain.get("name")}  ·  {chain.get("business_count",0)} negocios')
    search.trace_add("write",refresh); refresh()
    def choose():
        selection=listing.curselection()
        if not selection:
            messagebox.showwarning("Cadena","Selecciona una cadena de la lista.",parent=win); return
        result["chain"]=visible[selection[0]]; win.destroy()
    def create():
        name=simpledialog.askstring("Crear cadena","Nombre de la nueva cadena:",parent=win)
        if not name or len(name.strip())<2:return
        password=simpledialog.askstring("Contraseña de la cadena","Contraseña que protegerá esta cadena:",show="*",parent=win)
        if not password:return
        confirm=simpledialog.askstring("Confirmar contraseña","Repite la contraseña de la cadena:",show="*",parent=win)
        if password!=confirm:
            messagebox.showerror("Contraseña","Las contraseñas no coinciden.",parent=win); return
        try:
            data=_request("/api/desktop/provision/chains",activation,"POST",{"name":name.strip(),"password":password})
            result["chain"]={"id":data["chain_id"],"name":data["chain_name"],"code":data.get("chain_code")}
            win.destroy()
        except Exception as exc: messagebox.showerror("No se pudo crear la cadena",str(exc),parent=win)
    actions=tk.Frame(win); actions.pack(fill="x",padx=18,pady=(0,16))
    tk.Button(actions,text="Usar cadena seleccionada",command=choose).pack(side="left")
    tk.Button(actions,text="Crear nueva cadena",command=create).pack(side="right")
    win.protocol("WM_DELETE_WINDOW",lambda:win.destroy()); root.wait_window(win)
    return result["chain"]

def run_setup_wizard(license_endpoint, activate_license):
    import tkinter as tk
    from tkinter import simpledialog, messagebox, filedialog
    root=tk.Tk(); root.withdraw()
    try:
        license_value=simpledialog.askstring("Activar 240 Control System","Introduce la licencia general de instalación:",show="*",parent=root)
        if not license_value or not license_value.strip(): raise RuntimeError("Debes introducir la licencia general.")
        activation=activate_license(license_value.strip(),license_endpoint)
        license_value=None
        messagebox.showinfo("Licencia verificada","La licencia fue verificada por el servidor.",parent=root)

        response=_request("/api/desktop/provision/chains",activation)
        chains=response.get("chains",[])
        chain=_choose_chain(root,chains,activation)
        if not chain: raise RuntimeError("No se seleccionó ni creó una cadena.")

        business_name=simpledialog.askstring("Crear negocio","Nombre del negocio:",parent=root)
        if not business_name or len(business_name.strip())<2: raise RuntimeError("Debes introducir el nombre del negocio.")
        local_password=simpledialog.askstring("Contraseña local del negocio","Contraseña local para acceder a este negocio:",show="*",parent=root)
        if not local_password: raise RuntimeError("Debes introducir la contraseña local del negocio.")
        confirm=simpledialog.askstring("Confirmar contraseña local","Repite la contraseña local:",show="*",parent=root)
        if local_password!=confirm: raise RuntimeError("Las contraseñas locales no coinciden.")

        cab=filedialog.askopenfilename(parent=root,title="Selecciona el data.CAB original de OptimaVentas",
            filetypes=[("Base Access","*.CAB *.mdb"),("Todos los archivos","*.*")])
        if not cab: raise RuntimeError("No seleccionaste el data.CAB.")
        created=_request("/api/desktop/provision/business",activation,"POST",{
            "chain_id":chain["id"],"name":business_name.strip(),"local_password":local_password
        })
        if not created.get("success") or not created.get("sync_token"):
            raise RuntimeError("El servidor no creó el negocio y su sincronización automática.")
        messagebox.showinfo("Negocio creado",
            f'Negocio: {created.get("business_name",business_name)}\nCadena: {created.get("chain_name",chain.get("name"))}\n\nEl servidor creó la ramificación privada y vinculó la sincronización. Se iniciará la primera carga de data.CAB.',
            parent=root)
        return {
            "cab":cab,
            "endpoint":"https://mpejkdzuofwsbdjitonr.supabase.co/functions/v1/cs240-api?path=%2Fapi%2Fdesktop%2Fsync",
            "token":created["sync_token"],
            "activation_token":activation,
            "last_sha256":"",
            "business_id":created["business_id"],
            "chain_id":created["chain_id"],
            "business_name":created.get("business_name",business_name.strip()),
        }
    finally:
        root.destroy()

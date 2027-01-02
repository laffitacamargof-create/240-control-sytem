/*
 * 240 Control System - Instalador de escritorio Windows x64.
 *
 * Reemplaza al instalador Inno Setup anterior: el cargador de Inno Setup
 * es siempre de 32 bits, lo que impide ejecutarlo en entornos sin soporte
 * de 32 bits (p. ej. Wine de 64 bits sin WoW64). Este instalador es un
 * ejecutable nativo de 64 bits de principio a fin y conserva el flujo:
 *
 *   1. Asistente de alta (licencia -> establecimiento del negocio -> negocio -> data.CAB)
 *      o, en modo silencioso, validacion de la configuracion DPAPI.
 *   2. Instalacion por usuario en %LOCALAPPDATA%\Programs\ControlSystem240.
 *   3. Accesos directos, registro de desinstalacion y unins000.exe.
 *   4. install.ps1 (tareas programadas) solo en instalacion interactiva,
 *      igual que el instalador anterior (skipifsilent).
 *
 * Acepta las banderas silenciosas que ya usa update.ps1:
 *   /VERYSILENT /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS
 * Desinstalacion: /uninstall (o ejecutar unins000.exe).
 *
 * La carga util viaja como recursos RCDATA (ver build-installer.ps1 /
 * build-installer.sh, que generan payload.rc).
 */
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <shlobj.h>
#include <objbase.h>
#include <shellapi.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#ifndef CS240_VERSION
#define CS240_VERSION L"0.3.8"
#endif

#define RES_AGENT     101
#define RES_MANAGER   102
#define RES_ONBOARD   103
#define RES_INSTALL   104
#define RES_UPDATE    105
#define RES_RUNSYNC   106
#define RES_RECONF    107
#define RES_VERSION   108

#define APP_NAME      L"240 Control System"
#define INSTALL_SUB   L"Programs\\ControlSystem240"
#define CONFIG_SUB    L"ControlSystem240"
#define UNINSTALL_KEY L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\ControlSystem240"

static int g_silent = 0;
static int g_suppress = 0;
static int g_close_apps = 0;
static int g_uninstall = 0;
static HWND g_hwnd = NULL;
static HWND g_status = NULL;
static HWND g_button = NULL;
static volatile LONG g_done = 0;
static int g_result = 1;

#define WM_APP_STATUS (WM_APP + 1)
#define WM_APP_DONE   (WM_APP + 2)

/* ---------- utilidades de rutas y archivos ---------- */

static void join_path(WCHAR *out, size_t cap, const WCHAR *a, const WCHAR *b)
{
    _snwprintf(out, cap, L"%s\\%s", a, b);
    out[cap - 1] = L'\0';
}

static int local_appdata(WCHAR *out, size_t cap)
{
    DWORD n = GetEnvironmentVariableW(L"LOCALAPPDATA", out, (DWORD)cap);
    if (n > 0 && n < cap) return 1;
    return SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_LOCAL_APPDATA, NULL, 0, out));
}

static int install_root(WCHAR *out, size_t cap)
{
    WCHAR base[MAX_PATH];
    if (!local_appdata(base, MAX_PATH)) return 0;
    join_path(out, cap, base, INSTALL_SUB);
    return 1;
}

static int config_root(WCHAR *out, size_t cap)
{
    WCHAR base[MAX_PATH];
    if (!local_appdata(base, MAX_PATH)) return 0;
    join_path(out, cap, base, CONFIG_SUB);
    return 1;
}

static int make_dirs(const WCHAR *path)
{
    WCHAR tmp[MAX_PATH];
    size_t len = wcslen(path);
    if (len >= MAX_PATH) return 0;
    wcscpy(tmp, path);
    for (size_t i = 3; i <= len; i++) {
        if (tmp[i] == L'\\' || tmp[i] == L'\0') {
            WCHAR save = tmp[i];
            tmp[i] = L'\0';
            if (!CreateDirectoryW(tmp, NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
                return 0;
            tmp[i] = save;
        }
    }
    return 1;
}

static int extract_resource(int id, const WCHAR *dest)
{
    HRSRC res = FindResourceW(NULL, MAKEINTRESOURCEW(id), RT_RCDATA);
    if (!res) return 0;
    HGLOBAL loaded = LoadResource(NULL, res);
    if (!loaded) return 0;
    DWORD size = SizeofResource(NULL, res);
    const void *data = LockResource(loaded);
    if (!data) return 0;
    HANDLE file = CreateFileW(dest, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return 0;
    DWORD written = 0;
    int ok = WriteFile(file, data, size, &written, NULL) && written == size;
    CloseHandle(file);
    return ok;
}

static int delete_tree(const WCHAR *path)
{
    WCHAR pattern[MAX_PATH];
    join_path(pattern, MAX_PATH, path, L"*");
    WIN32_FIND_DATAW fd;
    HANDLE find = FindFirstFileW(pattern, &fd);
    if (find != INVALID_HANDLE_VALUE) {
        do {
            if (wcscmp(fd.cFileName, L".") == 0 || wcscmp(fd.cFileName, L"..") == 0)
                continue;
            WCHAR child[MAX_PATH];
            join_path(child, MAX_PATH, path, fd.cFileName);
            if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
                delete_tree(child);
            else {
                SetFileAttributesW(child, FILE_ATTRIBUTE_NORMAL);
                DeleteFileW(child);
            }
        } while (FindNextFileW(find, &fd));
        FindClose(find);
    }
    return RemoveDirectoryW(path);
}

/* ---------- procesos ---------- */

static int run_wait(WCHAR *cmdline, int hidden)
{
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    memset(&si, 0, sizeof(si));
    si.cb = sizeof(si);
    if (hidden) {
        si.dwFlags = STARTF_USESHOWWINDOW;
        si.wShowWindow = SW_HIDE;
    }
    memset(&pi, 0, sizeof(pi));
    if (!CreateProcessW(NULL, cmdline, NULL, NULL, FALSE,
                        hidden ? CREATE_NO_WINDOW : 0,
                        NULL, NULL, &si, &pi))
        return -1;
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return (int)code;
}

static void close_running_apps(void)
{
    static const WCHAR *names[] = {
        L"ControlSystem240.exe", L"ControlSystem240Manager.exe"
    };
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) return;
    PROCESSENTRY32W entry;
    entry.dwSize = sizeof(entry);
    DWORD self = GetCurrentProcessId();
    if (Process32FirstW(snap, &entry)) {
        do {
            if (entry.th32ProcessID == self) continue;
            for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
                if (_wcsicmp(entry.szExeFile, names[i]) == 0) {
                    HANDLE proc = OpenProcess(PROCESS_TERMINATE, FALSE,
                                              entry.th32ProcessID);
                    if (proc) {
                        TerminateProcess(proc, 0);
                        CloseHandle(proc);
                    }
                }
            }
        } while (Process32NextW(snap, &entry));
    }
    CloseHandle(snap);
    Sleep(300);
}

/* El residente lo lanza la tarea programada (powershell -> exe --interval).
   Si solo se mata el exe, la tarea lo relanza (RestartCount) y vuelve a
   bloquear el archivo a reemplazar: hay que parar la tarea primero. */
static void stop_sync_tasks(void)
{
    WCHAR cmd[1024];
    _snwprintf(cmd, 1024, L"schtasks.exe /End /TN \"240 Control System - Desktop Sync\"");
    run_wait(cmd, 1);
    _snwprintf(cmd, 1024, L"schtasks.exe /End /TN \"240 Control System - Actualizaciones\"");
    run_wait(cmd, 1);
}

static void restart_sync_tasks(void)
{
    WCHAR cmd[1024];
    _snwprintf(cmd, 1024, L"schtasks.exe /Run /TN \"240 Control System - Desktop Sync\"");
    run_wait(cmd, 1);
}

/* Extraer con reintentos: parar tarea, cerrar residente y, si el destino
   sigue bloqueado, renombrar el ejecutable en marcha (Windows lo permite)
   y escribir el nuevo en su sitio. */
static int extract_with_retry(int id, const WCHAR *dest)
{
    for (int attempt = 0; attempt < 10; attempt++) {
        if (extract_resource(id, dest)) return 1;
        stop_sync_tasks();
        close_running_apps();
        WCHAR old_path[MAX_PATH];
        _snwprintf(old_path, MAX_PATH, L"%s.old-%lu", dest,
                   (unsigned long)GetCurrentProcessId());
        DeleteFileW(old_path);
        if (MoveFileW(dest, old_path) && extract_resource(id, dest)) {
            DeleteFileW(old_path);
            return 1;
        }
        Sleep(500);
    }
    return 0;
}

static void status(const WCHAR *text)
{
    if (g_hwnd && g_status)
        PostMessageW(g_hwnd, WM_APP_STATUS, 0, (LPARAM)_wcsdup(text));
}

static void fail_msg(const WCHAR *text)
{
    if (!g_suppress && !g_silent)
        MessageBoxW(g_hwnd, text, APP_NAME, MB_OK | MB_ICONERROR);
    else if (!g_suppress)
        MessageBoxW(NULL, text, APP_NAME, MB_OK | MB_ICONERROR);
}

/* ---------- accesos directos ---------- */

static int make_shortcut(const WCHAR *link_path, const WCHAR *target,
                         const WCHAR *args, const WCHAR *workdir)
{
    IShellLinkW *link = NULL;
    HRESULT hr = CoCreateInstance(&CLSID_ShellLink, NULL, CLSCTX_INPROC_SERVER,
                                  &IID_IShellLinkW, (void **)&link);
    if (FAILED(hr)) return 0;
    link->lpVtbl->SetPath(link, target);
    if (args) link->lpVtbl->SetArguments(link, args);
    if (workdir) link->lpVtbl->SetWorkingDirectory(link, workdir);
    link->lpVtbl->SetIconLocation(link, target, 0);
    IPersistFile *persist = NULL;
    hr = link->lpVtbl->QueryInterface(link, &IID_IPersistFile, (void **)&persist);
    int ok = 0;
    if (SUCCEEDED(hr)) {
        ok = SUCCEEDED(persist->lpVtbl->Save(persist, link_path, TRUE));
        persist->lpVtbl->Release(persist);
    }
    link->lpVtbl->Release(link);
    return ok;
}

static void create_shortcuts(const WCHAR *root)
{
    WCHAR programs[MAX_PATH], desktop[MAX_PATH], folder[MAX_PATH], link[MAX_PATH];
    WCHAR manager[MAX_PATH], powershell[MAX_PATH], args[1024];
    join_path(manager, MAX_PATH, root, L"ControlSystem240Manager.exe");
    GetSystemDirectoryW(powershell, MAX_PATH);
    wcscat(powershell, L"\\WindowsPowerShell\\v1.0\\powershell.exe");

    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_PROGRAMS, NULL, 0, programs))) {
        join_path(folder, MAX_PATH, programs, APP_NAME);
        make_dirs(folder);
        join_path(link, MAX_PATH, folder, L"Administrador de escritorio.lnk");
        make_shortcut(link, manager, NULL, root);
        _snwprintf(args, 1024, L"-NoProfile -ExecutionPolicy Bypass -File \"%s\\reconfigure.ps1\"", root);
        join_path(link, MAX_PATH, folder, L"Reconfigurar sincronizacion.lnk");
        make_shortcut(link, powershell, args, root);
        /* Sin acceso de sincronizacion manual: es automatica. Se retira
           el acceso de versiones anteriores si existiera. */
        join_path(link, MAX_PATH, folder, L"Sincronizar ahora.lnk");
        DeleteFileW(link);
        _snwprintf(args, 1024, L"-NoProfile -ExecutionPolicy Bypass -File \"%s\\update.ps1\"", root);
        join_path(link, MAX_PATH, folder, L"Buscar actualizaciones.lnk");
        make_shortcut(link, powershell, args, root);
    }
    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_DESKTOPDIRECTORY, NULL, 0, desktop))) {
        join_path(link, MAX_PATH, desktop, L"240 Control System.lnk");
        make_shortcut(link, manager, NULL, root);
    }
}

static void remove_shortcuts(void)
{
    WCHAR programs[MAX_PATH], desktop[MAX_PATH], folder[MAX_PATH], link[MAX_PATH];
    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_PROGRAMS, NULL, 0, programs))) {
        join_path(folder, MAX_PATH, programs, APP_NAME);
        delete_tree(folder);
    }
    if (SUCCEEDED(SHGetFolderPathW(NULL, CSIDL_DESKTOPDIRECTORY, NULL, 0, desktop))) {
        join_path(link, MAX_PATH, desktop, L"240 Control System.lnk");
        DeleteFileW(link);
        /* Wine expone el acceso como .desktop; en Windows es .lnk. */
        join_path(link, MAX_PATH, desktop, L"240 Control System.desktop");
        DeleteFileW(link);
    }
}

/* ---------- registro de desinstalacion ---------- */

static void write_uninstall_registry(const WCHAR *root)
{
    HKEY key;
    if (RegCreateKeyExW(HKEY_CURRENT_USER, UNINSTALL_KEY, 0, NULL, 0,
                        KEY_WRITE, NULL, &key, NULL) != ERROR_SUCCESS)
        return;
    WCHAR value[MAX_PATH + 64];
    RegSetValueExW(key, L"DisplayName", 0, REG_SZ,
                   (const BYTE *)APP_NAME, (DWORD)((wcslen(APP_NAME) + 1) * sizeof(WCHAR)));
    RegSetValueExW(key, L"DisplayVersion", 0, REG_SZ,
                   (const BYTE *)CS240_VERSION,
                   (DWORD)((wcslen(CS240_VERSION) + 1) * sizeof(WCHAR)));
    RegSetValueExW(key, L"Publisher", 0, REG_SZ,
                   (const BYTE *)APP_NAME, (DWORD)((wcslen(APP_NAME) + 1) * sizeof(WCHAR)));
    RegSetValueExW(key, L"InstallLocation", 0, REG_SZ,
                   (const BYTE *)root, (DWORD)((wcslen(root) + 1) * sizeof(WCHAR)));
    _snwprintf(value, MAX_PATH + 64, L"\"%s\\unins000.exe\" /uninstall", root);
    RegSetValueExW(key, L"UninstallString", 0, REG_SZ,
                   (const BYTE *)value, (DWORD)((wcslen(value) + 1) * sizeof(WCHAR)));
    _snwprintf(value, MAX_PATH + 64,
               L"\"%s\\unins000.exe\" /uninstall /VERYSILENT /SUPPRESSMSGBOXES /NORESTART", root);
    RegSetValueExW(key, L"QuietUninstallString", 0, REG_SZ,
                   (const BYTE *)value, (DWORD)((wcslen(value) + 1) * sizeof(WCHAR)));
    _snwprintf(value, MAX_PATH + 64, L"%s\\ControlSystem240.exe", root);
    RegSetValueExW(key, L"DisplayIcon", 0, REG_SZ,
                   (const BYTE *)value, (DWORD)((wcslen(value) + 1) * sizeof(WCHAR)));
    DWORD one = 1;
    RegSetValueExW(key, L"NoModify", 0, REG_DWORD, (const BYTE *)&one, sizeof(one));
    RegSetValueExW(key, L"NoRepair", 0, REG_DWORD, (const BYTE *)&one, sizeof(one));
    RegCloseKey(key);
}

/* ---------- instalacion ---------- */

struct payload_file { int id; const WCHAR *name; };
static const struct payload_file PAYLOAD[] = {
    { RES_AGENT,   L"ControlSystem240.exe" },
    { RES_MANAGER, L"ControlSystem240Manager.exe" },
    { RES_INSTALL, L"install.ps1" },
    { RES_UPDATE,  L"update.ps1" },
    { RES_RUNSYNC, L"run-sync.ps1" },
    { RES_RECONF,  L"reconfigure.ps1" },
    { RES_VERSION, L"version.txt" },
};

static int do_install(void)
{
    WCHAR root[MAX_PATH], temp[MAX_PATH], onboarding[MAX_PATH], cmd[2048];
    if (!install_root(root, MAX_PATH)) return 1;
    GetTempPathW(MAX_PATH, temp);
    _snwprintf(onboarding, MAX_PATH, L"%scs240-onboarding-%lu.exe",
               temp, (unsigned long)GetCurrentProcessId());

    /* 0. Parar residente/tarea ANTES del alta: si la escritura fuera a
       fallar por archivo bloqueado, no se crea negocio/establecimiento
       en el servidor para una instalacion que no termina. */
    status(L"Cerrando el sincronizador anterior…");
    stop_sync_tasks();
    close_running_apps();

    /* 1. Alta previa / validacion de configuracion (como InitializeSetup). */
    status(g_silent ? L"Validando la configuración existente…"
                    : L"Completa la configuración previa para continuar…");
    if (!extract_resource(RES_ONBOARD, onboarding)) {
        restart_sync_tasks();
        fail_msg(L"No se pudo extraer el asistente de configuración.");
        return 1;
    }
    if (g_silent)
        _snwprintf(cmd, 2048, L"\"%s\" --validate-config", onboarding);
    else
        _snwprintf(cmd, 2048, L"\"%s\"", onboarding);
    int code = run_wait(cmd, g_silent);
    DeleteFileW(onboarding);
    if (code != 0) {
        restart_sync_tasks();
        fail_msg(g_silent
            ? L"La instalación silenciosa requiere una configuración DPAPI válida, con tokens de sincronización."
            : L"No se completó la verificación del servidor. No se instalará el programa.");
        return 1;
    }

    /* 2. Cerrar aplicaciones en ejecucion siempre (tambien interactivo:
       el residente anterior bloqueaba ControlSystem240.exe). */
    (void)g_close_apps;
    stop_sync_tasks();
    close_running_apps();

    /* 3. Extraer la carga util. */
    status(L"Instalando archivos…");
    if (!make_dirs(root)) {
        fail_msg(L"No se pudo crear la carpeta de instalación.");
        return 1;
    }
    for (size_t i = 0; i < sizeof(PAYLOAD) / sizeof(PAYLOAD[0]); i++) {
        WCHAR dest[MAX_PATH];
        join_path(dest, MAX_PATH, root, PAYLOAD[i].name);
        if (!extract_with_retry(PAYLOAD[i].id, dest)) {
            restart_sync_tasks();
            fail_msg(L"No se pudo escribir un archivo de la instalación "
                     L"tras cerrar el sincronizador y reintentar.");
            return 1;
        }
    }

    /* 4. Desinstalador: copia de este mismo ejecutable. */
    WCHAR self[MAX_PATH], unins[MAX_PATH];
    GetModuleFileNameW(NULL, self, MAX_PATH);
    join_path(unins, MAX_PATH, root, L"unins000.exe");
    if (_wcsicmp(self, unins) != 0)
        CopyFileW(self, unins, FALSE);

    write_uninstall_registry(root);
    CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    create_shortcuts(root);
    CoUninitialize();

    /* 5. Tareas programadas siempre, tambien en autoactualizacion
       silenciosa: registra/actualiza tareas, primera sincronizacion y
       residente rearrancado sin repetir el alta (persistencia). En
       silencio no se arranca el chequeo de actualizaciones (lo esta
       haciendo el actualizador que nos lanzo). */
    {
        status(L"Configurando sincronización segura…");
        _snwprintf(cmd, 2048,
                   g_silent
                     ? L"powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%s\\install.ps1\" -SkipUpdateCheckStart"
                     : L"powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%s\\install.ps1\"",
                   root);
        code = run_wait(cmd, g_silent);
        if (code == 2) {
            /* Instalado y residente arrancado; la primera sincronizacion
               aun no confirmo (conexion/base abierta): reintentara solo. */
            status(L"Instalado. Primera sincronización pendiente: el residente reintentará solo.");
            return 0;
        }
        if (code != 0) {
            fail_msg(L"El programa se instaló, pero no se pudieron registrar "
                     L"las tareas programadas de sincronización.");
            return 1;
        }
        status(L"Instalación completada y primera sincronización verificada.");
    }
    status(L"Instalación completada.");
    return 0;
}

/* ---------- desinstalacion ---------- */

/* Borrar con reintentos: si el residente relanzado por la tarea aun
   bloquea el exe, renombrarlo (Windows lo permite en marcha) para que
   la ruta instalada desaparezca ya; el .old se limpia diferido. */
static void delete_with_retry(const WCHAR *dest)
{
    for (int attempt = 0; attempt < 10; attempt++) {
        if (DeleteFileW(dest) || GetLastError() == ERROR_FILE_NOT_FOUND)
            return;
        stop_sync_tasks();
        close_running_apps();
        WCHAR old_path[MAX_PATH];
        _snwprintf(old_path, MAX_PATH, L"%s.old-%lu", dest,
                   (unsigned long)GetCurrentProcessId());
        DeleteFileW(old_path);
        if (MoveFileW(dest, old_path)) {
            DeleteFileW(old_path);
            return;
        }
        Sleep(500);
    }
}

static int do_uninstall(void)
{
    WCHAR root[MAX_PATH], config[MAX_PATH], cmd[2048];
    if (!install_root(root, MAX_PATH)) return 1;
    config_root(config, MAX_PATH);

    if (!g_silent && !g_suppress) {
        if (MessageBoxW(NULL, L"¿Desinstalar 240 Control System?\n"
                              L"El archivo data.CAB nunca se modifica ni se elimina.",
                        APP_NAME, MB_YESNO | MB_ICONQUESTION) != IDYES)
            return 1;
    }
    /* Parar las tareas ANTES de cerrar el residente: si no, la tarea
       (RestartCount) lo relanza, bloquea ControlSystem240.exe y el
       desinstalador lo deja atras (fallo del smoke en Actions). */
    stop_sync_tasks();
    close_running_apps();
    _snwprintf(cmd, 2048,
        L"powershell.exe -NoProfile -Command \""
        L"Unregister-ScheduledTask -TaskName '240 Control System - Desktop Sync' -Confirm:$false -ErrorAction SilentlyContinue; "
        L"Unregister-ScheduledTask -TaskName '240 Control System - Actualizaciones' -Confirm:$false -ErrorAction SilentlyContinue\"");
    run_wait(cmd, 1);
    stop_sync_tasks();
    close_running_apps();
    CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    remove_shortcuts();
    CoUninitialize();
    RegDeleteTreeW(HKEY_CURRENT_USER, UNINSTALL_KEY);
    delete_tree(config);

    /* Borrar la carpeta de instalacion; el propio unins000.exe se borra
       con un proceso auxiliar diferido. */
    WCHAR self[MAX_PATH];
    GetModuleFileNameW(NULL, self, MAX_PATH);
    for (size_t i = 0; i < sizeof(PAYLOAD) / sizeof(PAYLOAD[0]); i++) {
        WCHAR dest[MAX_PATH];
        join_path(dest, MAX_PATH, root, PAYLOAD[i].name);
        delete_with_retry(dest);
    }
    WCHAR unins[MAX_PATH];
    join_path(unins, MAX_PATH, root, L"unins000.exe");
    const WCHAR *self_base = wcsrchr(self, L'\\');
    self_base = self_base ? self_base + 1 : self;
    if (_wcsicmp(self, unins) == 0 || _wcsicmp(self_base, L"unins000.exe") == 0) {
        /* Renombrar el ejecutable en marcha permite borrarlo al salir. */
        WCHAR old_path[MAX_PATH];
        join_path(old_path, MAX_PATH, root, L"unins000.old");
        DeleteFileW(old_path);
        MoveFileW(unins, old_path);
        _snwprintf(cmd, 2048,
                   L"cmd.exe /c ping -n 3 127.0.0.1 >nul & del /q \"%s\" & del /q \"%s\\unins000.old\" & del /q \"%s\\*.old-*\" & rmdir \"%s\"",
                   unins, root, root, root);
        STARTUPINFOW si;
        PROCESS_INFORMATION pi;
        memset(&si, 0, sizeof(si));
        si.cb = sizeof(si);
        si.dwFlags = STARTF_USESHOWWINDOW;
        si.wShowWindow = SW_HIDE;
        memset(&pi, 0, sizeof(pi));
        if (CreateProcessW(NULL, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW,
                           NULL, NULL, &si, &pi)) {
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
        }
    } else {
        DeleteFileW(unins);
        RemoveDirectoryW(root);
    }
    return 0;
}

/* ---------- ventana del instalador ---------- */

static DWORD WINAPI install_thread(void *unused)
{
    (void)unused;
    g_result = do_install();
    InterlockedExchange(&g_done, 1);
    if (g_hwnd) PostMessageW(g_hwnd, WM_APP_DONE, 0, 0);
    return 0;
}

static LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case WM_CREATE: {
        HFONT font = (HFONT)GetStockObject(DEFAULT_GUI_FONT);
        HWND title = CreateWindowW(L"STATIC", L"240 Control System",
            WS_CHILD | WS_VISIBLE, 24, 20, 460, 28, hwnd, NULL, NULL, NULL);
        SendMessageW(title, WM_SETFONT, (WPARAM)font, TRUE);
        WCHAR text[512];
        _snwprintf(text, 512,
            L"Instalador del sincronizador de escritorio (versión %s, 64 bits).\n\n"
            L"Al pulsar Instalar se abrirá el asistente en 3 pantallas:\n"
            L"1) Licencia general.  2) Establecimiento del negocio, data.CAB (sin contraseña local).\n"
            L"3) Escoger un negocio existente o crear uno nuevo y relacionarlo.\n"
            L"Después se instalará el programa "
            L"en tu perfil de usuario, sin permisos de administrador.\n\n"
            L"El sincronizador nunca modifica ni sustituye tu data.CAB original.",
            CS240_VERSION);
        HWND body = CreateWindowW(L"STATIC", text,
            WS_CHILD | WS_VISIBLE, 24, 56, 460, 120, hwnd, NULL, NULL, NULL);
        SendMessageW(body, WM_SETFONT, (WPARAM)font, TRUE);
        g_status = CreateWindowW(L"STATIC", L"Pulsa Instalar para comenzar.",
            WS_CHILD | WS_VISIBLE, 24, 190, 460, 40, hwnd, NULL, NULL, NULL);
        SendMessageW(g_status, WM_SETFONT, (WPARAM)font, TRUE);
        g_button = CreateWindowW(L"BUTTON", L"Instalar",
            WS_CHILD | WS_VISIBLE | BS_DEFPUSHBUTTON, 356, 250, 128, 34,
            hwnd, (HMENU)1, NULL, NULL);
        SendMessageW(g_button, WM_SETFONT, (WPARAM)font, TRUE);
        HWND cancel = CreateWindowW(L"BUTTON", L"Cancelar",
            WS_CHILD | WS_VISIBLE, 216, 250, 128, 34,
            hwnd, (HMENU)2, NULL, NULL);
        SendMessageW(cancel, WM_SETFONT, (WPARAM)font, TRUE);
        return 0;
    }
    case WM_COMMAND:
        if (LOWORD(wp) == 1) {
            if (g_done) {
                DestroyWindow(hwnd);
            } else {
                EnableWindow(g_button, FALSE);
                SetWindowTextW(g_button, L"Instalando…");
                CreateThread(NULL, 0, install_thread, NULL, 0, NULL);
            }
        } else if (LOWORD(wp) == 2 && !g_done) {
            DestroyWindow(hwnd);
        }
        return 0;
    case WM_APP_STATUS: {
        WCHAR *text = (WCHAR *)lp;
        if (g_status && text) SetWindowTextW(g_status, text);
        free(text);
        return 0;
    }
    case WM_APP_DONE:
        EnableWindow(g_button, TRUE);
        SetWindowTextW(g_button, L"Cerrar");
        if (g_status)
            SetWindowTextW(g_status, g_result == 0
                ? L"Instalación completada. Ya puedes abrir el Administrador de escritorio."
                : L"La instalación no se completó.");
        return 0;
    case WM_DESTROY:
        PostQuitMessage(g_result);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static int run_gui(HINSTANCE instance)
{
    WNDCLASSW wc;
    memset(&wc, 0, sizeof(wc));
    wc.lpfnWndProc = wnd_proc;
    wc.hInstance = instance;
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    wc.lpszClassName = L"CS240SetupWindow";
    wc.hIcon = LoadIconW(instance, MAKEINTRESOURCEW(1));
    RegisterClassW(&wc);
    g_hwnd = CreateWindowW(wc.lpszClassName, L"240 Control System — Instalación",
        WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX,
        CW_USEDEFAULT, CW_USEDEFAULT, 532, 340,
        NULL, NULL, instance, NULL);
    if (!g_hwnd) return 1;
    ShowWindow(g_hwnd, SW_SHOW);
    UpdateWindow(g_hwnd);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return (int)msg.wParam;
}

/* ---------- entrada ---------- */

static int arg_is(const WCHAR *arg, const WCHAR *name)
{
    return _wcsicmp(arg, name) == 0;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE prev, PWSTR cmdline, int show)
{
    (void)prev; (void)cmdline; (void)show;
    SetProcessDPIAware();
    int argc = 0;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    for (int i = 1; i < argc; i++) {
        if (arg_is(argv[i], L"/VERYSILENT") || arg_is(argv[i], L"/SILENT") ||
            arg_is(argv[i], L"--silent"))
            g_silent = 1;
        else if (arg_is(argv[i], L"/SUPPRESSMSGBOXES"))
            g_suppress = 1;
        else if (arg_is(argv[i], L"/CLOSEAPPLICATIONS"))
            g_close_apps = 1;
        else if (arg_is(argv[i], L"/uninstall") || arg_is(argv[i], L"--uninstall"))
            g_uninstall = 1;
        /* /NORESTART y desconocidas: se ignoran, como hacia Inno. */
    }
    if (!g_uninstall && argc > 0) {
        const WCHAR *base = wcsrchr(argv[0], L'\\');
        base = base ? base + 1 : argv[0];
        if (_wcsicmp(base, L"unins000.exe") == 0) g_uninstall = 1;
    }
    if (g_uninstall) return do_uninstall();
    if (g_silent) return do_install();
    return run_gui(instance);
}

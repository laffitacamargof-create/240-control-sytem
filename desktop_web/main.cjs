const { app, BrowserWindow, shell, dialog } = require("electron");

const APP_URL = "https://240-control-sytem-git-feat-android-rel-c1ca37-control-system240.vercel.app/";
const TRUSTED_HOSTS = new Set([
  "240-control-sytem-git-feat-android-rel-c1ca37-control-system240.vercel.app"
]);

let mainWindow;

function isTrusted(rawUrl) {
  try {
    const url = new URL(rawUrl);
    return url.protocol === "https:" && TRUSTED_HOSTS.has(url.hostname);
  } catch {
    return false;
  }
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 940,
    minWidth: 960,
    minHeight: 640,
    show: false,
    autoHideMenuBar: true,
    title: "240 Control System",
    icon: require("path").join(__dirname, "..", "app.ico"),
    backgroundColor: "#081a30",
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
      allowRunningInsecureContent: false,
      webviewTag: false
    }
  });

  mainWindow.once("ready-to-show", () => mainWindow.show());
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (isTrusted(url)) {
      mainWindow.loadURL(url);
    } else {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });

  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (!isTrusted(url)) {
      event.preventDefault();
      shell.openExternal(url);
    }
  });

  mainWindow.webContents.on("render-process-gone", async () => {
    const choice = await dialog.showMessageBox(mainWindow, {
      type: "warning",
      buttons: ["Recargar", "Cerrar"],
      defaultId: 0,
      message: "La interfaz web dejó de responder.",
      detail: "No se han guardado datos localmente. Puedes volver a cargar la plataforma."
    });
    if (choice.response === 0) mainWindow.loadURL(APP_URL);
    else app.quit();
  });

  mainWindow.loadURL(APP_URL);
  mainWindow.on("closed", () => { mainWindow = null; });
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

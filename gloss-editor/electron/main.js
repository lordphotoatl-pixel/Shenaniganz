// Gloss - Shenaniganz photo editor (Electron shell)
const { app, BrowserWindow, shell } = require('electron');
const path = require('path');

let mainWindow = null;

function createWindow() {
  const win = new BrowserWindow({
    width: 1360,
    height: 860,
    minWidth: 1000,
    minHeight: 640,
    backgroundColor: '#15161a',
    title: 'Gloss',
    frame: false,
    titleBarStyle: 'hidden',
    titleBarOverlay: { color: '#141519', symbolColor: '#cfd2d8', height: 34 },
    icon: path.join(__dirname, '..', 'resources',
      process.platform === 'win32' ? 'gloss.ico' : 'gloss.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
      devTools: !app.isPackaged,
    },
    show: false,
  });

  win.once('ready-to-show', () => win.show());
  win.webContents.once('did-finish-load', () => win.show());

  // open external links in the system browser, never in-app
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) shell.openExternal(url).catch(() => {});
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e, url) => {
    if (!url.startsWith('file://')) { e.preventDefault(); shell.openExternal(url).catch(() => {}); }
  });

  win.loadFile(path.join(__dirname, '..', 'index.html'))
    .catch((err) => { console.error('loadFile failed', err); win.show(); });

  mainWindow = win;
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });

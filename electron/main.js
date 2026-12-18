// LabScan desktop shell (Electron).
// Serves the app from a private, secure "app://" origin so the camera, IndexedDB
// (training log, unfinished counts) and fonts work fully offline with no browser prompts.
const { app, BrowserWindow, protocol, net, session, ipcMain, dialog, shell, Menu } = require('electron');
const path = require('path');
const fs = require('fs');
const { pathToFileURL } = require('url');

const APP_DIR = path.join(__dirname, '..', 'app');
const ORIGIN = 'app://labscan';

protocol.registerSchemesAsPrivileged([
  { scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true } }
]);

// One window only: a second launch focuses the running app.
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    const w = BrowserWindow.getAllWindows()[0];
    if (w) { if (w.isMinimized()) w.restore(); w.focus(); }
  });
}

function resolveAppFile(urlStr) {
  const u = new URL(urlStr);
  let rel = decodeURIComponent(u.pathname);
  if (rel === '/' || rel === '') rel = '/index.html';
  const file = path.normalize(path.join(APP_DIR, rel));
  if (file !== APP_DIR && !file.startsWith(APP_DIR + path.sep)) return null; // no path traversal out of the app folder
  return file;
}

function defaultSaveDir() {
  const dir = path.join(app.getPath('documents'), 'LabScan');
  try { fs.mkdirSync(dir, { recursive: true }); } catch (_) {}
  return dir;
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 640,
    title: 'LabScan',
    backgroundColor: '#ffffff',
    icon: path.join(APP_DIR, 'icon-512.png'),
    autoHideMenuBar: true,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false
    }
  });
  win.once('ready-to-show', () => { win.maximize(); win.show(); });

  // Never navigate away from the app; open outside links in the system browser.
  win.webContents.on('will-navigate', (e, url) => {
    if (!url.startsWith(ORIGIN)) { e.preventDefault(); if (/^https?:/.test(url)) shell.openExternal(url); }
  });
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });

  win.loadURL(ORIGIN + '/index.html');
  return win;
}

app.whenReady().then(() => {
  protocol.handle('app', req => {
    const file = resolveAppFile(req.url);
    if (!file || !fs.existsSync(file)) return new Response('Not found', { status: 404 });
    return net.fetch(pathToFileURL(file).toString());
  });

  // Camera (and nothing else) is allowed, only for the app's own origin.
  const ses = session.defaultSession;
  ses.setPermissionRequestHandler((wc, permission, cb, details) => {
    const fromApp = (details.requestingUrl || wc.getURL()).startsWith(ORIGIN);
    if (!fromApp) return cb(false);
    if (permission === 'media') {
      const types = details.mediaTypes || [];
      return cb(types.length === 0 || types.every(t => t === 'video'));
    }
    cb(permission === 'clipboard-sanitized-write' || permission === 'fullscreen');
  });
  ses.setPermissionCheckHandler((wc, permission, origin) => {
    if (!String(origin || '').startsWith(ORIGIN)) return false;
    return permission === 'media' || permission === 'clipboard-sanitized-write' || permission === 'fullscreen';
  });
  ses.setDevicePermissionHandler(() => false);

  // Native "Save as" for exports, reports and datasets, defaulting to Documents/LabScan.
  ipcMain.handle('labscan:save', async (e, filename, data) => {
    try {
      const safe = String(filename || 'labscan-file').replace(/[\\/:*?"<>|]+/g, '_').slice(0, 180);
      const win = BrowserWindow.fromWebContents(e.sender);
      const ext = path.extname(safe).slice(1);
      const r = await dialog.showSaveDialog(win, {
        defaultPath: path.join(defaultSaveDir(), safe),
        filters: ext ? [{ name: ext.toUpperCase(), extensions: [ext] }, { name: 'All files', extensions: ['*'] }] : []
      });
      if (r.canceled || !r.filePath) return { ok: false, canceled: true };
      await fs.promises.writeFile(r.filePath, Buffer.from(data));
      return { ok: true, path: r.filePath };
    } catch (err) {
      return { ok: false, error: String(err && err.message || err) };
    }
  });
  ipcMain.handle('labscan:info', () => ({ version: app.getVersion(), platform: process.platform, noSandbox: process.env.LABSCAN_NO_SANDBOX === '1', appImage: !!process.env.APPIMAGE }));

  // Minimal menu: keeps standard shortcuts (copy/paste, zoom, full screen, quit).
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { role: 'fileMenu' },
    { role: 'editMenu' },
    { label: 'View', submenu: [{ role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { type: 'separator' }, { role: 'togglefullscreen' }, ...(app.isPackaged ? [] : [{ role: 'reload' }, { role: 'toggleDevTools' }])] },
    { role: 'windowMenu' }
  ]));

  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});

app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });

// Exposes only two narrow native calls to the page; no Node access in the renderer.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('labscan', {
  desktop: true,
  save: (filename, data) => ipcRenderer.invoke('labscan:save', String(filename), data),
  info: () => ipcRenderer.invoke('labscan:info')
});

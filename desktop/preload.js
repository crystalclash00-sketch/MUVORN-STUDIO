const { contextBridge } = require('electron');

contextBridge.exposeInMainWorld('muvornDesktop', {
  platform: process.platform,
});

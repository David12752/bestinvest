const { contextBridge } = require('electron');

contextBridge.exposeInMainWorld('bestInvestDesktop', {
  platform: process.platform,
  runtime: 'electron',
});

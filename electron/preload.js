const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('convertx', {
  getBackendStatus: () => ipcRenderer.invoke('get-backend-status'),
  onBackendStatus: (callback) => {
    ipcRenderer.on('backend-status', (_event, status) => callback(status))
  },
  openUploadsFolder: () => ipcRenderer.invoke('open-uploads-folder'),
  openProcessedFolder: () => ipcRenderer.invoke('open-processed-folder'),
  getVersion: () => '1.1.0',
  isDesktop: true,
})

// Case-schedule reminders: native Windows notifications + focus handling.
contextBridge.exposeInMainWorld('mizan', {
  notify: (payload) => ipcRenderer.send('mizan-notify', payload),
  onOpenSchedule: (callback) => {
    const listener = () => callback()
    ipcRenderer.on('mizan-open-schedule', listener)
    return () => ipcRenderer.removeListener('mizan-open-schedule', listener)
  },
  // Load the on-device model on demand and keep it alive while in use.
  ensureLlm: () => ipcRenderer.invoke('mizan-llm-start'),
  stopLlm: () => ipcRenderer.invoke('mizan-llm-stop'),
  touchLlm: () => ipcRenderer.send('mizan-llm-touch'),
})

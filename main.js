const { app, BrowserWindow, dialog, Menu, shell } = require('electron')
const path = require('path')
const { spawn } = require('child_process')
const http = require('http')

let mainWindow = null
let backendProcess = null
const BACKEND_PORT = 9876
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`

function getBackendPath() {
  const isDev = !app.isPackaged
  if (isDev) {
    return path.join(__dirname, '..', '..', 'backend-dist', 'convertx-server.exe')
  }
  return path.join(process.resourcesPath, 'backend', 'convertx-server.exe')
}

function getFrontendPath() {
  const isDev = !app.isPackaged
  if (isDev) {
    return path.join(__dirname, '..', '..', 'frontend-out')
  }
  return path.join(process.resourcesPath, 'frontend')
}

function getUploadsPath() {
  const userDataPath = app.getPath('userData')
  return path.join(userDataPath, 'uploads')
}

function getProcessedPath() {
  const userDataPath = app.getPath('userData')
  return path.join(userDataPath, 'processed')
}

function waitForServer(url, timeout = 30000) {
  return new Promise((resolve, reject) => {
    const startTime = Date.now()
    const check = () => {
      const req = http.get(url, (res) => {
        console.log(`Health check response: ${res.statusCode}`)
        resolve(true)
      })
      req.on('error', (err) => {
        const elapsed = Date.now() - startTime
        console.log(`Health check error (${elapsed}ms): ${err.code}`)
        if (elapsed > timeout) {
          reject(new Error('Backend server timeout'))
        } else {
          setTimeout(check, 500)
        }
      })
      req.end()
    }
    check()
  })
}

function startBackend() {
  const backendPath = getBackendPath()
  const uploadsPath = getUploadsPath()
  const processedPath = getProcessedPath()

  console.log(`Starting backend: ${backendPath}`)
  console.log(`Uploads: ${uploadsPath}`)
  console.log(`Processed: ${processedPath}`)
  const frontendPath = getFrontendPath()
  console.log(`PORT env: ${process.env.PORT}, IS_DESKTOP env: ${process.env.IS_DESKTOP}`)
  console.log(`Frontend path: ${frontendPath}`)

  backendProcess = spawn(backendPath, [], {
    env: {
      ...process.env,
      PORT: String(BACKEND_PORT),
      UPLOAD_DIR: uploadsPath,
      PROCESSED_DIR: processedPath,
      IS_DESKTOP: 'true',
      FRONTEND_DIR: frontendPath,
      DATABASE_URL: 'sqlite:///./data.db',
      REDIS_URL: '',
      SECRET_KEY: 'convertx-desktop-secret-key',
    },
    stdio: ['pipe', 'pipe', 'pipe'],
  })

  backendProcess.stdout.on('data', (data) => {
    console.log(`[backend] ${data}`)
  })

  backendProcess.stderr.on('data', (data) => {
    console.error(`[backend] ${data}`)
  })

  backendProcess.on('close', (code) => {
    console.log(`Backend exited with code ${code}`)
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('backend-status', { running: false, code })
    }
  })

  backendProcess.on('error', (err) => {
    console.error('Failed to start backend:', err)
    dialog.showErrorBox('Backend Error', `Failed to start the conversion engine:\n${err.message}`)
  })
}

function createWindow() {
  const { screen } = require('electron')
  const primaryDisplay = screen.getPrimaryDisplay()
  const { width: screenWidth, height: screenHeight } = primaryDisplay.workAreaSize

  const width = Math.min(1280, Math.round(screenWidth * 0.8))
  const height = Math.min(800, Math.round(screenHeight * 0.85))

  mainWindow = new BrowserWindow({
    width,
    height,
    minWidth: 900,
    minHeight: 600,
    icon: path.join(__dirname, 'icon.ico'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      webviewTag: false,
    },
    show: false,
    backgroundColor: '#f8fafc',
    titleBarStyle: 'default',
    autoHideMenuBar: true,
  })

  const menuTemplate = [
    {
      label: 'File',
      submenu: [
        { label: 'Open Uploads Folder', click: () => { shell.openPath(getUploadsPath()) } },
        { label: 'Open Processed Folder', click: () => { shell.openPath(getProcessedPath()) } },
        { type: 'separator' },
        { role: 'quit' },
      ],
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload' },
        { role: 'forceReload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { role: 'resetZoom' },
        { role: 'zoomIn' },
        { role: 'zoomOut' },
        { type: 'separator' },
        { role: 'togglefullscreen' },
      ],
    },
    {
      label: 'Help',
      submenu: [
        {
          label: 'About ConvertX',
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: 'About ConvertX',
              message: 'ConvertX v1.0.0',
              detail: 'All-in-One File Conversion Platform with Arabic OCR Support\n\nConvert, scan, enhance, and extract text from documents.\nSupports Arabic, English, French, Russian, Chinese, and 30+ languages.',
            })
          },
        },
      ],
    },
  ]

  const menu = Menu.buildFromTemplate(menuTemplate)
  Menu.setApplicationMenu(menu)

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
  })

  mainWindow.on('closed', () => {
    mainWindow = null
  })

        mainWindow.loadURL(BACKEND_URL + 'dashboard/')

  mainWindow.webContents.on('did-finish-load', () => {
    mainWindow.webContents.send('backend-status', { running: true })
  })

  mainWindow.webContents.on('did-fail-load', () => {
    setTimeout(() => {
      if (mainWindow && !mainWindow.isDestroyed()) {
  mainWindow.loadURL(BACKEND_URL + 'dashboard/')
      }
    }, 2000)
  })
}

app.whenReady().then(async () => {
  startBackend()

  try {
    await waitForServer(`${BACKEND_URL}/health`)
    console.log('Backend is ready')
  } catch (err) {
    console.error('Backend failed to start:', err)
    dialog.showErrorBox('Startup Error', 'The conversion engine failed to start. Please try reinstalling the application.')
    app.quit()
    return
  }

  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('before-quit', () => {
  if (backendProcess) {
    backendProcess.kill('SIGTERM')
    setTimeout(() => {
      if (backendProcess && !backendProcess.killed) {
        backendProcess.kill('SIGKILL')
      }
    }, 5000)
  }
})

app.setAppUserModelId('com.convertx.app')

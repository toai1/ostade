const { app, BrowserWindow, dialog, Menu, shell, ipcMain, Notification, session } = require('electron')
const path = require('path')
const { spawn } = require('child_process')
const http = require('http')
const fs = require('fs')
const crypto = require('crypto')

let mainWindow = null
let backendProcess = null
let llmProcess = null
let llmStarting = null
let llmStopping = null
let llmIdleTimer = null
const IS_WIN = process.platform === 'win32'
const IS_MAC = process.platform === 'darwin'
const EXE = IS_WIN ? '.exe' : ''
const ICON_FILE = IS_WIN ? 'icon.ico' : 'icon.png'
const BACKEND_PORT = 9876
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`
const LLM_PORT = 8790
const LLM_HEALTH_URL = `http://127.0.0.1:${LLM_PORT}/health`
const LLM_MODEL_FILE = 'qwen3-4b-instruct-2507-q4_k_m.gguf'
// The model occupies 2-3 GB of RAM and heavy CPU time, so it is only loaded
// when the member explicitly turns on local AI and is released soon after use.
// Fast mode (the default) never starts it.
const LLM_IDLE_MS = 2 * 60 * 1000
// Project root during development (electron/..). Packaged builds read everything
// from process.resourcesPath instead.
const PROJECT_ROOT = path.resolve(__dirname, '..')

// Keep the data folder stable and readable across platforms (and independent of
// the internal npm package name): %APPDATA%\Ostade, ~/Library/Application
// Support/Ostade, ~/.config/Ostade. Existing Mizan installs are migrated once,
// so members keep their database, uploads and settings after the rename.
const appDataRoot = app.getPath('appData')
const userDataDir = path.join(appDataRoot, 'Ostade')
const legacyUserDataDir = path.join(appDataRoot, 'Mizan')
try {
  if (!fs.existsSync(userDataDir) && fs.existsSync(legacyUserDataDir)) {
    try {
      fs.renameSync(legacyUserDataDir, userDataDir)
    } catch (renameErr) {
      // A running old copy or a cross-device move can block a rename; copy the
      // folder instead and leave the original untouched.
      console.log('Data folder rename failed, copying instead:', renameErr.message)
      fs.cpSync(legacyUserDataDir, userDataDir, {
        recursive: true,
        force: false,
        errorOnExist: false,
      })
    }
  }
} catch (err) {
  console.error('Could not migrate the user data folder:', err)
}
try {
  fs.mkdirSync(userDataDir, { recursive: true })
} catch (err) {
  console.error('Could not create the user data folder:', err)
}
app.setPath('userData', userDataDir)

// Native Windows notifications for the case schedule. The renderer asks for a
// toast through the preload bridge; clicking it focuses Ostade on the schedule.
ipcMain.on('mizan-notify', (_event, payload = {}) => {
  try {
    if (!Notification.isSupported()) return
    const notification = new Notification({
      title: String(payload.title || 'Ostade reminder').slice(0, 200),
      body: String(payload.body || '').slice(0, 500),
      icon: path.join(__dirname, ICON_FILE),
      silent: !!payload.silent,
    })
    notification.on('click', () => {
      if (!mainWindow || mainWindow.isDestroyed()) return
      if (mainWindow.isMinimized()) mainWindow.restore()
      mainWindow.show()
      mainWindow.focus()
      mainWindow.webContents.send('mizan-open-schedule')
    })
    notification.show()
  } catch (err) {
    console.error('Notification failed:', err)
  }
})

function getBackendPath() {
  const binary = `ostade-server${EXE}`
  const isDev = !app.isPackaged
  if (isDev) {
    return path.join(PROJECT_ROOT, 'backend-dist', binary)
  }
  return path.join(process.resourcesPath, 'backend', binary)
}

function getDevBackendCommand() {
  const exePath = getBackendPath()
  if (fs.existsSync(exePath)) {
    return { command: exePath, args: [], cwd: undefined }
  }
  // Dev fallback: no packaged server yet, so run the Python backend from source
  const backendDir = path.join(PROJECT_ROOT, 'backend')
  const command = process.platform === 'win32' ? 'python' : 'python3'
  return { command, args: [path.join(backendDir, 'main.py')], cwd: backendDir }
}

function getFrontendPath() {
  const isDev = !app.isPackaged
  if (isDev) {
    return path.join(PROJECT_ROOT, 'frontend-out')
  }
  return path.join(process.resourcesPath, 'frontend')
}

// Offline speech recognition: whisper.cpp + the multilingual base model.
function getWhisperPath() {
  if (app.isPackaged) return path.join(process.resourcesPath, 'whisper')
  return path.join(PROJECT_ROOT, 'whisper-dist')
}

// Ostade's open-source brain: llama.cpp's llama-server + the Qwen model.
// Everything runs on this device — no external API or key is used.
function getLlmRuntimeDir() {
  if (app.isPackaged) return path.join(process.resourcesPath, 'llm')
  return path.join(PROJECT_ROOT, 'llm-runtime-dist')
}

function getLlmModelPath() {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, 'llm-model', 'models', LLM_MODEL_FILE)
  }
  return path.join(PROJECT_ROOT, 'llm-model-dist', 'models', LLM_MODEL_FILE)
}

function findRuntimeBinary(directory, name) {
  const direct = path.join(directory, name)
  if (fs.existsSync(direct)) return direct
  // Release archives sometimes keep the binaries in a nested folder.
  try {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue
      const nested = path.join(directory, entry.name, name)
      if (fs.existsSync(nested)) return nested
    }
  } catch (err) {
    // ignore: the caller reports a missing runtime
  }
  return direct
}

// Archives and some installers drop the executable bit. Ensure bundled Unix
// binaries can be spawned regardless of how the package was unpacked.
function ensureExecutable(file) {
  if (IS_WIN) return
  try {
    fs.chmodSync(file, 0o755)
  } catch (err) {
    console.error(`Could not mark ${file} as executable:`, err)
  }
}

function checkServer(url, timeout = 2000) {
  return new Promise((resolve) => {
    const req = http.get(url, (res) => {
      res.resume()
      resolve(res.statusCode === 200)
    })
    req.setTimeout(timeout, () => {
      req.destroy()
      resolve(false)
    })
    req.on('error', () => resolve(false))
    req.end()
  })
}

function hasLocalLlm() {
  const serverExe = findRuntimeBinary(getLlmRuntimeDir(), `llama-server${EXE}`)
  return fs.existsSync(serverExe) && fs.existsSync(getLlmModelPath())
}

async function waitForLlm(timeoutMs = 180000) {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (!llmProcess || llmProcess.exitCode !== null) return false
    if (await checkServer(LLM_HEALTH_URL)) return true
    await new Promise((resolve) => setTimeout(resolve, 500))
  }
  return false
}

function scheduleLlmIdleStop() {
  if (llmIdleTimer) clearTimeout(llmIdleTimer)
  llmIdleTimer = setTimeout(() => {
    llmIdleTimer = null
    console.log('Local model idle - stopping it to free memory.')
    stopLlmServer()
  }, LLM_IDLE_MS)
  if (typeof llmIdleTimer.unref === 'function') llmIdleTimer.unref()
}

function stopLlmServer() {
  if (llmIdleTimer) {
    clearTimeout(llmIdleTimer)
    llmIdleTimer = null
  }
  const child = llmProcess
  if (!child) return
  llmProcess = null
  try {
    child.kill('SIGTERM')
  } catch (err) {
    console.error('Could not stop llama-server:', err)
  }

  // Do not spawn a new server until the old one has released the port.
  const stopped = new Promise((resolve) => {
    let settled = false
    const finish = () => {
      if (settled) return
      settled = true
      resolve()
    }
    child.once('close', finish)
    const force = setTimeout(() => {
      if (child.exitCode === null) {
        try {
          child.kill('SIGKILL')
        } catch (err) {
          // already gone
        }
      }
    }, 3000)
    const safety = setTimeout(finish, 5000)
    if (typeof force.unref === 'function') force.unref()
    if (typeof safety.unref === 'function') safety.unref()
    child.once('close', () => {
      clearTimeout(force)
      clearTimeout(safety)
    })
  })
  llmStopping = stopped
  stopped.finally(() => {
    if (llmStopping === stopped) llmStopping = null
  })
}

/**
 * Load the local model on demand. The first call spawns llama-server and
 * resolves once it answers /health; later calls just extend the idle timer.
 */
async function ensureLlm() {
  if (llmStopping) await llmStopping
  if (llmProcess) {
    scheduleLlmIdleStop()
    return true
  }
  if (llmStarting) return llmStarting

  const serverExe = findRuntimeBinary(getLlmRuntimeDir(), `llama-server${EXE}`)
  const modelPath = getLlmModelPath()
  if (!fs.existsSync(serverExe) || !fs.existsSync(modelPath)) {
    console.log('Local model runtime missing - Ostade will use the built-in law base only.')
    return false
  }

  const attempt = (async () => {
    const cpuCount = require('os').cpus().length || 4
    // Leave the rest of the cores for the UI and the OS. Generation and prompt
    // processing both stay on at most four threads, and the process runs at
    // low priority, so the machine stays responsive while Ostade thinks.
    const threads = Math.max(2, Math.min(4, Math.floor(cpuCount / 2)))
    const args = [
      '-m', modelPath,
      '--host', '127.0.0.1',
      '--port', String(LLM_PORT),
      '-c', '4096',
      '-t', String(threads),
      '-tb', String(threads),
      '-b', '1024',
      '-ub', '256',
      '--prio', '-1',
      '-fa', 'on',
      '-ctk', 'q8_0',
      '-ctv', 'q8_0',
      '--no-webui',
      '--parallel', '1',
    ]
    console.log(`Starting local model: ${serverExe} ${args.join(' ')}`)
    ensureExecutable(serverExe)
    let child
    try {
      child = spawn(serverExe, args, {
        cwd: getLlmRuntimeDir(),
        stdio: ['pipe', 'pipe', 'pipe'],
        windowsHide: true,
      })
    } catch (err) {
      console.error('Failed to start llama-server:', err)
      return false
    }
    llmProcess = child
    child.stdout.on('data', (data) => {
      console.log(`[llm] ${data}`)
    })
    child.stderr.on('data', (data) => {
      console.error(`[llm] ${data}`)
    })
    child.on('close', (code) => {
      if (llmProcess === child) llmProcess = null
      console.log(`llama-server exited with code ${code}`)
    })

    if (!(await waitForLlm())) {
      console.error('Local model did not become ready; stopping it.')
      stopLlmServer()
      return false
    }
    scheduleLlmIdleStop()
    return true
  })()

  llmStarting = attempt
  try {
    return await attempt
  } finally {
    if (llmStarting === attempt) llmStarting = null
  }
}

// Each Ostade request extends the idle timer. A renderer that stays open
// without asking questions therefore releases the model after two minutes.
function touchLlm() {
  if (llmProcess) scheduleLlmIdleStop()
}

ipcMain.handle('mizan-llm-start', () => ensureLlm())
ipcMain.handle('mizan-llm-stop', () => {
  stopLlmServer()
  return true
})
ipcMain.on('mizan-llm-touch', () => touchLlm())

// Writable data lives in the per-user application folder. Packaged installs
// put the backend inside a read-only location (macOS .app, /opt, AppImage), so
// the database, uploads and processed files must never be written next to it.
function getBackendDataPath() {
  if (app.isPackaged) {
    return path.join(app.getPath('userData'), 'data')
  }
  return path.join(PROJECT_ROOT, 'backend', 'data')
}

// A stable per-install secret so sessions survive restarts. Generated on the
// first launch and kept private in the user data folder.
function getOrCreateSecret() {
  const dir = app.getPath('userData')
  const file = path.join(dir, 'secret.key')
  try {
    const existing = fs.readFileSync(file, 'utf8').trim()
    if (existing.length >= 32) {
      // Keep the key private if the file was copied from a backup.
      if (!IS_WIN) {
        try { fs.chmodSync(file, 0o600) } catch (err) { /* best effort */ }
      }
      return existing
    }
  } catch (err) {
    // first launch
  }
  const secret = crypto.randomBytes(48).toString('base64url')
  try {
    fs.mkdirSync(dir, { recursive: true })
    fs.writeFileSync(file, secret, { mode: 0o600 })
  } catch (err) {
    console.error('Could not persist the desktop secret:', err)
  }
  return secret
}

function getUploadsPath() {
  return path.join(getBackendDataPath(), 'uploads')
}

function getProcessedPath() {
  return path.join(getBackendDataPath(), 'processed')
}

// Lavern/Ostade needs the camera for document capture and the microphone for
// speech input. Only the local Ostade origin is allowed to ask for media.
function configurePermissions() {
  const allowed = new Set(['media', 'audioCapture', 'videoCapture', 'notifications'])
  const isOstade = (url) => typeof url === 'string' && url.startsWith(BACKEND_URL)
  session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
    try {
      callback(allowed.has(permission) && isOstade(webContents.getURL()))
    } catch (err) {
      callback(false)
    }
  })
  session.defaultSession.setPermissionCheckHandler((_webContents, permission, requestingOrigin) => {
    return allowed.has(permission) && isOstade(requestingOrigin)
  })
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

function startBackend(llmAvailable = false) {
  const { command: backendPath, args: backendArgs, cwd: backendCwd } = getDevBackendCommand()
  const dataRoot = getBackendDataPath()
  const uploadsPath = getUploadsPath()
  const processedPath = getProcessedPath()
  try {
    fs.mkdirSync(dataRoot, { recursive: true })
    fs.mkdirSync(uploadsPath, { recursive: true })
    fs.mkdirSync(processedPath, { recursive: true })
  } catch (err) {
    console.error('Could not create the data folders:', err)
  }

  console.log(`Starting backend: ${backendPath} ${backendArgs.join(' ')}`)
  if (backendArgs.length === 0) ensureExecutable(backendPath)
  console.log(`Data: ${dataRoot}`)
  console.log(`Uploads: ${uploadsPath}`)
  console.log(`Processed: ${processedPath}`)
  const frontendPath = getFrontendPath()
  console.log(`Frontend path: ${frontendPath}`)

  // OCR (Tesseract/OpenMP) and numpy/OpenCV otherwise use every core, which
  // makes the machine crawl during a scan. Give them half the cores.
  const cpuCount = require('os').cpus().length || 4
  const workerThreads = String(Math.max(1, Math.floor(cpuCount / 2)))

  const env = {
    ...process.env,
    PORT: String(BACKEND_PORT),
    IS_DESKTOP: 'true',
    OSTADE_DATA_DIR: dataRoot,
    // Legacy name kept so the Python backend still finds the folder if an older
    // module has not been updated yet.
    MIZAN_DATA_DIR: dataRoot,
    UPLOAD_DIR: uploadsPath,
    PROCESSED_DIR: processedPath,
    FRONTEND_DIR: frontendPath,
    WHISPER_DIR: getWhisperPath(),
    REDIS_URL: '',
    SECRET_KEY: getOrCreateSecret(),
    OMP_THREAD_LIMIT: process.env.OMP_THREAD_LIMIT || workerThreads,
    OMP_NUM_THREADS: process.env.OMP_NUM_THREADS || workerThreads,
    OPENBLAS_NUM_THREADS: process.env.OPENBLAS_NUM_THREADS || workerThreads,
  }
  // Advertise the local model whenever it is installed. llama-server itself is
  // started lazily (when Ostade is opened), and the backend probes /health
  // before using it, so a missing server falls back to the law base quickly.
  if (llmAvailable) {
    env.AGENT_LLM_BASE_URL = `http://127.0.0.1:${LLM_PORT}/v1`
    env.AGENT_LLM_MODEL = 'qwen3-4b-instruct-2507'
  }

  backendProcess = spawn(backendPath, backendArgs, {
    // Run from the writable data folder in packaged builds; the Python dev
    // fallback needs the backend source folder for its imports.
    cwd: app.isPackaged ? dataRoot : backendCwd,
    env,
    stdio: ['pipe', 'pipe', 'pipe'],
    windowsHide: true,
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
    icon: path.join(__dirname, ICON_FILE),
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
        { label: 'Open Library Folder', click: () => { shell.openPath(getProcessedPath()) } },
        { label: 'Open Uploads Folder', click: () => { shell.openPath(getUploadsPath()) } },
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
          label: 'About Ostade',
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: 'About Ostade',
              message: `Ostade v${app.getVersion()}`,
              detail: 'The private network for lawyers.\n\nA legal feed, lawyer profiles and a FileManager with PDF, Word, image and OCR tools.\nDocuments are processed and stored on this device.',
            })
          },
        },
      ],
    },
  ]

  if (IS_MAC) {
    // macOS expects the application menu (with About / Quit) first.
    menuTemplate.unshift({
      label: app.name,
      submenu: [
        { role: 'about' },
        { type: 'separator' },
        { role: 'services' },
        { type: 'separator' },
        { role: 'hide' },
        { role: 'hideOthers' },
        { role: 'unhide' },
        { type: 'separator' },
        { role: 'quit' },
      ],
    })
  }

  const menu = Menu.buildFromTemplate(menuTemplate)
  Menu.setApplicationMenu(menu)

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
  })

  mainWindow.on('closed', () => {
    mainWindow = null
  })

  mainWindow.loadURL(`${BACKEND_URL}/dashboard/`)

  mainWindow.webContents.on('did-finish-load', () => {
    mainWindow.webContents.send('backend-status', { running: true })
  })

  mainWindow.webContents.on('did-fail-load', () => {
    setTimeout(() => {
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.loadURL(`${BACKEND_URL}/dashboard/`)
      }
    }, 2000)
  })

  // Keep external citations in the default browser instead of inside Ostade.
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) shell.openExternal(url)
    return { action: 'deny' }
  })
  mainWindow.webContents.on('will-navigate', (event, url) => {
    if (!url.startsWith(BACKEND_URL)) {
      event.preventDefault()
      if (/^https?:\/\//i.test(url)) shell.openExternal(url)
    }
  })
}

const gotSingleInstanceLock = app.requestSingleInstanceLock()

if (!gotSingleInstanceLock) {
  // Another copy is already running; focus it instead of starting a second
  // backend on the same port.
  app.quit()
} else {
  app.on('second-instance', () => {
    if (!mainWindow || mainWindow.isDestroyed()) return
    if (mainWindow.isMinimized()) mainWindow.restore()
    mainWindow.show()
    mainWindow.focus()
  })

  app.whenReady().then(async () => {
    // The local model is started lazily when Ostade is opened, not at launch:
    // loading 2-3 GB on every start was what made the whole machine crawl.
    startBackend(hasLocalLlm())

    try {
      // The one-folder backend normally answers in a few seconds; slower ARM
      // machines and first-run database seeding can take a little longer.
      await waitForServer(`${BACKEND_URL}/health`, 90000)
      console.log('Backend is ready')
    } catch (err) {
      console.error('Backend failed to start:', err)
      dialog.showErrorBox('Startup Error', 'The Ostade engine failed to start. Please try reinstalling the application.')
      app.quit()
      return
    }

    configurePermissions()
    createWindow()

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) {
        createWindow()
      }
    })
  })
}

app.on('window-all-closed', () => {
  if (process.platform === 'darwin') {
    // Keep the app in the dock but release the model's 2-3 GB of RAM.
    stopLlmServer()
    return
  }
  app.quit()
})

app.on('before-quit', () => {
  stopLlmServer()
  if (backendProcess) {
    backendProcess.kill('SIGTERM')
    setTimeout(() => {
      if (backendProcess && !backendProcess.killed) {
        backendProcess.kill('SIGKILL')
      }
    }, 5000)
  }
})

// Windows uses the app id to group taskbar entries and toast notifications.
// macOS and Linux derive the identity from the bundle / .desktop file instead.
if (IS_WIN) {
  app.setAppUserModelId('com.ostade.app')
}

const { app, BrowserWindow } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const http = require('http');
const net = require('net');

let backendProc = null;
let mainWindow = null;

function findFreePort(startPort = 8765) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.unref();
    server.on('error', () => resolve(findFreePort(startPort + 1)));
    server.listen(startPort, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function waitForHealth(port, retries = 40) {
  return new Promise((resolve, reject) => {
    const attempt = (n) => {
      http
        .get(`http://127.0.0.1:${port}/api/system/health`, (res) => {
          if (res.statusCode === 200) resolve();
          else if (n > 0) setTimeout(() => attempt(n - 1), 350);
          else reject(new Error('Backend health check failed'));
        })
        .on('error', () => {
          if (n > 0) setTimeout(() => attempt(n - 1), 350);
          else reject(new Error('Backend unreachable'));
        });
    };
    attempt(retries);
  });
}

async function createWindow() {
  const rootDir = path.resolve(__dirname, '..');
  const pythonBin = path.join(rootDir, '.venv', 'Scripts', 'python.exe');
  const port = await findFreePort(8765);

  backendProc = spawn(pythonBin, ['-m', 'backend.main'], {
    cwd: rootDir,
    env: { ...process.env, MUVORN_PORT: String(port), MUVORN_HOST: '127.0.0.1' },
    stdio: 'ignore',
    windowsHide: true,
  });

  await waitForHealth(port);

  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 700,
    backgroundColor: '#09090B',
    title: 'MUVORN STUDIO',
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  await mainWindow.loadURL(`http://127.0.0.1:${port}`);
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (backendProc) {
    try {
      backendProc.kill();
    } catch (_) {}
  }
  if (process.platform !== 'darwin') app.quit();
});

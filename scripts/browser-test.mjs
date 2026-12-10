import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createServer } from 'node:net'
import { once } from 'node:events'
import { setTimeout } from 'node:timers/promises'

const socket = createServer().listen(0, '127.0.0.1')
await once(socket, 'listening')
const port = String(socket.address().port)
await new Promise((resolve, reject) => socket.close(error => error ? reject(error) : resolve()))
const temporary = await mkdtemp(join(tmpdir(), 'punarmilan-test-'))
const virtualPython = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
const python = process.env.PYTHON_EXECUTABLE || (existsSync(virtualPython) ? virtualPython : 'python')
const backend = spawn(python, ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', port], {
  env: { ...process.env, STORAGE_BACKEND: 'sqlite', IMAGE_BUCKET: '', GEMINI_API_KEY: '',
    SQLITE_PATH: join(temporary, 'test.db'), IMAGE_PATH: join(temporary, 'images') },
  stdio: ['ignore', 'ignore', 'inherit']
})
backend.on('error', error => { console.error(error); process.exitCode = 1 })
try {
  const baseURL = 'http://127.0.0.1:' + port
  const deadline = Date.now() + 20_000
  while (!(await fetch(baseURL + '/api/health').catch(() => null))?.ok) {
    if (backend.exitCode !== null || Date.now() >= deadline) throw new Error('The browser-test API failed to start.')
    await setTimeout(200)
  }
  const tests = spawn(process.execPath, ['node_modules/@playwright/test/cli.js', 'test', ...process.argv.slice(2)], {
    env: { ...process.env, PW_BASE_URL: baseURL },
    stdio: 'inherit'
  })
  const [exitCode] = await once(tests, 'exit')
  process.exitCode = exitCode ?? 1
} finally {
  backend.kill()
}

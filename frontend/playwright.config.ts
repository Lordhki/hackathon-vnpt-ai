import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const db = join(mkdtempSync(join(tmpdir(), 'bidsphere-test-')), 'test.sqlite3')
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  use: { baseURL: 'http://127.0.0.1:4173' },
  projects: [{ name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
  webServer: [
    { command: '../backend/.venv/bin/uvicorn main:app --app-dir ../backend --host 127.0.0.1 --port 8000', url: 'http://127.0.0.1:8000/api/workspace', env: { BIDSPHERE_DB: db } },
    { command: 'npm run preview -- --host 127.0.0.1 --port 4173 --strictPort', url: 'http://127.0.0.1:4173' },
  ],
})

import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const db = join(mkdtempSync(join(tmpdir(), 'bidsphere-test-')), 'test.sqlite3')
const apiPort = process.env.BIDSPHERE_TEST_API_PORT || '8000'
const previewPort = process.env.BIDSPHERE_TEST_PREVIEW_PORT || '4173'
const apiUrl = 'http://127.0.0.1:' + apiPort
const baseURL = 'http://127.0.0.1:' + previewPort
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  use: { baseURL, channel: process.env.BIDSPHERE_TEST_CHROME ? 'chrome' : undefined },
  projects: [{ name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
  webServer: [
    { command: 'cd .. && backend/.venv/bin/python -m backend.demo_seed seed && cd frontend && ../backend/.venv/bin/python -m uvicorn e2e.workspace_app:app --app-dir ../backend --host 127.0.0.1 --port ' + apiPort,
      url: apiUrl + '/api/workspace', env: { BIDSPHERE_DB: db } },
    { command: 'npm run preview -- --host 127.0.0.1 --port ' + previewPort + ' --strictPort',
      url: baseURL, env: { BIDSPHERE_API_URL: apiUrl } },
  ],
})

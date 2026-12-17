import { defineConfig } from '@playwright/test'

export default defineConfig({
    testDir: './tests',
    workers: 1,
    retries: 0,
    timeout: 30000,
    use: {
        baseURL: 'http://localhost:5173',
        browserName: 'chromium',
        viewport: { width: 1440, height: 900 },
        screenshot: 'only-on-failure',
        trace: 'retain-on-failure'
    }
})

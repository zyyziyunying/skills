import { defineConfig } from '@playwright/test';
import base from './playwright.config';

const baseURL = 'http://127.0.0.1:4188';

export default defineConfig({
  ...base,
  testMatch: '**/production.smoke.ts',
  use: { ...base.use, baseURL },
  webServer: { command: 'npm run preview', url: baseURL, reuseExistingServer: false },
});

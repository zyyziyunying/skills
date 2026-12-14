import { test as base } from '@playwright/test';
import { validateCdpEndpoint } from '../scripts/inspect-threejs-canvas.mjs';

export { expect, type Page } from '@playwright/test';

// Keep Playwright's per-test contexts. The launcher owns the Chrome process.
const endpoint = process.env.BROWSER_CDP;
export const test = endpoint === undefined ? base : base.extend({
  browser: async ({ playwright }, use) => {
    const browser = await playwright.chromium.connectOverCDP(
      validateCdpEndpoint(endpoint), { timeout: 10_000 },
    );
    try {
      await use(browser);
    } finally {
      await browser.close();
    }
  },
});

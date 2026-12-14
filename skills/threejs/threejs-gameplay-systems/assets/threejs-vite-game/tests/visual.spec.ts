import { expect, test } from './browser';
import { PNG } from 'pngjs';
import { canvasProbeOptions, sampleCanvasPixels } from '../scripts/inspect-threejs-canvas.mjs';

async function sampleCanvas(page: import('@playwright/test').Page) {
  const canvas = page.locator('#game-canvas');
  const box = await canvas.boundingBox();
  if (!box || box.width < 32 || box.height < 32) {
    return { ok: false, reason: 'canvas-too-small' };
  }

  return sampleCanvasPixels(PNG.sync.read(await canvas.screenshot(canvasProbeOptions)));
}

test('a HUD and page background cannot pass the canvas check', async ({ page }) => {
  await page.setContent(`
    <body style="margin:0;background:linear-gradient(red,green)">
      <canvas id="game-canvas" width="128" height="128"></canvas>
      <div style="position:absolute;top:0;background:white">Score 42</div>
    </body>
  `);
  expect(await sampleCanvas(page)).toMatchObject({ ok: false, reason: 'low-variance' });
  await page.locator('canvas').evaluate((canvas: HTMLCanvasElement) => {
    const context = canvas.getContext('2d')!;
    context.fillStyle = '#102040';
    context.fillRect(0, 0, canvas.width, canvas.height);
  });
  expect(await sampleCanvas(page)).toMatchObject({ ok: false, variance: 0 });
  await expect(page.getByText('Score 42')).toBeVisible();
});

test('blur releases held controls even without keyup', async ({ page }) => {
  await page.goto('/');
  await page.waitForFunction(() => (window.__THREE_GAME_DIAGNOSTICS__?.frame ?? 0) > 10);
  const speed = () => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__?.player.speed);
  await page.keyboard.down('ShiftLeft');
  await page.keyboard.down('KeyD');
  await expect.poll(speed).toBeGreaterThan(1);
  await page.evaluate(() => window.dispatchEvent(new Event('blur')));
  await expect.poll(speed).toBeLessThan(0.1);
  await page.keyboard.up('KeyD');
  await page.keyboard.up('ShiftLeft');
});

test('renders a nonblank interactive game canvas', async ({ page }, testInfo) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') consoleErrors.push(message.text());
  });
  page.on('pageerror', (error) => pageErrors.push(error.message));

  await page.goto('/');
  await expect(page.locator('#game-canvas')).toBeVisible();
  await page.waitForFunction(() => (window.__THREE_GAME_DIAGNOSTICS__?.frame ?? 0) > 10);

  const sample = await sampleCanvas(page);
  expect(sample, JSON.stringify(sample)).toMatchObject({ ok: true });

  const score = await page.locator('#score-value').boundingBox();
  const target = await page.locator('#target-value').boundingBox();
  if (!score || !target) throw new Error('Missing score or target');
  expect(score.y, 'score and target must share one line').toBeCloseTo(target.y, 0);
  expect(score.x + score.width).toBeLessThan(target.x);

  const before = await page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__?.player.position.z ?? 0);

  if (testInfo.project.name.includes('mobile')) {
    const stick = page.locator('#touch-stick');
    await expect(stick).toBeVisible();
    const box = await stick.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2, box.y + box.height * 0.05, { steps: 6 });
      await page.waitForTimeout(450);
      await page.mouse.up();
    }
  } else {
    await page.keyboard.down('KeyW');
    await page.waitForTimeout(450);
    await page.keyboard.up('KeyW');
  }

  await expect
    .poll(async () => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__?.player.position.z ?? 0))
    .toBeLessThan(before - 0.3);

  const screenshot = await page.screenshot({ fullPage: true });
  await testInfo.attach(`${testInfo.project.name}-game`, {
    body: screenshot,
    contentType: 'image/png',
  });

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});

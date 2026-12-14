import { expect, test } from './browser';

test('production supports input without exposing test or tuning controls', async ({ page, isMobile }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/?debug');
  const score = page.locator('#score-value');
  await expect(score).toHaveText('0');

  // The starter arena has a relay southeast of spawn. Adapt to the game's objective.
  if (isMobile) {
    const stick = page.locator('#touch-stick');
    await expect(stick).toBeVisible();
    const box = await stick.boundingBox();
    if (!box) throw new Error('Missing touch stick bounds');
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.8, box.y + box.height * 0.8);
  } else {
    await page.keyboard.down('KeyD');
    await page.keyboard.down('KeyS');
  }
  await expect(score).toHaveText(/[1-9]/);
  await expect(page.locator('.lil-gui')).toHaveCount(0);
  expect(await page.evaluate(() =>
    '__THREE_GAME_TEST_HOOKS__' in window || '__THREE_GAME_DIAGNOSTICS__' in window,
  )).toBe(false);
  expect(errors).toEqual([]);
});

import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { sampleCanvasPixels } from '../../skills/threejs/threejs-qa-release/scripts/inspect-threejs-canvas.mjs';

const root = new URL('../../skills/threejs/', import.meta.url);

test('the scaffold ships the standalone inspector unchanged', async () => {
  const inspector = 'scripts/inspect-threejs-canvas.mjs';
  const standalone = new URL(`threejs-qa-release/${inspector}`, root);
  const scaffold = new URL(`threejs-gameplay-systems/assets/threejs-vite-game/${inspector}`, root);
  assert.deepEqual(await readFile(scaffold), await readFile(standalone));
});

function sample(colorAt, width = 64, height = 64) {
  const data = Buffer.alloc(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      data.set(colorAt(x, y), (y * width + x) * 4);
    }
  }
  return sampleCanvasPixels({ width, height, data });
}

for (const rgb of [[0, 0, 0], [16, 32, 64], [255, 0, 0]]) {
  test(`a solid RGB(${rgb}) background is blank`, () => {
    const result = sample(() => [...rgb, 255]);
    assert.equal(result.ok, false);
    assert.equal(result.variance, 0);
  });
}

test('invisible colors cannot make a canvas look populated', () => {
  assert.equal(sample((x, y) => [x, y, 255, 0]).ok, false);
  assert.equal(sample(x => x < 32 ? [0, 0, 0, 255] : [255, 255, 255, 0]).ok, false);
});

test('vertical stripes remain visible even when a linear stride would sample one color', () => {
  const result = sample(x => [64, x % 2 ? 16 : 128, 32, 255], 128, 128);
  assert.equal(result.ok, true);
  assert.equal(result.variance, 112);
  assert.equal(result.colorBuckets, 2);
});

test('a low-contrast image with four color buckets can pass', () => {
  const result = sample((x, y) => [x < 32 ? 30 : 35, y < 32 ? 30 : 35, 30, 255]);
  assert.equal(result.ok, true);
  assert.equal(result.variance, 5);
});

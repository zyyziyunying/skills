import assert from 'node:assert/strict';
import { link, mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { checkRenderBudget, parseArgs, readManifestCaptures, runCaptures, sampleCanvasPixels, summarize } from '../../skills/threejs/threejs-qa-release/scripts/inspect-threejs-canvas.mjs';

const root = new URL('../../skills/threejs/', import.meta.url);

test('profiler and starter diagnostics share measured, over-budget and unknown outcomes', () => {
  const info = { render: { calls: 9999, triangles: 800000 }, memory: { textures: 100, geometries: 400 } };
  const budget = checkRenderBudget(info, 'desktop');
  assert.equal(budget.withinBudget, false);
  assert.ok(budget.rows.every(row => row.ok === false));
  const flat = { calls: 100, triangles: 200, textures: 1, geometries: 1 };
  assert.equal(checkRenderBudget(flat, 'mobile').withinBudget, true);
  for (const data of [null, {}, { calls: 0 }, { ...flat, calls: NaN }]) {
    const renderBudget = checkRenderBudget(data, 'desktop');
    assert.equal(renderBudget.withinBudget, null);
    assert.match(summarize({ result: { ok: true, renderBudget } }, 'report'), /budget=unknown/);
  }
});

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

const desktop = { mode: 'desktop', state: null, report: 'evidence/desktop.json' };
const mobile = { mode: 'mobile', state: null, report: 'evidence/mobile.json' };
const manifest = { version: 1, runId: 'run-1', captures: [desktop, mobile] };

test('distinct viewports and named states produce distinct paths', () => {
  const named = { ...desktop, state: 'null', report: 'evidence/other view.json' };
  const captures = readManifestCaptures({ ...manifest, captures: [desktop, mobile, named] });
  assert.deepEqual(captures.map(c => c.screenshotPath),
    ['evidence/desktop.png', 'evidence/mobile.png', 'evidence/other view.png']);
});

test('manifest requires version 1 and distinct viewport/state pairs', () => {
  for (const version of [undefined, '1', 2]) {
    assert.throws(() => readManifestCaptures({ ...manifest, version }), /version/);
  }
  const duplicate = { ...mobile, mode: 'desktop' };
  assert.throws(() => readManifestCaptures({ ...manifest, captures: [desktop, duplicate] }), /duplicate capture/);
});

test('manifest cannot reuse outputs, overwrite itself, or destroy an artifact', () => {
  const alias = { ...mobile, report: path.resolve('evidence') + '/./desktop.json' };
  assert.throws(() => readManifestCaptures({ ...manifest, captures: [desktop, alias] }), /conflict/);
  assert.throws(() => readManifestCaptures(manifest, './evidence/desktop.json'), /conflict/);
  for (const artifact of ['evidence/desktop.json', 'evidence/sub/../mobile.png']) {
    assert.throws(() => readManifestCaptures({ ...manifest, artifacts: [artifact] }), /conflict/);
  }
  for (const artifacts of [null, 'file.png', [' ']]) {
    assert.throws(() => readManifestCaptures({ ...manifest, artifacts }), /artifacts/);
  }
});

test('manifest resolves existing symlinks before comparing new and existing paths', async t => {
  const dir = await mkdtemp(path.join(tmpdir(), 'capture-manifest-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  await symlink(dir, path.join(dir, 'alias'), 'junction');
  const report = path.join(dir, 'future', 'view.json');
  const alias = path.join(dir, 'alias', 'future', 'view.json');
  const captures = [{ ...desktop, report }, { ...mobile, report: alias }];
  assert.throws(() => readManifestCaptures({ ...manifest, captures }), /conflict/);
  const image = path.join(dir, 'saved.png');
  await writeFile(image, 'original');
  await symlink(image, path.join(dir, 'view.png'));
  const one = [{ ...desktop, report: path.join(dir, 'view.json') }];
  assert.throws(() => readManifestCaptures({ ...manifest, captures: one, artifacts: [image] }), /conflict/);
  await link(image, one[0].report);
  assert.throws(() => readManifestCaptures({ ...manifest, captures: one }, image), /conflict/);
  assert.equal(await readFile(image, 'utf8'), 'original');
});

test('case-only output aliases are rejected on macOS and Windows', {
  skip: !['darwin', 'win32'].includes(process.platform),
}, () => {
  const alias = { ...mobile, report: 'evidence/DESKTOP.json' };
  assert.throws(() => readManifestCaptures({ ...manifest, captures: [desktop, alias] }), /conflict/);
});

const cdpUrl = 'http://127.0.0.1:9235';
const cdpEnv = { BROWSER_CDP: cdpUrl };

test('CLI takes precedence over the environment and accepts only loopback CDP endpoints', () => {
  assert.equal(parseArgs([], cdpEnv).cdp, cdpUrl);
  for (const other of ['http://localhost:9234', 'http://[::1]:9234']) {
    assert.equal(parseArgs(['--cdp', other, '--manifest', 'run.json'], cdpEnv).cdp, other);
  }
  for (const bad of ['', 'ws://127.0.0.1:8000', 'http://user@localhost:1234', 'http://localhost:0',
    'http://localhost:65536', 'http://localhost.example:1234', 'http://localhost:1234/?token=test']) {
    assert.throws(() => parseArgs([], { BROWSER_CDP: bad }), /CDP/i);
    assert.throws(() => parseArgs(['--cdp', bad], cdpEnv), /CDP/i);
  }
});

test('failed CDP connection never launches a separate browser', async () => {
  const chromium = {
    connectOverCDP: async () => { throw new Error('connection refused'); },
    launch: () => assert.fail('unexpected launch'),
  };
  await assert.rejects(runCaptures(parseArgs([], cdpEnv), [], { chromium }), /connection refused/);
});

test('capture failure closes only the fresh context before disconnecting or stopping', async () => {
  for (const env of [cdpEnv, {}]) {
    const events = [];
    const browser = {
      newContext: async () => ({
        newPage: async () => { throw new Error('failed to open page'); },
        close: async () => events.push('context closed'),
      }),
      close: async () => events.push('browser closed'),
    };
    const chromium = {
      connectOverCDP: async endpoint => { events.push(endpoint); return browser; },
      launch: async options => { events.push(options.channel); return browser; },
    };
    await assert.rejects(runCaptures(parseArgs([], env), [{}], { chromium }), /failed to open page/);
    assert.deepEqual(events, [env.BROWSER_CDP ?? 'chromium', 'context closed', 'browser closed']);
  }
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));

async function startServer(t, env = {}) {
  const dataDir = await fs.mkdtemp(path.join(os.tmpdir(), 'gatux-test-'));
  const child = spawn(process.execPath, ['server.js'], {
    cwd: ROOT,
    env: { ...process.env, PORT: '0', GATUX_DATA_DIR: dataDir, ...env },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let out = '';
  const url = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`server did not start: ${out}`)), 10000);
    child.stdout.on('data', (chunk) => {
      out += chunk.toString();
      const m = /http:\/\/0\.0\.0\.0:(\d+)/.exec(out);
      if (m) { clearTimeout(timer); resolve(`http://127.0.0.1:${m[1]}`); }
    });
    child.stderr.on('data', (chunk) => { out += chunk.toString(); });
    child.on('exit', (code) => { clearTimeout(timer); reject(new Error(`server exited ${code}: ${out}`)); });
  });
  t.after(async () => {
    child.kill('SIGTERM');
    await fs.rm(dataDir, { recursive: true, force: true });
  });
  return { url, dataDir, child };
}

test('static app + health endpoint', { timeout: 20000 }, async (t) => {
  const { url } = await startServer(t);
  const health = await (await fetch(`${url}/api/health`)).json();
  assert.deepEqual(health, { ok: true, app: 'gatux-web', version: '0.2.0' });

  const html = await (await fetch(url)).text();
  assert.match(html, /Gatux Client 0\.2\.0/);
  assert.match(html, /src\/main\.js/);
  assert.match(html, /id="joystick"/);
  const css = await fetch(`${url}/styles.css`);
  assert.equal(css.status, 200);
  assert.match(css.headers.get('content-type'), /text\/css/);
  const js = await fetch(`${url}/src/main.js`);
  assert.equal(js.status, 200);
  assert.match(js.headers.get('content-type'), /javascript/);
  assert.equal((await fetch(`${url}/nope.js`)).status, 404);
});

test('config.json is persisted atomically and broken files are kept as .broken', { timeout: 20000 }, async (t) => {
  const { url, dataDir } = await startServer(t);
  const configPath = path.join(dataDir, 'config.json');

  const first = await (await fetch(`${url}/api/config`)).json();
  assert.equal(first.status, 'missing');

  const config = { version: 1, gui: { windows: { hud: [10, 20, false] } }, modules: { fps: { enabled: true, key: 70, settings: { scale: 1.5 } } } };
  const post = await fetch(`${url}/api/config`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ config }),
  });
  assert.deepEqual(await post.json(), { ok: true, saved: true });
  assert.deepEqual(JSON.parse(await fs.readFile(configPath, 'utf8')), config);
  assert.equal(await fs.access(configPath + '.tmp').then(() => true, () => false), false);

  const second = await (await fetch(`${url}/api/config`)).json();
  assert.equal(second.status, 'ok');
  assert.deepEqual(second.config, config);

  const bad = await fetch(`${url}/api/config`, { method: 'POST', body: 'not json' });
  assert.equal(bad.status, 400);

  await fs.writeFile(configPath, '{ broken json', 'utf8');
  const broken = await (await fetch(`${url}/api/config`)).json();
  assert.equal(broken.status, 'broken');
  assert.equal(broken.config, null);
  assert.equal(await fs.readFile(configPath + '.broken', 'utf8'), '{ broken json');
});

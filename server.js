#!/usr/bin/env node
// Gatux Web — zero-dependency static server + config.json persistence.
//
// The original mod writes ~/.var/app/io.mrarm.mcpelauncher/data/gatux/config.json
// with an atomic tmp+rename and renames a broken file to config.json.broken.
// This server mirrors that behaviour so the browser port speaks the exact same
// config format (see src/config.js).

import http from 'node:http';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const DATA_DIR = process.env.GATUX_DATA_DIR || path.join(ROOT, 'data');
const CONFIG_PATH = path.join(DATA_DIR, 'config.json');
const PORT = Number(process.env.PORT ?? 3000);
const MAX_BODY = 256 * 1024;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.md': 'text/plain; charset=utf-8',
};

function send(res, status, body, type = 'text/plain; charset=utf-8') {
  res.writeHead(status, {
    'Content-Type': type,
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(body);
}

function json(res, status, obj) {
  send(res, status, JSON.stringify(obj), 'application/json; charset=utf-8');
}

async function readBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY) throw new Error('body too large');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString('utf8');
}

// Only serves files that live under ROOT; no path traversal.
async function serveStatic(req, res, pathname) {
  const rel = decodeURIComponent(pathname === '/' ? '/index.html' : pathname);
  const target = path.resolve(ROOT, `.${rel}`);
  if (target !== ROOT && !target.startsWith(ROOT + path.sep)) {
    return send(res, 403, 'Forbidden');
  }
  try {
    const stat = await fsp.stat(target);
    if (!stat.isFile()) return send(res, 404, 'Not found');
    const body = await fsp.readFile(target);
    return send(res, 200, body, MIME[path.extname(target).toLowerCase()] || 'application/octet-stream');
  } catch {
    return send(res, 404, 'Not found');
  }
}

async function getConfig(res) {
  let text;
  try {
    text = await fsp.readFile(CONFIG_PATH, 'utf8');
  } catch (err) {
    if (err.code === 'ENOENT') return json(res, 200, { config: null, status: 'missing' });
    return json(res, 500, { error: String(err) });
  }
  try {
    const config = JSON.parse(text);
    if (!config || typeof config !== 'object' || Array.isArray(config)) throw new Error('not an object');
    return json(res, 200, { config, status: 'ok' });
  } catch {
    // Same recovery policy as core/src/config/config.cpp: keep the broken file.
    try {
      await fsp.rename(CONFIG_PATH, CONFIG_PATH + '.broken');
    } catch { /* best effort */ }
    return json(res, 200, { config: null, status: 'broken' });
  }
}

async function postConfig(req, res) {
  let body;
  try {
    body = await readBody(req);
  } catch (err) {
    return json(res, 413, { error: String(err.message || err) });
  }
  let parsed;
  try {
    parsed = JSON.parse(body);
  } catch {
    return json(res, 400, { error: 'invalid JSON' });
  }
  const config = parsed?.config ?? parsed;
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    return json(res, 400, { error: 'config must be an object' });
  }
  await fsp.mkdir(DATA_DIR, { recursive: true });
  const tmp = CONFIG_PATH + '.tmp';
  await fsp.writeFile(tmp, JSON.stringify(config, null, 2) + '\n', 'utf8');
  await fsp.rename(tmp, CONFIG_PATH); // atomic
  return json(res, 200, { ok: true, saved: true });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  try {
    if (url.pathname === '/api/health') {
      return json(res, 200, { ok: true, app: 'gatux-web', version: '0.2.0' });
    }
    if (url.pathname === '/api/config') {
      if (req.method === 'GET') return await getConfig(res);
      if (req.method === 'POST') return await postConfig(req, res);
      return json(res, 405, { error: 'method not allowed' });
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      return json(res, 405, { error: 'method not allowed' });
    }
    return await serveStatic(req, res, url.pathname);
  } catch (err) {
    return json(res, 500, { error: String(err?.stack || err) });
  }
});

server.listen(PORT, '0.0.0.0', () => {
  const port = server.address().port;
  console.log(`Gatux Web listening on http://0.0.0.0:${port}`);
  console.log(`config: ${CONFIG_PATH}`);
});

// config.js — port of core/src/config/config.cpp (config.json schema, type
// checking, clamping, 1s debounced save, broken-file recovery).
// Pure functions here are importable from Node for the test suite.

import {
  CONFIG_VERSION, CATEGORIES, clampFloat, clampInt, findModule,
} from './modules.js';

const r4 = (v) => Math.round(Number(v) * 1e4) / 1e4;
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const isInt = (v) => Number.isInteger(v);
const isBool = (v) => typeof v === 'boolean';
const isColor = (v) => Array.isArray(v) && v.length === 4 && v.every(isNum);
const isStrList = (v) => Array.isArray(v) && v.every((x) => typeof x === 'string');

function settingToJson(s) {
  switch (s.type) {
    case 'bool': return !!s.value;
    case 'float': return r4(s.value);
    case 'int':
    case 'enum': return Math.trunc(s.value);
    case 'color': return s.value.map(r4);
    case 'textlist': return (Array.isArray(s.value) ? s.value : []).map(String);
    default: return undefined; // Action: never persisted (config.cpp)
  }
}

/** Produces exactly the JSON that config.cpp::save() writes. */
export function serializeConfig(state) {
  const windows = {};
  for (const [id, w] of Object.entries(state.guiWindows)) {
    windows[id] = [Math.round(w.x), Math.round(w.y), !!w.collapsed];
  }
  const modules = {};
  for (const m of state.modules) {
    const mj = { enabled: !!m.enabled, key: m.key | 0 };
    if (m.hud) mj.pos = [r4(m.pos[0]), r4(m.pos[1])];
    const settings = {};
    for (const s of m.settings) {
      const v = settingToJson(s);
      if (v !== undefined) settings[s.id] = v;
    }
    mj.settings = settings;
    modules[m.id] = mj;
  }
  return { version: CONFIG_VERSION, gui: { windows }, modules };
}

/**
 * Applies a config.json object to a fresh state, mirroring config.cpp::load():
 * missing/invalid values keep defaults, HUD positions are clamped to 0..1,
 * floats are clamped to their min/max, and `enabled` is applied last.
 * Returns { status: 'ok' | 'broken', applied: number }.
 */
export function applyConfig(state, config) {
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    return { status: 'broken', applied: 0 };
  }
  let applied = 0;

  const wins = config?.gui?.windows;
  if (wins && typeof wins === 'object' && !Array.isArray(wins)) {
    for (const cat of CATEGORIES) {
      const w = wins[cat.id];
      if (Array.isArray(w) && w.length === 3 && isNum(w[0]) && isNum(w[1]) && isBool(w[2])) {
        state.guiWindows[cat.id] = { x: w[0], y: w[1], collapsed: w[2] };
        applied++;
      }
    }
  }

  const mods = config.modules;
  if (mods && typeof mods === 'object' && !Array.isArray(mods)) {
    for (const m of state.modules) {
      const mj = mods[m.id];
      if (!mj || typeof mj !== 'object' || Array.isArray(mj)) continue;
      if (isInt(mj.key)) m.key = mj.key;
      if (m.hud && Array.isArray(mj.pos) && mj.pos.length === 2 && mj.pos.every(isNum)) {
        m.pos = [clampFloat(mj.pos[0], 0, 1), clampFloat(mj.pos[1], 0, 1)];
      }
      const st = mj.settings;
      if (st && typeof st === 'object' && !Array.isArray(st)) {
        for (const s of m.settings) {
          const v = st[s.id];
          if (v === undefined || s.type === 'action') continue;
          switch (s.type) {
            case 'bool': if (isBool(v)) s.value = v; break;
            case 'float': if (isNum(v)) s.value = clampFloat(v, s.min, s.max); break;
            case 'int': if (isInt(v)) s.value = clampInt(v, s.min, s.max); break;
            case 'enum': if (isInt(v)) s.value = clampInt(v, 0, s.options.length - 1); break;
            case 'color': if (isColor(v)) s.value = v.map((n) => clampFloat(n, 0, 1)); break;
            case 'textlist': if (isStrList(v)) s.value = v.map(String); break;
          }
        }
      }
      if (isBool(mj.enabled)) m.enabled = mj.enabled;
      applied++;
    }
  }
  // ClickGUI is always on in the C++ mod (canToggle() == false).
  const gui = findModule(state, 'clickgui');
  if (gui) gui.enabled = true;
  return { status: 'ok', applied };
}

/** Throws on malformed JSON so import can report an error without mutating state. */
export function parseConfigText(text) {
  const config = JSON.parse(text);
  if (!config || typeof config !== 'object' || Array.isArray(config)) throw new Error('config.json no es un objeto');
  return config;
}

/** Browser-side store: GET/POST /api/config with the mod's 1s debounce. */
export class ConfigStore {
  constructor(fetchImpl = globalThis.fetch?.bind(globalThis)) {
    this.fetch = fetchImpl;
    this.dirty = false;
    this.lastChange = 0;
    this.saving = false;
    this.available = true;
  }

  async load() {
    try {
      const res = await this.fetch('/api/config', { cache: 'no-store' });
      const data = await res.json();
      return { status: data.status || (data.config ? 'ok' : 'missing'), config: data.config ?? null };
    } catch {
      this.available = false; // offline: app still runs with defaults
      return { status: 'missing', config: null };
    }
  }

  markDirty(now = Date.now()) {
    this.dirty = true;
    this.lastChange = now;
  }

  /** Called once per frame: write shortly after the last change (config.cpp::tick). */
  async tick(now = Date.now(), state) {
    if (!this.dirty || this.saving || now - this.lastChange <= 1000) return false;
    return this.flush(state);
  }

  async flush(state) {
    if (!this.dirty || this.saving) return false;
    this.saving = true;
    try {
      await this.write(state);
      this.dirty = false;
      return true;
    } catch {
      return false;
    } finally {
      this.saving = false;
    }
  }

  async write(state) {
    const config = serializeConfig(state);
    const res = await this.fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ config }),
    });
    if (!res.ok) throw new Error(`save failed: ${res.status}`);
    this.available = true;
    return config;
  }
}

/** Downloads the config as a real config.json (browser only). */
export function downloadConfig(state) {
  if (typeof document === 'undefined') return;
  const text = JSON.stringify(serializeConfig(state), null, 2) + '\n';
  const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = 'config.json';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

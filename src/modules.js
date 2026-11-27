// modules.js — 1:1 transcription of the module registry from the C++ mod.
// Sources: core/src/modules/hud/hud_modules.cpp,
//          core/src/modules/client/clickgui_module.cpp, core/src/modules/module.cpp
// Colors are ImVec4 floats [r,g,b,a] in 0..1 exactly as in the source.
//
// The "Send pop messages" module below is preloaded with the 22-line D4C-style
// Spiral pop-message rotation (see popMessages.js) and rotates it in order.

import { POP_MESSAGES, DEATH_MESSAGES, POP_RANDOM_MESSAGE } from './popMessages.js';

export const VERSION = '0.2.0';          // project(Gatux VERSION 0.2.0)
export const CONFIG_VERSION = 1;          // kConfigVersion in config.cpp

export const CATEGORIES = [
  { id: 'hud', title: 'HUD', index: 0 },
  { id: 'visual', title: 'Visual', index: 1 },
  { id: 'utility', title: 'Utilidad', index: 2 },
  { id: 'movement', title: 'Movement', index: 3 },
  { id: 'client', title: 'Cliente', index: 4 },
];

export const EMPTY_ROW_TEXT = 'Proximamente';
export const EMPTY_ROW_DESC = 'Necesita ingenieria inversa del juego: llega en la fase 4.';

const c = (r, g, b, a = 1) => [r, g, b, a];
const K_PINK = c(0.96, 0.45, 0.78, 1);
const TEXT = c(0.96, 0.94, 1.0, 1);
const BG = c(0.07, 0.05, 0.11, 0.55);

// TextHudModule::addStyleSettings() + HudModule::addHudSettings()
function hudStyleSettings() {
  return [
    { id: 'background', label: 'Fondo', type: 'bool', value: true },
    { id: 'text', label: 'Color del texto', type: 'color', value: [...TEXT] },
    { id: 'bg', label: 'Color del fondo', type: 'color', value: [...BG] },
    { id: 'scale', label: 'Escala', type: 'float', value: 1, min: 0.5, max: 3, format: 'x' },
  ];
}

function module(def) {
  return {
    enabled: false,
    key: 0,
    pos: null,
    defaultPos: null,
    hud: false,
    canToggle: true,
    ...def,
    settings: (def.settings || []).map((s) => ({ ...s, value: Array.isArray(s.value) ? [...s.value] : s.value })),
  };
}

export function createModules() {
  return [
    module({
      id: 'watermark', name: 'Marca de agua', description: 'Muestra el nombre del client.',
      category: 'hud', hud: true, enabled: true,
      pos: [0.01, 0.04], defaultPos: [0.01, 0.04],
      settings: [
        { id: 'version', label: 'Mostrar version', type: 'bool', value: false },
        { id: 'accent', label: 'Color de acento', type: 'color', value: [...K_PINK] },
        ...hudStyleSettings(),
      ],
    }),
    module({
      id: 'fps', name: 'FPS', description: 'Fotogramas por segundo.',
      category: 'hud', hud: true, enabled: true,
      pos: [0.01, 0.09], defaultPos: [0.01, 0.09],
      settings: hudStyleSettings(),
    }),
    module({
      id: 'cps', name: 'CPS', description: 'Clics por segundo (izquierdo y derecho).',
      category: 'hud', hud: true,
      pos: [0.01, 0.14], defaultPos: [0.01, 0.14],
      settings: [
        { id: 'mode', label: 'Mostrar', type: 'enum', value: 1, options: ['Izquierdo', 'Izquierdo | Derecho'] },
        ...hudStyleSettings(),
      ],
    }),
    module({
      id: 'keystrokes', name: 'Keystrokes', description: 'Teclas WASD, clics y espacio en pantalla.',
      category: 'hud', hud: true,
      pos: [0.01, 0.20], defaultPos: [0.01, 0.20],
      settings: [
        { id: 'mouse', label: 'Botones del raton', type: 'bool', value: true },
        { id: 'cps', label: 'CPS en los botones', type: 'bool', value: true },
        { id: 'space', label: 'Barra espaciadora', type: 'bool', value: true },
        { id: 'text', label: 'Texto', type: 'color', value: [...TEXT] },
        { id: 'textPressed', label: 'Texto pulsado', type: 'color', value: c(0.08, 0.05, 0.12, 1) },
        { id: 'bg', label: 'Fondo', type: 'color', value: [...BG] },
        { id: 'bgPressed', label: 'Fondo pulsado', type: 'color', value: c(0.85, 0.70, 1.0, 0.90) },
        { id: 'rounding', label: 'Redondeo', type: 'float', value: 5, min: 0, max: 12, format: 'int' },
        { id: 'scale', label: 'Escala', type: 'float', value: 1, min: 0.5, max: 3, format: 'x' },
      ],
    }),
    module({
      id: 'clock', name: 'Reloj', description: 'Hora local.',
      category: 'hud', hud: true,
      pos: [0.90, 0.04], defaultPos: [0.90, 0.04],
      settings: [
        { id: 'format', label: 'Formato', type: 'enum', value: 0, options: ['24 h', '12 h'] },
        { id: 'seconds', label: 'Segundos', type: 'bool', value: false },
        ...hudStyleSettings(),
      ],
    }),
    module({
      id: 'clickgui', name: 'ClickGUI', description: 'Apariencia del menu. Clic derecho para ajustarlo.',
      category: 'client', canToggle: false, enabled: true,
      settings: [
        { id: 'scale', label: 'Escala', type: 'float', value: 1, min: 0.75, max: 2, format: 'x' },
        { id: 'backdrop', label: 'Oscurecer fondo', type: 'bool', value: true },
        { id: 'descriptions', label: 'Descripciones', type: 'bool', value: true },
        { id: 'keybinds', label: 'Mostrar teclas', type: 'bool', value: true },
        { id: 'accent', label: 'Acento', type: 'color', value: c(168 / 255, 85 / 255, 247 / 255, 1) },
        { id: 'moduleOn', label: 'Modulo activo', type: 'color', value: c(168 / 255, 85 / 255, 247 / 255, 235 / 255) },
        { id: 'moduleOff', label: 'Modulo inactivo', type: 'color', value: c(60 / 255, 40 / 255, 90 / 255, 225 / 255) },
        { id: 'header', label: 'Cabecera', type: 'color', value: c(20 / 255, 12 / 255, 32 / 255, 248 / 255) },
        { id: 'panel', label: 'Panel', type: 'color', value: c(36 / 255, 22 / 255, 58 / 255, 240 / 255) },
        { id: 'border', label: 'Borde', type: 'color', value: c(88 / 255, 45 / 255, 150 / 255, 200 / 255) },
        { id: 'text', label: 'Texto', type: 'color', value: c(245 / 255, 235 / 255, 255 / 255, 1) },
        { id: 'muted', label: 'Texto secundario', type: 'color', value: c(200 / 255, 170 / 255, 230 / 255, 200 / 255) },
        { id: 'hover', label: 'Hover', type: 'color', value: c(168 / 255, 85 / 255, 247 / 255, 120 / 255) },
        { id: 'resetHud', label: 'Restablecer HUD', type: 'action', value: false },
        { id: 'resetLayout', label: 'Restablecer ventanas', type: 'action', value: false },
      ],
    }),
    // "Send pop messages": the two message lists are PRELOADED (non-empty
    // defaults) so the module already has messages the first time it opens.
    // textlist values are arrays of strings; one message per line in the UI.
    module({
      id: 'sendpopmessages',
      name: 'Send pop messages',
      description: 'Rotación D4C de 22 líneas ya cargada (texto plano, sin colores), en orden. Manda uno de la lista cuando un rival pope un totem o muera. Placeholders: !player!, !pops!, !totem!, !clientname!.',
      category: 'utility', canToggle: true, enabled: false,
      settings: [
        { id: 'popSendPop', label: 'Send pop message', type: 'bool', value: true },
        { id: 'popSendDeath', label: 'Send death message', type: 'bool', value: true },
        { id: 'popRandomMessage', label: 'Random messages (OFF = rotate in order)', type: 'bool', value: POP_RANDOM_MESSAGE },
        { id: 'popMessages', label: 'Pop messages', type: 'textlist', value: [...POP_MESSAGES] },
        { id: 'popDeathMessages', label: 'Death messages', type: 'textlist', value: [...DEATH_MESSAGES] },
        { id: 'testPop', label: 'Probar / Send test message', type: 'action', value: false },
      ],
    }),
    // Movement -> jetpack: forces the on-screen joystick knob fully forward
    // whenever the module is ON. No sprint flag, no speed slider, no settings.
    module({
      id: 'jetpack',
      name: 'jetpack',
      description: 'Always full-forward joystick while ON; no sprint flag.',
      category: 'movement', canToggle: true, enabled: false,
      settings: [],
    }),
  ];
}

export function defaultGuiWindows() {
  const out = {};
  for (const cat of CATEGORIES) out[cat.id] = { x: -1, y: -1, collapsed: false };
  return out;
}

export function createState() {
  return {
    version: CONFIG_VERSION,
    modules: createModules(),
    guiWindows: defaultGuiWindows(),
    layoutResetPending: false,
  };
}

export function findModule(state, id) {
  return state.modules.find((m) => m.id === id) || null;
}

/**
 * Restores defaults in place (keeps the very same module/setting objects so
 * the HUD and ClickGUI DOM nodes keep their bound references).
 */
export function resetState(state) {
  const fresh = createState();
  for (const m of state.modules) {
    const f = findModule(fresh, m.id);
    if (!f) continue;
    m.enabled = f.enabled;
    m.key = f.key;
    m.pos = f.pos ? [...f.pos] : null;
    m.defaultPos = f.defaultPos ? [...f.defaultPos] : null;
    for (const s of m.settings) {
      const fs = getSetting(f, s.id);
      if (fs) s.value = Array.isArray(fs.value) ? [...fs.value] : fs.value;
    }
  }
  state.guiWindows = defaultGuiWindows();
  state.layoutResetPending = false;
  return state;
}

export function getSetting(mod, id) {
  return mod.settings.find((s) => s.id === id) || null;
}

export function settingValue(mod, id) {
  const s = getSetting(mod, id);
  return s ? s.value : undefined;
}

export function formatValue(setting) {
  const v = setting.value;
  if (setting.type === 'enum') return setting.options[clampInt(v, 0, setting.options.length - 1)] ?? '?';
  if (setting.type === 'bool') return v ? 'Si' : 'No';
  if (setting.format === 'x') return `${Number(v).toFixed(2)}x`;
  if (setting.format === 'int') return String(Math.round(v));
  return String(Number(v).toFixed(2));
}

export function clampInt(v, lo, hi) {
  return Math.min(hi, Math.max(lo, Math.trunc(v)));
}

export function clampFloat(v, lo, hi) {
  return Math.min(hi, Math.max(lo, Number(v)));
}

// CSS helper: ImVec4 -> rgba()/hex.
export function rgba(color, alphaMul = 1) {
  const [r, g, b, a = 1] = color;
  return `rgba(${Math.round(r * 255)}, ${Math.round(g * 255)}, ${Math.round(b * 255)}, ${clampFloat(a * alphaMul, 0, 1)})`;
}

export function hex(color) {
  const [r, g, b] = color;
  return '#' + [r, g, b].map((v) => Math.round(clampFloat(v, 0, 1) * 255).toString(16).padStart(2, '0')).join('');
}

export function fromHex(hexString, alpha) {
  const s = hexString.replace('#', '');
  return [parseInt(s.slice(0, 2), 16) / 255, parseInt(s.slice(2, 4), 16) / 255, parseInt(s.slice(4, 6), 16) / 255, alpha];
}

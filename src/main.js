// main.js — Gatux Web bootstrap. Mirrors the mod's frame loop:
//   ui::draw() -> modules::frame() -> drawHud() -> clickgui::draw() -> config::tick()
// plus the DOM toolbar, chat, config import/export and debug switches.

import {
  VERSION, createState, findModule, getSetting, resetState,
} from './modules.js';
import {
  ConfigStore, applyConfig, downloadConfig, parseConfigText, serializeConfig,
} from './config.js';
import { Input, isTyping, keyName } from './input.js';
import { Hud } from './hud.js';
import { ClickGui } from './clickgui.js';
import { World, buildHotbar } from './world.js';
import { pickMessage, renderMessage } from './popMessages.js';

const $ = (id) => document.getElementById(id);
const app = $('app');
const joystickKnob = $('joystick-knob');
const joystickLabel = $('joystick-label');
const state = createState();
const store = new ConfigStore();
const input = new Input(window, document);
const world = new World($('world'));

let toastTimer = 0;
let popCursor = 0; // sequential cursor for the Send pop messages rotation
function toast(message) {
  const el = $('toast');
  el.textContent = message;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
}

function markDirty() {
  store.markDirty(Date.now());
  updateConfigPanel();
}

let hud, gui;
hud = new Hud($('hud-layer'), state, input, markDirty);
gui = new ClickGui($('gui-layer'), $('desc-tooltip'), state, input, { onChange: markDirty, toast });
buildHotbar($('hotbar'));

// ------------------------------------------------------------------ menu / chat
function setMenu(open) {
  input.setMenuOpen(open);
}

input.onMenuChange = (open) => {
  app.classList.toggle('menu-open', open);
  hud.setEditing(open);
  $('btn-menu').classList.toggle('active', open);
  if (!open) {
    gui.onClose();
    store.flush(state); // config.cpp::flush() on menu close
  }
};

const chat = $('chat');
const chatInput = $('chat-input');
let chatOpen = false;
function openChat() {
  chatOpen = true;
  input.externalTyping = true;
  chat.hidden = false;
  chatInput.value = '';
  chatInput.focus();
}
function closeChat() {
  chatOpen = false;
  input.externalTyping = false;
  chat.hidden = true;
  chatInput.blur();
}

// Capture phase: T opens chat, Esc closes it; the mod suppresses keybinds while typing.
window.addEventListener('keydown', (e) => {
  if (chatOpen) {
    if (e.code === 'Enter' || e.code === 'Escape') {
      if (e.code === 'Enter' && chatInput.value.trim()) toast(`Chat: ${chatInput.value.trim()}`);
      closeChat();
      e.preventDefault();
      e.stopImmediatePropagation();
    }
    return;
  }
  if (e.code === 'KeyT' && !input.menuOpen && !isTyping(document)) {
    openChat();
    e.preventDefault();
    e.stopImmediatePropagation();
  }
}, true);

// ------------------------------------------------------------------ toolbar
$('btn-menu').addEventListener('click', () => setMenu(!input.menuOpen));

const configPanel = $('config-panel');
function updateConfigPanel() {
  if (configPanel.hidden) return;
  const text = JSON.stringify(serializeConfig(state), null, 2);
  const pre = $('config-json');
  if (pre.textContent !== text) pre.textContent = text;
}
$('btn-config').addEventListener('click', () => {
  configPanel.hidden = !configPanel.hidden;
  $('btn-config').classList.toggle('active', !configPanel.hidden);
  updateConfigPanel();
});
$('btn-config-close').addEventListener('click', () => {
  configPanel.hidden = true;
  $('btn-config').classList.remove('active');
});
$('btn-export').addEventListener('click', () => {
  downloadConfig(state);
  toast('config.json descargado');
});
$('btn-import').addEventListener('click', () => $('file-import').click());
$('file-import').addEventListener('change', async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const config = parseConfigText(await file.text());
    const result = applyConfig(state, config);
    if (result.status === 'broken') throw new Error('formato no valido');
    gui.hidePicker();
    gui.binding = null;
    await store.write(state);
    toast(`config.json importado (${result.applied} entradas)`);
  } catch (err) {
    toast(`No se pudo importar: ${err.message}`);
  }
  e.target.value = '';
});
$('btn-reset').addEventListener('click', async () => {
  resetState(state);
  gui.expanded.clear();
  gui.syncExpanded();
  gui.hidePicker();
  gui.binding = null;
  markDirty();
  await store.flush(state);
  toast('Valores por defecto restablecidos');
});

window.addEventListener('resize', () => world.resize());

// ------------------------------------------------------------------ frame loop
let last = 0;
let fps = 60;
let lastStatus = 0;

function onFrame(m) {
  if (m.id !== 'clickgui') return;
  const resetHud = getSetting(m, 'resetHud');
  const resetLayout = getSetting(m, 'resetLayout');
  if (resetHud?.value) {
    resetHud.value = false;
    for (const mod of state.modules) if (mod.hud && mod.defaultPos) mod.pos = [...mod.defaultPos];
    markDirty();
    toast('Posiciones del HUD restablecidas');
  }
  if (resetLayout?.value) {
    resetLayout.value = false;
    state.layoutResetPending = true; // consumed by ClickGui::render()
    markDirty();
    toast('Ventanas del ClickGUI restablecidas');
  }
}

function frame(ts) {
  if (last) {
    const dt = Math.max(1, ts - last);
    fps = fps * 0.9 + (1000 / dt) * 0.1;
  }
  last = ts;

  world.draw(ts / 1000);

  // modules::frame(): keybind presses captured during gameplay.
  for (const key of input.takeBindPresses()) {
    for (const m of state.modules) {
      if (m.canToggle && m.key > 0 && m.key === key) {
        m.enabled = !m.enabled;
        markDirty();
        toast(`${m.name} ${m.enabled ? 'ON' : 'OFF'} (${keyName(key)})`);
      }
    }
  }
  for (const m of state.modules) if (m.enabled) onFrame(m);

  // "Send test message" action: render the next message in the PRELOADED
  // sequential rotation (or a random one if the setting is explicitly ON).
  const spm = findModule(state, 'sendpopmessages');
  const testPop = spm ? getSetting(spm, 'testPop') : null;
  if (testPop?.value) {
    testPop.value = false;
    const list = getSetting(spm, 'popMessages')?.value ?? [];
    const random = !!getSetting(spm, 'popRandomMessage')?.value;
    const pick = pickMessage(list, random ? 0 : popCursor, random);
    if (!random) popCursor = pick.index;
    const rendered = renderMessage(pick.message, { player: 'Notch', pops: 3 });
    toast(rendered);
    markDirty();
  }

  // Movement -> jetpack: preview the Android joystick being pushed fully
  // forward. No sprint flag or speed slider exists in either implementation.
  const jetpackOn = !!findModule(state, 'jetpack')?.enabled;
  app.classList.toggle('jetpack-on', jetpackOn);
  if (joystickKnob) {
    joystickKnob.style.transform = jetpackOn
      ? 'translate(-50%, -50%) translate(0px, -30px)'
      : 'translate(-50%, -50%)';
  }
  if (joystickLabel) {
    joystickLabel.textContent = jetpackOn
      ? 'jetpack · full forward · no sprint'
      : 'joystick · centered';
  }

  const stats = {
    fps,
    lCps: input.clicksPerSecond(1),
    rCps: input.clicksPerSecond(2),
  };
  hud.update(stats);
  gui.render();
  updateConfigPanel();
  store.tick(Date.now(), state);

  if (ts - lastStatus > 250) {
    lastStatus = ts;
    const on = state.modules.filter((m) => m.canToggle && m.enabled).length;
    const jetpackNote = jetpackOn ? ' · jetpack FULL' : '';
    $('status-text').textContent = input.menuOpen
      ? `menu abierto · ${on} modulos activos · ${Math.round(fps)} FPS${jetpackNote}`
      : `en partida · ${Math.round(fps)} FPS · ${stats.lCps}|${stats.rCps} CPS · ${on} modulos activos${jetpackNote}`;
  }
  requestAnimationFrame(frame);
}

// ------------------------------------------------------------------ boot
async function boot() {
  const loaded = await store.load();
  if (loaded.status === 'broken') {
    toast('config.json roto → .broken · usando valores por defecto');
  } else if (loaded.config) {
    applyConfig(state, loaded.config);
    toast(`config.json cargado (${loaded.config.version ?? '?'})`);
  } else {
    store.markDirty(); // write defaults shortly after first start
  }

  // Debug switches (README of the original mod): ?menu=1&expand=fps,clock
  // The web preview opens with the ClickGUI visible for discoverability;
  // ?menu=0 starts "in game" like the mod does.
  const params = new URLSearchParams(location.search);
  const expand = params.get('expand');
  if (expand) for (const id of expand.split(',')) if (findModule(state, id.trim())) gui.expanded.add(id.trim());
  gui.syncExpanded();
  if (params.get('menu') !== '0') setMenu(true);

  input.attach();
  requestAnimationFrame(frame);

  // Handy for poking at the port from the browser console.
  window.Gatux = { VERSION, state, input, hud, gui, store, serializeConfig, applyConfig, setMenu, toast };
}

boot();

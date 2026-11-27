// clickgui.js — DOM port of core/src/ui/clickgui.cpp.
// Five category windows, draggable headers, collapsible with right click,
// module rows (left = toggle, right = settings) and typed setting rows.

import {
  CATEGORIES, EMPTY_ROW_TEXT, EMPTY_ROW_DESC, VERSION,
  clampFloat, findModule, formatValue, fromHex, getSetting, hex, rgba,
} from './modules.js';
import { keyName } from './input.js';
import { joinMessageList, parseMessageList } from './popMessages.js';

const s = (m, id) => getSetting(m, id)?.value;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

const ICONS = {
  hud: '<rect x="1" y="2" width="10" height="7" fill="none" stroke="currentColor" stroke-width="1.2"/><line x1="4" y1="11" x2="8" y2="11" stroke="currentColor" stroke-width="1.2"/>',
  visual: '<circle cx="6" cy="6" r="5" fill="none" stroke="currentColor" stroke-width="1.2"/><circle cx="6" cy="6" r="2" fill="currentColor"/>',
  utility: '<path d="M6 1 L11 6 L6 11 L1 6 Z" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M6 4 L8 6 L6 8 L4 6 Z" fill="currentColor"/>',
  movement: '<path d="M6 1 L9 5 L7 5 L7 11 L5 11 L5 5 L3 5 Z" fill="currentColor"/>',
  client: '<rect x="1" y="1" width="4" height="4" fill="currentColor"/><rect x="7" y="1" width="4" height="4" fill="currentColor"/><rect x="1" y="7" width="4" height="4" fill="currentColor"/><rect x="7" y="7" width="4" height="4" fill="currentColor"/>',
};

export class ClickGui {
  constructor(layer, tooltip, state, input, hooks = {}) {
    this.layer = layer;
    this.tooltip = tooltip;
    this.state = state;
    this.input = input;
    this.onChange = hooks.onChange || (() => {});
    this.toast = hooks.toast || (() => {});
    this.expanded = new Set();
    this.binding = null;
    this.hoverDesc = '';
    this.windows = {};
    this.rows = {};
    this.applied = {};
    this.draggingSetting = null;
    this.pickerSetting = null;
    this.build();
  }

  build() {
    this.layer.innerHTML = '';
    for (const cat of CATEGORIES) {
      const win = document.createElement('div');
      win.className = 'cat-window';
      win.dataset.cat = cat.id;
      win.innerHTML = `
        <div class="cat-header" data-role="header">
          <svg class="icon" viewBox="0 0 12 12" aria-hidden="true">${ICONS[cat.id]}</svg>
          <span class="title">${cat.title}</span>
          <span class="count" data-role="count"></span>
        </div>
        <div class="cat-body" data-role="body"></div>`;
      const body = win.querySelector('[data-role="body"]');
      const mods = this.state.modules.filter((m) => m.category === cat.id);
      if (!mods.length) {
        const empty = document.createElement('div');
        empty.className = 'empty-row';
        empty.textContent = EMPTY_ROW_TEXT;
        empty.addEventListener('pointerenter', () => { this.hoverDesc = EMPTY_ROW_DESC; });
        empty.addEventListener('pointerleave', () => { this.hoverDesc = ''; });
        body.appendChild(empty);
      }
      for (const m of mods) body.appendChild(this.buildModule(m));
      this.bindWindow(win, cat);
      this.layer.appendChild(win);
      this.windows[cat.id] = win;
    }
    this.buildPicker();
    // Right click inside the GUI is part of the interaction model.
    this.layer.addEventListener('contextmenu', (e) => e.preventDefault());
    document.addEventListener('pointerdown', (e) => {
      if (this.picker && !this.picker.hidden && !this.picker.contains(e.target) && !e.target.closest('.setting-row')) this.hidePicker();
    });
  }

  buildModule(m) {
    const wrap = document.createElement('div');
    const row = document.createElement('div');
    row.className = 'module-row';
    row.innerHTML = `<span class="name">${m.name}</span><span class="right"><span class="keybind" data-role="key"></span><span class="chev" data-role="chev">▾</span></span>`;
    row.addEventListener('click', (e) => {
      if (e.button !== 0 || !m.canToggle) return;
      m.enabled = !m.enabled;
      this.onChange();
      this.toast(`${m.name}: ${m.enabled ? 'ON' : 'OFF'}`);
    });
    row.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      if (this.expanded.has(m.id)) this.expanded.delete(m.id);
      else this.expanded.add(m.id);
      this.syncExpanded();
    });
    row.addEventListener('pointerenter', () => { this.hoverDesc = m.description; });
    row.addEventListener('pointerleave', () => { this.hoverDesc = ''; });
    wrap.appendChild(row);

    const settings = document.createElement('div');
    settings.dataset.role = 'settings';
    settings.hidden = true;
    const settingRefs = [];
    for (const setting of m.settings) {
      const r = this.buildSettingRow(m, setting);
      settings.appendChild(r.el);
      settingRefs.push(r);
    }
    let keybindRef = null;
    if (m.canToggle) {
      keybindRef = this.buildKeybindRow(m);
      settings.appendChild(keybindRef.el);
    }
    wrap.appendChild(settings);
    this.rows[m.id] = { wrap, row, settings, settingRefs, keybindRef };
    return wrap;
  }

  buildSettingRow(m, setting) {
    const el = document.createElement('div');
    el.className = 'setting-row' + (setting.type === 'action' ? ' action' : '')
      + (setting.type === 'textlist' ? ' textlist' : '');
    el.innerHTML = `<div class="fill" data-role="fill"></div><div class="fill-line" data-role="fill-line"></div><span class="label">${setting.label}</span>`;
    let value = null, extra = null;

    switch (setting.type) {
      case 'bool':
        extra = document.createElement('span');
        extra.className = 'checkbox';
        extra.dataset.role = 'checkbox';
        el.appendChild(extra);
        el.addEventListener('click', (e) => {
          if (e.button !== 0) return;
          setting.value = !setting.value;
          this.onChange();
        });
        break;
      case 'float':
      case 'int': {
        value = document.createElement('span');
        value.className = 'value';
        el.appendChild(value);
        el.addEventListener('pointerdown', (e) => {
          if (e.button !== 0) return;
          el.setPointerCapture(e.pointerId);
          this.draggingSetting = el;
          this.applySlider(el, setting, e.clientX);
          e.preventDefault();
        });
        el.addEventListener('pointermove', (e) => {
          if (this.draggingSetting === el) this.applySlider(el, setting, e.clientX);
        });
        const end = () => { if (this.draggingSetting === el) this.draggingSetting = null; };
        el.addEventListener('pointerup', end);
        el.addEventListener('pointercancel', end);
        break;
      }
      case 'enum':
        value = document.createElement('span');
        value.className = 'value accent';
        el.appendChild(value);
        el.addEventListener('click', (e) => {
          if (e.button !== 0) return;
          setting.value = (setting.value + 1) % setting.options.length;
          this.onChange();
        });
        el.addEventListener('contextmenu', (e) => {
          e.preventDefault();
          setting.value = (setting.value - 1 + setting.options.length) % setting.options.length;
          this.onChange();
        });
        break;
      case 'color':
        extra = document.createElement('span');
        extra.className = 'swatch';
        extra.dataset.role = 'swatch';
        el.appendChild(extra);
        el.addEventListener('click', (e) => {
          if (e.button !== 0) return;
          this.showPicker(setting, el);
        });
        break;
      case 'textlist': {
        // Editable one-message-per-line list. Preloaded defaults already make
        // the module useful; the user can still add/remove lines freely.
        const wrap = document.createElement('div');
        wrap.className = 'textlist-wrap';
        value = document.createElement('span');
        value.className = 'value accent list-count';
        value.dataset.role = 'list-count';
        extra = document.createElement('textarea');
        extra.className = 'textlist-input';
        extra.dataset.role = 'textlist';
        extra.spellcheck = false;
        extra.rows = 6;
        extra.value = joinMessageList(setting.value);
        extra.setAttribute('aria-label', setting.label);
        extra.addEventListener('input', () => {
          setting.value = parseMessageList(extra.value);
          this.onChange();
        });
        // Keep clicks/drags inside the editor from bubbling to window handlers.
        extra.addEventListener('pointerdown', (e) => e.stopPropagation());
        extra.addEventListener('click', (e) => e.stopPropagation());
        wrap.appendChild(value);
        wrap.appendChild(extra);
        el.appendChild(wrap);
        break;
      }
      case 'action':
        el.title = setting.label;
        el.addEventListener('click', (e) => {
          if (e.button !== 0) return;
          setting.value = true; // consumed by modules::frame() in main.js
          this.onChange();
        });
        break;
    }

    if (setting.type === 'float' || setting.type === 'int') {
      el.addEventListener('pointerenter', () => { this.hoverDesc = `${setting.label}: arrastra para ajustar`; });
    } else {
      el.addEventListener('pointerenter', () => { this.hoverDesc = setting.label; });
    }
    el.addEventListener('pointerleave', () => { this.hoverDesc = ''; });
    return { el, setting, value, extra };
  }

  applySlider(el, setting, clientX) {
    const rect = el.getBoundingClientRect();
    const pct = clamp((clientX - rect.left) / Math.max(1, rect.width), 0, 1);
    let v = setting.min + (setting.max - setting.min) * pct;
    if (setting.format === 'int') v = Math.round(v);
    else v = Math.round(v * 100) / 100;
    if (v !== setting.value) {
      setting.value = v;
      this.onChange();
    }
  }

  buildKeybindRow(m) {
    const el = document.createElement('div');
    el.className = 'keybind-row';
    el.innerHTML = '<span class="label">Tecla</span><span class="value" data-role="key-value"></span>';
    el.addEventListener('click', (e) => {
      if (e.button !== 0) return;
      if (this.binding === m.id) {
        this.input.cancelKeyCapture();
        this.binding = null;
      } else {
        this.binding = m.id;
        this.input.startKeyCapture();
      }
    });
    el.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      if (this.binding === m.id) this.input.cancelKeyCapture();
      this.binding = null;
      m.key = 0;
      this.onChange();
    });
    el.addEventListener('pointerenter', () => { this.hoverDesc = 'Clic: asignar tecla (Esc la borra). Clic derecho: quitarla.'; });
    el.addEventListener('pointerleave', () => { this.hoverDesc = ''; });
    return { el };
  }

  bindWindow(win, cat) {
    const header = win.querySelector('[data-role="header"]');
    let start = null;
    header.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      const rect = win.getBoundingClientRect();
      start = { x: e.clientX, y: e.clientY, px: rect.left, py: rect.top };
      win.classList.add('dragging');
      header.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    header.addEventListener('pointermove', (e) => {
      if (!start) return;
      const w = this.state.guiWindows[cat.id];
      w.x = clamp(start.px + e.clientX - start.x, 0, Math.max(0, globalThis.innerWidth - win.offsetWidth));
      w.y = clamp(start.py + e.clientY - start.y, 0, Math.max(0, globalThis.innerHeight - header.offsetHeight));
      this.onChange();
    });
    const end = () => { start = null; win.classList.remove('dragging'); };
    header.addEventListener('pointerup', end);
    header.addEventListener('pointercancel', end);
    header.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      const w = this.state.guiWindows[cat.id];
      w.collapsed = !w.collapsed;
      this.onChange();
    });
  }

  buildPicker() {
    const p = document.createElement('div');
    p.id = 'picker';
    p.hidden = true;
    p.innerHTML = `
      <div class="picker-title"></div>
      <div class="picker-row"><input type="color" data-role="rgb" /><input class="picker-hex" data-role="hex" type="text" spellcheck="false" /></div>
      <div class="picker-row"><span>Alpha</span><input type="range" min="0" max="1" step="0.01" data-role="alpha" /><span data-role="alpha-value"></span></div>
      <button class="picker-close" data-role="close">Cerrar</button>`;
    const rgb = p.querySelector('[data-role="rgb"]');
    const hexInput = p.querySelector('[data-role="hex"]');
    const alpha = p.querySelector('[data-role="alpha"]');
    const alphaValue = p.querySelector('[data-role="alpha-value"]');
    const update = () => {
      if (!this.pickerSetting) return;
      const { setting } = this.pickerSetting;
      setting.value = fromHex(rgb.value, Number(alpha.value));
      hexInput.value = rgb.value;
      alphaValue.textContent = Number(alpha.value).toFixed(2);
      this.onChange();
    };
    rgb.addEventListener('input', update);
    hexInput.addEventListener('change', () => {
      if (/^#[0-9a-fA-F]{6}$/.test(hexInput.value.trim())) {
        rgb.value = hexInput.value.trim();
        update();
      } else hexInput.value = rgb.value;
    });
    alpha.addEventListener('input', update);
    p.querySelector('[data-role="close"]').addEventListener('click', () => this.hidePicker());
    p.addEventListener('keydown', (e) => e.stopPropagation());
    document.body.appendChild(p);
    this.picker = p;
    this.pickerEls = { rgb, hexInput, alpha, alphaValue };
  }

  showPicker(setting, row) {
    this.pickerSetting = { setting, row };
    const { rgb, hexInput, alpha, alphaValue } = this.pickerEls;
    rgb.value = hex(setting.value);
    hexInput.value = rgb.value;
    alpha.value = String(setting.value[3] ?? 1);
    alphaValue.textContent = Number(alpha.value).toFixed(2);
    const rect = row.getBoundingClientRect();
    this.picker.style.left = `${clamp(rect.left, 8, Math.max(8, globalThis.innerWidth - 236))}px`;
    this.picker.style.top = `${clamp(rect.bottom + 4, 8, Math.max(8, globalThis.innerHeight - 190))}px`;
    this.picker.querySelector('.picker-title').textContent = setting.label;
    this.picker.hidden = false;
  }

  hidePicker() {
    if (this.picker) this.picker.hidden = true;
    this.pickerSetting = null;
  }

  syncExpanded() {
    for (const m of this.state.modules) {
      const ref = this.rows[m.id];
      if (ref) ref.settings.hidden = !this.expanded.has(m.id);
    }
  }

  onClose() {
    if (this.binding) {
      this.input.cancelKeyCapture();
      this.binding = null;
    }
    this.hidePicker();
    this.hoverDesc = '';
  }

  pollKeybind() {
    if (!this.binding) return;
    const k = this.input.takeCapturedKey();
    if (k === -1) return;
    if (k >= 0) {
      const m = findModule(this.state, this.binding);
      if (m) {
        m.key = k;
        this.onChange();
        this.toast(`${m.name} → tecla ${keyName(k)}`);
      }
    } else if (k === -2) {
      this.toast('Esa tecla abre el menu y no se puede asignar');
    }
    this.binding = null;
  }

  applyTheme() {
    const gui = findModule(this.state, 'clickgui');
    if (!gui) return 1;
    const css = (id) => rgba(s(gui, id));
    // Set on :root so the color picker (appended to <body>) inherits too.
    const root = document.documentElement;
    root.style.setProperty('--s', s(gui, 'scale'));
    for (const [key, id] of Object.entries({
      '--accent': 'accent', '--on': 'moduleOn', '--off': 'moduleOff', '--header': 'header',
      '--panel': 'panel', '--border': 'border', '--text': 'text', '--muted': 'muted', '--hover': 'hover',
    })) root.style.setProperty(key, css(id));
    const headerColor = s(gui, 'header');
    root.style.setProperty('--backdrop', `rgba(${Math.round(headerColor[0] * 255)}, ${Math.round(headerColor[1] * 255)}, ${Math.round(headerColor[2] * 255)}, 0.35)`);
    const backdrop = document.getElementById('backdrop');
    if (backdrop) backdrop.style.display = s(gui, 'backdrop') ? '' : 'none';
    return s(gui, 'scale');
  }

  defaultPositions(scale) {
    const W = 215 * scale, gap = 18 * scale;
    const total = CATEGORIES.length * W + (CATEGORIES.length - 1) * gap;
    const startX = Math.max(20 * scale, (globalThis.innerWidth - total) * 0.5);
    const y = Math.floor(globalThis.innerHeight * 0.12);
    return CATEGORIES.map((cat, i) => [Math.floor(startX + i * (W + gap)), y]);
  }

  render() {
    const scale = this.applyTheme();
    this.pollKeybind();
    const defaults = this.defaultPositions(scale);
    const reset = this.state.layoutResetPending;
    if (reset) {
      for (const cat of CATEGORIES) this.state.guiWindows[cat.id] = { x: -1, y: -1, collapsed: false };
      this.state.layoutResetPending = false;
      this.applied = {};
    }

    CATEGORIES.forEach((cat, i) => {
      const win = this.windows[cat.id];
      const w = this.state.guiWindows[cat.id];
      const useDefault = w.x < 0 || w.y < 0;
      let x = useDefault ? defaults[i][0] : w.x;
      let y = useDefault ? defaults[i][1] : w.y;
      const maxX = Math.max(0, globalThis.innerWidth - win.offsetWidth);
      const maxY = Math.max(0, globalThis.innerHeight - win.querySelector('.cat-header').offsetHeight);
      const cx = clamp(x, 0, maxX), cy = clamp(y, 0, maxY);
      if (cx !== x || cy !== y) {
        w.x = cx; w.y = cy;
        this.onChange();
      }
      const key = `${Math.round(cx)},${Math.round(cy)}`;
      if (this.applied[cat.id] !== key || reset) {
        win.style.left = `${cx}px`;
        win.style.top = `${cy}px`;
        this.applied[cat.id] = key;
      }
      win.querySelector('[data-role="body"]').hidden = w.collapsed;
      const mods = this.state.modules.filter((m) => m.category === cat.id);
      const on = mods.filter((m) => m.enabled).length;
      win.querySelector('[data-role="count"]').textContent = w.collapsed ? '+' : `${on}/${mods.length}`;
    });

    this.syncExpanded();
    const gui = findModule(this.state, 'clickgui');
    const showKeybinds = gui ? s(gui, 'keybinds') : true;

    for (const m of this.state.modules) {
      const ref = this.rows[m.id];
      if (!ref) continue;
      ref.row.classList.toggle('enabled', !!m.enabled);
      const keyEl = ref.row.querySelector('[data-role="key"]');
      keyEl.textContent = showKeybinds && m.key > 0 ? keyName(m.key) : '';
      ref.row.querySelector('[data-role="chev"]').textContent = this.expanded.has(m.id) ? '▴' : '▾';
      if (!m.canToggle) ref.row.style.cursor = 'default';
      for (const r of ref.settingRefs) this.updateSettingRow(r);
      if (ref.keybindRef) {
        ref.keybindRef.el.querySelector('[data-role="key-value"]').textContent =
          this.binding === m.id ? '...' : keyName(m.key);
      }
    }

    if (gui && s(gui, 'descriptions') && this.hoverDesc) {
      this.tooltip.textContent = this.hoverDesc;
      this.tooltip.classList.add('show');
    } else {
      this.tooltip.classList.remove('show');
    }
  }

  updateSettingRow({ el, setting, value, extra }) {
    switch (setting.type) {
      case 'bool':
        extra?.classList.toggle('on', !!setting.value);
        break;
      case 'float':
      case 'int': {
        const pct = setting.max > setting.min
          ? clamp((setting.value - setting.min) / (setting.max - setting.min), 0, 1) : 0;
        el.querySelector('[data-role="fill"]').style.width = `${pct * 100}%`;
        el.querySelector('[data-role="fill-line"]').style.width = `${pct * 100}%`;
        if (value) value.textContent = formatValue(setting);
        break;
      }
      case 'enum':
        if (value) value.textContent = formatValue(setting);
        break;
      case 'color':
        if (extra) extra.style.background = hex(setting.value);
        break;
      case 'textlist': {
        const list = Array.isArray(setting.value) ? setting.value : [];
        if (value) value.textContent = `${list.length} mensajes`;
        // Don't clobber the text the user is currently typing.
        if (extra && document.activeElement !== extra) {
          const joined = joinMessageList(list);
          if (extra.value !== joined) extra.value = joined;
        }
        break;
      }
      case 'action':
        el.classList.toggle('active', !!setting.value);
        break;
    }
  }
}

// Keep these exports for the debug console and tests.
export { VERSION, clampFloat };

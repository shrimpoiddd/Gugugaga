// input.js — port of core/src/input/input.cpp + sdk/include/gatux/gamewindow_api.h
// KeyCode values are Windows virtual-key style, used verbatim by config.json
// so keybinds saved by this port are readable by the original C++ mod.

export const GW = {
  BACKSPACE: 8, TAB: 9, ENTER: 13,
  LEFT_SHIFT: 16, RIGHT_SHIFT: 16 | 256,
  LEFT_CTRL: 17, RIGHT_CTRL: 17 | 256,
  LEFT_ALT: 0x12, RIGHT_ALT: 0x12 | 256,
  ESCAPE: 27, SPACE: 32,
  PAGE_UP: 33, PAGE_DOWN: 34, END: 35, HOME: 36,
  LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40,
  INSERT: 45, DELETE: 46,
  KEY_0: 48, KEY_A: 65, F1: 112,
};

const SPECIAL = {
  Backspace: GW.BACKSPACE, Tab: GW.TAB, Enter: GW.ENTER, NumpadEnter: GW.ENTER,
  ShiftLeft: GW.LEFT_SHIFT, ShiftRight: GW.RIGHT_SHIFT,
  ControlLeft: GW.LEFT_CTRL, ControlRight: GW.RIGHT_CTRL,
  AltLeft: GW.LEFT_ALT, AltRight: GW.RIGHT_ALT,
  Escape: GW.ESCAPE, Space: GW.SPACE,
  PageUp: GW.PAGE_UP, PageDown: GW.PAGE_DOWN, End: GW.END, Home: GW.HOME,
  ArrowLeft: GW.LEFT, ArrowUp: GW.UP, ArrowRight: GW.RIGHT, ArrowDown: GW.DOWN,
  Insert: GW.INSERT, Delete: GW.DELETE,
};

/** KeyboardEvent.code -> GameWindow KeyCode (null when unmapped). */
export function codeToKey(code) {
  if (!code) return null;
  if (Object.prototype.hasOwnProperty.call(SPECIAL, code)) return SPECIAL[code];
  let m = /^Key([A-Z])$/.exec(code);
  if (m) return GW.KEY_A + (m[1].charCodeAt(0) - 65);
  m = /^Digit([0-9])$/.exec(code) || /^Numpad([0-9])$/.exec(code);
  if (m) return GW.KEY_0 + Number(m[1]);
  m = /^F([1-9]|1[0-2])$/.exec(code);
  if (m) return GW.F1 + Number(m[1]) - 1;
  return null;
}

export function isToggleKey(key) {
  return key === GW.RIGHT_SHIFT || key === GW.INSERT;
}

/** Same labels as input.cpp::keyName(), including the Spanish names. */
export function keyName(key) {
  if (!key || key <= 0) return 'Ninguna';
  if (key >= GW.KEY_A && key <= GW.KEY_A + 25) return String.fromCharCode(65 + key - GW.KEY_A);
  if (key >= GW.KEY_0 && key <= GW.KEY_0 + 9) return String.fromCharCode(48 + key - GW.KEY_0);
  if (key >= GW.F1 && key <= GW.F1 + 11) return `F${1 + key - GW.F1}`;
  const names = {
    [GW.BACKSPACE]: 'Retroceso', [GW.TAB]: 'Tab', [GW.ENTER]: 'Enter',
    [GW.LEFT_SHIFT]: 'Shift izq', [GW.LEFT_CTRL]: 'Ctrl izq', [GW.RIGHT_CTRL]: 'Ctrl der',
    [GW.LEFT_ALT]: 'Alt', [GW.RIGHT_ALT]: 'AltGr', [GW.SPACE]: 'Espacio',
    [GW.PAGE_UP]: 'RePag', [GW.PAGE_DOWN]: 'AvPag', [GW.END]: 'Fin', [GW.HOME]: 'Inicio',
    [GW.LEFT]: 'Izquierda', [GW.UP]: 'Arriba', [GW.RIGHT]: 'Derecha', [GW.DOWN]: 'Abajo',
    [GW.DELETE]: 'Supr',
  };
  return names[key] ?? `#${key}`;
}

export function isTyping(doc = globalThis.document) {
  const el = doc?.activeElement;
  if (!el) return false;
  const tag = el.tagName?.toLowerCase();
  return tag === 'input' || tag === 'textarea' || tag === 'select' || el.isContentEditable === true;
}

/** DOM button (0=left, 1=middle, 2=right) -> GameWindow button (1=left, 2=right, 3=middle). */
export function domButton(button) {
  return button === 0 ? 1 : button === 2 ? 2 : 3;
}

const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now()) / 1000;

/**
 * Live input state: keys, mouse buttons, CPS ring buffers, gameplay bind
 * presses and the ClickGUI key-capture protocol.
 * Pure helpers above are testable without a DOM; this class needs one.
 */
export class Input {
  constructor(target = globalThis.window, doc = globalThis.document) {
    this.target = target;
    this.doc = doc;
    this.keys = new Set();
    this.mouse = [false, false, false, false]; // index 1..3
    this.clicks = { 1: [], 2: [] };
    this.bindPresses = [];
    this.capturing = false;
    this.captured = -1;
    this.menuOpen = false;
    this.externalTyping = false; // chat box open
    this.onMenuChange = () => {};
    this._bound = {};
  }

  attach() {
    if (!this.target) return;
    const b = this._bound = {
      keydown: (e) => this.onKeyDown(e),
      keyup: (e) => this.onKeyUp(e),
      mousedown: (e) => this.onMouseDown(e),
      mouseup: (e) => this.onMouseUp(e),
      blur: () => this.releaseAll(),
      contextmenu: () => {},
    };
    this.target.addEventListener('keydown', b.keydown);
    this.target.addEventListener('keyup', b.keyup);
    this.target.addEventListener('mousedown', b.mousedown);
    this.target.addEventListener('mouseup', b.mouseup);
    this.target.addEventListener('blur', b.blur);
  }

  detach() {
    if (!this.target || !this._bound) return;
    for (const [name, fn] of Object.entries(this._bound)) this.target.removeEventListener(name, fn);
    this._bound = {};
  }

  releaseAll() {
    this.keys.clear();
    this.mouse = [false, false, false, false];
  }

  setMenuOpen(open) {
    if (this.menuOpen === open) return;
    this.menuOpen = open;
    if (!open) this.releaseAll();
    this.onMenuChange(open);
  }

  onKeyDown(e) {
    const key = codeToKey(e.code);
    if (key === null) return;
    const typing = this.externalTyping || isTyping(this.doc);

    // Keybind capture: Esc clears, menu keys are rejected, everything else binds.
    if (this.capturing && !e.repeat) {
      this.captured = key === GW.ESCAPE ? 0 : isToggleKey(key) ? -2 : key;
      this.capturing = false;
      e.preventDefault();
      return;
    }

    this.keys.add(key);
    if (isToggleKey(key)) {
      if (!e.repeat && !typing) this.setMenuOpen(!this.menuOpen);
      e.preventDefault();
      return;
    }
    if (!this.menuOpen) {
      // Module keybinds fire only in gameplay, never while typing in chat.
      if (!typing && !e.repeat && this.bindPresses.length < 64) this.bindPresses.push(key);
      return;
    }
    if (key === GW.ESCAPE) {
      if (!e.repeat) this.setMenuOpen(false);
      e.preventDefault();
      return;
    }
    if ([GW.SPACE, GW.UP, GW.DOWN, GW.LEFT, GW.RIGHT, GW.TAB, GW.PAGE_UP, GW.PAGE_DOWN].includes(key)) {
      e.preventDefault();
    }
  }

  onKeyUp(e) {
    const key = codeToKey(e.code);
    if (key !== null) this.keys.delete(key);
  }

  onMouseDown(e) {
    const b = domButton(e.button);
    if (b >= 1 && b <= 3) this.mouse[b] = true;
    if (b === 1 || b === 2) this.recordClick(b); // CPS counts every click, menu open or not
  }

  onMouseUp(e) {
    const b = domButton(e.button);
    if (b >= 1 && b <= 3) this.mouse[b] = false;
  }

  recordClick(button) {
    const ring = this.clicks[button];
    ring.push(now());
    if (ring.length > 128) ring.shift();
  }

  clicksPerSecond(button) {
    const ring = this.clicks[button];
    if (!ring) return 0;
    const cutoff = now() - 1;
    return ring.reduce((n, t) => n + (t > cutoff ? 1 : 0), 0);
  }

  keyDown(key) { return this.keys.has(key); }
  mouseDown(button) { return !!this.mouse[button]; }
  takeBindPresses() { const out = this.bindPresses; this.bindPresses = []; return out; }

  startKeyCapture() { this.captured = -1; this.capturing = true; }
  cancelKeyCapture() { this.capturing = false; this.captured = -1; }
  capturingKey() { return this.capturing; }
  takeCapturedKey() { const v = this.captured; this.captured = -1; return v; }
}

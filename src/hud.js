// hud.js — DOM port of core/src/modules/hud/*.cpp and ui.cpp::drawHud().
// Text boxes use the same 18*s font, 9x5*s padding, 6*s rounding and 1px
// drop shadow as hud_common.cpp; keystrokes uses the 42*s / 4*s geometry.

import { GW, keyName } from './input.js';
import { getSetting, rgba, VERSION } from './modules.js';

const s = (m, id) => getSetting(m, id)?.value;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function clockText(m, date) {
  const fmt = s(m, 'format');
  const seconds = s(m, 'seconds');
  let h = date.getHours();
  let suffix = '';
  if (fmt === 1) {
    suffix = h < 12 ? ' AM' : ' PM';
    h = h % 12 === 0 ? 12 : h % 12;
  }
  const pad = (n) => String(n).padStart(2, '0');
  return seconds
    ? `${pad(h)}:${pad(date.getMinutes())}:${pad(date.getSeconds())}${suffix}`
    : `${pad(h)}:${pad(date.getMinutes())}${suffix}`;
}

export class Hud {
  constructor(layer, state, input, onChange) {
    this.layer = layer;
    this.state = state;
    this.input = input;
    this.onChange = onChange;
    this.els = {};
    this.editing = false;
    this.build();
  }

  build() {
    this.layer.innerHTML = '';
    for (const m of this.state.modules) {
      if (!m.hud) continue;
      const el = document.createElement('div');
      el.className = 'hud-element';
      el.dataset.id = m.id;
      el.innerHTML = `<div class="hud-name">${m.name}</div>`;
      const content = m.id === 'keystrokes' ? this.buildKeystrokes() : this.buildTextBox(m);
      el.appendChild(content);
      this.bindDrag(el, m);
      el.addEventListener('pointerenter', () => { if (this.editing) el.classList.add('hovered'); });
      el.addEventListener('pointerleave', () => el.classList.remove('hovered'));
      this.layer.appendChild(el);
      this.els[m.id] = el;
    }
  }

  buildTextBox(m) {
    const box = document.createElement('div');
    box.className = 'hud-box' + (m.id === 'watermark' ? ' with-accent' : '');
    box.setAttribute('data-role', 'box');
    return box;
  }

  buildKeystrokes() {
    const wrap = document.createElement('div');
    wrap.className = 'keystrokes';
    wrap.innerHTML = `
      <div class="ks-row spacer-first"><div class="ks-spacer"></div><div class="key" data-k="W">W</div><div class="ks-spacer"></div></div>
      <div class="ks-row"><div class="key" data-k="A">A</div><div class="key" data-k="S">S</div><div class="key" data-k="D">D</div></div>
      <div class="ks-row mouse" data-role="mouse-row">
        <div class="key" data-k="LMB"><span>LMB</span><span class="small" data-role="lmb-cps"></span></div>
        <div class="key" data-k="RMB"><span>RMB</span><span class="small" data-role="rmb-cps"></span></div>
      </div>
      <div class="ks-row space" data-role="space-row"><div class="key" data-k="SPACE"><span class="bar"></span></div></div>`;
    return wrap;
  }

  bindDrag(el, m) {
    let start = null;
    el.addEventListener('pointerdown', (e) => {
      if (!this.editing || e.button !== 0) return;
      start = { x: e.clientX, y: e.clientY, pos: [...m.pos] };
      el.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    el.addEventListener('pointermove', (e) => {
      if (!start) return;
      m.pos = [
        clamp(start.pos[0] + (e.clientX - start.x) / globalThis.innerWidth, 0, 1),
        clamp(start.pos[1] + (e.clientY - start.y) / globalThis.innerHeight, 0, 1),
      ];
      this.onChange();
    });
    const end = () => { start = null; };
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
  }

  setEditing(open) {
    this.editing = open;
    if (!open) for (const el of Object.values(this.els)) el.classList.remove('hovered');
  }

  update(stats) {
    const W = globalThis.innerWidth, H = globalThis.innerHeight;
    const date = new Date();
    for (const m of this.state.modules) {
      if (!m.hud) continue;
      const el = this.els[m.id];
      if (!el) continue;
      el.style.display = m.enabled ? '' : 'none';
      if (!m.enabled) continue;

      const scale = s(m, 'scale') ?? 1;
      el.style.setProperty('--hs', scale);
      const x = clamp(m.pos[0] * W, 0, Math.max(0, W - el.offsetWidth));
      const y = clamp(m.pos[1] * H, 0, Math.max(0, H - el.offsetHeight));
      el.style.left = `${x}px`;
      el.style.top = `${y}px`;

      if (m.id === 'keystrokes') {
        this.updateKeystrokes(el, m, stats);
      } else {
        this.updateTextBox(el, m, stats, date);
      }
    }
  }

  updateTextBox(el, m, stats, date) {
    const box = el.querySelector('[data-role="box"]');
    const text = s(m, 'text'), bg = s(m, 'bg');
    el.style.setProperty('--hud-text', rgba(text));
    el.style.setProperty('--hud-bg', s(m, 'background') ? rgba(bg) : 'transparent');
    box.classList.toggle('no-bg', !s(m, 'background'));
    if (m.id === 'watermark') {
      el.style.setProperty('--hud-accent', rgba(s(m, 'accent')));
      box.textContent = s(m, 'version') ? `Gatux ${VERSION}` : 'Gatux';
    } else if (m.id === 'fps') {
      box.textContent = `${Math.round(stats.fps)} FPS`;
    } else if (m.id === 'cps') {
      const l = stats.lCps, r = stats.rCps;
      box.textContent = s(m, 'mode') === 0 ? `${l} CPS` : `${l} | ${r} CPS`;
    } else if (m.id === 'clock') {
      box.textContent = clockText(m, date);
    }
  }

  updateKeystrokes(el, m, stats) {
    const text = s(m, 'text'), textP = s(m, 'textPressed'), bg = s(m, 'bg'), bgP = s(m, 'bgPressed');
    el.style.setProperty('--ks-bg', rgba(bg));
    el.style.setProperty('--ks-bg-pressed', rgba(bgP));
    el.style.setProperty('--ks-text', rgba(text));
    el.style.setProperty('--ks-text-pressed', rgba(textP));
    el.style.setProperty('--ks-round', `${(s(m, 'rounding') ?? 5) * (s(m, 'scale') ?? 1)}px`);

    const showMouse = s(m, 'mouse'), showSpace = s(m, 'space'), showCps = s(m, 'cps');
    el.querySelector('[data-role="mouse-row"]').hidden = !showMouse;
    el.querySelector('[data-role="space-row"]').hidden = !showSpace;
    el.querySelector('[data-role="lmb-cps"]').textContent = showCps ? `${stats.lCps} CPS` : '';
    el.querySelector('[data-role="rmb-cps"]').textContent = showCps ? `${stats.rCps} CPS` : '';

    const down = {
      W: this.input.keyDown(GW.KEY_A + ('W'.charCodeAt(0) - 65)),
      A: this.input.keyDown(GW.KEY_A),
      S: this.input.keyDown(GW.KEY_A + ('S'.charCodeAt(0) - 65)),
      D: this.input.keyDown(GW.KEY_A + ('D'.charCodeAt(0) - 65)),
      SPACE: this.input.keyDown(GW.SPACE),
      LMB: this.input.mouseDown(1),
      RMB: this.input.mouseDown(2),
    };
    for (const key of el.querySelectorAll('.key')) {
      key.classList.toggle('pressed', !!down[key.dataset.k]);
    }
    // Debug helper: show the currently held key in the element tooltip.
    el.title = Object.entries(down).filter(([, v]) => v).map(([k]) => k).join(' ') || m.name;
  }
}

// Re-exported for the config/keybind panel and tests.
export { keyName };

// world.js — lightweight procedural "game view" backdrop. The original mod
// draws its HUD over Minecraft itself; this port needs something to draw over.

const ITEMS = [
  ['#7b5230', '#a9793f'], ['#8a8a8a', '#c0c0c0'], ['#4f7a3a', '#79ad55'],
  ['#9b6b3e', '#c89455'], ['#3f5f8a', '#6d9bd0'], ['#6d3a3a', '#a95c5c'],
  ['#d8c27a', '#f0dda0'], ['#4a3b6b', '#7b62b0'], ['#5a4632', '#8d6c4a'],
];

export function buildHotbar(el) {
  if (!el) return;
  el.innerHTML = '';
  ITEMS.forEach(([a, b], i) => {
    const slot = document.createElement('div');
    slot.className = 'hotbar-slot' + (i === 0 ? ' selected' : '');
    const item = document.createElement('div');
    item.className = 'item';
    item.style.background = `linear-gradient(135deg, ${b}, ${a})`;
    item.style.boxShadow = `inset -3px -3px 0 ${a}, inset 3px 3px 0 ${b}`;
    slot.appendChild(item);
    if (i === 0 || i === 2 || i === 6) {
      const count = document.createElement('span');
      count.className = 'count';
      count.textContent = String(64 - i * 7);
      slot.appendChild(count);
    }
    el.appendChild(slot);
  });
}

export class World {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.w = 0;
    this.h = 0;
    this.clouds = Array.from({ length: 7 }, (_, i) => ({
      x: (i * 0.19 + 0.03) % 1, y: 0.08 + (i % 3) * 0.055, w: 0.10 + (i % 4) * 0.035, speed: 0.004 + (i % 3) * 0.002,
    }));
    this.particles = Array.from({ length: 26 }, () => ({ x: Math.random(), y: Math.random(), s: 1 + Math.random() * 2, v: 0.01 + Math.random() * 0.02 }));
    this.resize();
  }

  resize() {
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2);
    this.w = globalThis.innerWidth;
    this.h = globalThis.innerHeight;
    this.canvas.width = Math.round(this.w * dpr);
    this.canvas.height = Math.round(this.h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  draw(t) {
    const { ctx, w, h } = this;
    if (!ctx || !w || !h) return;
    const horizon = h * 0.56;

    // Sky
    const sky = ctx.createLinearGradient(0, 0, 0, horizon);
    sky.addColorStop(0, '#160f2c');
    sky.addColorStop(0.55, '#4b2c68');
    sky.addColorStop(1, '#a4628f');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, horizon + 1);

    // Sun / glow
    const sx = w * 0.76, sy = horizon * 0.42;
    const glow = ctx.createRadialGradient(sx, sy, 4, sx, sy, w * 0.22);
    glow.addColorStop(0, 'rgba(255,214,170,.85)');
    glow.addColorStop(0.25, 'rgba(255,160,190,.28)');
    glow.addColorStop(1, 'rgba(255,160,190,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, horizon);
    ctx.fillStyle = '#ffe3bf';
    ctx.fillRect(sx - 22, sy - 22, 44, 44);

    // Clouds
    ctx.fillStyle = 'rgba(255,235,255,.12)';
    for (const c of this.clouds) {
      const x = ((c.x + t * c.speed) % 1.25 - 0.12) * w;
      const y = c.y * h;
      const cw = c.w * w, ch = 16 + c.w * 60;
      ctx.fillRect(x, y, cw, ch);
      ctx.fillRect(x + cw * 0.18, y - ch * 0.45, cw * 0.55, ch * 0.6);
    }

    // Distant hills (blocky silhouettes)
    ctx.fillStyle = '#33244d';
    for (let i = 0; i < 26; i++) {
      const bw = w / 26;
      const bh = 22 + Math.abs(Math.sin(i * 1.7)) * 46;
      ctx.fillRect(i * bw, horizon - bh, bw + 1, bh + 2);
    }
    ctx.fillStyle = '#241a38';
    for (let i = 0; i < 18; i++) {
      const bw = w / 18;
      const bh = 12 + Math.abs(Math.cos(i * 2.1)) * 30;
      ctx.fillRect(i * bw, horizon - bh, bw + 1, bh + 2);
    }

    // Ground: rows of blocks with a simple perspective.
    const rows = 9;
    for (let r = 0; r < rows; r++) {
      const y0 = horizon + (h - horizon) * Math.pow(r / rows, 1.35);
      const y1 = horizon + (h - horizon) * Math.pow((r + 1) / rows, 1.35);
      const size = 26 + r * 10;
      const cols = Math.ceil(w / size) + 2;
      for (let cx = 0; cx < cols; cx++) {
        const seed = Math.sin(cx * 12.9898 + r * 78.233) * 43758.5453;
        const n = seed - Math.floor(seed);
        const grass = r === 0;
        let base = grass ? '#5b8b3e' : n > 0.82 ? '#6b5140' : n > 0.55 ? '#5a4436' : '#4c382d';
        if (grass && n > 0.9) base = '#6fa349';
        ctx.fillStyle = base;
        ctx.fillRect(cx * size, y0, size - 1, y1 - y0 - 1);
        if (r === 0) {
          ctx.fillStyle = 'rgba(120,175,80,.9)';
          ctx.fillRect(cx * size, y0, size - 1, 5);
        }
        ctx.fillStyle = 'rgba(0,0,0,.10)';
        ctx.fillRect(cx * size + size - 3, y0, 3, y1 - y0 - 1);
      }
    }

    // A few blocky trees near the horizon.
    const trees = [[0.13, 0.50], [0.31, 0.52], [0.62, 0.49], [0.88, 0.52]];
    for (const [tx, ty] of trees) {
      const x = tx * w, y = ty * h, s = 16;
      ctx.fillStyle = '#4a3222';
      ctx.fillRect(x - s / 3, y - s * 2.6, s * 0.66, s * 2.7);
      ctx.fillStyle = '#3f7a35';
      ctx.fillRect(x - s * 1.1, y - s * 3.5, s * 2.2, s * 1.3);
      ctx.fillStyle = '#4c8f3c';
      ctx.fillRect(x - s * 0.8, y - s * 4.1, s * 1.6, s * 1.0);
    }

    // Floating particles
    ctx.fillStyle = 'rgba(255,225,255,.35)';
    for (const p of this.particles) {
      const x = p.x * w;
      const y = ((p.y - t * p.v) % 1 + 1) % 1 * h;
      ctx.fillRect(x, y, p.s, p.s);
    }
  }
}

// Akkii Clips 2.5D Bright Studio Canvas Engine:
// Bright sunlit backgrounds, volumetric studio light beams, magnifying cutaway lenses,
// 2.5D perspective wheels/boxes, expressive chibi engineers, and word-synced captions.
export const W = 1080;
export const H = 1920;

export let ctx = null;
export function setCtx(c) { ctx = c; }

export const C = {
  ochre: '#f4c552',
  ochreDark: '#d49a2a',
  cobalt: '#234678',
  cobaltMid: '#3665a3',
  chalk: '#fffdf7',
  cream: '#fbf4e2',
  terra: '#eb6a3d',
  terraDark: '#b8431b',
  ink: '#18141c',
  teal: '#1db5a6',
  tealLight: '#e3faf7',
  red: '#e03131',
  redLight: '#ffe8e8',
  gold: '#ffd43b',
  wood: '#b07846',
  woodDark: '#7a4d26',
  wallTop: '#fff9eb',
  wallBot: '#f5e4bc',
  steel: '#b8c4d4',
  steelDark: '#5b6b82',
  grass: '#7ec850',
  grassDark: '#5ea337',
  skyTop: '#7cc6fe',
  skyBot: '#fff9e6',
  skin: '#fde4c8',
  blush: '#ff9b94',
};

export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, k) => a + (b - a) * k;
export const seg = (t, a, b) => clamp((t - a) / Math.max(1e-5, b - a));
export const eo = (x) => 1 - (1 - x) ** 3;
export const ei = (x) => x ** 3;
export const eio = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2);
export const eob = (x) => { const c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2; };
export const rnd = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

// Word timing & narration helpers
export const T = { dur: 10, words: [], shotIdx: 0 };
export function setTiming(words, dur) { T.words = words; T.dur = dur; }
export function setShotIndex(i) { T.shotIdx = i; }
export function Wd(word, n = 0) {
  if (word === '__START__') return 0;
  const clean = String(word).replace(/[^\w'-]/g, '').toLowerCase();
  const hits = T.words.filter((x) => x.w.replace(/[^\w'-]/g, '').toLowerCase() === clean);
  if (!hits.length) return 0;
  return hits[Math.min(n, hits.length - 1)].s;
}
export function wordAt(t) {
  for (const w of T.words) if (t >= w.s && t <= w.e) return w.w.replace(/[^\w'-]/g, '').toLowerCase();
  return '';
}

export function rr(x, y, w, h, r = 14) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}
export function fillStroke(fill, lw = 6, stroke = C.ink) {
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw > 0) { ctx.lineWidth = lw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
}
export function shadowEllipse(cx, cy, rx, ry, alpha = 0.18) {
  ctx.save();
  ctx.fillStyle = `rgba(24,20,28,${alpha})`;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

export function bigText(txt, x, y, size = 76, fill = C.chalk, rot = 0, sc = 1) {
  const safeSc = clamp(Number(sc) || 1, 0.01, 1.8);
  const safeSize = clamp(Number(size) || 76, 16, 110);
  const safeFill = typeof fill === 'string' && fill ? fill : C.chalk;
  const safeRot = Number.isFinite(+rot) && Math.abs(+rot) <= 0.65 ? +rot : 0;
  const str = String(txt ?? '');
  if (!str) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(safeRot);
  ctx.font = `900 ${safeSize}px Inter, sans-serif`;
  const fit = Math.min(safeSc, 920 / Math.max(1, ctx.measureText(str).width));
  ctx.scale(fit, fit);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.lineWidth = Math.max(10, safeSize * 0.2);
  ctx.strokeStyle = C.ink;
  ctx.strokeText(str, 0, 4);
  ctx.strokeText(str, 0, 0);
  ctx.fillStyle = safeFill;
  ctx.fillText(str, 0, 0);
  ctx.restore();
}

// Soft studio spotlight cone + warm radial glow
export function sunGlow(cx = 540, cy = 680, r = 620, alpha = 0.35, col = '#fff8dc') {
  ctx.save();
  const g = ctx.createRadialGradient(cx, cy, 10, cx, cy, r);
  g.addColorStop(0, col);
  g.addColorStop(1, 'rgba(255,248,220,0)');
  ctx.globalAlpha = alpha;
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

export function spotlight(topX = 540, botX = 540, botW = 460, alpha = 0.22) {
  ctx.save();
  const g = ctx.createLinearGradient(topX, 0, botX, 1180);
  g.addColorStop(0, `rgba(255,253,235,${alpha})`);
  g.addColorStop(1, 'rgba(255,253,235,0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(topX - 90, 0);
  ctx.lineTo(topX + 90, 0);
  ctx.lineTo(botX + botW, 1220);
  ctx.lineTo(botX - botW, 1220);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

export function proj(x, y, z, cx = 540, cy = 980, focal = 720) {
  const dz = Math.max(120, focal + z);
  const k = focal / dz;
  return { x: cx + x * k, y: cy + y * k, k };
}

export function box25(cx, cy, w, h, d, topCol, frontCol, sideCol, sideView = 0.25) {
  const dx = sideView * d * 0.65;
  const dy = -d * 0.35;
  const x0 = cx - w / 2, y0 = cy - h / 2;

  ctx.save();
  ctx.lineJoin = 'round';
  ctx.strokeStyle = C.ink;

  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x0 + dx, y0 + dy);
  ctx.lineTo(x0 + w + dx, y0 + dy);
  ctx.lineTo(x0 + w, y0);
  ctx.closePath();
  fillStroke(topCol, 4);

  ctx.beginPath();
  const sx = dx >= 0 ? x0 + w : x0;
  ctx.moveTo(sx, y0);
  ctx.lineTo(sx + dx, y0 + dy);
  ctx.lineTo(sx + dx, y0 + h + dy);
  ctx.lineTo(sx, y0 + h);
  ctx.closePath();
  fillStroke(sideCol, 4);

  ctx.beginPath();
  ctx.rect(x0, y0, w, h);
  fillStroke(frontCol, 4);
  ctx.restore();
}

const safeCol = (v, fallback) => (typeof v === 'string' && v.trim() ? v.trim() : fallback);

// Cel-shaded 2.5D glossy sphere (pendulum damper, ball, dome, sub hull)
export function sphere25(cx, cy, r = 70, col = C.gold, hi = C.chalk) {
  r = Math.max(4, Number(r) || 70);
  const cMain = safeCol(col, C.gold);
  const cHi = safeCol(hi, C.chalk);
  ctx.save();
  const g = ctx.createRadialGradient(cx - r * 0.32, cy - r * 0.32, r * 0.1, cx, cy, r);
  try { g.addColorStop(0, cHi); } catch { g.addColorStop(0, C.chalk); }
  try { g.addColorStop(0.35, cMain); } catch { g.addColorStop(0.35, C.gold); }
  g.addColorStop(1, C.ink);
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  fillStroke(g, 6);
  ctx.fillStyle = 'rgba(255,255,255,0.45)';
  ctx.beginPath();
  ctx.ellipse(cx - r * 0.35, cy - r * 0.38, r * 0.22, r * 0.12, -0.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

// Hanging pendulum / tuned mass damper / wrecking ball
export function pendulum25(px, py, len = 240, angle = 0, r = 64, col = C.gold) {
  len = Number(len) || 240;
  angle = Number(angle) || 0;
  r = Math.max(4, Number(r) || 64);
  const bx = px + Math.sin(angle) * len;
  const by = py + Math.cos(angle) * len;
  ctx.save();
  ctx.beginPath(); ctx.arc(px, py, 12, 0, Math.PI * 2); fillStroke(C.steelDark, 4);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 10;
  ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(bx, by); ctx.stroke();
  ctx.strokeStyle = C.steel; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(bx, by); ctx.stroke();
  sphere25(bx, by, r, safeCol(col, C.gold));
  ctx.restore();
  return { x: bx, y: by };
}

// 2.5D tapered cylinder/cone wheel with crisp sunlit highlight & rim shading
export function wheel25(cx, cy, rOuter, rInner, width, angle = 0, facing = 1, col = C.ochre, rimCol = C.cobalt, flangeR = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  const squish = 0.44;
  const dx = facing * width;

  if (flangeR > 0) {
    ctx.beginPath();
    ctx.ellipse(-dx * 0.52, 0, flangeR * squish, flangeR, 0, 0, Math.PI * 2);
    fillStroke(C.steel, 5);
  }

  const xBack = -dx * 0.42;
  const xFront = dx * 0.42;
  const cWheel = safeCol(col, C.ochre);
  const grad = ctx.createLinearGradient(0, -Math.max(rOuter, rInner), 0, Math.max(rOuter, rInner));
  grad.addColorStop(0, C.chalk);
  try { grad.addColorStop(0.28, cWheel); } catch { grad.addColorStop(0.28, C.ochre); }
  try { grad.addColorStop(0.75, cWheel); } catch { grad.addColorStop(0.75, C.ochre); }
  grad.addColorStop(1, C.steelDark);

  ctx.beginPath();
  ctx.moveTo(xBack, -rInner);
  ctx.lineTo(xFront, -rOuter);
  ctx.ellipse(xFront, 0, rOuter * squish, rOuter, 0, -Math.PI / 2, Math.PI / 2, facing < 0);
  ctx.lineTo(xBack, rInner);
  ctx.ellipse(xBack, 0, rInner * squish, rInner, 0, Math.PI / 2, -Math.PI / 2, facing < 0);
  ctx.closePath();
  fillStroke(grad, 5);

  ctx.beginPath();
  ctx.ellipse(xFront, 0, rOuter * squish, rOuter, 0, 0, Math.PI * 2);
  fillStroke(rimCol, 5);

  ctx.strokeStyle = C.chalk;
  ctx.lineWidth = 4.5;
  for (let i = 0; i < 4; i++) {
    const a = angle + (i * Math.PI) / 2;
    ctx.beginPath();
    ctx.moveTo(xFront, 0);
    ctx.lineTo(xFront + Math.cos(a) * rOuter * squish * 0.72, Math.sin(a) * rOuter * 0.72);
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.ellipse(xFront, 0, rOuter * squish * 0.3, rOuter * 0.3, 0, 0, Math.PI * 2);
  fillStroke(C.gold, 4);
  ctx.restore();
}

export function arrow25(x1, y1, x2, y2, col = C.terra, label = '', lw = 11) {
  const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
  if (len < 6) return;
  const ux = dx / len, uy = dy / len;
  const hw = 22, hl = 34;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = lw + 10;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2 - ux * hl * 0.5, y2 - uy * hl * 0.5); ctx.stroke();
  ctx.strokeStyle = col;
  ctx.lineWidth = lw;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2 - ux * hl * 0.5, y2 - uy * hl * 0.5); ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - ux * hl - uy * hw, y2 - uy * hl + ux * hw);
  ctx.lineTo(x2 - ux * hl + uy * hw, y2 - uy * hl - ux * hw);
  ctx.closePath();
  fillStroke(col, 5);

  if (label) bigText(label, (x1 + x2) / 2, (y1 + y2) / 2 - 38, 36, C.chalk);
  ctx.restore();
}

export function tag(txt, x, y, tx = null, ty = null, sc = 1, col = C.ochre) {
  if (typeof tx === 'string') { col = tx; tx = null; ty = null; sc = 1; }
  if (typeof sc === 'string') { col = sc; sc = 1; }
  let safeSc = clamp(Number.isFinite(+sc) ? +sc : 1, 0.01, 1.35);
  if (T.shotIdx === 0 && safeSc < 0.92) safeSc = 0.92;
  const safeCol = typeof col === 'string' && col ? col : C.ochre;
  const label = String(txt ?? '');
  if (!label) return;
  ctx.save();
  // Only draw leader line when a real target point inside the canvas is specified
  if (Number.isFinite(+tx) && Number.isFinite(+ty) && (+tx > 20 || +ty > 20)) {
    ctx.strokeStyle = C.ink;
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(+tx, +ty); ctx.stroke();
    ctx.beginPath(); ctx.arc(+tx, +ty, 11 * safeSc, 0, Math.PI * 2); fillStroke(safeCol, 4);
  }

  ctx.translate(x, y);
  ctx.font = '900 36px Inter, sans-serif';
  const rawW = ctx.measureText(label).width + 46;
  const fit = Math.min(safeSc, 880 / Math.max(1, rawW));
  ctx.scale(fit, fit);
  rr(-rawW / 2, -32, rawW, 64, 16);
  fillStroke(safeCol, 6);
  ctx.fillStyle = C.ink;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(label, 0, 2);
  ctx.restore();
}

// Thermal friction / danger glow
export function heatGlow(x, y, power = 1, t = 0) {
  if (power <= 0.02) return;
  ctx.save();
  const r = (75 + Math.sin(t * 24) * 14) * power;
  const g = ctx.createRadialGradient(x, y, 4, x, y, r);
  g.addColorStop(0, 'rgba(255,212,59,0.92)');
  g.addColorStop(0.5, 'rgba(235,106,61,0.55)');
  g.addColorStop(1, 'rgba(224,49,49,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

export function sparks(x, y, t, count = 8, radius = 90, col = C.gold) {
  ctx.save();
  for (let i = 0; i < count; i++) {
    const ph = (t * 2.8 + i / count) % 1;
    const a = (i / count) * Math.PI * 2 + Math.sin(t * 9 + i) * 0.3;
    const d = 14 + ph * radius;
    const sz = (1 - ph) * 14 + 4;
    ctx.globalAlpha = 1 - ph;
    ctx.fillStyle = i % 2 ? col : C.terra;
    ctx.strokeStyle = C.ink;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * 0.75, sz, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();
}

export function speedLines(cx = 540, cy = 860, strength = 1, t = 0) {
  if (strength <= 0.02) return;
  ctx.save();
  ctx.globalAlpha = 0.5 * strength;
  ctx.strokeStyle = C.chalk;
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2 + Math.floor(t * 20) * 0.13;
    const r0 = 330 + rnd(i) * 170;
    const r1 = 980;
    ctx.lineWidth = 3 + rnd(i + 9) * 6;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0 * 1.4);
    ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1 * 1.4);
    ctx.stroke();
  }
  ctx.restore();
}

// Circular magnifying glass / zoom-in physics lens
export function lens(cx, cy, r = 135, tx = null, ty = null, title = '', pop = 1, drawInside = null) {
  let safePop = clamp(Number.isFinite(+pop) ? +pop : 1, 0, 1.1);
  if (T.shotIdx === 0 && safePop < 0.92) safePop = 0.92;
  if (safePop <= 0.02) return;
  pop = safePop;
  ctx.save();
  if (tx !== null && ty !== null) {
    ctx.strokeStyle = C.ink;
    ctx.lineWidth = 7;
    ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(tx, ty); ctx.stroke();
    ctx.setLineDash([]);
    ctx.beginPath(); ctx.arc(tx, ty, 12 * pop, 0, Math.PI * 2); fillStroke(C.gold, 4);
  }
  ctx.translate(cx, cy);
  ctx.scale(pop, pop);

  // Drop shadow
  ctx.fillStyle = 'rgba(24,20,28,0.18)';
  ctx.beginPath(); ctx.arc(10, 14, r + 8, 0, Math.PI * 2); ctx.fill();

  // Clipped interior illustration
  ctx.save();
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2);
  ctx.fillStyle = C.chalk;
  ctx.fill();
  ctx.clip();
  if (drawInside) drawInside(r);
  // Subtle glass reflection
  ctx.fillStyle = 'rgba(255,255,255,0.22)';
  ctx.beginPath(); ctx.ellipse(-r * 0.35, -r * 0.42, r * 0.55, r * 0.22, -0.5, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // Crisp magnifier frame
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2);
  ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.lineWidth = 5; ctx.strokeStyle = C.ochre; ctx.stroke();

  if (title) {
    ctx.font = '900 26px Inter, sans-serif';
    const tw = ctx.measureText(title).width + 30;
    rr(-tw / 2, r - 18, tw, 40, 12); fillStroke(C.gold, 4);
    ctx.fillStyle = C.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(title, 0, r + 3);
  }
  ctx.restore();
}

// Bright Sunlit Studio Backgrounds
export function bgWorkshop(parX = 0, parY = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, C.wallTop);
  g.addColorStop(0.62, C.wallBot);
  g.addColorStop(0.62, '#9a683a');
  g.addColorStop(1, '#6f4623');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);

  sunGlow(540, 620, 680, 0.5, '#ffffff');
  spotlight(540, 540, 500, 0.26);

  ctx.save();
  ctx.translate(-parX * 0.35, -parY * 0.35);
  for (const [bx, by] of [[810, 480], [886, 480], [110, 510]]) {
    rr(bx, by, 72, 34, 6); fillStroke('#f09d7c', 4);
  }
  // Cheerful bright slate-blue wainscoting instead of dark navy
  ctx.fillStyle = '#d7e6f7';
  ctx.fillRect(-100, 910, W + 200, 230);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 7;
  ctx.strokeRect(-100, 910, W + 200, 230);
  ctx.restore();

  // Warm sunlit workbench
  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(540, 1200, 960, 46, 180, '#d89b62', C.wood, C.woodDark, 0);
  ctx.fillStyle = C.woodDark;
  ctx.strokeStyle = C.ink; ctx.lineWidth = 6;
  for (const lx of [140, 900]) {
    ctx.fillRect(lx, 1220, 46, 540);
    ctx.strokeRect(lx, 1220, 46, 540);
  }
  ctx.restore();
}

export function bgOutdoor(parX = 0, parY = 0, t = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, 1140);
  g.addColorStop(0, C.skyTop);
  g.addColorStop(0.65, '#bae2ff');
  g.addColorStop(1, C.skyBot);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);

  // Warm sun + rays
  sunGlow(920, 180, 420, 0.55, '#fff3b0');

  ctx.save();
  ctx.translate(-parX * 0.25, -parY * 0.25);
  for (let i = 0; i < 4; i++) {
    const cx = ((220 + i * 280 + t * 18) % 1300) - 100;
    const cy = 170 + (i % 2) * 85;
    ctx.fillStyle = 'rgba(255,255,255,0.92)';
    ctx.beginPath(); ctx.arc(cx, cy, 48, 0, Math.PI * 2); ctx.arc(cx + 48, cy - 12, 58, 0, Math.PI * 2); ctx.arc(cx + 100, cy, 44, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();

  // Bright rolling sunlit meadow
  ctx.fillStyle = C.grass;
  ctx.fillRect(0, 1070, W, H - 1070);
  ctx.fillStyle = C.grassDark;
  ctx.fillRect(0, 1260, W, H - 1260);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 7;
  ctx.beginPath(); ctx.moveTo(0, 1070); ctx.lineTo(W, 1070); ctx.stroke();

  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(540, 1180, 940, 56, 200, '#dbe4ee', C.steel, C.steelDark, 0);
  ctx.restore();
}

export function bgLab(parX = 0, parY = 0) {
  // Bright airy cyan-cream physics studio (instead of dark heavy navy!)
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, '#eef7ff');
  g.addColorStop(0.65, '#d9ecff');
  g.addColorStop(1, '#c3d9ee');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);

  ctx.strokeStyle = 'rgba(35,70,120,0.09)';
  ctx.lineWidth = 2;
  for (let x = 0; x < W; x += 64) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1200); ctx.stroke(); }
  for (let y = 0; y < 1200; y += 64) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

  sunGlow(540, 580, 620, 0.55, '#ffffff');
  spotlight(540, 540, 480, 0.25);

  ctx.fillStyle = '#c8daec';
  ctx.fillRect(0, 1180, W, H - 1180);
  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(540, 1190, 940, 52, 190, '#ffffff', '#dde7f2', C.steel, 0);
  ctx.restore();
}

// Bright Crisp Explanatory Diagram Card (top zone y=70..430) with optional inline custom vector diagram!
export function board({ mode = 'diagram', title = '', sub = '', left = '', right = '', callout = '', pop = 1, drawGraphic = null } = {}) {
  let rawPop = Number.isFinite(+pop) ? +pop : 1;
  if (T.shotIdx === 0 && rawPop < 0.96) rawPop = 1;
  if (rawPop <= 0.01) return;
  const safePop = clamp(rawPop, 0.01, 1.05);
  ctx.save();
  ctx.translate(540, 275);
  ctx.scale(safePop * 0.96, safePop * 0.96);

  // Card shadow + clean bright ivory panel
  ctx.fillStyle = 'rgba(24,20,28,0.16)';
  rr(-452, -155, 920, 330, 24); ctx.fill();
  rr(-460, -165, 920, 330, 24);
  fillStroke(C.chalk, 9);

  // Subtle light blueprint grid
  ctx.strokeStyle = 'rgba(35,70,120,0.07)';
  ctx.lineWidth = 2;
  for (let gx = -410; gx <= 410; gx += 68) { ctx.beginPath(); ctx.moveTo(gx, -155); ctx.lineTo(gx, 155); ctx.stroke(); }
  for (let gy = -110; gy <= 110; gy += 55) { ctx.beginPath(); ctx.moveTo(-450, gy); ctx.lineTo(450, gy); ctx.stroke(); }

  // Header pill (crimson for alert, cobalt for info)
  rr(-438, -146, 876, 80, 14);
  fillStroke(mode === 'alert' ? C.red : C.cobalt, 0);

  ctx.fillStyle = C.chalk;
  ctx.font = '900 44px Inter, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const fitText = (text, maxW, maxPt) => {
    let pt = maxPt;
    ctx.font = `900 ${pt}px Inter, sans-serif`;
    while (pt > 20 && ctx.measureText(text).width > maxW) {
      pt -= 2;
      ctx.font = `900 ${pt}px Inter, sans-serif`;
    }
    return pt;
  };
  const titleStr = String(title).toUpperCase();
  fitText(titleStr, 830, 44);
  ctx.fillText(titleStr, 0, -105);

  if (drawGraphic) {
    drawGraphic();
  } else if (mode === 'compare' || (left && right)) {
    rr(-420, -40, 370, 128, 16); fillStroke(C.redLight, 5, C.red);
    rr(50, -40, 370, 128, 16); fillStroke(C.tealLight, 5, C.teal);
    const lStr = '✗ ' + left.toUpperCase();
    const rStr = '✓ ' + right.toUpperCase();
    ctx.fillStyle = C.red; fitText(lStr, 330, 32);
    ctx.fillText(lStr, -235, 25);
    ctx.fillStyle = '#0d7a70'; fitText(rStr, 330, 32);
    ctx.fillText(rStr, 235, 25);
    ctx.beginPath(); ctx.arc(0, 25, 32, 0, Math.PI * 2); fillStroke(C.gold, 5);
    ctx.fillStyle = C.ink; ctx.font = '900 25px Inter, sans-serif';
    ctx.fillText('VS', 0, 27);
  } else if (sub) {
    ctx.fillStyle = C.cobalt;
    const subStr = String(sub).toUpperCase();
    fitText(subStr, 830, 36);
    ctx.fillText(subStr, 0, 18);
  }

  if (callout) {
    rr(-340, 96, 680, 52, 14); fillStroke(C.gold, 4);
    ctx.fillStyle = C.ink;
    const callStr = String(callout).toUpperCase();
    fitText(callStr, 640, 27);
    ctx.fillText(callStr, 0, 122);
  }
  ctx.restore();
}

// Expressive Sunlit Ochre & Cobalt Chibi Engineer (Hero or Skeptic)
export function engineer({
  who = 'hero',
  x = 240,
  y = 1140,
  s = 1,
  squashX = 1,
  squashY = 1,
  face = 'neutral',
  armL = 0.3,
  armR = -0.3,
  talk = false,
  t = 0,
  flip = false,
} = {}) {
  const isHero = who === 'hero';
  const breath = Math.sin(t * 2.8 + (isHero ? 0 : 1.7)) * 0.025;
  const blink = (t + (isHero ? 0.4 : 1.9)) % 3.2 < 0.09;

  shadowEllipse(x, y + 6, 86 * s, 22 * s, 0.2);

  ctx.save();
  ctx.translate(x, y);
  ctx.scale((flip ? -1 : 1) * s * squashX, s * (squashY + breath));

  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 14;
  ctx.lineCap = 'round';
  for (const lx of [-28, 28]) {
    ctx.beginPath(); ctx.moveTo(lx, -78); ctx.lineTo(lx, -6); ctx.stroke();
    rr(lx - 18, -14, 38, 16, 8); fillStroke(C.ink, 0);
  }

  rr(-62, -210, 124, 140, 26);
  fillStroke(isHero ? C.cobalt : C.ochre, 8);
  ctx.beginPath();
  ctx.moveTo(-24, -208); ctx.lineTo(0, -135); ctx.lineTo(24, -208); ctx.closePath();
  fillStroke(C.chalk, 5);
  if (isHero) {
    rr(-46, -130, 92, 60, 10); fillStroke(C.terra, 5);
  }

  const drawArm = (side, ang) => {
    ctx.save();
    ctx.translate(side * 58, -182);
    ctx.rotate(ang);
    ctx.lineWidth = 22; ctx.strokeStyle = C.ink; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(side * 68, 42); ctx.stroke();
    ctx.lineWidth = 10; ctx.strokeStyle = isHero ? C.cobalt : C.ochre;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(side * 68, 42); ctx.stroke();
    ctx.beginPath(); ctx.arc(side * 72, 44, 15, 0, Math.PI * 2); fillStroke(C.skin, 5);
    ctx.restore();
  };
  drawArm(-1, armL);
  drawArm(1, armR);

  const headBob = Math.sin(t * 2.8 + (isHero ? 0 : 1.7)) * 3;
  ctx.save();
  ctx.translate(0, -295 + headBob);

  rr(-98, -86, 196, 172, 68);
  fillStroke(C.skin, 9);

  ctx.fillStyle = isHero ? '#4a2d1b' : '#5e3f28';
  ctx.beginPath(); ctx.arc(-78, -28, 30, 0, Math.PI * 2); fillStroke(ctx.fillStyle, 6);
  ctx.beginPath(); ctx.arc(78, -28, 30, 0, Math.PI * 2); fillStroke(ctx.fillStyle, 6);

  if (isHero) {
    ctx.fillStyle = C.blush;
    ctx.globalAlpha = 0.55;
    ctx.beginPath(); ctx.ellipse(-52, 22, 18, 10, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(52, 22, 18, 10, 0, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;
  }

  for (const ex of [-34, 34]) {
    if (blink || face === 'laugh') {
      ctx.strokeStyle = C.ink; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.arc(ex, -4, 12, Math.PI + 0.2, -0.2); ctx.stroke();
    } else if (face === 'shock') {
      ctx.beginPath(); ctx.arc(ex, -4, 14, 0, Math.PI * 2); fillStroke(C.chalk, 5);
      ctx.beginPath(); ctx.arc(ex, -4, 5, 0, Math.PI * 2); fillStroke(C.ink, 0);
    } else {
      ctx.beginPath(); ctx.arc(ex, -4, 9, 0, Math.PI * 2); fillStroke(C.ink, 0);
      ctx.beginPath(); ctx.arc(ex - 3, -7, 3, 0, Math.PI * 2); fillStroke(C.chalk, 0);
    }
    const browTilt = face === 'determined' || face === 'angry' ? (ex < 0 ? 0.35 : -0.35) : face === 'worried' || face === 'shock' ? (ex < 0 ? -0.3 : 0.3) : 0;
    ctx.save();
    ctx.translate(ex, -26);
    ctx.rotate(browTilt);
    ctx.strokeStyle = C.ink; ctx.lineWidth = 7; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-14, 0); ctx.lineTo(14, 0); ctx.stroke();
    ctx.restore();
  }

  if (!isHero) {
    ctx.fillStyle = '#4a2d1b';
    ctx.beginPath(); ctx.ellipse(-18, 22, 22, 10, -0.2, 0, Math.PI * 2); fillStroke('#4a2d1b', 4);
    ctx.beginPath(); ctx.ellipse(18, 22, 22, 10, 0.2, 0, Math.PI * 2); fillStroke('#4a2d1b', 4);
  }

  const talkOpen = talk ? Math.abs(Math.sin(t * 22)) : 0;
  if (face === 'shock' || talkOpen > 0.45) {
    ctx.beginPath(); ctx.ellipse(0, 42, 16, 12 + talkOpen * 8, 0, 0, Math.PI * 2); fillStroke('#7b222a', 5);
  } else if (face === 'laugh' || face === 'smug') {
    ctx.beginPath(); ctx.arc(0, 34, 20, 0.15, Math.PI - 0.15); ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
  } else {
    ctx.beginPath(); ctx.moveTo(-16, 40); ctx.lineTo(16, 38); ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
  }

  if (isHero) {
    rr(-102, -98, 204, 34, 14); fillStroke('#3c2618', 7);
    for (const gx of [-34, 34]) {
      ctx.beginPath(); ctx.arc(gx, -84, 28, 0, Math.PI * 2); fillStroke(C.ochre, 7);
      ctx.beginPath(); ctx.arc(gx, -84, 18, 0, Math.PI * 2); fillStroke(C.teal, 4);
    }
  } else {
    rr(-104, -92, 208, 24, 10); fillStroke(C.cobalt, 7);
    rr(-66, -172, 132, 86, 10); fillStroke(C.cobalt, 7);
    ctx.fillStyle = C.red; ctx.fillRect(-62, -112, 124, 18);
  }

  ctx.restore();
  ctx.restore();
}

let caps = [];
export function buildCaptions(words) {
  const merged = [];
  for (const w of words) {
    const raw = (w.w || '').trim();
    const punct = (w.p || '').trim();
    if (raw.startsWith('-') && merged.length) {
      merged[merged.length - 1] = {
        ...merged[merged.length - 1],
        w: merged[merged.length - 1].w + raw,
        p: punct || merged[merged.length - 1].p,
        e: w.e,
      };
    } else {
      merged.push({ ...w, w: raw, p: punct });
    }
  }
  const LEAD = 0.13;
  caps = merged.map((w, i) => {
    const nxt = merged[i + 1];
    const clean = `${w.w}${w.p || ''}`.replace(/["""]/g, '').trim();
    const hi = /[!?\u2014]/.test(clean);
    return {
      txt: clean,
      hi,
      s: Math.max(0, w.s - LEAD),
      e: nxt ? Math.max(w.s + 0.12, nxt.s - LEAD) : w.e + 0.5,
    };
  });
}

export function drawCaption(t) {
  const c = caps.find((x) => t >= x.s && t < x.e);
  if (!c) return;
  ctx.save();
  // Style spec: y = 70.5% (1354px), mixed/sentence case + punctuation, hard cut with no fade/pop
  ctx.translate(540, 1354);
  ctx.font = '900 88px Inter, sans-serif';
  const fit = Math.min(1, 940 / Math.max(1, ctx.measureText(c.txt).width));
  ctx.scale(fit, fit);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.shadowColor = 'rgba(0,0,0,0.55)';
  ctx.shadowBlur = 10;
  ctx.shadowOffsetY = 5;
  ctx.lineWidth = 18;
  ctx.strokeStyle = '#080506';
  ctx.strokeText(c.txt, 0, 0);
  ctx.shadowColor = 'transparent';
  ctx.fillStyle = c.hi ? C.gold : '#FBFBF9';
  ctx.fillText(c.txt, 0, 0);
  ctx.restore();
}

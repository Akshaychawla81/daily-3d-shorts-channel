// Akkii Clips 2.5D Canvas Engine: Sunlit Ochre & Cobalt cel-shaded chibi engineers,
// 2.5D perspective primitives, parallax sets, dynamic diagram boards, VFX & word captions.
export const W = 1080;
export const H = 1920;

export let ctx = null;
export function setCtx(c) { ctx = c; }

export const C = {
  ochre: '#e9c46a',
  ochreDark: '#c99e3e',
  cobalt: '#1d3557',
  cobaltMid: '#2c4c7c',
  chalk: '#f4f1de',
  terra: '#d65a31',
  terraDark: '#a63e1c',
  ink: '#141016',
  teal: '#2ec4b6',
  red: '#c1121f',
  gold: '#ffd166',
  wood: '#8c5a32',
  woodDark: '#5b391e',
  wallTop: '#d7be82',
  wallBot: '#c5a562',
  steel: '#9aa5b4',
  steelDark: '#4f5d70',
  grass: '#6a994e',
  skyTop: '#7cb5d9',
  skyBot: '#f4e8ce',
  skin: '#f6dec2',
  blush: '#ef8f86',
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
export const T = { dur: 10, words: [] };
export function setTiming(words, dur) { T.words = words; T.dur = dur; }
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

// Inked drawing helpers
export function rr(x, y, w, h, r = 14) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}
export function fillStroke(fill, lw = 6, stroke = C.ink) {
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw > 0) { ctx.lineWidth = lw; ctx.strokeStyle = stroke; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
}
export function shadowEllipse(cx, cy, rx, ry, alpha = 0.25) {
  ctx.save();
  ctx.fillStyle = `rgba(20,16,22,${alpha})`;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

export function bigText(txt, x, y, size = 76, fill = C.chalk, rot = 0, sc = 1) {
  if (sc <= 0.01) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.scale(sc, sc);
  ctx.font = `900 ${size}px Inter, sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.lineWidth = Math.max(10, size * 0.2);
  ctx.strokeStyle = C.ink;
  ctx.strokeText(txt, 0, 4);
  ctx.strokeText(txt, 0, 0);
  ctx.fillStyle = fill;
  ctx.fillText(txt, 0, 0);
  ctx.restore();
}

// 2.5D perspective projection & inked cel-shaded 3D shapes
export function proj(x, y, z, cx = 540, cy = 980, focal = 720) {
  const dz = Math.max(120, focal + z);
  const k = focal / dz;
  return { x: cx + x * k, y: cy + y * k, k };
}

export function box25(x, y, z, w, h, d, topCol, frontCol, sideCol, camCx = 540, camCy = 980, sideView = 0.25) {
  const dx = sideView * d * 0.65;
  const dy = -d * 0.35;
  const p = proj(x, y, z, camCx, camCy);
  const sw = w * p.k, sh = h * p.k, sdx = dx * p.k, sdy = dy * p.k;
  const x0 = p.x - sw / 2, y0 = p.y - sh / 2;

  ctx.save();
  ctx.lineJoin = 'round';
  ctx.lineWidth = 4;
  ctx.strokeStyle = C.ink;

  // Top face
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x0 + sdx, y0 + sdy);
  ctx.lineTo(x0 + sw + sdx, y0 + sdy);
  ctx.lineTo(x0 + sw, y0);
  ctx.closePath();
  fillStroke(topCol, 4);

  // Side face
  ctx.beginPath();
  const sx = sdx >= 0 ? x0 + sw : x0;
  ctx.moveTo(sx, y0);
  ctx.lineTo(sx + sdx, y0 + sdy);
  ctx.lineTo(sx + sdx, y0 + sh + sdy);
  ctx.lineTo(sx, y0 + sh);
  ctx.closePath();
  fillStroke(sideCol, 4);

  // Front face
  ctx.beginPath();
  ctx.rect(x0, y0, sw, sh);
  fillStroke(frontCol, 4);
  ctx.restore();
}

// 2.5D tapered cylinder/cone wheel oriented horizontally (left/right facing)
export function wheel25(cx, cy, rOuter, rInner, width, angle = 0, facing = 1, col = C.ochre, rimCol = C.cobalt, flangeR = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  const squish = 0.42; // 2.5D foreshortening
  const dx = facing * width;

  // Inner flange (if any, sits on inside edge)
  if (flangeR > 0) {
    ctx.beginPath();
    ctx.ellipse(-dx * 0.52, 0, flangeR * squish, flangeR, 0, 0, Math.PI * 2);
    fillStroke(C.steelDark, 5);
  }

  // Barrel frustum connecting back ellipse (-dx*0.4) to front ellipse (+dx*0.4)
  const xBack = -dx * 0.42;
  const xFront = dx * 0.42;
  const grad = ctx.createLinearGradient(0, -Math.max(rOuter, rInner), 0, Math.max(rOuter, rInner));
  grad.addColorStop(0, col);
  grad.addColorStop(0.55, col);
  grad.addColorStop(1, C.ink);

  ctx.beginPath();
  ctx.moveTo(xBack, -rInner);
  ctx.lineTo(xFront, -rOuter);
  ctx.ellipse(xFront, 0, rOuter * squish, rOuter, 0, -Math.PI / 2, Math.PI / 2, facing < 0);
  ctx.lineTo(xBack, rInner);
  ctx.ellipse(xBack, 0, rInner * squish, rInner, 0, Math.PI / 2, -Math.PI / 2, facing < 0);
  ctx.closePath();
  fillStroke(grad, 5);

  // Front cap face + rotating spokes so spin is unmistakable!
  ctx.beginPath();
  ctx.ellipse(xFront, 0, rOuter * squish, rOuter, 0, 0, Math.PI * 2);
  fillStroke(rimCol, 5);

  ctx.strokeStyle = C.chalk;
  ctx.lineWidth = 4;
  for (let i = 0; i < 4; i++) {
    const a = angle + (i * Math.PI) / 2;
    ctx.beginPath();
    ctx.moveTo(xFront, 0);
    ctx.lineTo(xFront + Math.cos(a) * rOuter * squish * 0.72, Math.sin(a) * rOuter * 0.72);
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.ellipse(xFront, 0, rOuter * squish * 0.28, rOuter * 0.28, 0, 0, Math.PI * 2);
  fillStroke(C.ochre, 4);
  ctx.restore();
}

export function arrow25(x1, y1, x2, y2, col = C.terra, label = '', lw = 10) {
  const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
  if (len < 6) return;
  const ux = dx / len, uy = dy / len;
  const hw = 22, hl = 32;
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

  if (label) bigText(label, (x1 + x2) / 2, (y1 + y2) / 2 - 36, 36, C.chalk);
  ctx.restore();
}

export function tag(txt, x, y, tx, ty, sc = 1, col = C.ochre) {
  if (sc <= 0.02) return;
  ctx.save();
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 6;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(tx, ty); ctx.stroke();
  ctx.beginPath(); ctx.arc(tx, ty, 10 * sc, 0, Math.PI * 2); fillStroke(col, 4);

  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.font = '900 40px Inter, sans-serif';
  const pw = ctx.measureText(txt).width + 48;
  rr(-pw / 2, -34, pw, 68, 16);
  fillStroke(col, 6);
  ctx.fillStyle = C.ink;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(txt, 0, 2);
  ctx.restore();
}

export function sparks(x, y, t, count = 8, radius = 90, col = C.gold) {
  ctx.save();
  for (let i = 0; i < count; i++) {
    const ph = (t * 2.6 + i / count) % 1;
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
  ctx.globalAlpha = 0.45 * strength;
  ctx.strokeStyle = C.chalk;
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2 + Math.floor(t * 20) * 0.13;
    const r0 = 320 + rnd(i) * 180;
    const r1 = 980;
    ctx.lineWidth = 3 + rnd(i + 9) * 6;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0 * 1.4);
    ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1 * 1.4);
    ctx.stroke();
  }
  ctx.restore();
}

// Parallax Workshop / Outdoor / Lab Backgrounds + Top Diagram Board
export function bgWorkshop(parX = 0, parY = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, C.wallTop);
  g.addColorStop(0.62, C.wallBot);
  g.addColorStop(0.62, C.woodDark);
  g.addColorStop(1, '#3b2412');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);

  // Parallax brick accent & wainscoting
  ctx.save();
  ctx.translate(-parX * 0.35, -parY * 0.35);
  ctx.fillStyle = C.terra;
  for (const [bx, by] of [[780, 120], [860, 120], [820, 165], [140, 210]]) {
    rr(bx, by, 72, 34, 4); fillStroke(C.terra, 4);
  }
  ctx.fillStyle = C.cobalt;
  ctx.fillRect(-100, 920, W + 200, 220);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 8;
  ctx.strokeRect(-100, 920, W + 200, 220);
  ctx.restore();

  // Foreground workbench with 2.5D thickness
  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(0, 220, 0, 960, 44, 180, '#a86e3e', C.wood, C.woodDark, 540, 980, 0);
  // Workbench legs
  ctx.fillStyle = C.woodDark;
  ctx.strokeStyle = C.ink; ctx.lineWidth = 6;
  for (const lx of [140, 900]) {
    ctx.fillRect(lx, 1220, 46, 540);
    ctx.strokeRect(lx, 1220, 46, 540);
  }
  ctx.restore();
}

export function bgOutdoor(parX = 0, parY = 0, t = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, 1180);
  g.addColorStop(0, C.skyTop);
  g.addColorStop(1, C.skyBot);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);

  // Clouds
  ctx.save();
  ctx.translate(-parX * 0.25, -parY * 0.25);
  for (let i = 0; i < 4; i++) {
    const cx = ((220 + i * 280 + t * 18) % 1300) - 100;
    const cy = 150 + (i % 2) * 90;
    ctx.fillStyle = 'rgba(244,241,222,0.85)';
    ctx.beginPath(); ctx.arc(cx, cy, 48, 0, Math.PI * 2); ctx.arc(cx + 48, cy - 12, 58, 0, Math.PI * 2); ctx.arc(cx + 100, cy, 44, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();

  // Rolling ground + foreground grass/stage
  ctx.fillStyle = C.grass;
  ctx.fillRect(0, 1080, W, H - 1080);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(0, 1080); ctx.lineTo(W, 1080); ctx.stroke();

  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(0, 200, 0, 940, 56, 200, '#728399', C.steelDark, '#333d4b', 540, 980, 0);
  ctx.restore();
}

export function bgLab(parX = 0, parY = 0) {
  ctx.fillStyle = C.cobalt;
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(244,241,222,0.08)';
  ctx.lineWidth = 2;
  for (let x = 0; x < W; x += 64) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1200); ctx.stroke(); }
  for (let y = 0; y < 1200; y += 64) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

  ctx.fillStyle = '#334257';
  ctx.fillRect(0, 1180, W, H - 1180);
  ctx.save();
  ctx.translate(-parX * 0.75, -parY * 0.75);
  box25(0, 210, 0, 940, 52, 190, '#6a7c93', C.steelDark, '#2b3445', 540, 980, 0);
  ctx.restore();
}

// Top-center Blueprint Diagram Board (fits cleanly at y = 90..430 above characters & props)
export function board({ mode = 'diagram', title = '', sub = '', left = '', right = '', callout = '', pop = 1 } = {}) {
  if (pop <= 0.01) return;
  ctx.save();
  ctx.translate(540, 255);
  ctx.scale(pop, pop);
  rr(-460, -165, 920, 330, 22);
  fillStroke(C.cobalt, 10);

  // Grid inside board
  ctx.strokeStyle = 'rgba(244,241,222,0.09)';
  ctx.lineWidth = 2;
  for (let gx = -410; gx <= 410; gx += 68) { ctx.beginPath(); ctx.moveTo(gx, -155); ctx.lineTo(gx, 155); ctx.stroke(); }
  for (let gy = -110; gy <= 110; gy += 55) { ctx.beginPath(); ctx.moveTo(-450, gy); ctx.lineTo(450, gy); ctx.stroke(); }

  if (mode === 'alert') {
    rr(-438, -144, 876, 86, 12);
    fillStroke(C.red, 0);
  }
  ctx.fillStyle = C.chalk;
  ctx.font = '900 50px Inter, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(String(title).toUpperCase().slice(0, 26), 0, -100);

  if (mode === 'compare' || (left && right)) {
    rr(-420, -34, 370, 130, 14); fillStroke(C.red, 5, C.chalk);
    rr(50, -34, 370, 130, 14); fillStroke(C.teal, 5, C.chalk);
    ctx.fillStyle = C.chalk; ctx.font = '900 34px Inter, sans-serif';
    ctx.fillText('✗ ' + left.toUpperCase().slice(0, 16), -235, 32);
    ctx.fillText('✓ ' + right.toUpperCase().slice(0, 16), 235, 32);
    ctx.beginPath(); ctx.arc(0, 32, 32, 0, Math.PI * 2); fillStroke(C.ochre, 5);
    ctx.fillStyle = C.ink; ctx.font = '900 26px Inter, sans-serif';
    ctx.fillText('VS', 0, 34);
  } else if (sub) {
    ctx.fillStyle = C.ochre;
    ctx.font = '900 40px Inter, sans-serif';
    ctx.fillText(String(sub).toUpperCase().slice(0, 30), 0, 18);
  }

  if (callout) {
    rr(-290, 92, 580, 52, 12); fillStroke(C.ochre, 4);
    ctx.fillStyle = C.ink; ctx.font = '900 28px Inter, sans-serif';
    ctx.fillText(String(callout).toUpperCase().slice(0, 32), 0, 118);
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

  shadowEllipse(x, y + 6, 86 * s, 22 * s, 0.28);

  ctx.save();
  ctx.translate(x, y);
  ctx.scale((flip ? -1 : 1) * s * squashX, s * (squashY + breath));

  // Legs
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 14;
  ctx.lineCap = 'round';
  for (const lx of [-28, 28]) {
    ctx.beginPath(); ctx.moveTo(lx, -78); ctx.lineTo(lx, -6); ctx.stroke();
    rr(lx - 18, -14, 38, 16, 8); fillStroke(C.ink, 0);
  }

  // Torso (cobalt coat for Hero, ochre waistcoat for Skeptic)
  rr(-62, -210, 124, 140, 26);
  fillStroke(isHero ? C.cobalt : C.ochre, 8);
  // White collar V
  ctx.beginPath();
  ctx.moveTo(-24, -208); ctx.lineTo(0, -135); ctx.lineTo(24, -208); ctx.closePath();
  fillStroke(C.chalk, 5);
  if (isHero) {
    // Terracotta apron
    rr(-46, -130, 92, 60, 10); fillStroke(C.terra, 5);
  }

  // Arms (smooth bezier arms with gloved hands)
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

  // Chibi rounded square head
  const headBob = Math.sin(t * 2.8 + (isHero ? 0 : 1.7)) * 3;
  ctx.save();
  ctx.translate(0, -295 + headBob);

  rr(-98, -86, 196, 172, 68);
  fillStroke(C.skin, 9);

  // Hair / sideburns
  ctx.fillStyle = isHero ? '#4a2d1b' : '#5e3f28';
  ctx.beginPath(); ctx.arc(-78, -28, 30, 0, Math.PI * 2); fillStroke(ctx.fillStyle, 6);
  ctx.beginPath(); ctx.arc(78, -28, 30, 0, Math.PI * 2); fillStroke(ctx.fillStyle, 6);

  // Cheeks & Mustache
  if (isHero) {
    ctx.fillStyle = C.blush;
    ctx.globalAlpha = 0.55;
    ctx.beginPath(); ctx.ellipse(-52, 22, 18, 10, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(52, 22, 18, 10, 0, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;
  }

  // Eyes & eyebrows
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

  // Mustache for skeptic
  if (!isHero) {
    ctx.fillStyle = '#4a2d1b';
    ctx.beginPath(); ctx.ellipse(-18, 22, 22, 10, -0.2, 0, Math.PI * 2); fillStroke('#4a2d1b', 4);
    ctx.beginPath(); ctx.ellipse(18, 22, 22, 10, 0.2, 0, Math.PI * 2); fillStroke('#4a2d1b', 4);
  }

  // Mouth (animated lip-sync if talk=true)
  const talkOpen = talk ? Math.abs(Math.sin(t * 22)) : 0;
  if (face === 'shock' || talkOpen > 0.45) {
    ctx.beginPath(); ctx.ellipse(0, 42, 16, 12 + talkOpen * 8, 0, 0, Math.PI * 2); fillStroke('#7b222a', 5);
  } else if (face === 'laugh' || face === 'smug') {
    ctx.beginPath(); ctx.arc(0, 34, 20, 0.15, Math.PI - 0.15); ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
  } else {
    ctx.beginPath(); ctx.moveTo(-16, 40); ctx.lineTo(16, 38); ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
  }

  // Hat / Goggles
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

// One-word Inter Black Captions synced to words.json
let caps = [];
export function buildCaptions(words) {
  const merged = [];
  for (const w of words) {
    const raw = w.w.trim();
    if (raw.startsWith('-') && merged.length) {
      merged[merged.length - 1] = { ...merged[merged.length - 1], w: merged[merged.length - 1].w + raw, e: w.e };
    } else {
      merged.push({ ...w, w: raw });
    }
  }
  caps = merged.map((w, i) => {
    const nxt = merged[i + 1];
    const clean = w.w.trim();
    const hi = clean.replace(/[^A-Za-z]/g, '').length >= 6 || /!|\?/.test(clean);
    return {
      txt: clean.toUpperCase(),
      hi,
      s: Math.max(0, w.s - 0.04),
      e: nxt ? Math.max(w.s + 0.12, nxt.s - 0.04) : w.e + 0.45,
    };
  });
}

export function drawCaption(t) {
  const c = caps.find((x) => t >= x.s && t < x.e);
  if (!c) return;
  const lt = t - c.s;
  const pop = lt < 0.14 ? lerp(0.72, 1, eob(seg(lt, 0, 0.14))) : 1;
  ctx.save();
  ctx.translate(540, 1410);
  ctx.scale(pop, pop);
  ctx.font = '900 104px Inter, sans-serif';
  const fit = Math.min(1, 920 / Math.max(1, ctx.measureText(c.txt).width));
  ctx.scale(fit, fit);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.lineWidth = 22;
  ctx.strokeStyle = C.ink;
  ctx.strokeText(c.txt, 0, 6);
  ctx.strokeText(c.txt, 0, 0);
  ctx.fillStyle = c.hi ? C.ochre : C.chalk;
  ctx.fillText(c.txt, 0, 0);
  ctx.restore();
}

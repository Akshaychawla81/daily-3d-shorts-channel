// Showcase / default 2.5D shots for "Why Train Wheels are Cones" (replaced dynamically per episode by Gemini).
import { ctx, C, clamp, lerp, seg, eo, eio, eob, Wd, bigText } from './core.js';
import * as K from './core.js';

function drawTracks(cx = 540, y = 1040, curveOffset = 0) {
  // Wooden sleepers + twin steel rails in 2.5D
  for (let i = 0; i < 7; i++) {
    const depth = i / 6;
    const yy = y + 36 - depth * 90;
    const sw = 380 - depth * 90;
    const off = curveOffset * depth * depth;
    K.box25(cx - 540 + off, yy - 980, 0, sw, 14, 18, '#7a4a24', K.C.woodDark, '#3b2412', 540, 980, 0);
  }
  ctx.save();
  ctx.strokeStyle = C.ink; ctx.lineWidth = 18; ctx.lineCap = 'round';
  for (const side of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(cx + side * 145, y + 48);
    ctx.quadraticCurveTo(cx + side * 125 + curveOffset * 0.35, y - 10, cx + side * 95 + curveOffset, y - 62);
    ctx.stroke();
    ctx.strokeStyle = C.steel; ctx.lineWidth = 10;
    ctx.stroke();
    ctx.strokeStyle = C.ink; ctx.lineWidth = 18;
  }
  ctx.restore();
}

function drawTrainAxle(cx, cy, { isCone = false, shiftX = 0, liftY = 0, tilt = 0, angle = 0, showLoco = true, grind = false, ring = false, t = 0 } = {}) {
  ctx.save();
  ctx.translate(cx + shiftX, cy - liftY);
  ctx.rotate(tilt);

  // Axle bar
  ctx.strokeStyle = C.ink; ctx.lineWidth = 22; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-165, 0); ctx.lineTo(165, 0); ctx.stroke();
  ctx.strokeStyle = C.steel; ctx.lineWidth = 10;
  ctx.beginPath(); ctx.moveTo(-165, 0); ctx.lineTo(165, 0); ctx.stroke();

  // Left & Right 2.5D wheels (cylinders vs cones!)
  const rOut = isCone ? 52 : 76;
  const rIn = isCone ? 94 : 76;
  K.wheel25(-155, 0, rOut, rIn, 64, angle, -1, isCone ? C.ochre : C.steelDark, C.cobalt, 98);
  K.wheel25(155, 0, rOut, rIn, 64, angle, 1, isCone ? C.ochre : C.steelDark, C.cobalt, 98);

  if (ring) {
    ctx.save();
    ctx.strokeStyle = C.teal;
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.ellipse(135 + shiftX * 0.1, 0, 38, 92 + Math.sin(t * 9) * 5, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  if (grind) K.sparks(126, 20, t, 8, 70, C.red);

  if (showLoco) {
    // Draw locomotive cab & boiler sitting cleanly right atop the wheelset
    K.box25(0, -108, 0, 260, 128, 95, C.cobaltMid, C.cobalt, '#14243d', 0, 0, 0.25);
    K.box25(-45, -190, 0, 118, 72, 65, C.ochre, C.terra, C.terraDark, 0, 0, 0.25);
    K.box25(68, -196, 0, 44, 60, 44, C.terra, C.terraDark, C.ink, 0, 0, 0.2);
  }
  ctx.restore();
}

export function buildShots() {
  const S = [];
  const add = (o) => (S.push(o), o);

  // 1. HOOK: 500-ton train barreling into a sharp curve
  add({ id: 'hook', at: 0, cam: [540, 900], zoom: 0.05, note: 'speeding train entering sharp curve',
    draw(lt, d, t) {
      K.bgWorkshop(lt * 12, 0);
      K.speedLines(540, 860, 0.8, t);
      K.board({ mode: 'alert', title: 'SHARP CURVE DANGER', sub: '500 TONS • NO STEERING WHEEL', callout: 'HOW DOES IT TURN?', pop: eob(seg(lt, 0, 0.28)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -1.1, talk: true, t });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'shock', armL: 1.2 + Math.sin(t * 14) * 0.2, armR: -1.2, t });
      drawTracks(540, 1020, 60);
      drawTrainAxle(540, 975, { showLoco: true, shiftX: Math.sin(t * 14) * 8, angle: t * 14, t });
    } });

  // 2. FLANGES: Skeptic thinks flanges work like a slot car
  add({ id: 'flanges', at: Math.max(2, Wd('flanges', 0) - 0.12), cam: [580, 960], zoom: 0.07, note: 'close-up on wheel flange lip',
    draw(lt, d, t) {
      K.bgWorkshop(20, 0);
      K.board({ mode: 'diagram', title: 'THE FLANGE LIP', sub: 'INTERNAL METAL RIM', callout: 'SKEPTIC GUESS: SLOT CAR', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'skeptic', x: 860, y: 1120, s: 0.95, face: 'smug', armL: 0.85, talk: true, t });
      drawTracks(540, 1020, 0);
      drawTrainAxle(540, 975, { showLoco: false, shiftX: 16, angle: t * 9, t });
      K.tag('FLANGE LIP', 380, 740, 650, 930, eob(seg(lt, 0.3, 0.6)), C.ochre);
    } });

  // 3. WRONG: Flat cylinder grinding & melting
  add({ id: 'grind', at: Math.max(4, Wd('cylinders', 0) - 0.15), cam: [540, 950], zoom: 0.08, note: 'flat cylinder flanges grinding rail',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({ mode: 'alert', title: 'FLAT CYLINDERS FAIL', sub: 'MASSIVE FRICTION & HEAT', callout: 'MELTS STEEL IN MINUTES', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -0.9, talk: true, t });
      drawTracks(540, 1020, -45);
      const vib = Math.sin(t * 75) * 7;
      drawTrainAxle(540, 975, { isCone: false, showLoco: false, shiftX: 28 + vib, grind: true, angle: t * 14, t });
      K.arrow25(350, 820, 495, 895, C.red, 'FRICTION!', 12);
    } });

  // 4. DERAIL: Centrifugal force hops the tracks
  add({ id: 'derail', at: Math.max(6, Wd('hop', 0) - 0.15), cam: [540, 910], zoom: 0.05, note: 'cylinder axle derailing off track',
    draw(lt, d, t) {
      K.bgWorkshop(0, 0);
      K.speedLines(540, 880, 0.9, t);
      K.board({ mode: 'alert', title: 'DERAILMENT!', sub: 'CENTRIFUGAL FORCE WINS', callout: 'FLAT WHEELS JUMP TRACK', pop: eob(seg(lt, 0, 0.22)) });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'shock', armL: 1.3, armR: -1.3, t });
      drawTracks(540, 1020, -70);
      const jump = eo(seg(lt, 0.15, Math.min(d, 1.4)));
      drawTrainAxle(540, 975, { isCone: false, showLoco: true, shiftX: jump * 140, liftY: Math.sin(jump * Math.PI) * 140, tilt: -jump * 0.45, angle: t * 12, grind: jump < 0.4, t });
      if (jump > 0.3) bigText('CRASH!', 540, 680, 92, C.red, -0.1, eob(seg(lt, 0.35, 0.6)));
    } });

  // 5. TWIST: Tapered Cone reveal!
  add({ id: 'cones', at: Math.max(8, Wd('geometry', 0) - 0.15), cam: [540, 940], zoom: 0.06, note: 'reveal tapered gold cone wheels',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({ mode: 'diagram', title: 'THE SECRET: CONES!', sub: 'TAPERED 1:20 SLOPE', callout: 'PURE GEOMETRY STEERING', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'laugh', armR: -1.1, talk: true, t });
      drawTracks(540, 1020, 0);
      const pop = eob(seg(lt, 0, 0.35));
      drawTrainAxle(540, 975, { isCone: true, showLoco: false, liftY: (1 - pop) * 90, angle: t * 7, t });
      K.tag('TAPERED CONE', 730, 740, 660, 940, eob(seg(lt, 0.35, 0.65)), C.teal);
    } });

  // 6. MECHANISM: Axle slides outward -> outer wheel larger radius, inner smaller radius
  add({ id: 'radius', at: Math.max(10, Wd('outward', 0) - 0.15), cam: [540, 940], zoom: 0.06, note: 'cone axle shifts outward creating radius differential',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({ mode: 'compare', title: 'RADIUS DIFFERENCE', left: 'INNER: SMALL', right: 'OUTER: LARGE', callout: 'AUTOMATIC STEERING!', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -0.95, talk: true, t });
      drawTracks(540, 1020, 45);
      const shift = Math.sin(clamp(lt / 1.5) * Math.PI * 0.5) * 44;
      drawTrainAxle(540, 975, { isCone: true, showLoco: false, shiftX: shift, angle: t * 9, ring: true, t });
      K.arrow25(430, 835, 650, 835, C.teal, 'SLIDES OUT', 10);
      K.tag('WIDER BASE!', 765, 765, 690, 970, eob(seg(lt, 0.5, 0.8)), C.teal);
    } });

  // 7. PAYOFF: Self-centering train gliding smoothly for 2 centuries
  add({ id: 'payoff', at: Math.max(12, Wd('self', 0) - 0.15), cam: [540, 910], zoom: 0.04, note: 'self-centering train cruising safely',
    draw(lt, d, t) {
      K.bgOutdoor(lt * 10, 0, t);
      K.board({ mode: 'diagram', title: 'SELF-CENTERING', sub: 'SAFE FOR 200+ YEARS', callout: 'ZERO STEERING WHEEL NEEDED', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'laugh', armR: -1.1, talk: true, t });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'smug', armL: 0.9, t });
      drawTracks(540, 1020, 50);
      const sway = Math.sin(t * 3.5) * 18;
      drawTrainAxle(540, 975, { isCone: true, showLoco: true, shiftX: sway, angle: t * 12, ring: true, t });
    } });

  return { shots: S };
}

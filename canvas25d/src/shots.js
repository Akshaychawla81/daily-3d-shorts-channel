// Bright, self-explanatory 2.5D shots for "Why Train Wheels are Cones"
// Features curved rail visuals, magnifying wheel-rail cross-sections, heat glow, and visual rolling radius diagrams.
import { ctx, C, clamp, seg, eo, eob, Wd, bigText } from './core.js';
import * as K from './core.js';

function drawTracks(cx = 540, y = 1040, curveOffset = 0) {
  for (let i = 0; i < 7; i++) {
    const depth = i / 6;
    const yy = y + 36 - depth * 90;
    const sw = 380 - depth * 90;
    const off = curveOffset * depth * depth;
    K.box25(cx - 540 + off, yy - 980, 0, sw, 14, 18, '#a86e3e', C.wood, C.woodDark, 540, 980, 0);
  }
  ctx.save();
  ctx.lineCap = 'round';
  for (const side of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(cx + side * 145, y + 48);
    ctx.quadraticCurveTo(cx + side * 125 + curveOffset * 0.35, y - 10, cx + side * 95 + curveOffset, y - 62);
    ctx.strokeStyle = C.ink; ctx.lineWidth = 18; ctx.stroke();
    ctx.strokeStyle = C.steel; ctx.lineWidth = 10; ctx.stroke();
  }
  ctx.restore();
}

function drawTrainAxle(cx, cy, { isCone = false, shiftX = 0, liftY = 0, tilt = 0, angle = 0, showLoco = true, grind = false, ring = false, t = 0 } = {}) {
  ctx.save();
  ctx.translate(cx + shiftX, cy - liftY);
  ctx.rotate(tilt);

  ctx.strokeStyle = C.ink; ctx.lineWidth = 22; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-165, 0); ctx.lineTo(165, 0); ctx.stroke();
  ctx.strokeStyle = C.steel; ctx.lineWidth = 10;
  ctx.beginPath(); ctx.moveTo(-165, 0); ctx.lineTo(165, 0); ctx.stroke();

  const rOut = isCone ? 50 : 76;
  const rIn = isCone ? 96 : 76;
  K.wheel25(-155, 0, rOut, rIn, 64, angle, -1, isCone ? C.ochre : C.steel, C.cobalt, 102);
  K.wheel25(155, 0, rOut, rIn, 64, angle, 1, isCone ? C.ochre : C.steel, C.cobalt, 102);

  if (grind) {
    K.heatGlow(124, 24, 1.15, t);
    K.sparks(126, 20, t, 10, 75, C.gold);
  }

  if (ring) {
    ctx.save();
    ctx.strokeStyle = C.teal;
    ctx.lineWidth = 11;
    ctx.beginPath();
    ctx.ellipse(134 + shiftX * 0.1, 0, 38, 94 + Math.sin(t * 9) * 5, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  if (showLoco) {
    K.box25(0, -108, 0, 260, 128, 95, C.cobaltMid, C.cobalt, '#173054', 0, 0, 0.25);
    K.box25(-45, -190, 0, 118, 72, 65, C.gold, C.terra, C.terraDark, 0, 0, 0.25);
    K.box25(68, -196, 0, 44, 60, 44, C.terra, C.terraDark, C.ink, 0, 0, 0.2);
    // Crisp cartoon steam puffs
    for (let i = 0; i < 3; i++) {
      const sp = (t * 1.4 + i * 0.33) % 1;
      ctx.save();
      ctx.globalAlpha = 0.85 * (1 - sp);
      ctx.fillStyle = C.chalk;
      ctx.strokeStyle = C.ink;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(68 - sp * 90, -248 - sp * 95, 18 + sp * 22, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
  }
  ctx.restore();
}

// Self-explanatory wheel cross-section diagram inside magnifying lens or card
function drawProfileCrossSection(isCone) {
  ctx.save();
  ctx.translate(0, 14);
  K.rr(-36, 26, 72, 54, 8);
  K.fillStroke(C.steel, 5);
  ctx.beginPath();
  if (isCone) {
    ctx.moveTo(-78, -56);
    ctx.lineTo(-56, -56);
    ctx.lineTo(-56, 22);
    ctx.lineTo(66, -12);
    ctx.lineTo(66, -38);
    ctx.lineTo(-78, -38);
  } else {
    ctx.moveTo(-78, -56);
    ctx.lineTo(-56, -56);
    ctx.lineTo(-56, 20);
    ctx.lineTo(66, 20);
    ctx.lineTo(66, -38);
    ctx.lineTo(-78, -38);
  }
  ctx.closePath();
  K.fillStroke(isCone ? C.ochre : C.steel, 6);
  ctx.fillStyle = C.ink;
  ctx.font = '900 22px Inter, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(isCone ? 'SLOPED CONE' : 'FLAT 90°', 8, -74);
  ctx.restore();
}

export function buildShots() {
  const S = [];
  const add = (o) => (S.push(o), o);

  // 1. HOOK: Bright sunlit curved track with locomotive racing into the bend
  add({ id: 'hook', at: 0, cam: [540, 900], zoom: 0.05, note: 'sunlit train entering curve + top-down bend diagram',
    draw(lt, d, t) {
      K.bgOutdoor(lt * 10, 0, t);
      K.speedLines(540, 860, 0.75, t);
      K.board({
        mode: 'alert',
        title: 'HOW DO TRAINS TURN?',
        callout: 'ZERO STEERING WHEEL!',
        pop: eob(seg(lt, 0, 0.28)),
        drawGraphic() {
          // Clear top-down curved track diagram inside the card!
          ctx.strokeStyle = C.steelDark; ctx.lineWidth = 10;
          ctx.beginPath(); ctx.arc(-40, 120, 145, -1.3, -0.35); ctx.stroke();
          ctx.beginPath(); ctx.arc(-40, 120, 100, -1.3, -0.35); ctx.stroke();
          ctx.save();
          ctx.translate(45, 5); ctx.rotate(0.55);
          K.rr(-55, -24, 110, 48, 10); K.fillStroke(C.cobalt, 5);
          K.rr(10, -18, 36, 36, 6); K.fillStroke(C.terra, 4);
          ctx.restore();
          K.arrow25(100, 15, 210, 50, C.red, 'CURVE!', 9);
        },
      });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -1.1, talk: true, t });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'shock', armL: 1.2 + Math.sin(t * 14) * 0.2, armR: -1.2, t });
      drawTracks(540, 1020, 75);
      drawTrainAxle(540, 975, { showLoco: true, shiftX: Math.sin(t * 14) * 8, angle: t * 14, t });
    } });

  // 2. FLANGES: Bright workshop + Magnifying lens cross-section showing flange lip
  add({ id: 'flanges', at: Math.max(2, Wd('flanges', 0) - 0.12), cam: [560, 950], zoom: 0.06, note: 'magnifying cross-section on flange lip',
    draw(lt, d, t) {
      K.bgWorkshop(20, 0);
      K.board({ mode: 'diagram', title: 'THE METAL FLANGE?', sub: 'SKEPTIC THINKS IT STEERS LIKE A SLOT CAR', callout: 'BUT DOES IT?', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'skeptic', x: 875, y: 1120, s: 0.95, face: 'smug', armL: 0.85, talk: true, t });
      drawTracks(540, 1020, 0);
      drawTrainAxle(540, 975, { showLoco: false, shiftX: 14, angle: t * 9, t });
      K.lens(320, 725, 130, 415, 920, 'ZOOM: FLANGE LIP', eob(seg(lt, 0.2, 0.55)), () => {
        drawProfileCrossSection(false, 130);
        K.arrow25(-110, -45, -78, -45, C.gold, '', 8);
      });
    } });

  // 3. WRONG: Bright lab + Flat cylinder friction sparks & red heat bar
  add({ id: 'grind', at: Math.max(4, Wd('cylinders', 0) - 0.15), cam: [540, 950], zoom: 0.08, note: 'flat cylinder grinding + thermal lens',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({
        mode: 'alert',
        title: 'FLAT CYLINDERS FAIL!',
        callout: 'MELTS STEEL RAILS IN MINUTES',
        pop: eob(seg(lt, 0, 0.25)),
        drawGraphic() {
          // Live friction meter bar!
          K.rr(-320, -28, 640, 62, 16); K.fillStroke(C.cream, 5);
          const w = 628 * eo(seg(lt, 0.2, 1.5));
          K.rr(-314, -22, Math.max(40, w), 50, 12); K.fillStroke(C.red, 0);
          ctx.fillStyle = C.chalk; ctx.font = '900 30px Inter, sans-serif';
          ctx.fillText('FRICTION & HEAT: 100%', 0, 4);
        },
      });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -0.9, talk: true, t });
      drawTracks(540, 1020, -45);
      const vib = Math.sin(t * 75) * 7;
      drawTrainAxle(540, 975, { isCone: false, showLoco: false, shiftX: 28 + vib, grind: true, angle: t * 14, t });
      K.lens(800, 710, 128, 668, 970, 'GRINDING CONTACT!', eob(seg(lt, 0.15, 0.45)), () => {
        drawProfileCrossSection(false, 128);
        K.heatGlow(-48, 22, 0.9, t);
      });
    } });

  // 4. DERAIL: Sunlit workshop + Flat cylinder train jumps off track
  add({ id: 'derail', at: Math.max(6, Wd('hop', 0) - 0.15), cam: [540, 910], zoom: 0.05, note: 'train hops tracks on flat wheels',
    draw(lt, d, t) {
      K.bgWorkshop(0, 0);
      K.speedLines(540, 880, 0.85, t);
      K.board({ mode: 'alert', title: 'DERAILMENT!', sub: 'CENTRIFUGAL FORCE PUSHES AXLE OFF', callout: 'FLAT WHEELS HOP THE RAIL', pop: eob(seg(lt, 0, 0.22)) });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'shock', armL: 1.3, armR: -1.3, t });
      drawTracks(540, 1020, -75);
      const jump = eo(seg(lt, 0.15, Math.min(d, 1.4)));
      drawTrainAxle(540, 975, { isCone: false, showLoco: true, shiftX: jump * 145, liftY: Math.sin(jump * Math.PI) * 145, tilt: -jump * 0.45, angle: t * 12, grind: jump < 0.4, t });
      if (jump > 0.28) bigText('CRASH!', 540, 620, 96, C.red, -0.08, eob(seg(lt, 0.3, 0.6)));
    } });

  // 5. TWIST: Bright studio reveal + Close-up Tapered Cone Cross-Section Lens
  add({ id: 'cones', at: Math.max(8, Wd('geometry', 0) - 0.15), cam: [540, 940], zoom: 0.06, note: 'reveal tapered gold cone wheels',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({ mode: 'diagram', title: 'THE SECRET: CONES!', sub: 'SLOPED SHAPE INSTEAD OF FLAT', callout: '1:20 TAPER ANGLE', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'laugh', armR: -1.1, talk: true, t });
      drawTracks(540, 1020, 0);
      const pop = eob(seg(lt, 0, 0.35));
      drawTrainAxle(540, 975, { isCone: true, showLoco: false, liftY: (1 - pop) * 90, angle: t * 7, t });
      K.lens(790, 710, 132, 680, 955, 'CONICAL PROFILE', eob(seg(lt, 0.25, 0.6)), () => {
        drawProfileCrossSection(true, 132);
      });
    } });

  // 6. MECHANISM: Unmistakable Small Radius vs Large Radius visual circle diagram + shifted cone axle!
  add({ id: 'radius', at: Math.max(10, Wd('outward', 0) - 0.15), cam: [540, 940], zoom: 0.06, note: 'visual small circle vs large circle rolling difference',
    draw(lt, d, t) {
      K.bgLab(0, 0);
      K.board({
        mode: 'diagram',
        title: 'WHY CONES STEER BY THEMSELVES',
        callout: 'BIGGER OUTER CIRCLE CURVES AXLE INWARD!',
        pop: eob(seg(lt, 0, 0.25)),
        drawGraphic() {
          // Side-by-side visual rolling circle proof (mute-proof!)
          ctx.beginPath(); ctx.arc(-230, 12, 34, 0, Math.PI * 2); K.fillStroke(C.redLight, 5, C.red);
          ctx.fillStyle = C.red; ctx.font = '900 24px Inter, sans-serif';
          ctx.fillText('INNER: SMALL', -230, 68);
          K.arrow25(-175, 12, -90, 12, C.red, '', 8);

          ctx.beginPath(); ctx.arc(170, 8, 56, 0, Math.PI * 2); K.fillStroke(C.tealLight, 5, C.teal);
          ctx.fillStyle = '#0d7a70'; ctx.font = '900 24px Inter, sans-serif';
          ctx.fillText('OUTER: LARGE', 170, 72);
          K.arrow25(245, 8, 395, 8, C.teal, '', 10);
        },
      });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'determined', armR: -0.95, talk: true, t });
      drawTracks(540, 1020, 48);
      const shift = Math.sin(clamp(lt / 1.5) * Math.PI * 0.5) * 44;
      drawTrainAxle(540, 975, { isCone: true, showLoco: false, shiftX: shift, angle: t * 9, ring: true, t });
      K.arrow25(430, 835, 650, 835, C.teal, 'SLIDES OUT →', 10);
      K.tag('WIDER BASE!', 785, 745, 695, 970, eob(seg(lt, 0.45, 0.75)), C.teal);
    } });

  // 7. PAYOFF: Bright golden-hour outdoor curved bend with self-centering train
  add({ id: 'payoff', at: Math.max(12, Wd('self', 0) - 0.15), cam: [540, 910], zoom: 0.04, note: 'safe self-centering cone train gliding cleanly',
    draw(lt, d, t) {
      K.bgOutdoor(lt * 10, 0, t);
      K.board({ mode: 'diagram', title: '200+ YEARS OF PURE GEOMETRY', sub: 'CONES SELF-CENTER ON EVERY CURVE', callout: 'NO STEERING WHEEL NEEDED!', pop: eob(seg(lt, 0, 0.25)) });
      K.engineer({ who: 'hero', x: 185, y: 1120, s: 0.95, face: 'laugh', armR: -1.1, talk: true, t });
      K.engineer({ who: 'skeptic', x: 895, y: 1120, s: 0.95, face: 'smug', armL: 0.9, t });
      drawTracks(540, 1020, 60);
      const sway = Math.sin(t * 3.5) * 18;
      drawTrainAxle(540, 975, { isCone: true, showLoco: true, shiftX: sway, angle: t * 12, ring: true, t });
    } });

  return { shots: S };
}

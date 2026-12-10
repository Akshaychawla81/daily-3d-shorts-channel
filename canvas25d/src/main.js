// Main loop for Akkii Clips 2.5D Canvas engine (loads ../src/films/episode/words.json + ./shots.js).
import { W, H, setCtx, ctx, clamp, eo, eio, setTiming, setShotIndex, buildCaptions, drawCaption, bgWorkshop, bgOutdoor, bgLab, board } from './core.js';
import { buildShots } from './shots.js';

const cv = document.getElementById('cv');
setCtx(cv.getContext('2d'));
const OP = (window.OP = { ready: false });

function draw(t) {
  t = clamp(t, 0, OP.duration() - 1e-4);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.fillStyle = '#fff9eb';
  ctx.fillRect(0, 0, W, H);

  const S = OP._shots;
  let i = S.length - 1;
  while (i > 0 && S[i].at > t) i--;
  setShotIndex(i);
  const sh = S[i];
  const end = i < S.length - 1 ? S[i + 1].at : OP.duration();
  const d = Math.max(0.05, end - sh.at);
  const lt = t - sh.at;

  // @RicksClips3000 camera grammar: continuous handheld push/pull + whip-pans + snap push-ins
  // Clamp sh.zoom/cam strictly so rogue LLM parameters never blow up or crop the diagram board.
  const u = clamp(lt / d);
  const camModes = ['push', 'whipL', 'pull', 'whipR'];
  const mode = camModes[i % camModes.length];
  const whipT = eo(clamp(lt / 0.17));
  const panX = mode === 'whipL' ? (1 - whipT) * 38 : mode === 'whipR' ? -(1 - whipT) * 38 : 0;
  const shZoom = clamp(Number.isFinite(+sh.zoom) ? +sh.zoom : (mode === 'push' ? 0.045 : 0.025), 0, 0.06);
  const punch = i === 0 ? 1 : (mode === 'pull' ? 1.035 - 0.03 * eio(u) : 1 + 0.03 * (1 - eo(clamp(lt / 0.2))));
  const drift = 1.015 + shZoom * eio(u);
  const hx = Math.sin(t * 2.1) * 4 + Math.cos(t * 3.7) * 2;
  const hy = Math.cos(t * 1.9) * 3 + Math.sin(t * 2.9) * 2;
  const hRot = Math.sin(t * 1.6) * 0.003;
  const defaultFocus = [[540, 740], [510, 720], [570, 750], [540, 700]][i % 4];
  const rawCam = Array.isArray(sh.cam) && sh.cam.length >= 2 ? sh.cam : defaultFocus;
  const cx = clamp(Number.isFinite(+rawCam[0]) ? +rawCam[0] : 540, 440, 640);
  const cy = clamp(Number.isFinite(+rawCam[1]) ? +rawCam[1] : 740, 620, 880);
  ctx.save();
  ctx.translate(cx + hx + panX, cy + hy);
  ctx.rotate(hRot);
  ctx.scale(punch * drift, punch * drift);
  ctx.translate(-cx, -cy);
  // Guarantee a bright sunlit set background even if sh.draw skips calling bg*()
  if (sh.bg === 'outdoor') bgOutdoor(lt * 10 + hx * 0.4, 0, t);
  else if (sh.bg === 'lab') bgLab(hx * 0.3, 0);
  else if (sh.bg !== 'custom') bgWorkshop(lt * 8 + hx * 0.4, 0);
  ctx.save();
  sh.draw(lt, d, t);
  ctx.restore();
  if (sh.board) board({ pop: i === 0 ? 1 : Math.min(1, 0.72 + lt * 3.5), ...sh.board });
  ctx.restore();

  // Brief crisp transition flash on hard cuts
  ctx.globalAlpha = 1;
  if (i > 0 && lt < 0.07) {
    ctx.fillStyle = '#f4f1de';
    ctx.globalAlpha = 0.32 * (1 - lt / 0.07);
    ctx.fillRect(0, 0, W, H);
    ctx.globalAlpha = 1;
  }

  drawCaption(t);
}

(async () => {
  try {
    await Promise.all([
      document.fonts.load('700 40px Inter'),
      document.fonts.load('900 100px Inter'),
    ]);
    const words = await (await fetch('../src/films/episode/words.json', { cache: 'no-store' })).json();
    const dur = words.length ? words[words.length - 1].e + 0.45 : 10;
    setTiming(words, dur);
    buildCaptions(words);

    const rawBuilt = buildShots();
    const rawList = Array.isArray(rawBuilt) ? rawBuilt : (rawBuilt?.shots || []);
    const shots = rawList
      .filter((s) => s && typeof s === 'object')
      .map((s, idx) => {
        const drawFn = typeof s.draw === 'function' ? s.draw
          : typeof s.render === 'function' ? s.render
          : typeof s.paint === 'function' ? s.paint
          : typeof s.fn === 'function' ? s.fn
          : typeof s.drawFn === 'function' ? s.drawFn
          : null;
        return {
          ...s,
          id: String(s.id ?? `shot_${idx + 1}`),
          at: Number.isFinite(+s.at) ? +s.at : idx * 5,
          draw: drawFn,
        };
      })
      .filter((s) => typeof s.draw === 'function');
    if (!shots.length) throw new Error('buildShots() returned 0 valid shots with draw(lt, d, t)');
    shots.sort((a, b) => a.at - b.at);
    OP._shots = shots;
    OP.duration = () => dur;
    OP.draw = draw;
    OP.frame = (t, q = 0.93) => { draw(t); return cv.toDataURL('image/jpeg', q); };
    OP.shots = () => shots.map((s, idx) => ({ id: String(s.id ?? `shot_${idx + 1}`), at: +s.at.toFixed(3), end: +(idx < shots.length - 1 ? shots[idx + 1].at : dur).toFixed(3), note: String(s.note || '') }));
    OP.ready = true;

    const q = new URLSearchParams(location.search);
    if (!q.has('capture')) {
      if (q.has('t')) draw(+q.get('t'));
      else {
        const audio = new Audio('../public/episode/voice.wav');
        let t0 = null;
        const btn = document.getElementById('play');
        btn.hidden = false;
        btn.onclick = () => { btn.hidden = true; t0 = performance.now(); audio.currentTime = 0; audio.play().catch(() => {}); };
        const loop = (now) => {
          const t = t0 == null ? 0 : (now - t0) / 1000;
          draw(t);
          if (t0 != null && t > dur) { t0 = null; btn.hidden = false; }
          requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
      }
    }
  } catch (e) {
    OP.bootError = String((e && e.stack) || e);
    console.error(e);
  }
})();

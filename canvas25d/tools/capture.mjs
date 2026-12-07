// Frame-exact 2.5D Canvas capturer (zero npm dependencies).
// Serves repo root so canvas25d/ fetches ../public/fonts and ../src/films/episode/words.json.
//   node canvas25d/tools/capture.mjs check
//   node canvas25d/tools/capture.mjs frames work/stills25 "1.0,15.0,32.0,48.5"
//   node canvas25d/tools/capture.mjs video out/episode/latest.mp4
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const TOOL_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(TOOL_DIR, '../..');
const FPS = +(process.env.FPS || 30);

function findRemotionShell() {
  const base = path.join(ROOT, 'node_modules/.remotion/chrome-headless-shell');
  if (!fs.existsSync(base)) return null;
  for (const plat of ['win64', 'linux64', 'mac-arm64', 'mac-x64']) {
    const pdir = path.join(base, plat);
    if (!fs.existsSync(pdir)) continue;
    for (const d of fs.readdirSync(pdir)) {
      for (const exe of ['chrome-headless-shell.exe', 'chrome-headless-shell']) {
        const cand = path.join(pdir, d, exe);
        if (fs.existsSync(cand)) return cand;
      }
    }
  }
  return null;
}

const CHROME = [
  process.env.CHROME,
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
  '/snap/bin/chromium',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  findRemotionShell(),
].find((p) => p && fs.existsSync(p));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith('--')));
const [mode, ...rest] = args.filter((a) => !a.startsWith('--'));

const MIME = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.json': 'application/json',
  '.otf': 'font/otf',
  '.ttf': 'font/ttf',
  '.woff2': 'font/woff2',
  '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
};

function serve(port = 0) {
  return new Promise((res) => {
    const srv = http.createServer((req, r) => {
      const u = decodeURIComponent(req.url.split('?')[0]);
      const rel = u === '/' ? 'canvas25d/index.html' : u.replace(/^\/+/, '');
      const f = path.resolve(ROOT, rel);
      if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) {
        r.writeHead(404);
        r.end();
        return;
      }
      r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
      fs.createReadStream(f).pipe(r);
    });
    srv.listen(port, '127.0.0.1', () => res(srv));
  });
}

async function openPage(port) {
  if (!CHROME) throw new Error('Chrome/Edge not found. Install Google Chrome or set CHROME=/path/to/chrome');
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'akkii-25d-'));
  const chrome = spawn(CHROME, [
    '--headless=new',
    '--remote-debugging-port=0',
    `--user-data-dir=${prof}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-scrollbars',
    '--window-size=1080,1920',
    ...(process.getuid?.() === 0 ? ['--no-sandbox'] : []),
    '--disable-background-timer-throttling',
    '--disable-renderer-backgrounding',
    'about:blank',
  ], { stdio: 'ignore' });

  let dbg;
  for (let i = 0; i < 200 && !dbg; i++) {
    try {
      const p = parseInt(fs.readFileSync(path.join(prof, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(), 10);
      if (p > 0 && p < 65536) dbg = p;
    } catch {}
    if (!dbg) await sleep(100);
  }
  if (!dbg) throw new Error('Chrome DevTools failed to start');

  const url = `http://127.0.0.1:${port}/canvas25d/index.html?capture=1`;
  const r = await fetch(`http://127.0.0.1:${dbg}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' });
  const target = await r.json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0;
  const pend = new Map();
  const logs = [];
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) {
      const p = pend.get(m.id);
      pend.delete(m.id);
      m.error ? p.rej(new Error(m.error.message)) : p.res(m.result);
    } else if (m.method === 'Runtime.exceptionThrown') {
      logs.push('EXCEPTION ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
    } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
      logs.push('ERROR ' + m.params.args.map((a) => a.value ?? a.description).join(' '));
    }
  };

  const send = (method, params = {}) => new Promise((res, rej) => {
    const i = ++id;
    pend.set(i, { res, rej });
    ws.send(JSON.stringify({ id: i, method, params }));
  });
  const ev = async (expr) => {
    const x = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (x.exceptionDetails) throw new Error(x.exceptionDetails.exception?.description || x.exceptionDetails.text);
    return x.result.value;
  };

  await send('Runtime.enable');
  for (let i = 0; ; i++) {
    const st = await ev('window.OP ? (OP.bootError ? "ERR:" + OP.bootError : OP.ready) : false').catch(() => false);
    if (st === true) break;
    if (typeof st === 'string') throw new Error('boot failed: ' + st + '\n' + logs.join('\n'));
    if (i > 5 && logs.some((l) => l.startsWith('EXCEPTION '))) throw new Error('boot failed:\n' + logs.join('\n'));
    if (i > 600) throw new Error('boot timeout\n' + logs.join('\n'));
    await sleep(100);
  }

  const close = () => {
    try { ws.close(); } catch {}
    try { chrome.kill('SIGKILL'); } catch {}
    setTimeout(() => { try { fs.rmSync(prof, { recursive: true, force: true }); } catch {} }, 300);
  };
  return { ev, logs, close };
}

const jpg = (d) => Buffer.from(d.slice(d.indexOf(',') + 1), 'base64');

const srv = await serve(mode === 'preview' ? 8765 : 0);
const port = srv.address().port;

if (mode === 'preview') {
  console.log(`Preview at http://127.0.0.1:${port}/canvas25d/`);
} else {
  const P = await openPage(port);
  try {
    const dur = await P.ev('OP.duration()');
    if (mode === 'check') {
      console.log(`2.5D check: duration ${dur.toFixed(2)}s`);
      for (const s of await P.ev('OP.shots()')) {
        console.log(`  ${String(s.id ?? 'shot').padEnd(16)} ${Number(s.at).toFixed(2).padStart(6)} -> ${Number(s.end).toFixed(2).padStart(6)}  ${s.note || ''}`);
      }
      let bad = 0;
      for (let t = 0; t < dur; t += 0.25) {
        try { await P.ev(`OP.draw(${t})`); } catch (e) { bad++; console.log(`ERR at ${t.toFixed(2)}: ${e.message}`); }
      }
      if (P.logs.length) console.log(P.logs.join('\n'));
      if (bad || P.logs.length) process.exitCode = 1;
      else console.log('CHECK OK');
    } else if (mode === 'frames') {
      const dir = path.resolve(ROOT, rest[0] || 'work/stills25');
      fs.mkdirSync(dir, { recursive: true });
      for (const t of (rest[1] || '1,15,32,48').split(',').map(Number)) {
        fs.writeFileSync(path.join(dir, `t_${t.toFixed(1)}.jpg`), jpg(await P.ev(`OP.frame(${t}, 0.93)`)));
      }
      console.log(`Saved frames to ${dir}`);
    } else if (mode === 'video') {
      const out = path.resolve(ROOT, rest[0] || 'out/episode/latest.mp4');
      fs.mkdirSync(path.dirname(out), { recursive: true });
      const n = Math.round(dur * FPS);
      const t0 = Date.now();
      const ff = spawn('ffmpeg', [
        '-v', 'error', '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', String(FPS), '-i', '-',
        '-c:v', 'libx264', '-preset', flags.has('--draft') ? 'ultrafast' : 'veryfast',
        '-crf', flags.has('--draft') ? '24' : '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out,
      ], { stdio: ['pipe', 'inherit', 'inherit'] });

      for (let i = 0; i < n; i++) {
        const b = jpg(await P.ev(`OP.frame(${(i / FPS).toFixed(4)}, ${flags.has('--draft') ? 0.85 : 0.94})`));
        if (!ff.stdin.write(b)) await new Promise((r) => ff.stdin.once('drain', r));
        if (i % 150 === 0 || i === n - 1) process.stdout.write(`\rRendering 2.5D: ${i + 1}/${n} frames`);
      }
      ff.stdin.end();
      const code = await new Promise((r) => ff.on('close', r));
      if (code !== 0) throw new Error(`ffmpeg exited with code ${code}`);
      console.log(`\nWrote ${out} (${n} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    } else {
      console.log('Usage: node canvas25d/tools/capture.mjs <check|frames|video|preview>');
    }
  } finally {
    P.close();
    srv.close();
  }
}

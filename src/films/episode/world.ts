// Bespoke topic-driven 3D cartoon world (Rick's Clips style) for "Why Manhole Covers Are Round #Shorts".
// Keeps the exact Akkii Clips characters and clean zero-overlap board/prop spacing while replacing
// generic grass/walls with a sunny cartoon city street, underground sewer cutaway, and bright drafting yard.
import * as THREE from 'three';
import { boxUVs, paint, planeUVs } from '../../engine/paint';
import { rng } from '../../engine/util';
import { buildCustomProp } from './customProp';
import { DiagramSpec, SceneId } from './types';

const R = rng(303);
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export const SCENE_ORIGINS: Record<SceneId, THREE.Vector3> = {
  workshop: V(0, 0, 0),
  outdoor: V(20, 0, 0),
  lab: V(0, 0, -20),
  cabin: V(-20, 0, 0),
};

function mesh(g: THREE.BufferGeometry, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x = 0, y = 0, z = 0, shadow = true) {
  const o = new THREE.Mesh(g, m);
  o.position.set(x, y, z);
  o.castShadow = shadow;
  o.receiveShadow = true;
  parent.add(o);
  return o;
}

function box(w: number, h: number, d: number, m: THREE.Material | THREE.Material[], parent: THREE.Object3D, x: number, y: number, z: number) {
  const g = new THREE.BoxGeometry(w, h, d);
  boxUVs(g, w, h, d, R);
  return mesh(g, m, parent, x, y, z);
}

function wrapText(c: CanvasRenderingContext2D, text: string, x: number, y: number, maxW: number, lineH: number, maxLines = 2) {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    const test = cur ? `${cur} ${w}` : w;
    if (c.measureText(test).width > maxW && cur) {
      lines.push(cur);
      cur = w;
      if (lines.length >= maxLines) break;
    } else cur = test;
  }
  if (cur && lines.length < maxLines) lines.push(cur);
  const startY = y - ((lines.length - 1) * lineH) / 2;
  lines.forEach((ln, i) => c.fillText(ln, x, startY + i * lineH));
}

function drawBoard(cv: HTMLCanvasElement, bg: string, fg: string, d: DiagramSpec) {
  const c = cv.getContext('2d')!;
  const W = cv.width;
  const H = cv.height;
  c.fillStyle = bg;
  c.fillRect(0, 0, W, H);

  // Subtle blueprint grid
  c.strokeStyle = 'rgba(255,255,255,0.08)';
  c.lineWidth = 2;
  for (let gx = 48; gx < W; gx += 48) {
    c.beginPath(); c.moveTo(gx, 0); c.lineTo(gx, H); c.stroke();
  }
  for (let gy = 48; gy < H; gy += 48) {
    c.beginPath(); c.moveTo(0, gy); c.lineTo(W, gy); c.stroke();
  }

  // Thick cartoon border
  c.strokeStyle = '#141016';
  c.lineWidth = 20;
  c.strokeRect(10, 10, W - 20, H - 20);

  const mode = d.mode ?? (d.left_label && d.right_label ? 'compare' : 'diagram');
  c.textAlign = 'center';
  c.textBaseline = 'middle';

  // Header badge
  if (mode === 'alert') {
    c.fillStyle = '#c1121f';
    c.fillRect(28, 28, W - 56, 118);
    c.fillStyle = '#f4f1de';
  } else {
    c.fillStyle = fg;
  }
  const titleText = (d.title || 'PHYSICS').toUpperCase();
  let titleSize = 70;
  c.font = `900 ${titleSize}px Inter, sans-serif`;
  while (titleSize > 38 && c.measureText(titleText).width > W - 104) {
    titleSize -= 4;
    c.font = `900 ${titleSize}px Inter, sans-serif`;
  }
  wrapText(c, titleText, W / 2, mode === 'alert' ? 88 : 92, W - 90, Math.round(titleSize * 1.08), 1);

  if (mode === 'compare' && (d.left_label || d.right_label)) {
    const boxY = 175;
    const boxH = 225;
    const boxW = 430;
    c.fillStyle = d.left_bad !== false ? 'rgba(193,18,31,0.90)' : 'rgba(29,53,87,0.90)';
    c.fillRect(46, boxY, boxW, boxH);
    c.strokeStyle = '#f4f1de';
    c.lineWidth = 6;
    c.strokeRect(46, boxY, boxW, boxH);
    c.fillStyle = '#f4f1de';
    c.font = '900 44px Inter, sans-serif';
    wrapText(c, `${d.left_bad !== false ? '✗ ' : ''}${d.left_label ?? ''}`, 46 + boxW / 2, boxY + boxH / 2, boxW - 36, 52, 3);

    c.fillStyle = '#e9c46a';
    c.beginPath();
    c.arc(W / 2, boxY + boxH / 2, 42, 0, Math.PI * 2);
    c.fill();
    c.fillStyle = '#141016';
    c.font = '900 34px Inter, sans-serif';
    c.fillText('VS', W / 2, boxY + boxH / 2 + 2);

    c.fillStyle = d.right_good !== false ? 'rgba(42,157,143,0.94)' : 'rgba(29,53,87,0.90)';
    c.fillRect(W - 46 - boxW, boxY, boxW, boxH);
    c.strokeStyle = '#f4f1de';
    c.strokeRect(W - 46 - boxW, boxY, boxW, boxH);
    c.fillStyle = '#f4f1de';
    c.font = '900 44px Inter, sans-serif';
    wrapText(c, `${d.right_good !== false ? '✓ ' : ''}${d.right_label ?? ''}`, W - 46 - boxW / 2, boxY + boxH / 2, boxW - 36, 52, 3);
  } else {
    c.fillStyle = '#e9c46a';
    c.font = '700 48px Inter, sans-serif';
    wrapText(c, (d.subtitle || '').toUpperCase(), W / 2, 235, W - 110, 58, 2);
  }

  if (d.callout) {
    c.fillStyle = '#e9c46a';
    c.fillRect(80, H - 96, W - 160, 62);
    c.fillStyle = '#141016';
    const calloutText = d.callout.toUpperCase();
    let calloutSize = 36;
    c.font = `900 ${calloutSize}px Inter, sans-serif`;
    while (calloutSize > 22 && c.measureText(calloutText).width > W - 192) {
      calloutSize -= 2;
      c.font = `900 ${calloutSize}px Inter, sans-serif`;
    }
    c.fillText(calloutText, W / 2, H - 64, W - 184);
  }
}

// Helper: build a sunny Rick's Clips-style cartoon city building with windows + roof trim + optional awning
function addBuilding(
  parent: THREE.Object3D,
  x: number,
  z: number,
  w: number,
  h: number,
  d: number,
  wallColor: string,
  trimColor: string,
  awningColor?: string
) {
  const b = new THREE.Group();
  const wallMat = new THREE.MeshStandardMaterial({ color: wallColor, roughness: 0.72 });
  const trimMat = new THREE.MeshStandardMaterial({ color: trimColor, roughness: 0.55 });
  const winMat = new THREE.MeshStandardMaterial({ color: '#bae6fd', roughness: 0.25, metalness: 0.2 });
  const frameMat = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.6 });

  box(w, h, d, wallMat, b, 0, h / 2, 0);
  // Rooftop cornice lip
  box(w + 0.16, 0.16, d + 0.16, trimMat, b, 0, h + 0.08, 0);

  // Cute sunlit window grid facing front (+z)
  const cols = Math.max(2, Math.floor(w / 0.62));
  const rows = Math.max(2, Math.floor((h - 0.8) / 0.75));
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const wx = -((cols - 1) * 0.52) / 2 + c * 0.52;
      const wy = 1.05 + r * 0.68;
      box(0.32, 0.42, 0.05, frameMat, b, wx, wy, d / 2 + 0.02);
      box(0.24, 0.34, 0.06, winMat, b, wx, wy, d / 2 + 0.025);
    }
  }

  // Optional storefront striped awning
  if (awningColor) {
    const awMat = new THREE.MeshStandardMaterial({ color: awningColor, roughness: 0.6 });
    const aw = mesh(new THREE.BoxGeometry(w * 0.84, 0.12, 0.44), awMat, b, 0, 0.68, d / 2 + 0.2);
    aw.rotation.x = 0.28;
  }

  b.position.set(x, 0, z);
  parent.add(b);
}

// Helper: cute rounded cartoon street tree
function addTree(parent: THREE.Object3D, x: number, z: number, scale = 1.0) {
  const t = new THREE.Group();
  const trunkMat = new THREE.MeshStandardMaterial({ color: '#78350f', roughness: 0.88 });
  const leafMat1 = new THREE.MeshStandardMaterial({ color: '#22c55e', roughness: 0.68 });
  const leafMat2 = new THREE.MeshStandardMaterial({ color: '#16a34a', roughness: 0.72 });
  mesh(new THREE.CylinderGeometry(0.08 * scale, 0.11 * scale, 0.9 * scale, 10), trunkMat, t, 0, 0.45 * scale, 0);
  mesh(new THREE.DodecahedronGeometry(0.46 * scale, 1), leafMat1, t, 0, 1.08 * scale, 0);
  mesh(new THREE.DodecahedronGeometry(0.32 * scale, 1), leafMat2, t, 0.24 * scale, 0.96 * scale, 0.12 * scale);
  mesh(new THREE.DodecahedronGeometry(0.28 * scale, 1), leafMat2, t, -0.22 * scale, 0.94 * scale, -0.1 * scale);
  t.position.set(x, 0, z);
  parent.add(t);
}

// Helper: classic cartoon city streetlamp
function addLamp(parent: THREE.Object3D, x: number, z: number) {
  const l = new THREE.Group();
  const poleMat = new THREE.MeshStandardMaterial({ color: '#1e293b', metalness: 0.65, roughness: 0.35 });
  const glowMat = new THREE.MeshBasicMaterial({ color: '#fef08a' });
  mesh(new THREE.CylinderGeometry(0.04, 0.06, 2.3, 10), poleMat, l, 0, 1.15, 0);
  mesh(new THREE.BoxGeometry(0.26, 0.05, 0.06), poleMat, l, 2.28, 0.1);
  mesh(new THREE.SphereGeometry(0.11, 12, 12), glowMat, l, 2.22, 0.18, 0, false);
  l.position.set(x, 0, z);
  parent.add(l);
}

// Helper: fluffy white low-poly cartoon cloud
function addCloud(parent: THREE.Object3D, x: number, y: number, z: number, s = 1.0) {
  const c = new THREE.Group();
  const m = new THREE.MeshBasicMaterial({ color: '#ffffff' });
  mesh(new THREE.SphereGeometry(0.48 * s, 12, 10), m, c, 0, 0, 0, false);
  mesh(new THREE.SphereGeometry(0.36 * s, 12, 10), m, c, -0.38 * s, -0.06 * s, 0, false);
  mesh(new THREE.SphereGeometry(0.38 * s, 12, 10), m, c, 0.40 * s, -0.05 * s, 0, false);
  c.position.set(x, y, z);
  parent.add(c);
}

export interface World {
  lampLight: THREE.PointLight;
  update: (sc: SceneId, propState: string, diagram: DiagramSpec, p: number, t: number, word: string) => void;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  const wood = paint('wood', { base: '#8c5a32', seed: 12, grime: 0.12 });
  const plaster = paint('plaster', { base: '#f4f1de', seed: 13, grime: 0.08 });
  const slabs = paint('slabs', { base: '#51637a', seed: 17, grime: 0.16 });
  const asphaltBg = new THREE.MeshStandardMaterial({ color: '#334155', roughness: 0.90 });
  const sidewalkBg = new THREE.MeshStandardMaterial({ color: '#cbd5e1', roughness: 0.80 });
  const stripeWhite = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.5 });
  const stripeYellow = new THREE.MeshStandardMaterial({ color: '#facc15', roughness: 0.5 });
  const cobaltMat = new THREE.MeshStandardMaterial({ color: '#1d3557', roughness: 0.5 });
  const steelMat = new THREE.MeshStandardMaterial({ color: '#475569', metalness: 0.65, roughness: 0.35 });
  const brickWallMat = new THREE.MeshStandardMaterial({ color: '#7c2d12', roughness: 0.88 });
  const earthMat = new THREE.MeshStandardMaterial({ color: '#78350f', roughness: 0.94 });
  const waterMat = new THREE.MeshBasicMaterial({ color: '#38bdf8' });
  const terraMat = new THREE.MeshStandardMaterial({ color: '#d65a31', roughness: 0.48 });

  // Vast warm park/city ground plane underneath all sets
  const grassG = new THREE.PlaneGeometry(320, 320);
  planeUVs(grassG, 320, 320);
  grassG.rotateX(-Math.PI / 2);
  mesh(grassG, new THREE.MeshStandardMaterial({ color: '#65a34e', roughness: 0.9 }), root, 0, 0, 0, false);

  const signs: Record<SceneId, { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; last: string; bg: string; fg: string }> = {} as never;
  const makeSign = (id: SceneId, parent: THREE.Object3D, x: number, y: number, z: number, w: number, h: number, bg: string, fg: string) => {
    const cv = document.createElement('canvas');
    cv.width = 1024;
    cv.height = 512;
    drawBoard(cv, bg, fg, { mode: 'diagram', title: 'HOW IT WORKS', subtitle: 'PHYSICS TEST' });
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, depthWrite: true }));
    m.position.set(x, y, z);
    parent.add(m);
    signs[id] = { cv, tex, last: '', bg, fg };
  };

  // =========================================================================
  // 1. OUTDOOR (20, 0, 0) — SUNNY RICK'S CLIPS CARTOON CITY STREET!
  // =========================================================================
  const out = new THREE.Group();
  out.position.copy(SCENE_ORIGINS.outdoor);
  root.add(out);

  // Full wide city street asphalt spanning foreground -> horizon
  const street = new THREE.Mesh(new THREE.PlaneGeometry(18, 22), asphaltBg);
  street.rotation.x = -Math.PI / 2;
  street.position.set(0, 0.015, -6);
  street.receiveShadow = true;
  out.add(street);

  // Raised concrete sidewalks flanking the city street
  box(18, 0.14, 4.0, sidewalkBg, out, 0, 0.07, -3.9);
  box(4.5, 0.12, 18, sidewalkBg, out, -5.2, 0.06, -4);
  box(4.5, 0.12, 18, sidewalkBg, out, 5.2, 0.06, -4);

  // Crisp crosswalk stripes behind the stage
  for (let i = -3; i <= 3; i++) {
    box(0.32, 0.015, 1.05, stripeWhite, out, i * 0.62, 0.024, -1.65);
  }
  // Double yellow lane lines disappearing back
  box(0.08, 0.014, 6.0, stripeYellow, out, -0.10, 0.024, 1.8);
  box(0.08, 0.014, 6.0, stripeYellow, out, 0.10, 0.024, 1.8);

  // Colorful cartoon city skyline buildings flanking behind the street!
  addBuilding(out, -3.45, -5.8, 2.25, 3.9, 1.8, '#e07a5f', '#f4f1de', '#dc2626'); // Coral bakery
  addBuilding(out, -1.45, -6.5, 1.95, 5.1, 1.9, '#3b82f6', '#e0f2fe', '#f59e0b'); // Cobalt office
  addBuilding(out, 1.55, -6.3, 2.05, 4.5, 1.9, '#f4c542', '#fffbeb', '#0ea5e9');  // Sunny yellow shop
  addBuilding(out, 3.65, -5.6, 2.15, 3.5, 1.8, '#10b981', '#d1fae5', '#1d3557'); // Mint cafe

  // Distant taller skyline silhouettes for parallax depth
  addBuilding(out, -5.6, -8.5, 2.4, 6.2, 2.0, '#64748b', '#cbd5e1');
  addBuilding(out, 0.1, -9.2, 2.6, 6.8, 2.2, '#475569', '#e2e8f0');
  addBuilding(out, 5.7, -8.4, 2.3, 5.9, 2.0, '#64748b', '#cbd5e1');

  // Cartoon street trees & classic streetlamps framing characters cleanly
  addTree(out, -2.15, -2.85, 0.95);
  addTree(out, 2.20, -2.95, 0.92);
  addLamp(out, -1.65, -2.15);
  addLamp(out, 1.65, -2.15);

  // Fluffy cartoon clouds in the bright blue sky
  addCloud(out, -2.4, 4.4, -7.8, 1.15);
  addCloud(out, 2.3, 4.8, -8.4, 1.25);

  // Thin dark support deck under the hero manhole module
  box(1.70, 0.14, 0.90, slabs, out, 0, 0.07, -0.1);

  // Elevated crisp board floating cleanly above city street & characters
  makeSign('outdoor', out, 0, 2.48, -2.65, 2.35, 1.18, '#1d3557', '#e9c46a');

  // =========================================================================
  // 2. LAB (0, 0, -20) — UNDERGROUND SEWER & ROAD CUTAWAY!
  // =========================================================================
  const lab = new THREE.Group();
  lab.position.copy(SCENE_ORIGINS.lab);
  root.add(lab);

  // Layered soil floor + bright slate cutaway wall (replaces dark flat box)
  const lFloor = new THREE.PlaneGeometry(12, 12);
  planeUVs(lFloor, 12, 12);
  lFloor.rotateX(-Math.PI / 2);
  mesh(lFloor, slabs, lab, 0, 0.015, 0, false);

  // Cutaway soil strata back wall + brick masonry sewer tunnel arch
  box(12, 1.15, 0.28, earthMat, lab, 0, 0.58, -2.55);
  box(12, 0.18, 0.34, stripeYellow, lab, 0, 1.18, -2.52); // Underground utility stripe
  box(12, 4.0, 0.26, new THREE.MeshStandardMaterial({ color: '#1e3a5f', roughness: 0.7 }), lab, 0, 3.2, -2.58);

  // Cute recessed brick sewer pipe arch silhouette behind the deck
  mesh(new THREE.TorusGeometry(0.95, 0.18, 10, 24, Math.PI), brickWallMat, lab, 0, 0.02, -2.35, false);
  mesh(new THREE.CircleGeometry(0.84, 24, 0, Math.PI), new THREE.MeshBasicMaterial({ color: '#0f172a' }), lab, 0, 0.02, -2.38, false);
  // Bright turquoise sewer water stream glow along floor back edge
  box(10, 0.05, 0.45, waterMat, lab, 0, 0.03, -2.15);

  // Vertical steel cutaway columns on left & right edges
  box(0.26, 5.2, 0.32, steelMat, lab, -2.55, 2.6, -2.42);
  box(0.26, 5.2, 0.32, steelMat, lab, 2.55, 2.6, -2.42);

  // Support deck for hero manhole prop
  box(1.66, 0.14, 0.85, steelMat, lab, 0, 0.07, -0.1);
  makeSign('lab', lab, 0, 2.48, -2.26, 2.35, 1.18, '#141016', '#f4f1de');

  // =========================================================================
  // 3. WORKSHOP (0, 0, 0) — BRIGHT CITY ENGINEERING DRAFTING BAY!
  // =========================================================================
  const ws = new THREE.Group();
  root.add(ws);

  // Clean sunlit concrete drafting yard floor (no dark gloomy wood wall!)
  const wsFloor = new THREE.PlaneGeometry(12, 10);
  planeUVs(wsFloor, 12, 10);
  wsFloor.rotateX(-Math.PI / 2);
  mesh(wsFloor, new THREE.MeshStandardMaterial({ color: '#64748b', roughness: 0.78 }), ws, 0, 0.015, -0.5, false);

  // Bright sky-blue drafting back wall with white grid panel trim & steel trusses
  box(12, 4.6, 0.25, new THREE.MeshStandardMaterial({ color: '#e0f2fe', roughness: 0.65 }), ws, 0, 2.3, -3.15);
  box(12, 1.05, 0.28, cobaltMat, ws, 0, 0.52, -3.08);
  box(12, 0.12, 0.32, stripeYellow, ws, 0, 1.08, -3.05); // Crisp safety stripe rail
  for (const gx of [-2.4, 2.4]) {
    box(0.22, 4.6, 0.28, steelMat, ws, gx, 2.3, -2.98);
  }
  // Workbench table (clean painted steel frame + wood top)
  box(1.58, 0.10, 0.74, wood, ws, 0, 0.73, -0.1);
  for (const [lx, lz] of [[-0.66, -0.38], [0.66, -0.38], [-0.66, 0.18], [0.66, 0.18]]) {
    box(0.09, 0.72, 0.09, steelMat, ws, lx, 0.36, lz);
  }

  // City skyline silhouette peeking through bright back bay windows
  box(1.4, 1.2, 0.08, new THREE.MeshStandardMaterial({ color: '#7dd3fc', roughness: 0.2 }), ws, -1.65, 2.75, -3.01);
  box(1.4, 1.2, 0.08, new THREE.MeshStandardMaterial({ color: '#7dd3fc', roughness: 0.2 }), ws, 1.65, 2.75, -3.01);

  const lampLight = new THREE.PointLight('#fff3c4', 4.5, 16, 2);
  lampLight.position.set(0.35, 2.9, 0.2);
  ws.add(lampLight);
  makeSign('workshop', ws, 0, 2.48, -2.92, 2.35, 1.18, '#1d3557', '#f4f1de');

  // 4. CABIN (-20,0,0) - preserved fallback set
  const cab = new THREE.Group();
  cab.position.copy(SCENE_ORIGINS.cabin);
  root.add(cab);
  const cFloor = new THREE.PlaneGeometry(9, 9);
  planeUVs(cFloor, 9, 9);
  cFloor.rotateX(-Math.PI / 2);
  mesh(cFloor, cobaltMat, cab, 0, 0.015, -0.5, false);
  box(9, 4.0, 0.25, plaster, cab, 0, 2.0, -2.8);
  box(1.55, 0.1, 0.72, terraMat, cab, 0, 0.73, -0.1);
  makeSign('cabin', cab, 0, 2.48, -2.62, 2.35, 1.18, '#d65a31', '#f4f1de');

  // Topic-specific dynamic 3D hero mechanism placed cleanly on the active scene's stage/workbench
  const propRig = buildCustomProp(root);
  if (propRig.group.parent !== root) root.add(propRig.group);

  const update = (sc: SceneId, propState: string, diagram: DiagramSpec, p: number, t: number, word: string) => {
    const sg = signs[sc];
    const key = JSON.stringify(diagram);
    if (sg && key !== sg.last) {
      drawBoard(sg.cv, sg.bg, sg.fg, diagram);
      sg.tex.needsUpdate = true;
      sg.last = key;
    }
    const orig = SCENE_ORIGINS[sc];
    const stageY = sc === 'workshop' || sc === 'cabin' ? 0.78 : 0.14;
    propRig.group.position.set(orig.x, stageY, orig.z - 0.1);
    propRig.update(propState || 'default', p, t, word);
  };

  return { lampLight, update };
}

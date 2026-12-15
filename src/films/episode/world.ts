// Modular 4-set 3D world driven by episode.json + topic-specific customProp.ts + dynamic explanatory diagrams.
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
    // Left box
    c.fillStyle = d.left_bad !== false ? 'rgba(193,18,31,0.88)' : 'rgba(29,53,87,0.88)';
    c.fillRect(46, boxY, boxW, boxH);
    c.strokeStyle = '#f4f1de';
    c.lineWidth = 6;
    c.strokeRect(46, boxY, boxW, boxH);
    c.fillStyle = '#f4f1de';
    c.font = '900 44px Inter, sans-serif';
    wrapText(c, `${d.left_bad !== false ? '✗ ' : ''}${d.left_label ?? ''}`, 46 + boxW / 2, boxY + boxH / 2, boxW - 36, 52, 3);

    // VS badge
    c.fillStyle = '#e9c46a';
    c.beginPath();
    c.arc(W / 2, boxY + boxH / 2, 42, 0, Math.PI * 2);
    c.fill();
    c.fillStyle = '#141016';
    c.font = '900 34px Inter, sans-serif';
    c.fillText('VS', W / 2, boxY + boxH / 2 + 2);

    // Right box
    c.fillStyle = d.right_good !== false ? 'rgba(42,157,143,0.92)' : 'rgba(29,53,87,0.88)';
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

export interface World {
  lampLight: THREE.PointLight;
  update: (sc: SceneId, propState: string, diagram: DiagramSpec, p: number, t: number, word: string) => void;
}

export function buildWorld(scene: THREE.Scene): World {
  const root = new THREE.Group();
  scene.add(root);

  const wood = paint('wood', { base: '#8c5a32', seed: 12, grime: 0.15 });
  const plaster = paint('plaster', { base: '#f4f1de', seed: 13, grime: 0.12 });
  const slabs = paint('slabs', { base: '#51637a', seed: 17, grime: 0.2 });
  const cobaltMat = new THREE.MeshStandardMaterial({ color: '#1d3557', roughness: 0.5 });
  const ochreMat = new THREE.MeshStandardMaterial({ color: '#e9c46a', roughness: 0.45 });
  const terraMat = new THREE.MeshStandardMaterial({ color: '#d65a31', roughness: 0.48 });

  // Ground
  const grassG = new THREE.PlaneGeometry(320, 320);
  planeUVs(grassG, 320, 320);
  grassG.rotateX(-Math.PI / 2);
  mesh(grassG, paint('grass', { seed: 9, grime: 0 }), root, 0, 0, 0, false);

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

  // 1. WORKSHOP (0,0,0) - wide workbench + prominent board
  const ws = new THREE.Group();
  root.add(ws);
  const wsFloor = new THREE.PlaneGeometry(10, 9);
  planeUVs(wsFloor, 10, 9);
  wsFloor.rotateX(-Math.PI / 2);
  mesh(wsFloor, paint('wood', { base: '#5e432e', seed: 20, grime: 0.1 }), ws, 0, 0.015, -0.5, false);
  box(10, 4.4, 0.25, plaster, ws, 0, 2.2, -3.1);
  box(9.8, 1.05, 0.28, cobaltMat, ws, 0, 0.52, -3.05);
  box(1.55, 0.1, 0.72, wood, ws, 0, 0.73, -0.1);
  for (const [lx, lz] of [[-0.66, -0.38], [0.66, -0.38], [-0.66, 0.18], [0.66, 0.18]]) {
    box(0.1, 0.72, 0.1, wood, ws, lx, 0.36, lz);
  }
  const lampLight = new THREE.PointLight('#ffd27d', 4.5, 14, 2);
  lampLight.position.set(0.35, 2.6, -0.1);
  ws.add(lampLight);
  makeSign('workshop', ws, 0, 2.08, -2.92, 2.35, 1.18, '#1d3557', '#f4f1de');

  // 2. OUTDOOR (20,0,0) - open demonstration stage + board close in frame
  const out = new THREE.Group();
  out.position.copy(SCENE_ORIGINS.outdoor);
  root.add(out);
  const trackG = new THREE.PlaneGeometry(10, 26);
  planeUVs(trackG, 10, 26);
  trackG.rotateX(-Math.PI / 2);
  mesh(trackG, new THREE.MeshStandardMaterial({ color: '#70a25a', roughness: 0.85 }), out, 0, 0.015, -8, false);
  box(1.7, 0.14, 0.9, slabs, out, 0, 0.07, -0.1);
  mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.8, 10), plaster, out, -1.25, 1.4, -2.7);
  mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.8, 10), plaster, out, 1.25, 1.4, -2.7);
  makeSign('outdoor', out, 0, 2.02, -2.65, 2.35, 1.18, '#1d3557', '#e9c46a');

  // 3. LAB / CUTAWAY (0,0,-20)
  const lab = new THREE.Group();
  lab.position.copy(SCENE_ORIGINS.lab);
  root.add(lab);
  const lFloor = new THREE.PlaneGeometry(10, 10);
  planeUVs(lFloor, 10, 10);
  lFloor.rotateX(-Math.PI / 2);
  mesh(lFloor, slabs, lab, 0, 0.015, 0, false);
  box(10, 5.0, 0.25, cobaltMat, lab, 0, 2.5, -2.5);
  box(1.65, 0.14, 0.85, wood, lab, 0, 0.07, -0.1);
  makeSign('lab', lab, 0, 2.08, -2.32, 2.35, 1.18, '#141016', '#f4f1de');

  // 4. CABIN / ROOM (-20,0,0)
  const cab = new THREE.Group();
  cab.position.copy(SCENE_ORIGINS.cabin);
  root.add(cab);
  const cFloor = new THREE.PlaneGeometry(9, 9);
  planeUVs(cFloor, 9, 9);
  cFloor.rotateX(-Math.PI / 2);
  mesh(cFloor, cobaltMat, cab, 0, 0.015, -0.5, false);
  box(9, 4.0, 0.25, plaster, cab, 0, 2.0, -2.8);
  box(1.55, 0.1, 0.72, terraMat, cab, 0, 0.73, -0.1);
  makeSign('cabin', cab, 0, 2.08, -2.62, 2.35, 1.18, '#d65a31', '#f4f1de');

  // Topic-specific dynamic 3D hero mechanism placed directly on the active scene's stage/workbench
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

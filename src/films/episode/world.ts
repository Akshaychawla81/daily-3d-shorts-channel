// Modular 4-set 3D world driven by episode.json (workshop, outdoor, lab, cabin) in Sunlit Ochre & Cobalt.
import * as THREE from 'three';
import { boxUVs, canvasTexture, paint, planeUVs } from '../../engine/paint';
import { rng } from '../../engine/util';
import { PropKind, SceneId } from './types';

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

function dimpleTex(): THREE.CanvasTexture {
  return canvasTexture(256, 256, (c) => {
    c.fillStyle = '#f4f1de';
    c.fillRect(0, 0, 256, 256);
    for (let y = 12; y < 256; y += 22) {
      const off = ((y / 22) | 0) % 2 ? 11 : 0;
      for (let x = 12 + off; x < 256; x += 22) {
        const g = c.createRadialGradient(x, y, 1, x, y, 8);
        g.addColorStop(0, '#9eb0c2');
        g.addColorStop(0.7, '#d9d5c3');
        g.addColorStop(1, '#f4f1de');
        c.fillStyle = g;
        c.beginPath();
        c.arc(x, y, 8, 0, Math.PI * 2);
        c.fill();
      }
    }
  });
}

function drawSign(cv: HTMLCanvasElement, bg: string, fg: string, title: string, sub: string) {
  const c = cv.getContext('2d')!;
  c.fillStyle = bg;
  c.fillRect(0, 0, 512, 256);
  c.strokeStyle = '#141016';
  c.lineWidth = 14;
  c.strokeRect(7, 7, 498, 242);
  c.fillStyle = fg;
  c.textAlign = 'center';
  c.textBaseline = 'middle';
  c.font = '900 54px Inter, sans-serif';
  c.fillText(title.slice(0, 22), 256, sub ? 96 : 128);
  if (sub) {
    c.font = '700 34px Inter, sans-serif';
    c.fillText(sub.slice(0, 28), 256, 174);
  }
}

export interface World {
  lampLight: THREE.PointLight;
  update: (scene: SceneId, prop: PropKind, signTitle: string, signSub: string, t: number) => void;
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
  const smoothMat = new THREE.MeshStandardMaterial({ color: '#f4f1de', roughness: 0.22 });
  const dimpleMat = new THREE.MeshStandardMaterial({ map: dimpleTex(), bumpMap: dimpleTex(), bumpScale: 0.015, roughness: 0.35 });
  const ironMat = new THREE.MeshStandardMaterial({ color: '#2b3445', roughness: 0.4, metalness: 0.5 });

  // Ground
  const grassG = new THREE.PlaneGeometry(320, 320);
  planeUVs(grassG, 320, 320);
  grassG.rotateX(-Math.PI / 2);
  mesh(grassG, paint('grass', { seed: 9, grime: 0 }), root, 0, 0, 0, false);

  // Per-scene dynamic sign canvas
  const signs: Record<SceneId, { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; last: string; bg: string; fg: string }> = {} as never;
  const makeSign = (id: SceneId, parent: THREE.Object3D, x: number, y: number, z: number, w: number, h: number, bg: string, fg: string) => {
    const cv = document.createElement('canvas');
    cv.width = 512;
    cv.height = 256;
    drawSign(cv, bg, fg, 'SCIENCE', 'EXPERIMENT');
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, depthWrite: true }));
    m.position.set(x, y, z);
    parent.add(m);
    signs[id] = { cv, tex, last: '', bg, fg };
  };

  // 1. WORKSHOP (0,0,0)
  const ws = new THREE.Group();
  root.add(ws);
  const wsFloor = new THREE.PlaneGeometry(9, 8);
  planeUVs(wsFloor, 9, 8);
  wsFloor.rotateX(-Math.PI / 2);
  mesh(wsFloor, paint('wood', { base: '#5e432e', seed: 20, grime: 0.1 }), ws, 0, 0.015, -0.5, false);
  box(9, 4.2, 0.25, plaster, ws, 0, 2.1, -3.5);
  box(8.8, 1.05, 0.28, cobaltMat, ws, 0, 0.52, -3.45);
  box(2.3, 0.12, 0.95, wood, ws, 0.35, 0.86, -0.35);
  for (const [lx, lz] of [[-0.7, -0.7], [1.4, -0.7], [-0.7, 0.02], [1.4, 0.02]]) {
    box(0.12, 0.84, 0.12, wood, ws, lx, 0.42, lz);
  }
  mesh(new THREE.CylinderGeometry(0.14, 0.19, 0.1, 16), ochreMat, ws, 0.35, 0.97, -0.35);
  const lampLight = new THREE.PointLight('#ffd27d', 4.5, 14, 2);
  lampLight.position.set(0.35, 2.5, -0.35);
  ws.add(lampLight);
  makeSign('workshop', ws, 0.2, 2.25, -3.32, 1.8, 0.85, '#1d3557', '#f4f1de');

  // 2. OUTDOOR (20,0,0)
  const out = new THREE.Group();
  out.position.copy(SCENE_ORIGINS.outdoor);
  root.add(out);
  const trackG = new THREE.PlaneGeometry(7.5, 32);
  planeUVs(trackG, 7.5, 32);
  trackG.rotateX(-Math.PI / 2);
  mesh(trackG, new THREE.MeshStandardMaterial({ color: '#70a25a', roughness: 0.85 }), out, 0, 0.015, -12, false);
  mesh(new THREE.CylinderGeometry(0.04, 0.04, 2.4, 10), plaster, out, 1.2, 1.2, -10);
  box(0.75, 0.42, 0.04, terraMat, out, 1.58, 2.15, -10);
  makeSign('outdoor', out, -0.6, 1.55, -6.5, 1.8, 0.85, '#1d3557', '#e9c46a');

  // 3. LAB / CUTAWAY (0,0,-20)
  const lab = new THREE.Group();
  lab.position.copy(SCENE_ORIGINS.lab);
  root.add(lab);
  const lFloor = new THREE.PlaneGeometry(10, 10);
  planeUVs(lFloor, 10, 10);
  lFloor.rotateX(-Math.PI / 2);
  mesh(lFloor, slabs, lab, 0, 0.015, 0, false);
  box(10, 5.0, 0.25, cobaltMat, lab, 0, 2.5, -2.6);
  mesh(new THREE.CylinderGeometry(0.05, 0.07, 1.2, 12), ironMat, lab, 0, 0.6, 0);
  makeSign('lab', lab, 0.1, 2.65, -2.4, 1.65, 0.65, '#e9c46a', '#1d3557');

  // 4. CABIN / ROOM (-20,0,0)
  const cab = new THREE.Group();
  cab.position.copy(SCENE_ORIGINS.cabin);
  root.add(cab);
  const cFloor = new THREE.PlaneGeometry(8, 8);
  planeUVs(cFloor, 8, 8);
  cFloor.rotateX(-Math.PI / 2);
  mesh(cFloor, cobaltMat, cab, 0, 0.015, -0.5, false);
  box(8, 3.6, 0.25, plaster, cab, 0, 1.8, -3.2);
  box(0.6, 0.7, 0.18, ochreMat, cab, 0.65, 0.6, -0.3);
  box(0.6, 0.18, 0.52, ochreMat, cab, 0.65, 0.3, -0.52);
  makeSign('cabin', cab, 0, 2.25, -3.02, 1.8, 0.85, '#d65a31', '#f4f1de');

  // Shared hero props moved to active scene origin
  const propGroup = new THREE.Group();
  root.add(propGroup);
  const propSmooth = mesh(new THREE.SphereGeometry(0.24, 24, 18), smoothMat, propGroup, 0, 1.25, 0);
  const propDimpled = mesh(new THREE.SphereGeometry(0.24, 24, 18), dimpleMat, propGroup, 0, 1.25, 0);
  const propGear = mesh(new THREE.TorusGeometry(0.24, 0.08, 12, 24), ochreMat, propGroup, 0, 1.25, 0);
  const propPendulum = new THREE.Group();
  propGroup.add(propPendulum);
  mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.1, 8), ironMat, propPendulum, 0, -0.55, 0);
  mesh(new THREE.SphereGeometry(0.16, 18, 14), terraMat, propPendulum, 0, -1.1, 0);
  propPendulum.position.set(0, 2.2, 0);

  const flowParticles: THREE.Mesh[] = [];
  for (let i = 0; i < 6; i++) {
    flowParticles.push(mesh(new THREE.BoxGeometry(0.32, 0.06, 0.06), ochreMat, propGroup, 0, 1.25, 0.1, false));
  }

  const update = (sc: SceneId, prop: PropKind, signTitle: string, signSub: string, t: number) => {
    const sg = signs[sc];
    const key = `${signTitle}|${signSub}`;
    if (sg && key !== sg.last && (signTitle || signSub)) {
      drawSign(sg.cv, sg.bg, sg.fg, signTitle, signSub);
      sg.tex.needsUpdate = true;
      sg.last = key;
    }
    const orig = SCENE_ORIGINS[sc];
    propGroup.position.set(orig.x, sc === 'workshop' ? 0.0 : 0.15, orig.z - (sc === 'workshop' ? 0.35 : 0));
    propSmooth.visible = prop === 'sphere' || prop === 'airflow';
    propDimpled.visible = prop === 'dimpled';
    propGear.visible = prop === 'gear';
    propPendulum.visible = prop === 'pendulum';
    propGear.rotation.z = t * 2.2;
    propPendulum.rotation.z = Math.sin(t * 2.8) * 0.45;
    for (let i = 0; i < flowParticles.length; i++) {
      const show = prop === 'airflow';
      flowParticles[i].visible = show;
      if (show) {
        const p = (t * 1.4 + i * 0.16) % 1;
        flowParticles[i].position.set(-1.6 + p * 3.2, 1.25 + ((i % 2 ? 1 : -1) * 0.36), 0.1);
      }
    }
  };

  return { lampLight, update };
}

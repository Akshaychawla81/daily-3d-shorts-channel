import * as THREE from 'three';
import { Grade } from '../../engine/core';
import { EnvKind, Look, skyLight } from '../starter/looks';
import { SceneId } from './types';

export { skyLight };
export type { EnvKind, Look };

export const SUN_DIR = new THREE.Vector3(0.45, 0.82, 0.36).normalize();
export const LAMP_DIR = new THREE.Vector3(-0.35, 0.72, 0.58).normalize();

export const WORKSHOP: Look = {
  hemiSky: '#988875',
  hemiGround: '#24416b',
  hemi: 0.78,
  envKind: 'warm',
  env: 0.55,
  key: 1.85,
  keyColor: '#ffdf9e',
  keyDir: LAMP_DIR,
  fog: '#293f60',
  fogDensity: 0.011,
  clear: '#293f60',
  tint: [1.05, 0.99, 0.92],
  ink: 0.8,
  bloom: 0.2,
  bloomThreshold: 1.05,
  grade: { exposure: 1.12, lift: 0.115, gain: 0.96, sat: 1.16, contrast: 1.0, warm: 0.03, liftTint: [0.88, 0.92, 1.12], gamma: 0.94 },
  shadow: [0, 0, 8],
  sky: { top: '#254470', horizon: '#355687', bottom: '#293f60', clouds: 0, cloudCol: '#355687', stars: 0, moon: 0, bands: 0 },
  lamp: 1,
};

export const OUTDOOR: Look = {
  hemiSky: '#c6e2f7',
  hemiGround: '#566844',
  hemi: 1.05,
  envKind: 'day',
  env: 0.82,
  key: 2.3,
  keyColor: '#ffebb8',
  keyDir: SUN_DIR,
  fog: '#a7cde6',
  fogDensity: 0.005,
  clear: '#95c2df',
  tint: [1.01, 0.99, 0.95],
  ink: 0.68,
  bloom: 0.14,
  bloomThreshold: 1.15,
  grade: { exposure: 1.02, lift: 0.09, gain: 0.96, sat: 1.14, contrast: 1.02, warm: 0.03, gamma: 0.97 },
  shadow: [20, 2, 14],
  sky: { top: '#1d3557', horizon: '#a9d6e5', bottom: '#9ec6e0', clouds: 0.45, cloudCol: '#f4f1de', stars: 0, moon: 0, bands: 0 },
  lamp: 0,
};

export const LAB: Look = {
  ...WORKSHOP,
  hemiSky: '#7ea8d4',
  hemiGround: '#1b314f',
  hemi: 0.82,
  envKind: 'night',
  env: 0.65,
  key: 2.05,
  keyColor: '#f7f3e3',
  fog: '#1e3557',
  fogDensity: 0.01,
  clear: '#1e3557',
  tint: [0.98, 1.01, 1.07],
  ink: 0.76,
  bloom: 0.25,
  bloomThreshold: 1.02,
  grade: { exposure: 1.12, lift: 0.115, gain: 0.96, sat: 1.18, contrast: 1.02, warm: -0.01, liftTint: [0.84, 0.92, 1.16], gamma: 0.95 },
  shadow: [0, -20, 10],
};

export const CABIN: Look = {
  ...WORKSHOP,
  hemiSky: '#9f9486',
  hemiGround: '#24416b',
  hemi: 0.8,
  key: 1.8,
  keyColor: '#ffebb8',
  fog: '#273a59',
  clear: '#273a59',
  shadow: [-20, 0, 8],
};

export const SCENE_LOOKS: Record<SceneId, Look> = {
  workshop: WORKSHOP,
  outdoor: OUTDOOR,
  lab: LAB,
  cabin: CABIN,
};

export const TRIM: Partial<Grade> = { exposure: 0.95, gamma: 1.04, lift: 1.0, contrast: 1.04, sat: 1.24 };

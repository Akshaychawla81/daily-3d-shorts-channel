import * as THREE from 'three';
import { Grade } from '../../engine/core';
import { EnvKind, Look, skyLight } from '../starter/looks';
import { SceneId } from './types';

export { skyLight };
export type { EnvKind, Look };

export const SUN_DIR = new THREE.Vector3(0.45, 0.82, 0.36).normalize();
export const LAMP_DIR = new THREE.Vector3(-0.35, 0.72, 0.58).normalize();

export const WORKSHOP: Look = {
  hemiSky: '#7d6c5a',
  hemiGround: '#1d3557',
  hemi: 0.58,
  envKind: 'warm',
  env: 0.45,
  key: 1.5,
  keyColor: '#ffd98e',
  keyDir: LAMP_DIR,
  fog: '#1d2d44',
  fogDensity: 0.013,
  clear: '#1d2d44',
  tint: [1.04, 0.98, 0.9],
  ink: 0.82,
  bloom: 0.22,
  bloomThreshold: 1.05,
  grade: { exposure: 1.04, lift: 0.105, gain: 0.94, sat: 1.08, contrast: 0.98, warm: 0.02, liftTint: [0.85, 0.9, 1.15], gamma: 0.94 },
  shadow: [0, 0, 8],
  sky: { top: '#1d3557', horizon: '#2a456e', bottom: '#1d2d44', clouds: 0, cloudCol: '#2a456e', stars: 0, moon: 0, bands: 0 },
  lamp: 1,
};

export const OUTDOOR: Look = {
  hemiSky: '#b8d8f0',
  hemiGround: '#4a5a3a',
  hemi: 1.0,
  envKind: 'day',
  env: 0.8,
  key: 2.2,
  keyColor: '#ffe7b3',
  keyDir: SUN_DIR,
  fog: '#9ec6e0',
  fogDensity: 0.0055,
  clear: '#8fbcd9',
  tint: [1.0, 0.98, 0.94],
  ink: 0.68,
  bloom: 0.14,
  bloomThreshold: 1.15,
  grade: { exposure: 0.94, lift: 0.08, gain: 0.95, sat: 1.08, contrast: 1.0, warm: 0.02, gamma: 0.98 },
  shadow: [20, 2, 14],
  sky: { top: '#1d3557', horizon: '#a9d6e5', bottom: '#9ec6e0', clouds: 0.45, cloudCol: '#f4f1de', stars: 0, moon: 0, bands: 0 },
  lamp: 0,
};

export const LAB: Look = {
  ...WORKSHOP,
  hemiSky: '#6890b8',
  hemiGround: '#14243b',
  hemi: 0.68,
  envKind: 'night',
  env: 0.6,
  key: 1.85,
  keyColor: '#f4f1de',
  fog: '#152742',
  fogDensity: 0.011,
  clear: '#152742',
  tint: [0.96, 1.0, 1.06],
  ink: 0.78,
  bloom: 0.28,
  bloomThreshold: 1.0,
  grade: { exposure: 1.04, lift: 0.105, gain: 0.95, sat: 1.12, contrast: 1.0, warm: -0.02, liftTint: [0.8, 0.9, 1.18], gamma: 0.96 },
  shadow: [0, -20, 10],
};

export const CABIN: Look = {
  ...WORKSHOP,
  hemiSky: '#8c8376',
  hemiGround: '#1d3557',
  hemi: 0.68,
  key: 1.55,
  keyColor: '#ffe8ba',
  fog: '#1b2b44',
  clear: '#1b2b44',
  shadow: [-20, 0, 8],
};

export const SCENE_LOOKS: Record<SceneId, Look> = {
  workshop: WORKSHOP,
  outdoor: OUTDOOR,
  lab: LAB,
  cabin: CABIN,
};

export const TRIM: Partial<Grade> = { exposure: 0.95, gamma: 1.04, lift: 1.0, contrast: 1.04, sat: 1.24 };

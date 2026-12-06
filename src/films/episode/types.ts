import { Arms, Face, Hat } from '../../engine/cast';

export type SceneId = 'workshop' | 'outdoor' | 'lab' | 'cabin';
export type PropKind = 'sphere' | 'dimpled' | 'gear' | 'pendulum' | 'airflow' | 'none';

export interface DiagramSpec {
  mode?: 'diagram' | 'compare' | 'alert' | 'formula';
  title: string;
  subtitle?: string;
  left_label?: string;
  right_label?: string;
  left_bad?: boolean;
  right_good?: boolean;
  callout?: string;
}

export interface CastDef {
  body: string;
  shirt: string;
  hat: Hat;
  hatColor: string;
  hair: string;
  skin?: string;
  apron?: string;
  scarf?: string;
  mustache?: boolean;
  waistcoat?: boolean;
  blush?: boolean;
  height?: number;
}

export interface ActorPlacement {
  who: string;
  /** Local X offset inside the active scene (-1.5 .. 1.5) */
  x: number;
  /** Local Z offset inside the active scene (-1.0 .. 1.0) */
  z: number;
  face: Face;
  arms: Arms;
  turn?: number;
  talk?: boolean;
  walk?: boolean;
  bob?: number;
  flip?: boolean;
}

export interface EpisodeShot {
  id: string;
  /** Word in script to start this shot on (or "__START__" for 0.0s) */
  start_word: string;
  word_index?: number;
  scene: SceneId;
  /** True = smooth 8-frame dissolve; false + join_prev = continuous camera flight */
  dissolve?: boolean;
  join_prev?: boolean;
  /** Camera start & end offsets relative to the scene origin */
  cam_from: [number, number, number];
  cam_to: [number, number, number];
  tgt_from: [number, number, number];
  tgt_to: [number, number, number];
  fov?: number;
  sign_title?: string;
  sign_sub?: string;
  prop?: PropKind;
  /** Custom state name passed to customProp.ts for word/beat-synced 3D animation */
  prop_state?: string;
  /** Rich explanatory diagram drawn on the in-world display board */
  diagram?: DiagramSpec;
  actors: ActorPlacement[];
}

export interface EpisodeSpec {
  slug: string;
  title: string;
  yt_title: string;
  yt_description: string;
  yt_tags: string[];
  voice: string;
  speed: number;
  music_mode: 'marimba' | 'synth';
  music_bpm: number;
  script: string;
  cast: Record<string, CastDef>;
  shots: EpisodeShot[];
  sfx: [string, string, number, number, number][];
  bursts?: { start_word: string; end_word: string; word_index?: number }[];
}

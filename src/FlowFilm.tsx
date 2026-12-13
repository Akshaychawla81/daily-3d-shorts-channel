import React from 'react';
import {
  AbsoluteFill,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { Captions } from './Captions';
import { loadFonts } from './Film';
import { SpeedLines } from './SpeedLines';
import { Burst, Word } from './types';

export interface FlowClipDef {
  src: string;
  fromFrame: number;
  durationInFrames: number;
  playbackRate?: number;
  label?: string;
}

export interface FlowFilmProps {
  title: string;
  durationInFrames: number;
  clips: FlowClipDef[];
  words: Word[];
  bursts?: Burst[];
  captions?: boolean;
  [key: string]: unknown;
}

const SceneClip: React.FC<{ clip: FlowClipDef; index: number }> = ({ clip, index }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isFirst = index === 0;
  // Snappy 5-frame whip-pan + continuous push-in drift (zero zoom-out gaps at Frame 0)
  const enter = isFirst ? 1 : spring({ frame, fps, config: { damping: 18, stiffness: 260, mass: 0.5 } });
  const dir = index % 2 === 0 ? 1 : -1;
  const panX = isFirst ? 0 : interpolate(enter, [0, 1], [dir * 90, 0]);
  const drift = interpolate(frame, [0, Math.max(1, clip.durationInFrames)], [1.02, 1.08], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: '#0f1d32' }}>
      <div
        style={{
          width: '100%',
          height: '100%',
          transform: `translateX(${panX}px) scale(${drift})`,
          transformOrigin: 'center center',
        }}
      >
        <OffthreadVideo
          src={staticFile(clip.src)}
          muted
          playbackRate={clip.playbackRate ?? 1}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
        />
      </div>
      {clip.label ? (
        <div
          style={{
            position: 'absolute',
            top: 86,
            left: 56,
            right: 56,
            display: 'flex',
            justifyContent: 'center',
            pointerEvents: 'none',
          }}
        >
          <div
            style={{
              backgroundColor: 'rgba(29, 53, 87, 0.92)',
              border: '4px solid #e9c46a',
              borderRadius: 20,
              padding: '14px 26px',
              color: '#f4f1de',
              fontFamily: 'Inter, sans-serif',
              fontWeight: 900,
              fontSize: 34,
              letterSpacing: '0.02em',
              textTransform: 'uppercase',
              textAlign: 'center',
              boxShadow: '0 10px 28px rgba(0,0,0,0.45)',
            }}
          >
            {clip.label}
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

export const FlowFilm: React.FC<FlowFilmProps> = ({
  clips = [],
  words = [],
  bursts = [],
  captions = true,
}) => {
  React.useEffect(() => {
    loadFonts().catch(() => {});
  }, []);

  return (
    <AbsoluteFill style={{ backgroundColor: '#0f1d32' }}>
      {clips.map((clip, i) => (
        <Sequence
          key={`${clip.src}-${i}`}
          from={clip.fromFrame}
          durationInFrames={Math.max(1, clip.durationInFrames)}
        >
          <SceneClip clip={clip} index={i} />
        </Sequence>
      ))}
      <SpeedLines bursts={bursts} />
      {captions ? <Captions words={words} /> : null}
    </AbsoluteFill>
  );
};

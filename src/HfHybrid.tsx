import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  OffthreadVideo,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import wordsRaw from '../public/hf_hybrid/words.json';

interface WordItem {
  w: string;
  p?: string;
  s: number;
  e: number;
}

const WORDS = wordsRaw as WordItem[];

// Key impact beat timestamps (aligned to narration words) for subtle punch-in zooms & flash transitions
const BEATS = [
  { t: 2.34, label: 'PLUNGE' },   // plunges
  { t: 8.32, label: 'DIAGONAL' }, // diagonal
  { t: 15.18, label: 'CIRCLE' },  // circle
  { t: 24.80, label: 'ROLL' },    // roll
];

interface Phrase {
  words: WordItem[];
  s: number;
  e: number;
}

// Group words cleanly into 2-word punchy phrases (never crossing punctuation)
function buildPhrases(words: WordItem[]): Phrase[] {
  const out: Phrase[] = [];
  let i = 0;
  while (i < words.length) {
    const group: WordItem[] = [words[i]];
    const punct = /[.,!?;:]/.test(words[i].p ?? '');
    if (!punct && i + 1 < words.length) {
      group.push(words[i + 1]);
    }
    out.push({
      words: group,
      s: group[0].s,
      e: group[group.length - 1].e,
    });
    i += group.length;
  }
  return out;
}

const PHRASES = buildPhrases(WORDS);

export const HfHybrid: React.FC<{ beats?: number[] }> = ({ beats }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const activeBeats = beats && beats.length ? beats.map((bt) => ({ t: bt, label: '' })) : BEATS;

  // 1. Subtle cinematic breathing zoom + punch-in pulses on key narration beats
  let punchZoom = 0;
  let flashOpacity = 0;
  for (const b of activeBeats) {
    const dt = t - b.t;
    if (dt >= 0 && dt < 0.65) {
      const env = Math.sin((dt / 0.65) * Math.PI);
      punchZoom = Math.max(punchZoom, env * 0.032);
    }
    if (dt >= -0.04 && dt < 0.22) {
      flashOpacity = Math.max(flashOpacity, interpolate(dt, [-0.04, 0.02, 0.22], [0, 0.28, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
    }
  }
  // Keep 1:1 native pixel sharpness on calm frames; only punch-in gently on impact beats
  const gentleZoom = 1.0 + punchZoom;
  const driftX = 0;
  const driftY = 0;

  // 2. Smooth top progress bar
  const progress = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));

  // 3. Active word-synced phrase with spring pop & active-word gold highlight
  const activePhrase = PHRASES.find((p, idx) => {
    const nextStart = idx + 1 < PHRASES.length ? PHRASES[idx + 1].s : p.e + 0.5;
    return t >= p.s - 0.06 && t < Math.max(p.e + 0.08, nextStart - 0.06);
  });

  const phraseSpring = activePhrase
    ? spring({
        frame: Math.max(0, Math.round((t - (activePhrase.s - 0.06)) * fps)),
        fps,
        config: { damping: 14, stiffness: 260, mass: 0.7 },
      })
    : 1;

  // 4. Subtle speed-line burst during transition beats
  const lineOpacity = flashOpacity * 1.4;

  return (
    <AbsoluteFill style={{ backgroundColor: '#0f172a', overflow: 'hidden' }}>
      {/* Hyperframes + GSAP Rendered Layer with Remotion Cinematic Motion */}
      <AbsoluteFill
        style={{
          transform: `translate(${driftX}px, ${driftY}px) scale(${gentleZoom})`,
          transformOrigin: '50% 48%',
        }}
      >
        <OffthreadVideo src={staticFile('hf_hybrid/hf_raw.mp4')} />
      </AbsoluteFill>

      {/* Subtle Vignette for Broadcast Depth */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          background:
            'radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 60%, rgba(7,11,20,0.34) 100%)',
        }}
      />

      {/* Beat Flash + Crisp Diagonal Accent Lines */}
      {flashOpacity > 0.005 && (
        <>
          <AbsoluteFill
            style={{
              pointerEvents: 'none',
              backgroundColor: '#fef08a',
              opacity: flashOpacity * 0.45,
            }}
          />
          <AbsoluteFill style={{ pointerEvents: 'none', opacity: lineOpacity }}>
            {[12, 26, 74, 88].map((pct, i) => (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  top: `${pct}%`,
                  left: i % 2 === 0 ? '-10%' : '62%',
                  width: '48%',
                  height: 6,
                  borderRadius: 6,
                  background: 'linear-gradient(90deg, transparent, #facc15, transparent)',
                  transform: 'rotate(-8deg)',
                }}
              />
            ))}
          </AbsoluteFill>
        </>
      )}

      {/* Top Retention Progress Bar */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 12,
          backgroundColor: 'rgba(15,23,42,0.45)',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${progress}%`,
            background: 'linear-gradient(90deg, #38bdf8, #10b981, #facc15)',
            boxShadow: '0 0 12px rgba(56,189,248,0.85)',
          }}
        />
      </div>

      {/* Subtle Channel Watermark Pill */}
      <div
        style={{
          position: 'absolute',
          top: 28,
          right: 36,
          padding: '8px 18px',
          borderRadius: 999,
          backgroundColor: 'rgba(15,23,42,0.72)',
          border: '3px solid #141016',
          color: '#f4f1de',
          fontFamily: 'Inter, Arial, sans-serif',
          fontSize: 22,
          fontWeight: 900,
          letterSpacing: 1.2,
        }}
      >
        AKKII CLIPS
      </div>

      {/* Word-Synced Remotion Spring-Pop Captions (Clean Bottom Safe Zone) */}
      {activePhrase && (
        <div
          style={{
            position: 'absolute',
            left: 48,
            right: 48,
            top: 1625,
            transform: `translateY(-50%) scale(${interpolate(phraseSpring, [0, 1], [0.84, 1.0])})`,
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            gap: 28,
            flexWrap: 'wrap',
            pointerEvents: 'none',
          }}
        >
          {activePhrase.words.map((w, idx) => {
            const isActive = t >= w.s - 0.04 && t <= w.e + 0.06;
            return (
              <span
                key={`${w.s}-${idx}`}
                style={{
                  fontFamily: 'Inter, Arial Black, sans-serif',
                  fontSize: 74,
                  fontWeight: 900,
                  letterSpacing: '-0.02em',
                  color: isActive ? '#facc15' : '#f8fafc',
                  WebkitTextStroke: '7px #141016',
                  paintOrder: 'stroke fill',
                  textShadow: isActive
                    ? '0 8px 0 #141016, 0 0 24px rgba(250,204,21,0.55)'
                    : '0 8px 0 rgba(20,16,22,0.85)',
                  transform: isActive ? 'scale(1.10) translateY(-4px)' : 'scale(1.0)',
                  display: 'inline-block',
                }}
              >
                {w.w}
                {w.p ?? ''}
              </span>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};

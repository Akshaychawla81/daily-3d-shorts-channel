import React from 'react';
import { Composition } from 'remotion';
import { FilmPlayer, FilmProps } from './Film';
import { FlowFilm, FlowFilmProps } from './FlowFilm';
import { FILMS } from './films';

// One 9x16 composition per film, 30 fps, as long as its narration.
export const RemotionRoot: React.FC = () => (
  <>
    {FILMS.map((f) => (
      <Composition
        key={f.id}
        id={f.id}
        component={FilmPlayer}
        durationInFrames={Math.round(f.duration * 30)}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ film: f.id, quality: 0, scale: 1, captions: true, audio: false } as FilmProps}
      />
    ))}
    <Composition
      id="FlowOverlay"
      component={FlowFilm}
      durationInFrames={1500}
      fps={30}
      width={1080}
      height={1920}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(30, Number((props as FlowFilmProps).durationInFrames) || 1500),
      })}
      defaultProps={{ title: 'Akkii Clips Flow', durationInFrames: 1500, clips: [], words: [], bursts: [], captions: true } as FlowFilmProps}
    />
  </>
);

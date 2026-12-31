import React from 'react';
import { Composition, getInputProps, registerRoot } from 'remotion';
import { HfHybrid } from './HfHybrid';

interface HybridProps {
  durationInFrames?: number;
  beats?: number[];
}

const HybridRoot: React.FC = () => {
  const input = (getInputProps() || {}) as HybridProps;
  const durationInFrames = Math.max(30, Number(input.durationInFrames) || 891);
  return (
    <Composition
      id="HfHybrid"
      component={HfHybrid}
      durationInFrames={durationInFrames}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{ beats: input.beats }}
    />
  );
};

registerRoot(HybridRoot);

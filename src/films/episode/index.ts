import { FilmDef, Word } from '../../types';
import { atWord, DURATION, Film } from './film';
import { EpisodeSpec } from './types';
import episodeRaw from './episode.json';
import words from './words.json';

const spec = episodeRaw as unknown as EpisodeSpec;
const words_ = words as Word[];

export const episode: FilmDef = {
  id: 'Episode',
  duration: DURATION,
  words: words_,
  voice: 'episode/voice.wav',
  captions: {
    words: 1,
    minHold: 0.35,
    y: 0.705,
    lead: 0.13,
    font: 'Inter',
    weight: 900,
    size: 74,
    color: '#F4F1DE',
    stroke: 6,
    strokeColor: '#141016',
    shadow: '0px 4px 8px rgba(0,0,0,0.55)',
  },
  bursts: (spec.bursts ?? []).map((b) => ({
    a: atWord(b.start_word, b.word_index ?? 0),
    b: atWord(b.end_word, b.word_index ?? 0) + 0.25,
    cx: 0.5,
    cy: 0.42,
  })),
  create: (canvas, o) => Film.create(canvas, o),
};

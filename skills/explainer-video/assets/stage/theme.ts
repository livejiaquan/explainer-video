import {staticFile} from 'remotion';

export const FONT = 'FusionPixelTW';
export const FONT_URL = staticFile('fonts/fusion-pixel-12px-proportional-zh_tw.otf.woff2');

export const C = {
  bg: '#f7eee1',
  dotMajor: '#e2d8c7',
  dotMinor: '#efe6d6',
  bracket: '#cdbc9f',
  ink: '#1f1b23',
  topbar: '#1f1b25',
  progress: '#55b862',
  line: '#eee1d0',
  marker: '#ff8337',
  shadow: '#d3cabf',
  cream: '#fcf3e6',
  dark: '#3b3546',
  darkTop: '#6f6b7a',
  darkBottom: '#2f2a3a',
  orange: '#ff8435',
  orangeTop: '#ffaf7b',
  orangeBottom: '#de6b2a',
  yellow: '#ffcf62',
  yellowTop: '#fee095',
  yellowBottom: '#e3ae4c',
  teal: '#35a8a9',
  tealTop: '#79c6c4',
  tealBottom: '#2a8b8d',
  panel: '#1f1c27',
  panelTrack: '#302c3b',
  red: '#f0524f',
  barYellow: '#fcd060',
  green: '#4cb860',
  label: '#fcd372',
  hilite: '#ffcc4d',
  accent: '#e8662f',
} as const;

export const SHADOW = 8;

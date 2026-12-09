import React from 'react';
import {C, FONT, SHADOW} from './theme';
import {PixelArt} from './Pixel';

type Variant = 'dark' | 'orange' | 'yellow' | 'teal';
const VARIANTS: Record<Variant, {fill: string; top: string; bottom: string; text: string}> = {
  dark: {fill: C.dark, top: C.darkTop, bottom: C.darkBottom, text: C.cream},
  orange: {fill: C.orange, top: C.orangeTop, bottom: C.orangeBottom, text: C.cream},
  yellow: {fill: C.yellow, top: C.yellowTop, bottom: C.yellowBottom, text: '#2a2230'},
  teal: {fill: C.teal, top: C.tealTop, bottom: C.tealBottom, text: C.cream},
};

// 帶外框、上亮帶、下暗帶、四角鉚釘與投影的方塊
export const Block: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  variant: Variant;
  children?: React.ReactNode;
  style?: React.CSSProperties;
}> = ({x, y, w, h, variant, children, style}) => {
  const v = VARIANTS[variant];
  const rivet = (l: number, t: number) => (
    <div style={{position: 'absolute', left: l, top: t, width: 4, height: 4, background: 'rgba(255,255,255,0.55)'}} />
  );
  return (
    <div
      style={{
        position: 'absolute',
        left: x,
        top: y,
        width: w,
        height: h,
        background: C.ink,
        boxShadow: `${SHADOW}px ${SHADOW}px 0 ${C.shadow}`,
        ...style,
      }}
    >
      <div style={{position: 'absolute', left: 4, top: 4, right: 4, bottom: 4, background: v.fill}}>
        <div style={{position: 'absolute', left: 0, top: 0, right: 0, height: 8, background: v.top}} />
        <div style={{position: 'absolute', left: 0, bottom: 0, right: 0, height: 12, background: v.bottom}} />
        {rivet(4, 12)}
        {rivet(w - 16, 12)}
        {rivet(4, h - 24)}
        {rivet(w - 16, h - 24)}
      </div>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontFamily: FONT,
          color: v.text,
          fontSize: 56,
          letterSpacing: 3,
          lineHeight: 1,
          whiteSpace: 'pre',
        }}
      >
        {children}
      </div>
    </div>
  );
};

const Q_GLYPH = [
  '.wwoo.',
  'wo..oo',
  '....oo',
  '...oo.',
  '..oo..',
  '..oo..',
  '......',
  '..oo..',
];

// 黃色問號磚
export const QuestionBlock: React.FC<{x: number; y: number; size?: number}> = ({x, y, size = 160}) => {
  const s = size;
  const u = s / 20;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: s, height: s, background: C.ink, boxShadow: `12px 12px 0 ${C.shadow}`}}>
      <div style={{position: 'absolute', left: u, top: u, right: u, bottom: u, background: C.yellow}}>
        <div style={{position: 'absolute', right: 0, top: 0, bottom: 0, width: u * 1.5, background: C.accent}} />
        <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: u * 1.5, background: C.accent}} />
        {[
          [u * 1.5, u * 1.5],
          [s - u * 5.5, u * 1.5],
          [u * 1.5, s - u * 5.5],
          [s - u * 5.5, s - u * 5.5],
        ].map(([l, t], i) => (
          <div key={i} style={{position: 'absolute', left: l, top: t, width: u, height: u, background: C.accent}} />
        ))}
      </div>
      <div style={{position: 'absolute', left: (s - 6 * u) / 2, top: s * 0.28}}>
        <PixelArt rows={Q_GLYPH} palette={{o: '#e2532d', w: '#fff2dc'}} unit={u} />
      </div>
    </div>
  );
};

export const RedX: React.FC<{x: number; y: number; w: number; h: number}> = ({x, y, w, h}) => (
  <svg width={w} height={h} style={{position: 'absolute', left: x, top: y}}>
    <line x1={4} y1={4} x2={w - 4} y2={h - 4} stroke="#f0524a" strokeWidth={9} strokeLinecap="square" />
    <line x1={w - 4} y1={4} x2={4} y2={h - 4} stroke="#f0524a" strokeWidth={9} strokeLinecap="square" />
  </svg>
);

// 深色面板：外框、四角白點、投影
export const Panel: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  children?: React.ReactNode;
}> = ({x, y, w, h, children}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: w,
      height: h,
      background: C.panel,
      border: '4px solid #15131a',
      boxSizing: 'border-box',
      boxShadow: `4px 4px 0 #fcf8ef, 12px 12px 0 ${C.shadow}`,
      overflow: 'hidden',
    }}
  >
    {h > 40 &&
      [
        [6, 6],
        [w - 18, 6],
        [6, h - 18],
        [w - 18, h - 18],
      ].map(([l, t], i) => (
        <div key={i} style={{position: 'absolute', left: l, top: t, width: 8, height: 8, background: '#f4efe8'}} />
      ))}
    {children}
  </div>
);

// 分段式能量條：前 9 格紅、接著黃、最後綠
export const SegBar: React.FC<{
  x: number;
  y: number;
  cells: number;
  filled: number;
  colors: string[];
}> = ({x, y, cells, filled, colors}) => (
  <div style={{position: 'absolute', left: x, top: y, width: cells * 24 + 4, height: 40, background: C.panelTrack}}>
    {Array.from({length: Math.min(filled, colors.length)}).map((_, i) => (
      <div
        key={i}
        style={{position: 'absolute', left: 4 + i * 24, top: 4, width: 20, height: 32, background: colors[i]}}
      >
        <div style={{height: 4, background: 'rgba(255,255,255,0.25)'}} />
      </div>
    ))}
  </div>
);

export const barColors = (red: number, yellow: number, green: number) => [
  ...Array(red).fill(C.red),
  ...Array(yellow).fill(C.barYellow),
  ...Array(green).fill(C.green),
];

const BOLT = ['...XXX', '..XXX.', '.XXX..', 'XXXXXX', '...XXX', '..XXX.', '.XX...', 'XX....'];
export const Bolt: React.FC<{x: number; y: number}> = ({x, y}) => (
  <PixelArt rows={BOLT} palette={{X: C.barYellow}} unit={12} style={{position: 'absolute', left: x, top: y}} />
);

const ARROW = ['..X..', '.XXX.', 'XXXXX', '.XXX.', '.XXX.', '.XXX.'];
export const UpArrow: React.FC<{x: number; y: number}> = ({x, y}) => (
  <PixelArt rows={ARROW} palette={{X: C.green}} unit={8} style={{position: 'absolute', left: x, top: y}} />
);

const CHECK = ['.......XX', '......XX.', '.....XX..', 'XX..XX...', '.XXXX....', '..XX.....'];
export const Check: React.FC<{x: number; y: number}> = ({x, y}) => (
  <PixelArt rows={CHECK} palette={{X: C.green}} unit={10} style={{position: 'absolute', left: x, top: y}} />
);

const RED_Q = ['.kkkk.', 'krrrrk', 'krkkrr', 'kk.krr', '..krrk', '.krrk.', '.krk..', '.kkk..', '.krk..', '.kkk..'];
export const QuestionMark: React.FC<{x: number; y: number}> = ({x, y}) => (
  <PixelArt rows={RED_Q} palette={{k: '#3a1f24', r: '#ef4f45'}} unit={10} style={{position: 'absolute', left: x, top: y}} />
);

// 齒輪造型的螺帽（vLLM 兩側）
export const Nut: React.FC<{x: number; y: number}> = ({x, y}) => (
  <svg width={64} height={64} style={{position: 'absolute', left: x, top: y}} shapeRendering="crispEdges">
    <polygon points="20,0 44,0 64,20 64,44 44,64 20,64 0,44 0,20" fill={C.ink} />
    <polygon points="22,5 42,5 59,22 59,42 42,59 22,59 5,42 5,22" fill="#c9c4cf" />
    <rect x={8} y={36} width={48} height={8} fill="#a8a2b0" />
    <rect x={24} y={24} width={16} height={16} fill={C.ink} />
  </svg>
);

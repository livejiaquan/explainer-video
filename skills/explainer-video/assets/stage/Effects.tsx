import React from 'react';
import {kf} from './anim';
import {Panel} from './Elements';
import {FONT} from './theme';
import {TrackState, trackStyle} from './useTrack';

// 把 useTrack 的狀態套到一組元素上；w/h 用來決定縮放中心
export const Tracked: React.FC<{s: TrackState; w?: number; h?: number; children: React.ReactNode}> = ({s, w = 0, h = 0, children}) => (
  <div style={{...trackStyle(s), width: w, height: h}}>{children}</div>
);

// M6 收斂揭曉：子元素從 origin 依序噴出，畫弧線落到各自位置，落地擠壓回彈
export const RevealBurst: React.FC<{
  t: number; // 揭曉觸發後經過的幀數（sinceBeat）
  origin: {x: number; y: number};
  items: {node: React.ReactNode; x: number; y: number; w: number; delay: number}[];
  flight?: number;
  arc?: number;
}> = ({t, origin, items, flight = 4, arc = 120}) => (
  <>
    {items.map((it, i) => {
      const lt = t - it.delay;
      if (lt < 0) return null;
      const p = Math.min(1, lt / flight);
      const ease = 1 - (1 - p) ** 2;
      const land = lt - flight;
      const bounce = land >= 0 ? kf(land, [[0, 36], [3, -10], [6, 0]]) : 0;
      const squash = land >= 0 ? kf(land, [[0, 0.82], [2, 1.08], [4, 1]]) : 1;
      const cx = origin.x + (it.x - origin.x) * ease;
      const top = origin.y + (it.y - origin.y) * p - arc * Math.sin(Math.PI * p) + bounce;
      const scale = 0.8 + 0.2 * ease;
      return (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: cx - it.w / 2,
            top,
            transform: `scale(${scale}, ${scale * squash})`,
            transformOrigin: '50% 100%',
            zIndex: 500,
          }}
        >
          {it.node}
        </div>
      );
    })}
  </>
);

// M9 量化回報：面板從一條細線往上下展開（實測約 6 幀）
const EXPAND: [number, number][] = [[0, 0.017], [1, 0.27], [2, 0.48], [3, 0.68], [4, 0.81], [5, 0.91], [6, 1]];
export const ExpandPanel: React.FC<{
  t: number;
  x: number;
  cy: number;
  w: number;
  h: number;
  contentDelay?: number;
  children?: React.ReactNode;
}> = ({t, x, cy, w, h, contentDelay = 8, children}) => {
  if (t < 0) return null;
  const hh = Math.max(8, h * kf(t, EXPAND));
  return (
    <Panel x={x} y={cy - hh / 2} w={w} h={hh}>
      {t >= contentDelay && children}
    </Panel>
  );
};

// 能量條逐格填滿：回傳目前填了幾格
export const fillCount = (t: number, total: number, cellsPerFrame = 0.77) =>
  Math.max(0, Math.min(total, Math.floor(t * cellsPerFrame)));

// 粗體立體字：任意文字都可用（像素字型 + 外框 + 斜向厚度）
export const ChunkyText: React.FC<{
  text: string;
  size: number;
  colors?: [string, string, string];
  outline?: string;
  extrude?: string;
  outlineWidth?: number; // 外框粗細（px），預設 4；細筆畫字型或小寫英文不要調大
}> = ({text, size, colors = ['#ffd25e', '#ffb048', '#f57a30'], outline = '#2a1a1a', extrude = '#c24d24', outlineWidth = 4}) => {
  const u = Math.max(4, Math.round(size / 28));
  const o = outlineWidth;
  const shadow = [
    `${u}px ${u}px 0 ${extrude}`,
    `${u * 2}px ${u * 2}px 0 ${extrude}`,
    // 外框只畫一圈；厚度交給上面兩層 extrude。外框太厚會把小寫字母的洞填滿（Docker 變 Dacker）
    ...[[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]].map(
      ([dx, dy]) => `${dx * o}px ${dy * o}px 0 ${outline}`,
    ),
  ].join(', ');
  const base: React.CSSProperties = {fontFamily: FONT, fontSize: size, lineHeight: 1, whiteSpace: 'pre'};
  return (
    <div style={{position: 'relative'}}>
      <div style={{...base, color: outline, textShadow: shadow}}>{text}</div>
      <div
        style={{
          ...base,
          position: 'absolute',
          left: 0,
          top: 0,
          color: 'transparent',
          backgroundImage: `linear-gradient(180deg, ${colors[0]} 0%, ${colors[0]} 38%, ${colors[1]} 38%, ${colors[1]} 62%, ${colors[2]} 62%, ${colors[2]} 100%)`,
          WebkitBackgroundClip: 'text',
          backgroundClip: 'text',
        }}
      >
        {text}
      </div>
    </div>
  );
};

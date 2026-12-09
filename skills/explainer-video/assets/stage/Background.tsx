import {AbsoluteFill} from 'remotion';
import {C} from './theme';

const Bracket: React.FC<{x: number; y: number; fx: 1 | -1; fy: 1 | -1}> = ({x, y, fx, fy}) => {
  const t = 8;
  const len = 56;
  return (
    <>
      <div style={{position: 'absolute', left: fx === 1 ? x : x - len, top: fy === 1 ? y : y - t, width: len, height: t, background: C.bracket}} />
      <div style={{position: 'absolute', left: fx === 1 ? x : x - t, top: fy === 1 ? y : y - len, width: t, height: len, background: C.bracket}} />
    </>
  );
};

const Cluster: React.FC<{x: number; y: number; color: string}> = ({x, y, color}) => (
  <div style={{position: 'absolute', left: x, top: y}}>
    <div style={{position: 'absolute', left: 0, top: 0, width: 12, height: 12, background: color}} />
    <div style={{position: 'absolute', left: 16, top: 0, width: 12, height: 12, background: color}} />
    <div style={{position: 'absolute', left: 0, top: 16, width: 12, height: 12, background: color}} />
    <div style={{position: 'absolute', left: 36, top: 36, width: 6, height: 6, background: color}} />
  </div>
);

// 像素風舞台背景：點陣、四角括號、底線跑馬燈、頂部影片進度條
// progress = 目前在整支影片中的進度（0..1）
const CLUSTERS: [number, number, string][] = [
  [240, 240, '#f8d6bd'],
  [1680, 316, '#c6e0d4'],
  [160, 668, '#fbe6c2'],
  [1760, 740, '#fbd5bb'],
  [1000, 124, '#c6e0d4'],
];

export const Background: React.FC<{frame: number; progress: number}> = ({frame, progress: ratio}) => {
  const progress = ratio * 1920;
  // 底線上的橘色標記：每幀右移 16/3 px，在 116..1812 之間循環
  const markerX = 116 + ((416 + (frame * 16) / 3) % 1696);
  return (
    <AbsoluteFill style={{background: C.bg}}>
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        <defs>
          <pattern id="dots" width={64} height={64} patternUnits="userSpaceOnUse">
            <rect x={0} y={0} width={4} height={4} fill={C.dotMinor} />
            <rect x={32} y={32} width={4} height={4} fill={C.dotMajor} />
            <rect x={32} y={0} width={4} height={4} fill={C.dotMinor} />
            <rect x={0} y={32} width={4} height={4} fill={C.dotMinor} />
          </pattern>
        </defs>
        <rect width={1920} height={1080} fill="url(#dots)" />
      </svg>
      {CLUSTERS.map(([x, y, color], i) => (
        <Cluster key={i} x={x} y={y} color={color} />
      ))}
      <Bracket x={40} y={96} fx={1} fy={1} />
      <Bracket x={1880} y={96} fx={-1} fy={1} />
      <Bracket x={40} y={960} fx={1} fy={-1} />
      <Bracket x={1880} y={960} fx={-1} fy={-1} />
      <div style={{position: 'absolute', left: 112, top: 932, width: 1728, height: 4, background: C.line}} />
      <div style={{position: 'absolute', left: Math.round(markerX), top: 928, width: 24, height: 10, background: C.marker}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 12, background: C.topbar}}>
        <div style={{width: progress, height: 12, background: C.progress}} />
      </div>
    </AbsoluteFill>
  );
};

import React from 'react';

// 以字元陣列畫像素圖：每個非 '.' 字元對應 palette 中的顏色
export const PixelArt: React.FC<{
  rows: string[];
  palette: Record<string, string>;
  unit: number;
  style?: React.CSSProperties;
}> = ({rows, palette, unit, style}) => {
  const w = Math.max(...rows.map((r) => r.length));
  const rects: React.ReactNode[] = [];
  rows.forEach((row, y) => {
    [...row].forEach((ch, x) => {
      if (ch === '.' || ch === ' ') return;
      rects.push(<rect key={`${x}-${y}`} x={x} y={y} width={1.02} height={1.02} fill={palette[ch]} />);
    });
  });
  return (
    <svg
      width={w * unit}
      height={rows.length * unit}
      viewBox={`0 0 ${w} ${rows.length}`}
      shapeRendering="crispEdges"
      style={{display: 'block', ...style}}
    >
      {rects}
    </svg>
  );
};

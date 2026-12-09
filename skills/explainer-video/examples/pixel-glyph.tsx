// 用法：把 assets/stage 複製到專案的 src/stage，本檔複製到 src/examples/ 後再 import
// 範例：自訂像素字形（每格 12px），比字型檔更粗壯的立體字。要做其他字母就在 GLYPHS 裡補點陣
const GLYPHS: Record<string, string[]> = {
  v: ['XXX...XXX', 'XXX...XXX', 'XXX...XXX', '.XXX.XXX.', '.XXX.XXX.', '..XXXXX..', '..XXXXX..', '...XXX...'],
  L: [...Array(10).fill('XXX.....'), 'XXXXXXXX', 'XXXXXXXX', 'XXXXXXXX'],
  M: ['XXX....XXX', 'XXXX..XXXX', 'XXXXXXXXXX', 'XXX.XX.XXX', ...Array(9).fill('XXX....XXX')],
};
const CELL = 12;
const ROWS = 13;
const OUTLINE = '#2a1a1a';
const EXTRUDE = '#c24d24';
const rowColor = (r: number) => (r < 4 ? '#ffd25e' : r < 7 ? '#ffb048' : '#f57a30');

const GlyphImpl: React.FC<{ch: string}> = ({ch}) => {
  const rows = GLYPHS[ch];
  const offset = ROWS - rows.length;
  const w = rows[0].length * CELL;
  const cells: [number, number][] = [];
  rows.forEach((row, r) => [...row].forEach((c, x) => c === 'X' && cells.push([x, r + offset])));
  return (
    <svg width={w + 28} height={ROWS * CELL + 28} viewBox={`-8 -8 ${w + 28} ${ROWS * CELL + 28}`} shapeRendering="crispEdges" style={{display: 'block'}}>
      {cells.map(([x, r]) => (
        <rect key={`o${x}-${r}`} x={x * CELL - 8} y={r * CELL - 8} width={CELL + 28} height={CELL + 28} fill={OUTLINE} />
      ))}
      {cells.map(([x, r]) => (
        <rect key={`e${x}-${r}`} x={x * CELL + 8} y={r * CELL + 8} width={CELL + 4} height={CELL + 4} fill={EXTRUDE} />
      ))}
      {cells.map(([x, r]) => (
        <rect key={`m${x}-${r}`} x={x * CELL} y={r * CELL} width={CELL} height={CELL} fill={rowColor(r)} />
      ))}
      {cells
        .filter(([x, r]) => x === Math.min(...cells.filter((c) => c[1] === r).map((c) => c[0])) && r < 6)
        .map(([x, r]) => (
          <rect key={`h${x}-${r}`} x={x * CELL} y={r * CELL} width={4} height={CELL} fill="#fff1c9" />
        ))}
    </svg>
  );
};

// 寬度含外框，RevealBurst 用來置中
export const PixelGlyph = Object.assign(GlyphImpl, {
  width: (ch: string) => GLYPHS[ch][0].length * CELL + 16,
});

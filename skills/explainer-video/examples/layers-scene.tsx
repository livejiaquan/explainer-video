// 用法：把 assets/stage 複製到專案的 src/stage，本檔複製到 src/examples/ 後再 import
import {useCurrentFrame} from 'remotion';
import {Block, Check, QuestionBlock, QuestionMark, RevealBurst, sinceBeat, Tracked, useTrack} from '../stage';
import {C} from '../stage/theme';
import type {Timeline} from '../stage';
import {PixelGlyph} from './pixel-glyph';

// 範例：原片「沒有什麼是加一層中間層不能解決的……就是 vLLM」
// 招式：M11 清場 → M3 讓位插入 → M4 評價 → M5 重複 → M6 收斂揭曉
// 只宣告每個元素在各拍的狀態，轉場交給 useTrack
const X = 596;
const W = 728;
const H = 128;

export const LayersScene: React.FC<{tl: Timeline}> = ({tl}) => {
  const frame = useCurrentFrame();

  const app = useTrack(tl, [{at: 'b04', x: X, y: 156}]);
  const bottom = useTrack(tl, [
    {at: 'b04', x: X, y: 316},
    {at: 'b05', y: 476, motion: 'jump'}, // 先讓位
    {at: 'b08', y: 636, motion: 'jump'}, // 再讓一次
    {at: 'b09', y: 716, motion: 'jump'},
  ]);
  const middle = useTrack(tl, [
    {at: 'b05', delay: 1, x: X, y: 316, motion: 'drop'}, // 再放入
    {at: 'b09', visible: false},
  ]);
  const extra = useTrack(tl, [
    {at: 'b08', delay: 1, x: X, y: 476, motion: 'drop'},
    {at: 'b08', delay: 12, y: 458, motion: 'slide'}, // 落地後擠一下中間層
    {at: 'b08', delay: 18, y: 476, motion: 'slide'},
    {at: 'b09', visible: false},
  ]);
  const check = useTrack(tl, [
    {at: 'b05', delay: 14, x: 1409, y: 350},
    {at: 'b07', visible: false},
  ]);
  const doubt = useTrack(tl, [
    {at: 'b07', x: 1424, y: 346},
    {at: 'b09', visible: false},
  ]);
  const box = useTrack(tl, [
    {at: 'b09', x: 600, y: 400},
    {at: 'b10', delay: 9, visible: false},
  ]);
  const qblock = useTrack(tl, [
    {at: 'b09', delay: 1, x: 888, y: 392, motion: 'drop'},
    {at: 'b10', delay: 9, visible: false},
  ]);

  const letters = [
    {ch: 'v', x: 768, delay: 0},
    {ch: 'L', x: 900, delay: 2},
    {ch: 'L', x: 1026, delay: 3},
    {ch: 'M', x: 1152, delay: 4},
  ];

  return (
    <>
      <Tracked s={app}><Block x={0} y={0} w={W} h={H} variant="dark">應用 / 問題</Block></Tracked>
      <Tracked s={bottom}><Block x={0} y={0} w={W} h={H} variant="teal">底層 / 硬件</Block></Tracked>
      <Tracked s={middle}><Block x={0} y={0} w={W} h={H} variant="orange">中間層</Block></Tracked>
      <Tracked s={extra}><Block x={0} y={0} w={W} h={H} variant="yellow">再加一層</Block></Tracked>
      <Tracked s={check}><Check x={0} y={0} /></Tracked>
      <Tracked s={doubt}><QuestionMark x={0} y={0} /></Tracked>
      <Tracked s={box}>
        <div style={{width: 720, height: 156, border: `3px dashed ${C.accent}`, opacity: 0.7, boxSizing: 'border-box'}} />
      </Tracked>
      <Tracked s={qblock}><QuestionBlock x={0} y={0} size={144} /></Tracked>
      <RevealBurst
        t={sinceBeat(tl, 'b10', frame)}
        origin={{x: 960, y: 464}}
        items={letters.map((l) => ({node: <PixelGlyph ch={l.ch} />, x: l.x, y: 390, w: PixelGlyph.width(l.ch), delay: l.delay}))}
      />
    </>
  );
};

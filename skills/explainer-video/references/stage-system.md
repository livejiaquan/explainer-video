# 舞台元件（Phase 5）

Remotion 本身的寫法照官方 `remotion-best-practices`。這份文件只講本 Skill 提供的舞台元件：怎麼把分鏡的「狀態差異」直接寫成程式碼。

## 安裝到專案

```bash
cp -R "$SKILL_DIR/assets/stage" src/stage
```

像素風（概念型預設）才需要下載字型，時事片用系統黑體就好。字型放到 `public/fonts/`（Fusion Pixel 12px 台灣字形，OFL 授權）：

```bash
gh release download -R TakWolf/fusion-pixel-font -p 'fusion-pixel-font-12px-proportional-otf.woff2-*.zip'
```

解壓縮後把 `fusion-pixel-12px-proportional-zh_tw.otf.woff2` 和 `OFL.txt` 放進 `public/fonts/`。下載前先問使用者。

## 座標系

- 一律用 **1920×1080** 設計，輸出 4K 時加 `--scale=2`。
- 像素風的最小單位是 **4px**。位置、尺寸、外框都用 4 的倍數。

## 核心：useTrack

每個元素宣告它在各拍的狀態，轉場自動補：

```tsx
import {useTrack, Tracked, Block} from './stage';
import {TIMELINE as tl} from './timeline';

const bottom = useTrack(tl, [
  {at: 'b04', x: 596, y: 316},               // 第一次出現（沒寫 motion = 瞬間出現）
  {at: 'b05', y: 476, motion: 'jump'},       // 讓位：只寫有變的欄位
]);
const middle = useTrack(tl, [
  {at: 'b05', delay: 1, x: 596, y: 316, motion: 'drop'},  // 放入：比讓位晚 1 幀
  {at: 'b09', visible: false},                            // 收掉
]);

<Tracked s={bottom}><Block x={0} y={0} w={728} h={128} variant="teal">底層 / 硬件</Block></Tracked>
```

規則：

- `at` 是 beat id（`'b05'`）或 cue（`'b02.cross'`），**不要寫幀號**。
- 沒寫的欄位沿用上一拍的值，所以只寫差異，跟分鏡表一致。
- `delay` 以幀為單位，用來把同一拍裡的動作錯開（讓位 → 放入）。
- 越晚進場的元素畫在越上層。
- `{visible: false}` 之後，**任何一個 key 都會讓元素重新出現**（沒寫 `visible` 時預設為 `true`）。收掉之後就不要再寫只改位置的 key。
- 對一整組元素用 `pop` 或 `scale` 時，`Tracked` 要傳 `w`、`h`，否則會以左上角為中心縮放，看起來像從角落彈出來。

### motion 一覽

曲線取自參考影片的實測值（30fps）。

| motion | 效果 | 時長 | 用在 |
|---|---|---|---|
| （省略） | 首次出現 = 瞬間出現；之後 = 瞬間換位置 | 0 | 大部分情況 |
| `cut` | 瞬間出現／消失 | 0 | 打叉、清場 |
| `jump` | 瞬間換位置 | 0 | M3 讓位 |
| `drop` | 從上方重力加速掉落，落地回彈 | 4 + 3 幀 | M3 放入、M1 問號磚 |
| `rise` | 從下方 36px 浮上來 | 4 幀 | M2 直覺解法 |
| `pop` | 0.6 → 1.08 → 1 縮放 | 4 幀 | 標記、圖示 |
| `slide` | 平滑移動（ease-out） | 6 幀 | 位置微調、擠壓回彈 |
| `fade` | 淡入／淡出 | 6 幀 | 少用；像素風以硬切為主 |

## 連續動畫

面板展開、能量條、揭曉這類「觸發後持續一段時間」的動畫，用 `sinceBeat` 取得觸發後經過的幀數：

```tsx
const frame = useCurrentFrame();
<ExpandPanel t={sinceBeat(tl, 'b15', frame)} x={1204} cy={432} w={632} h={472}>
  <SegBar x={40} y={120} cells={23} filled={fillCount(sinceBeat(tl, 'b16', frame))} colors={barColors(9, 7, 4)} />
</ExpandPanel>
```

## 元件清單（`assets/stage/`）

| 檔案 | 元件 | 用途 |
|---|---|---|
| `useTrack.ts` | `useTrack`、`resolveTrack`、`sinceBeat`、`trackStyle` | 狀態引擎 |
| `timeline.ts` | `Timeline`、`frameOf`、`currentBeatIndex` | 時間軸型別 |
| `Effects.tsx` | `Tracked`、`RevealBurst`、`ExpandPanel`、`fillCount`、`ChunkyText` | 套用狀態、M6 揭曉、M9 面板與能量條、立體字 |
| `Elements.tsx` | `Block`、`QuestionBlock`、`Panel`、`SegBar`、`Check`、`QuestionMark`、`RedX`、`Nut`、`Bolt`、`UpArrow` | 像素風基本元件 |
| `Subtitle.tsx` | `Subtitle` | 讀時間軸的打字字幕 |
| `Background.tsx` | `Background` | 點陣背景、四角括號、底線跑馬燈、頂部進度條 |
| `Hud.tsx` | `Hud` | 右上角狀態列（愛心、金幣、頻道名） |
| `Pixel.tsx` | `PixelArt` | 用字元陣列畫像素圖示 |
| `theme.ts` | `C`、`FONT` | 配色與字型（換風格時改這裡） |

## 根組件骨架

```tsx
export const Main: React.FC = () => {
  useFont();
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Background frame={frame} progress={frame / tl.durationInFrames} />
      <Sequence from={0} durationInFrames={frameOf(tl, 'b11')}><SectionLayers /></Sequence>
      <Sequence from={frameOf(tl, 'b11')}><SectionVllm /></Sequence>
      <Subtitle tl={tl} />
      <Hud frame={frame} name="頻道名稱" />
      <Audio src={staticFile('narration.wav')} />
    </AbsoluteFill>
  );
};
```

`<Audio>` 照官方 remotion-best-practices 的建議從 `@remotion/media` 匯入（要另外 `npm i @remotion/media`）；`remotion` 套件內建的 `<Audio>` 也能用。

注意：放在 `<Sequence>` 裡的元件，`useCurrentFrame()` 會從 0 開始算。`useTrack` 用的是時間軸上的全域幀號，所以**段落元件不要包在有 `from` 的 Sequence 裡**，改用條件渲染：

```tsx
{frame < frameOf(tl, 'b11') && <SectionLayers />}
{frame >= frameOf(tl, 'b11') && <SectionVllm />}
```

## 範例

- [examples/layers-scene.tsx](../examples/layers-scene.tsx)：M11 → M3 → M4 → M5 → M6 一整段。
- [examples/timeline.example.ts](../examples/timeline.example.ts)：對應的時間軸。
- [examples/pixel-glyph.tsx](../examples/pixel-glyph.tsx)：自訂像素字形（揭曉用的立體字）。

這個範例已實測：和手寫關鍵幀的版本相比，與參考影片的 SSIM 分別是 0.9398 和 0.9401，效果相同，程式碼短很多。

// 用法：把 assets/stage 複製到專案的 src/stage，本檔複製到 src/examples/ 後再 import
import type {Timeline} from '../stage';

// 範例時間軸：原片 0:23.8–0:45.0 的 18 句旁白（30fps，片段內幀號）
// 正式專案由 scripts/align_beats.py 依配音自動產生，不要手填
export const TIMELINE: Timeline = {
  fps: 30,
  durationInFrames: 635,
  beats: [
    {id: 'b00', text: '導致性能很差', start: -10, trigger: -10, end: 2},
    {id: 'b01', text: '那麼問題來了', start: 2, trigger: 1, end: 34, cut: false},
    {id: 'b02', text: '怎樣才能在不增加{GPU}的前提下', start: 34, trigger: 33, end: 104},
    {id: 'b03', text: '提升模型性能', start: 104, trigger: 103, end: 138},
    {id: 'b04', text: '沒有什麼是', start: 138, trigger: 139, end: 158, cut: true},
    {id: 'b05', text: '加一層中間層', start: 158, trigger: 156, end: 186},
    {id: 'b06', text: '不能解決的', start: 186, trigger: 186, end: 210},
    {id: 'b07', text: '如果有', start: 210, trigger: 208, end: 225},
    {id: 'b08', text: '那就再加一層', start: 225, trigger: 223, end: 256},
    {id: 'b09', text: '這次我們要加的中間層', start: 256, trigger: 255, end: 303},
    {id: 'b10', text: '就是 {vLLM}', start: 303, trigger: 304, end: 336},
    {id: 'b11', text: '你可以將它簡單理解為是', start: 336, trigger: 334, end: 390},
    {id: 'b12', text: '模型和顯卡', start: 390, trigger: 400, end: 416},
    {id: 'b13', text: '之間的中間層', start: 416, trigger: 414, end: 448},
    {id: 'b14', text: '通過一系列工程優化', start: 448, trigger: 447, end: 489},
    {id: 'b15', text: '讓大模型能更好的', start: 489, trigger: 488, end: 526},
    {id: 'b16', text: '利用顯卡的顯存和算力', start: 526, trigger: 531, end: 577},
    {id: 'b17', text: '最終讓模型性能', start: 577, trigger: 575, end: 613},
    {id: 'b18', text: '翻上幾倍', start: 613, trigger: 612, end: 635},
  ],
};

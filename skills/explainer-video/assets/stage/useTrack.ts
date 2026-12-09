import {useCurrentFrame} from 'remotion';
import {kf} from './anim';
import {frameOf, Timeline} from './timeline';

// 轉場方式。曲線取自實測的像素風講解影片（30fps）
export type Motion =
  | 'cut' // 瞬間出現／消失
  | 'jump' // 瞬間換位置（M3 讓位用）
  | 'drop' // 從上方重力加速掉落，落地小回彈（M3 放入、M1 問號磚）
  | 'rise' // 從下方浮上來（M2 直覺解法）
  | 'pop' // 縮放彈出（標記、圖示）
  | 'slide' // 位置平滑移動
  | 'fade'; // 透明度淡入淡出

export type Key = {
  at: string; // beat id（'b05'）或 cue（'b02.cross'）
  delay?: number; // 相對觸發幀的延遲（幀），讓位與放入可以錯開
  motion?: Motion;
  x?: number;
  y?: number;
  scale?: number;
  opacity?: number;
  visible?: boolean;
};

export type TrackState = {
  visible: boolean;
  x: number;
  y: number;
  scale: number;
  opacity: number;
  z: number; // 越晚進場越上層
  t: number; // 距離最近一次關鍵幀的幀數
};

type Abs = Required<Omit<Key, 'at' | 'delay' | 'motion'>>;

const DROP: [number, number][] = [[0, -480], [1, -360], [2, -200], [3, -64], [4, 0], [5, -10], [7, 0]];
const RISE: [number, number][] = [[0, 36], [1, 20], [2, 12], [3, 4], [4, 0]];
const POP: [number, number][] = [[0, 0.6], [2, 1.08], [4, 1]];
const SLIDE_FRAMES = 6;
const FADE_FRAMES = 6;

// 由「各拍的狀態」推出目前這一幀的樣子
export const resolveTrack = (tl: Timeline, keys: Key[], frame: number): TrackState => {
  const timed = keys
    .map((k) => ({k, f: frameOf(tl, k.at) + (k.delay ?? 0)}))
    .sort((a, b) => a.f - b.f);
  let cur: Abs = {x: 0, y: 0, scale: 1, opacity: 1, visible: false};
  let prev = cur;
  let active: (typeof timed)[number] | null = null;
  let entered = 0;
  for (const item of timed) {
    if (item.f > frame) break;
    prev = cur;
    const {k} = item;
    cur = {
      x: k.x ?? cur.x,
      y: k.y ?? cur.y,
      scale: k.scale ?? cur.scale,
      opacity: k.opacity ?? cur.opacity,
      visible: k.visible ?? true,
    };
    if (!prev.visible && cur.visible) entered = item.f;
    active = item;
  }
  if (!active) return {...cur, visible: false, z: 0, t: 0};

  const t = frame - active.f;
  const motion = active.k.motion ?? (prev.visible ? 'jump' : 'cut');
  const out: TrackState = {...cur, z: entered, t};
  const entering = !prev.visible && cur.visible;
  const leaving = prev.visible && !cur.visible;

  if (leaving) {
    if (motion === 'fade' && t < FADE_FRAMES) return {...prev, visible: true, opacity: prev.opacity * (1 - t / FADE_FRAMES), z: entered, t};
    return {...out, visible: false};
  }
  switch (motion) {
    case 'drop': {
      const off = kf(t, DROP);
      if (entering) out.y = cur.y + off;
      else out.y = t >= 4 ? cur.y + off : prev.y + (cur.y - prev.y) * (1 + off / 480);
      break;
    }
    case 'rise':
      out.y = cur.y + kf(t, RISE);
      break;
    case 'pop':
      out.scale = cur.scale * kf(t, POP);
      break;
    case 'slide': {
      if (!entering) {
        const p = Math.min(1, t / SLIDE_FRAMES);
        const e = 1 - (1 - p) ** 3;
        out.x = prev.x + (cur.x - prev.x) * e;
        out.y = prev.y + (cur.y - prev.y) * e;
      }
      break;
    }
    case 'fade':
      if (entering) out.opacity = cur.opacity * Math.min(1, t / FADE_FRAMES);
      break;
    default:
      break;
  }
  return out;
};

export const useTrack = (tl: Timeline, keys: Key[]): TrackState => resolveTrack(tl, keys, useCurrentFrame());

// 方便套到絕對定位的元素上
export const trackStyle = (s: TrackState): React.CSSProperties => ({
  position: 'absolute',
  left: s.x,
  top: s.y,
  opacity: s.opacity,
  transform: s.scale === 1 ? undefined : `scale(${s.scale})`,
  transformOrigin: '50% 50%',
  zIndex: s.z,
  display: s.visible ? undefined : 'none',
});

// 某一拍觸發後經過的幀數（未觸發為負數），給能量條、面板展開這類連續動畫用
export const sinceBeat = (tl: Timeline, at: string, frame: number, delay = 0) => frame - (frameOf(tl, at) + delay);

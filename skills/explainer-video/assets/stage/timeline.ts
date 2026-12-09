// 時間軸型別。實際資料由 scripts/align_beats.py 產生到專案的 src/timeline.ts
export type Beat = {
  id: string;
  text: string; // 字幕，{} 內為強調詞
  start: number; // 字幕開始的幀（這句開始念）
  trigger: number; // 這拍主要變化的幀：預設是句首，指定觸發詞時是該詞開始念的幀
  cues?: Record<string, number>; // 句中的第二個變化，例如 {cross: 53}，用 'b02.cross' 引用
  end: number; // 這句念完的幀
  cut?: boolean; // 這拍要清場（M11），字幕框會從中間展開
};

export type Timeline = {fps: number; durationInFrames: number; beats: Beat[]};

export const beatOf = (tl: Timeline, id: string): Beat => {
  const b = tl.beats.find((x) => x.id === id);
  if (!b) throw new Error(`timeline 裡沒有 beat「${id}」`);
  return b;
};

// 'b05' → 該拍 trigger；'b02.cross' → 該拍的 cue
export const frameOf = (tl: Timeline, at: string): number => {
  const [id, cue] = at.split('.');
  const b = beatOf(tl, id);
  if (!cue) return b.trigger;
  const f = b.cues?.[cue];
  if (f === undefined) throw new Error(`beat「${id}」沒有 cue「${cue}」`);
  return f;
};

// 目前這一幀屬於哪一拍（最後一個 start <= frame 的 beat）
export const currentBeatIndex = (tl: Timeline, frame: number) => {
  let idx = -1;
  tl.beats.forEach((b, i) => {
    if (b.start <= frame) idx = i;
  });
  return idx;
};

// 關鍵幀線性插值：keys = [[frame, value], ...]，超出範圍時夾住兩端
export const kf = (frame: number, keys: [number, number][]): number => {
  if (frame <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [f1, v1] = keys[i];
    const [f0, v0] = keys[i - 1];
    if (frame <= f1) return v0 + ((v1 - v0) * (frame - f0)) / (f1 - f0);
  }
  return keys[keys.length - 1][1];
};

// 像素風：位移對齊 4px 網格
export const snap = (v: number, unit = 4) => Math.round(v / unit) * unit;

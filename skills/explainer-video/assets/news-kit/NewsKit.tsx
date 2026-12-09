// 時事解讀片的畫面元件。配色與版位量自言究院（references/visual-grammar.md）。
// 時間軸引擎沿用 assets/stage（useTrack、frameOf、currentBeatIndex）。
// 元件只管長相；「什麼時候出現、亮到第幾個」由場景用 useAt / useTrack 決定後傳進來。
import React from 'react';
import {Img, interpolate, staticFile, useCurrentFrame, Easing} from 'remotion';
import {currentBeatIndex, Timeline as TL} from '../stage/timeline';

export const N = {
  bg: '#10141c',
  panel: '#171c26',
  line: '#2a3140',
  fg: '#ffffff',
  sub: '#8a93a6',
  yellow: '#f8c02d',
  green: '#2fbf71',
  red: '#ef4a4a',
  card: '#f3efe6',
  ink: '#151821',
  font: '"PingFang TC", "Noto Sans TC", "Heiti TC", sans-serif',
  left: 72,
} as const;

export const t = (size: number, color: string = N.fg, weight = 700): React.CSSProperties => ({
  fontFamily: N.font,
  fontSize: size,
  fontWeight: weight,
  color,
  lineHeight: 1.25,
  letterSpacing: 1,
});

const fadeIn = (frame: number, from: number, len = 8) =>
  interpolate(frame, [from, from + len], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

// ---------- 底 ----------
export const NewsBackground: React.FC = () => <div style={{position: 'absolute', inset: 0, background: N.bg}} />;

// 照片壓暗慢推。from：開始的幀（場景用 frameOf(tl, id) 傳進來）
export const PhotoBg: React.FC<{src: string; from: number; dim?: number; push?: number; dur?: number; origin?: string}> = ({
  src,
  from,
  dim = 0.35,
  push = 0.06,
  dur = 360,
  origin = '50% 40%',
}) => {
  const f = useCurrentFrame();
  const k = interpolate(f, [from, from + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)});
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', opacity: fadeIn(f, from, 10)}}>
      <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1 + push * k})`, transformOrigin: origin, filter: `brightness(${dim})`}} />
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(90deg, rgba(16,20,28,0.85) 0%, rgba(16,20,28,0.2) 60%, rgba(16,20,28,0.5) 100%)'}} />
    </div>
  );
};

// 左上角段落標籤（黃）＋日期或來源（白小字）
export const Corner: React.FC<{label: string; sub?: string}> = ({label, sub}) => (
  <div style={{position: 'absolute', left: N.left, top: 58}}>
    <div style={t(34, N.yellow, 800)}>{label}</div>
    {sub && <div style={{...t(24, N.fg, 500), marginTop: 6, opacity: 0.85}}>{sub}</div>}
  </div>
);

// 右上角圖片出處
export const Credit: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div style={{position: 'absolute', right: 40, top: 26, ...t(20, N.sub, 500), textShadow: '0 1px 2px rgba(0,0,0,0.8)'}}>{children}</div>
);

// 大標兩行：白＋黃。(x, y) 是第一行左上
export const Headline: React.FC<{line1: string; line2?: string; x?: number; y?: number; size?: number}> = ({line1, line2, x = N.left, y = 640, size = 84}) => (
  <div style={{position: 'absolute', left: x, top: y}}>
    <div style={t(size, N.fg, 800)}>{line1}</div>
    {line2 && <div style={{...t(size, N.yellow, 800), marginTop: 8}}>{line2}</div>}
  </div>
);

// ---------- 資訊圖 ----------
export type KV = {k: string; v: string; ksub?: string; vsub?: string; tone?: 'yellow' | 'white' | 'red' | 'green'};
// 鍵值列：shown 決定出現到第幾列
export const KeyValues: React.FC<{rows: KV[]; shown?: number; x?: number; y?: number; w?: number; gap?: number; size?: number}> = ({
  rows,
  shown = rows.length,
  x = N.left,
  y = 200,
  w = 1776,
  gap = 108,
  size = 40,
}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w}}>
    {rows.slice(0, shown).map((r, i) => {
      const color = r.tone === 'white' ? N.fg : r.tone === 'red' ? N.red : r.tone === 'green' ? N.green : N.yellow;
      return (
        <div key={i} style={{position: 'absolute', left: 0, top: i * gap, width: w, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start'}}>
          <div>
            <div style={t(size, N.fg, 700)}>{r.k}</div>
            {r.ksub && <div style={{...t(Math.round(size * 0.55), N.sub, 500), marginTop: 4}}>{r.ksub}</div>}
          </div>
          <div style={{textAlign: 'right'}}>
            <div style={t(size, color, 800)}>{r.v}</div>
            {r.vsub && <div style={{...t(Math.round(size * 0.55), N.sub, 500), marginTop: 4}}>{r.vsub}</div>}
          </div>
        </div>
      );
    })}
  </div>
);

export type TLNode = {date: string; title: string; sub?: string};
// 時間線：lit 之前的節點變黃，lit 那一個放大
export const Timeline: React.FC<{nodes: TLNode[]; lit: number; x?: number; y?: number; w?: number; title?: string}> = ({nodes, lit, x = 120, y = 420, w = 1680, title}) => {
  const step = nodes.length > 1 ? w / (nodes.length - 1) : 0;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w}}>
      {title && <div style={{position: 'absolute', left: -48, top: -230, ...t(34, N.fg, 800)}}>{title}</div>}
      <div style={{position: 'absolute', left: 0, top: 0, width: w, height: 4, background: N.line}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: Math.max(0, lit) * step, height: 4, background: N.yellow}} />
      {nodes.map((n, i) => {
        const on = i <= lit;
        const cur = i === lit;
        const up = i % 2 === 0;
        return (
          <div key={i} style={{position: 'absolute', left: i * step, top: 0}}>
            <div style={{position: 'absolute', left: cur ? -14 : -10, top: cur ? -12 : -8, width: cur ? 28 : 20, height: cur ? 28 : 20, borderRadius: 99, background: on ? N.yellow : N.bg, border: `4px solid ${on ? N.yellow : N.line}`, boxSizing: 'border-box'}} />
            <div style={{position: 'absolute', left: -170, width: 340, textAlign: 'center', top: up ? -150 : 40, opacity: on ? 1 : 0.35}}>
              <div style={t(cur ? 40 : 34, on ? N.yellow : N.sub, 800)}>{n.date}</div>
              <div style={{...t(26, N.fg, 600), marginTop: 6}}>{n.title}</div>
              {n.sub && <div style={{...t(20, N.sub, 500), marginTop: 4}}>{n.sub}</div>}
            </div>
          </div>
        );
      })}
    </div>
  );
};

// 大數字：(x, y) 是數字的左上
export const BigNumber: React.FC<{value: string; unit?: string; label?: string; color?: string; x?: number; y?: number; size?: number}> = ({
  value,
  unit,
  label,
  color = N.yellow,
  x = N.left,
  y = 380,
  size = 180,
}) => (
  <div style={{position: 'absolute', left: x, top: y}}>
    <div style={{display: 'flex', alignItems: 'baseline', gap: 16}}>
      <div style={t(size, color, 900)}>{value}</div>
      {unit && <div style={t(Math.round(size * 0.36), color, 800)}>{unit}</div>}
    </div>
    {label && <div style={{...t(34, N.fg, 600), marginTop: 8}}>{label}</div>}
  </div>
);

export type BarRow = {label: string; value: number; display?: string; sub?: string};
// 橫條圖：正綠負紅（或指定 color），數字寫在條尾。max：滿格代表的絕對值
export const Bars: React.FC<{rows: BarRow[]; max: number; shown?: number; x?: number; y?: number; w?: number; gap?: number; color?: string; arrows?: boolean}> = ({
  rows,
  max,
  shown = rows.length,
  x = N.left,
  y = 260,
  w = 1100,
  gap = 96,
  color,
  arrows = true,
}) => (
  <div style={{position: 'absolute', left: x, top: y}}>
    {rows.slice(0, shown).map((r, i) => {
      const neg = r.value < 0;
      const c = color ?? (neg ? N.red : N.green);
      const len = Math.max(6, (Math.abs(r.value) / max) * w);
      const txt = r.display ?? `${neg ? '' : '+'}${r.value}`;
      return (
        <div key={i} style={{position: 'absolute', left: 0, top: i * gap, display: 'flex', alignItems: 'center'}}>
          <div style={{width: 280}}>
            <div style={t(34, N.fg, 700)}>{r.label}</div>
            {r.sub && <div style={{...t(20, N.sub, 500), marginTop: 2}}>{r.sub}</div>}
          </div>
          <div style={{width: len, height: 30, background: c}} />
          <div style={{...t(36, c, 800), marginLeft: 18, whiteSpace: 'nowrap'}}>
            {arrows && !color ? (neg ? '▼ ' : '▲ ') : ''}
            {txt}
          </div>
        </div>
      );
    })}
  </div>
);

// 流程：方框加箭頭，lit 之前（含）亮黃框
export const Flow: React.FC<{steps: {title: string; sub?: string}[]; lit: number; x?: number; y?: number; boxW?: number; gap?: number}> = ({steps, lit, x = N.left, y = 260, boxW = 360, gap = 80}) => (
  <div style={{position: 'absolute', left: x, top: y}}>
    {steps.map((s, i) => {
      const on = i <= lit;
      return (
        <React.Fragment key={i}>
          <div style={{position: 'absolute', left: i * (boxW + gap), top: 0, width: boxW, height: 120, border: `3px solid ${on ? N.yellow : N.line}`, boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', opacity: on ? 1 : 0.4}}>
            <div style={t(34, on ? N.fg : N.sub, 700)}>{s.title}</div>
            {s.sub && <div style={{...t(20, N.sub, 500), marginTop: 6}}>{s.sub}</div>}
          </div>
          {i < steps.length - 1 && (
            <div style={{position: 'absolute', left: i * (boxW + gap) + boxW + 12, top: 44, ...t(32, i < lit ? N.yellow : N.line, 800)}}>→</div>
          )}
        </React.Fragment>
      );
    })}
  </div>
);

// 原文引言卡：上面原文（米白卡），下面翻譯
export const QuoteCard: React.FC<{tag?: string; original: string; translation: string; source?: string; x?: number; y?: number; w?: number}> = ({
  tag,
  original,
  translation,
  source,
  x = N.left,
  y = 150,
  w = 1600,
}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w}}>
    {tag && <div style={{...t(32, N.yellow, 800), marginBottom: 20}}>{tag}</div>}
    <div style={{background: N.card, padding: '28px 40px', boxShadow: '0 12px 30px rgba(0,0,0,0.4)'}}>
      {source && <div style={{...t(18, '#4c8a2e', 700), marginBottom: 12, letterSpacing: 2}}>{source}</div>}
      <div style={{...t(34, N.ink, 500), fontFamily: 'Georgia, "Times New Roman", serif', lineHeight: 1.45}}>{original}</div>
    </div>
    <div style={{...t(38, N.fg, 700), marginTop: 34, lineHeight: 1.5}}>{translation}</div>
  </div>
);

// 社群貼文卡（重新排版，不截圖）
export const PostCard: React.FC<{name: string; handle: string; text: string; date: string; x?: number; y?: number; w?: number}> = ({name, handle, text, date, x = 460, y = 220, w = 1000}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, background: N.panel, border: `2px solid ${N.line}`, borderRadius: 18, padding: '30px 36px', boxSizing: 'border-box'}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
      <div style={{width: 64, height: 64, borderRadius: 99, background: N.line, display: 'flex', alignItems: 'center', justifyContent: 'center', ...t(30, N.fg, 800)}}>{name.slice(0, 1)}</div>
      <div>
        <div style={t(30, N.fg, 800)}>{name}</div>
        <div style={t(22, N.sub, 500)}>{handle}</div>
      </div>
    </div>
    <div style={{...t(34, N.fg, 500), marginTop: 22, lineHeight: 1.5}}>{text}</div>
    <div style={{...t(20, N.sub, 500), marginTop: 18}}>{date}</div>
  </div>
);

// 章節卡
export const ChapterCard: React.FC<{no: string; title: string}> = ({no, title}) => (
  <div style={{position: 'absolute', left: N.left + 40, top: 400}}>
    <div style={t(36, N.yellow, 800)}>{no}</div>
    <div style={{...t(96, N.fg, 900), marginTop: 12}}>{title}</div>
    <div style={{width: 120, height: 6, background: N.yellow, marginTop: 30}} />
  </div>
);

// ---------- 字幕 ----------
// 白字、黑色半透明圓角底框、底部置中；{重點} 會上黃色
export const NewsSubtitle: React.FC<{tl: TL}> = ({tl}) => {
  const frame = useCurrentFrame();
  const idx = currentBeatIndex(tl, frame);
  if (idx < 0) return null;
  const beat = tl.beats[idx];
  const parts = beat.text.split(/(\{[^}]*\})/).filter(Boolean);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 908, display: 'flex', justifyContent: 'center', zIndex: 1000}}>
      <div style={{background: 'rgba(0,0,0,0.72)', borderRadius: 10, padding: '12px 30px', ...t(46, N.fg, 700), whiteSpace: 'pre'}}>
        {parts.map((p, i) => (p.startsWith('{') ? <span key={i} style={{color: N.yellow}}>{p.slice(1, -1)}</span> : <span key={i}>{p}</span>))}
      </div>
    </div>
  );
};

// ======================================================================
// 動態元件（2026-11 第二版）：言究院的畫面「會動」靠三件事
// 1) 背景永遠有東西在動：照片慢推慢移，沒有照片就用流動的底紋
// 2) 大字跟著旁白出現，模糊→清楚（約 12 幀）
// 3) 換景用淡出＋模糊，不硬切
// 這些元件都吃 `from`（開始的幀），自己算動畫；場景只要決定什麼時候出現。
// ======================================================================

const ease = (x: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);

// 大字揭示：模糊、微放大 → 清楚。children 用 t() 自己排版
export const Reveal: React.FC<{from: number; dur?: number; children: React.ReactNode; style?: React.CSSProperties; blur?: number}> = ({from, dur = 12, children, style, blur = 14}) => {
  const f = useCurrentFrame();
  const k = ease((f - from) / dur);
  if (f < from) return null;
  return <div style={{opacity: k, filter: `blur(${(1 - k) * blur}px)`, transform: `scale(${1.04 - 0.04 * k})`, transformOrigin: 'left center', ...style}}>{children}</div>;
};

// 照片：慢推＋往一個方向慢移＋暖色壓暗；整段都在動
export const KenBurns: React.FC<{src: string; from: number; dur?: number; dim?: number; zoom?: [number, number]; pan?: [number, number]; warm?: boolean; origin?: string}> = ({
  src,
  from,
  dur = 300,
  dim = 0.42,
  zoom = [1.05, 1.16],
  pan = [-30, 0],
  warm = true,
  origin = '50% 40%',
}) => {
  const f = useCurrentFrame();
  const k = Math.min(1, Math.max(0, (f - from) / dur));
  const z = zoom[0] + (zoom[1] - zoom[0]) * k;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', opacity: ease((f - from) / 14)}}>
      <Img
        src={staticFile(src)}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `translate(${pan[0] * k}px, ${pan[1] * k}px) scale(${z})`,
          transformOrigin: origin,
          filter: `brightness(${dim}) saturate(${warm ? 0.85 : 1}) ${warm ? 'sepia(0.18)' : ''}`,
        }}
      />
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(90deg, rgba(16,20,28,0.88) 0%, rgba(16,20,28,0.25) 55%, rgba(16,20,28,0.55) 100%)'}} />
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)'}} />
    </div>
  );
};

// 沒有照片時的底：緩慢流動的光暈＋淡格線，讓畫面不死
export const MovingBg: React.FC<{tint?: string}> = ({tint = 'rgba(248,192,45,0.10)'}) => {
  const f = useCurrentFrame();
  const x = 50 + 18 * Math.sin(f / 140);
  const y = 40 + 14 * Math.cos(f / 170);
  return (
    <div style={{position: 'absolute', inset: 0, background: N.bg, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(circle at ${x}% ${y}%, ${tint} 0%, rgba(0,0,0,0) 45%)`}} />
      <div
        style={{
          position: 'absolute',
          inset: -80,
          backgroundImage: 'linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)',
          backgroundSize: '80px 80px',
          transform: `translate(${(f * 0.25) % 80}px, ${(f * 0.12) % 80}px)`,
        }}
      />
    </div>
  );
};

// 數字跳動：from 開始，dur 幀內從 0 跑到 to
export const CountUp: React.FC<{from: number; to: number; dur?: number; format?: (n: number) => string; style?: React.CSSProperties}> = ({from, to, dur = 24, format, style}) => {
  const f = useCurrentFrame();
  const v = to * ease((f - from) / dur);
  return <span style={style}>{format ? format(v) : Math.round(v).toLocaleString('en-US')}</span>;
};

// 劃掉：from 開始畫一條紅線穿過內容
export const Strike: React.FC<{from: number; children: React.ReactNode; color?: string; dur?: number}> = ({from, children, color = N.red, dur = 10}) => {
  const f = useCurrentFrame();
  const k = ease((f - from) / dur);
  return (
    <span style={{position: 'relative', display: 'inline-block'}}>
      {children}
      {f >= from && <span style={{position: 'absolute', left: '-4%', top: '52%', height: 8, width: `${108 * k}%`, background: color, transform: 'rotate(-3deg)', borderRadius: 4}} />}
    </span>
  );
};

// 重做的試算表介面（不截圖）：rows 是儲存格文字，hi 是要框起來的列
export const SheetMock: React.FC<{from: number; title: string; cols: string[]; rows: string[][]; hi?: number; hiFrom?: number; x?: number; y?: number; w?: number; colW?: number[]}> = ({
  from,
  title,
  cols,
  rows,
  hi,
  hiFrom,
  x = 360,
  y = 170,
  w = 1200,
  colW,
}) => {
  const f = useCurrentFrame();
  const k = ease((f - from) / 14);
  const cw = colW ?? cols.map(() => w / cols.length);
  const rowH = 64;
  const hk = hiFrom !== undefined ? ease((f - hiFrom) / 10) : 0;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, opacity: k, transform: `translateY(${(1 - k) * 30}px) perspective(1600px) rotateX(${(1 - k) * 8}deg)`, boxShadow: '0 30px 80px rgba(0,0,0,0.6)'}}>
      <div style={{height: 52, background: '#1d6f42', display: 'flex', alignItems: 'center', paddingLeft: 20, ...t(24, '#ffffff', 700)}}>{title}</div>
      <div style={{background: '#f4f4f4'}}>
        <div style={{display: 'flex', background: '#e3e3e3', borderBottom: '1px solid #c8c8c8'}}>
          {cols.map((c, i) => (
            <div key={i} style={{width: cw[i], height: 40, display: 'flex', alignItems: 'center', justifyContent: 'center', borderRight: '1px solid #c8c8c8', ...t(20, '#555', 600)}}>{c}</div>
          ))}
        </div>
        {rows.map((r, ri) => (
          <div key={ri} style={{display: 'flex', position: 'relative', borderBottom: '1px solid #d8d8d8', background: ri === hi ? `rgba(248,192,45,${0.35 * hk})` : '#ffffff'}}>
            {r.map((cell, ci) => (
              <div key={ci} style={{width: cw[ci], height: rowH, display: 'flex', alignItems: 'center', paddingLeft: 16, borderRight: '1px solid #e2e2e2', boxSizing: 'border-box', ...t(30, ri === hi ? '#111' : '#9aa0a6', ri === hi ? 800 : 500)}}>{cell}</div>
            ))}
            {ri === hi && hk > 0 && <div style={{position: 'absolute', inset: -4, border: `5px solid ${N.yellow}`, opacity: hk}} />}
          </div>
        ))}
      </div>
    </div>
  );
};

// 一排卡片依序飛入（例如 7 筆匯款）
export const CardRow: React.FC<{from: number; n: number; label: string; x?: number; y?: number; w?: number; gap?: number; stagger?: number; color?: string}> = ({from, n, label, x = 160, y = 520, w = 200, gap = 22, stagger = 4, color = N.yellow}) => {
  const f = useCurrentFrame();
  return (
    <div style={{position: 'absolute', left: x, top: y, display: 'flex', gap}}>
      {Array.from({length: n}).map((_, i) => {
        const k = ease((f - from - i * stagger) / 10);
        return (
          <div key={i} style={{width: w, height: 120, border: `4px solid ${color}`, background: 'rgba(248,192,45,0.08)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', opacity: k, transform: `translateY(${(1 - k) * 60}px)`, ...t(44, color, 900)}}>
            {label}
            <div style={t(20, N.sub, 500)}>政治獻金</div>
          </div>
        );
      })}
    </div>
  );
};

// 換景：在 [a, b) 之間顯示；進場淡入＋去模糊，離場淡出＋模糊
export const Scene: React.FC<{a: number; b?: number; children: React.ReactNode}> = ({a, b, children}) => {
  const f = useCurrentFrame();
  if (f < a || (b !== undefined && f >= b + 10)) return null;
  const kin = ease((f - a) / 12);
  const kout = b !== undefined ? 1 - ease((f - b) / 10) : 1;
  const k = Math.min(kin, kout);
  return <div style={{position: 'absolute', inset: 0, opacity: k, filter: `blur(${(1 - k) * 10}px)`}}>{children}</div>;
};

import {useCurrentFrame} from 'remotion';
import {C, FONT} from './theme';
import {currentBeatIndex, Timeline} from './timeline';

const parse = (text: string) => {
  const chars: {ch: string; hi: boolean}[] = [];
  let hi = false;
  for (const ch of text) {
    if (ch === '{') hi = true;
    else if (ch === '}') hi = false;
    else chars.push({ch, hi});
  }
  return chars;
};

const CHARS_PER_FRAME = 2;

// 字幕：每拍換句時框體縮 1 幀再逐字打出；清場拍（cut）框體從中間展開
export const Subtitle: React.FC<{tl: Timeline}> = ({tl}) => {
  const frame = useCurrentFrame();
  const idx = currentBeatIndex(tl, frame);
  if (idx < 0) return null;
  const beat = tl.beats[idx];
  const t = frame - beat.start;

  let scaleX = 1;
  let revealed: number;
  if (beat.cut) {
    if (t === 0) return null;
    scaleX = [0, 0.04, 0.47, 0.96][t] ?? 1;
    revealed = Math.max(0, (t - 3) * CHARS_PER_FRAME);
  } else {
    if (t === 0) scaleX = 0.94;
    revealed = t * CHARS_PER_FRAME;
  }
  const chars = parse(beat.text);
  const showMarks = scaleX === 1;

  return (
    <div style={{position: 'absolute', left: 0, width: 1916, top: 960, display: 'flex', justifyContent: 'center', zIndex: 1000}}>
      <div
        style={{
          position: 'relative',
          height: 88,
          padding: '0 57px 0 61px',
          background: '#211b25',
          boxShadow: `4px 4px 0 #fcf8eb, 10px 12px 0 #cbc3ba`,
          transform: `scaleX(${scaleX})`,
          display: 'flex',
          alignItems: 'center',
          fontFamily: FONT,
          fontSize: 48,
          letterSpacing: 4,
          lineHeight: 1,
          whiteSpace: 'pre',
        }}
      >
        {showMarks && (
          <>
            <div style={{position: 'absolute', left: 16, top: 34, width: 4, height: 20, background: C.marker}} />
            <div style={{position: 'absolute', right: 16, top: 34, width: 4, height: 20, background: C.marker}} />
          </>
        )}
        {chars.map((c, i) => (
          <span key={i} style={{color: c.hi ? C.hilite : C.cream, opacity: i < revealed ? 1 : 0}}>
            {c.ch}
          </span>
        ))}
      </div>
    </div>
  );
};

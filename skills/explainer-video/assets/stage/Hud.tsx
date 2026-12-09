import {C, FONT} from './theme';
import {PixelArt} from './Pixel';

const HEART = ['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...'];

// 右上角狀態列：三顆心、旋轉金幣、x00、頻道名稱
export const Hud: React.FC<{frame: number; name: string}> = ({frame, name}) => {
  const coinWidths = [16, 12, 6, 12];
  const coinW = coinWidths[Math.floor(frame / 5) % coinWidths.length];
  return (
    <div
      style={{
        position: 'absolute',
        right: 36,
        top: 16,
        height: 60,
        display: 'flex',
        alignItems: 'center',
        padding: '0 28px 0 20px',
        background: '#221f2a',
        border: '4px solid #3a3440',
        boxShadow: `0 4px 0 #fcf8ef, 6px 8px 0 ${C.shadow}`,
        boxSizing: 'border-box',
        fontFamily: FONT,
      }}
    >
      {[0, 1, 2].map((i) => (
        <PixelArt key={i} rows={HEART} palette={{X: C.red}} unit={3.5} style={{marginRight: i < 2 ? 12 : 0}} />
      ))}
      <div style={{width: 36, display: 'flex', justifyContent: 'center', marginLeft: 26}}>
        <div style={{width: coinW, height: 20, background: C.yellow}} />
      </div>
      <div style={{color: C.yellow, fontSize: 48, marginLeft: 12, lineHeight: 1, letterSpacing: 2}}>x00</div>
      <div style={{color: C.cream, fontSize: 48, marginLeft: 26, lineHeight: 1, letterSpacing: 4}}>{name}</div>
    </div>
  );
};

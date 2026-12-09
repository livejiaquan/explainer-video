// 每 40 幀換一個元件，用來截圖檢查長相
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {NewsBackground, PhotoBg, Corner, Credit, Headline, KeyValues, Timeline, BigNumber, Bars, Flow, QuoteCard, PostCard, ChapterCard, NewsSubtitle} from './news/NewsKit';

const SUBS = ['美國時間 11 月 8 號星期天下午', '據《紐約時報》報導', '十天裡發生了什麼', '至少 48 億美元', '費城半導體指數一週跌了超過 12%', 'Megaspeed 做的生意', '第一個收件人是他的家人', '被偷的錢裡有很多{穩定幣}', '第二章'];
const L = 40;
export const DEMO_LEN = SUBS.length * L;
const tl = {fps: 30, durationInFrames: DEMO_LEN, beats: SUBS.map((text, i) => ({id: `b${i}`, text, start: i * L, trigger: i * L, end: (i + 1) * L, cues: {}}))} as any;

export const Demo: React.FC = () => {
  const f = useCurrentFrame();
  const s = Math.floor(f / L);
  return (
    <AbsoluteFill>
      <NewsBackground />
      {s === 0 && (<><PhotoBg src="img/placeholder.jpg" from={0} /><Credit>圖：White House（Public domain）</Credit><Corner label="美東時間 2026.11.8（週日）" sub="全員信" /><Headline line1="輝達創辦人兼執行長黃仁勳" line2="全員信：承認出軌，向家人和員工道歉" /></>)}
      {s === 1 && (<><PhotoBg src="img/placeholder.jpg" from={L} dim={0.25} /><Corner label="美方怎麼看她" /><KeyValues y={200} rows={[{k: '美國情報機構', ksub: '據《紐約時報》', v: '對她電子監控'}, {k: '紐約時報', v: '官員認定她直接向北京傳遞情報'}, {k: '金融時報', v: '情報界認為她被中國國安部吸收', tone: 'red'}]} /></>)}
      {s === 2 && (<><Corner label="十天裡發生了什麼" /><Timeline lit={2} nodes={[{date: '10/29', title: '紐時首次報導', sub: '黃仁勳：「完全正常」'}, {date: '11/4', title: '三委員會主席聯名信', sub: '請她 11/18 閉門簡報'}, {date: '11/6', title: '金融時報：備忘錄', sub: '兩人是戀愛關係'}, {date: '11/8', title: '全員信', sub: '承認出軌'}]} /></>)}
      {s === 3 && (<><Corner label="Megaspeed 買了多少" sub="資料：紐時引述貿易紀錄（2024 年中～2026 年 2 月）" /><BigNumber value="48" unit="億美元" label="至少：含輝達晶片的設備" /></>)}
      {s === 4 && (<><Corner label="這一週（10/30 → 11/6）" /><Bars max={25} rows={[{label: '費城半導體', value: -12.25, display: '-12.25%', sub: '1994 年來第 2 慘'}, {label: '美光', value: -22.0, display: '-22.0%'}, {label: 'AMD', value: 11.04, display: '+11.04%'}, {label: '台積電 ADR', value: 6.33, display: '+6.33%'}]} /></>)}
      {s === 5 && (<><Corner label="Megaspeed 的生意" /><Flow lit={1} steps={[{title: '買輝達晶片'}, {title: '東南亞資料中心', sub: '馬來西亞'}, {title: '出租算力', sub: '客戶含中國大公司'}]} /></>)}
      {s === 6 && (<QuoteCard tag="收件人 1｜家人" source="NVIDIA · A MESSAGE TO OUR COMPANY · NOV. 8, 2026" original="I was unfaithful to my wife. My actions hurt her and our children. There is no excuse for what I did. I am deeply sorry." translation="我對妻子不忠。我的行為傷害了她，也傷害了我們的孩子。我沒有任何藉口，我深感抱歉。" />)}
      {s === 7 && (<PostCard name="Binance" handle="@binance" date="11:58 AM · Nov 1, 2026" text="這個故事更具戲劇性，但並非真實。" />)}
      {s === 8 && (<ChapterCard no="第二章" title="一封信，三個收件人" />)}
      <NewsSubtitle tl={tl} />
    </AbsoluteFill>
  );
};

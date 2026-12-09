import {useEffect, useState} from 'react';
import {continueRender, delayRender} from 'remotion';
import {FONT, FONT_URL} from './theme';

export const useFont = () => {
  const [handle] = useState(() => delayRender('load pixel font'));
  useEffect(() => {
    const face = new FontFace(FONT, `url(${FONT_URL})`);
    face
      .load()
      .then((f) => {
        document.fonts.add(f);
        continueRender(handle);
      })
      .catch((err) => {
        console.error(err);
        continueRender(handle);
      });
  }, [handle]);
};

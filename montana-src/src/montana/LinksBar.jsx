import { useEffect, useRef, useState } from "react";
import { PLATFORMS } from "./platforms";
import { createMusic } from "./music";
import styles from "./LinksBar.module.scss";

// all of Cylar's platforms + the background music toggle, over the paper world
export default function LinksBar() {
  const music = useRef(null);
  const [st, setSt] = useState({ title: "", playing: false, muted: false });
  useEffect(() => {
    music.current = createMusic({ onChange: setSt });
    setSt(music.current.state());
  }, []);
  return (
    <>
      <nav className={styles.links} aria-label="Listen to Cylar Taylor">
        {PLATFORMS.map((p) => (
          <a key={p.name} href={p.url} target="_blank" rel="noopener noreferrer" title={p.name} aria-label={p.name}
            dangerouslySetInnerHTML={{ __html: p.svg }} />
        ))}
      </nav>
      <div className={styles.player}>
        <button onClick={() => music.current && music.current.toggleMute()} aria-label={st.muted || !st.playing ? "Play music" : "Mute music"}>
          {st.muted || !st.playing
            ? <svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor" aria-hidden="true"><path d="M4 2.5v11l9-5.5z"/></svg>
            : <svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor" aria-hidden="true"><rect x="3.5" y="2.5" width="3" height="11" rx="1"/><rect x="9.5" y="2.5" width="3" height="11" rx="1"/></svg>}
        </button>
        <span className={styles.title}>♪ {st.title}</span>
        <button onClick={() => music.current && music.current.next()} aria-label="Next song"><svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor" aria-hidden="true"><path d="M2.5 2.5v11l7-5.5z"/><rect x="10.5" y="2.5" width="3" height="11" rx="1"/></svg></button>
      </div>
    </>
  );
}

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
          {st.muted || !st.playing ? "▶" : "❚❚"}
        </button>
        <span className={styles.title}>♪ {st.title}</span>
        <button onClick={() => music.current && music.current.next()} aria-label="Next song">⏭</button>
      </div>
    </>
  );
}

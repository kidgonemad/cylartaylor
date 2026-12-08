import { PLATFORMS } from "./platforms";

// open a platform link from a paper card in the scene
export const openPlatform = (name) => {
  const p = PLATFORMS.find((x) => x.name === name);
  if (p) window.open(p.url, "_blank", "noopener");
};
// pointer cursor while over a clickable paper card
export const hoverCursor = (on) => {
  document.body.style.cursor = on ? "pointer" : "";
};

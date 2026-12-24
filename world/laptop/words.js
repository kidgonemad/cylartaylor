// (c) 2026 DVERSO STUDIO S.R.L. All rights reserved. Used with permission
// (NOTICE). How the desktop looks and moves, as theirs does; what it says and
// holds is Cylar's.
import { hex } from "./paint.js";
import { TRACKS } from "../../desk2/tracks.js";
import { PLATFORMS } from "../../shared/platforms.js";

const day = (d) => new Date(d + "T12:00:00").toLocaleDateString("en-US", { day: "numeric", month: "long", year: "numeric" });
export const SONGS = TRACKS.map((t, i) => ({ title: t.title, out: day(t.out), art: "cover" + i, large: "large" + i, src: new URL("../../desk2/" + t.cover, import.meta.url).href }));
const out = (n) => PLATFORMS.find((p) => p.name === n);
export const SPOTIFY = out("Spotify");

export const L = {
  player: { spin: 0.5, stiff: 26, damp: 3.2, light: 9 },
  look: { compact: 600, glass: 160, margin: 16 },
  motion: { open: 0.6, zoom: 0.34, pop: 0.26, stagger: 0.05, flash: 0.5, shake: 0.42, back: 0.4, bounce: 0.55, layout: 0.35, caret: 0.53, double: 0.4, slop: 4, magnify: 0.32, reach: 120, ease: 14 },
  most: 24,
  palette: {
    titlebar: "#1E2125", body: "#2A2D32", toolbar: "#33373D", terminal: "#0F1114F5", onDark: "#FFFFFF", onDarkDim: "#AEB6C2", onLight: "#121418", ink: "#111318", inkSoft: "#111318BF", inkDim: "#11131899", inkFaint: "#11131880",
    selection: "#2F6FE0", play: "#1ED760", close: "#FF5F57", minimise: "#FEBC2E", zoom: "#28C840", idle: "#5E6672", line: "#FFFFFF14", glassBar: "#DCEBFA8C", glassDock: "#E6F0FA59", glassAlert: "#ECEDEFE5", popover: "#ECEDEFF0",
  },
  words: {
    home: "Cylar Taylor",
    apps: { folder: "Cylar Taylor", covers: "Covers", trash: "Trash", view: "Preview", net: "Links", term: "Terminal", cam: "Booth", player: "Player", tour: "Tour" },
    dock: { folder: "Songs", cam: "Booth", player: "Player", tour: "Tour", net: "Links", term: "Terminal", trash: "Trash" },
    days: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], months: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    trash: "Trash", folder: "CYLAR TAYLOR", covers: "Covers", desktop: "Desktop", items: ["item", "items"],
    doodles: ["star.png", "heart.png", "hammer.png"],
    refused: { title: "You can\u2019t move \u201c%\u201d to the Trash", text: "This folder is locked.", ok: "OK" },
    refusedFile: { title: "You can\u2019t move \u201c%\u201d to the Trash", text: "This one stays.", ok: "OK" },
    logo: { menu: "Menu", about: "About This Laptop", off: "Shut Down\u2026" },
    about: { lines: ["Cylar Taylor", "From Montana", "Making music", `New: ${SONGS[0].title}`], ok: "OK" },
    search: { hint: "Search", none: "No results." },
    net: { address: "links", title: "Bookmarks", count: ["bookmark", "bookmarks"], marks: PLATFORMS.map((p) => ({ name: p.name, note: new URL(p.url).hostname.replace(/^(www|open|music)\./, ""), url: p.url })) },
    term: { login: "Last login: %", prompt: "cylar:~ guest$", first: "songs", unknown: "command not found: %   (try help)", none: "no song called %",
      commands: { songs: SONGS.map((s, i) => `${i + 1}  ${s.title}`), help: ["songs  play 1  tour  links  whoami  ls  date  clear"], whoami: ["guest"], ls: SONGS.map((s) => `${s.title}.mp3`), date: ["%"], tour: ["dates coming soon"] } },
    cam: { effects: "Effects", shutter: "Take a picture", modes: ["Normal", "Black & white", "Sepia", "Thermal"] },
    player: { artist: "Cylar Taylor", time: "0:00", unknown: "-:--", previous: "Previous song", play: "Play", pause: "Pause", next: "Next song", out: "Listen on Spotify" },
    tour: { address: "tour", title: "Dates coming soon", near: "Montana, where he\u2019s from", far: "Tap the map", open: "Look at Montana", back: "The whole map" },
    note: { title: "Out now", text: `${SONGS[0].title} \u00b7 Cylar Taylor`, when: "now", play: "Listen on Spotify", close: "Close" },
    window: { close: "Close", minimise: "Minimise", zoom: "Zoom" },
  },
};
export const C = Object.fromEntries(Object.entries(L.palette).map(([k, v]) => [k, hex(v)]));

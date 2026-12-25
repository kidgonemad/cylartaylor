// node versions.mjs: gives every script of the page a number of its own (from
// what is in it) in index.html, so that a browser never runs an old copy of
// one beside a new copy of another. To be run whenever a script has changed.
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url)), seen = new Map();
const walk = (file) => {
  if (seen.has(file)) return;
  const text = readFileSync(file, "utf8");
  seen.set(file, createHash("sha1").update(text).digest("hex").slice(0, 7));
  for (const [, to] of text.matchAll(/(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)["'](\.{1,2}\/[^"'?]+\.js)["']/g)) { const f = join(dirname(file), to); if (existsSync(f)) walk(f); }
};
walk(join(here, "main.js"));
const url = (f) => { const r = relative(here, f); return r.startsWith("..") ? r : "./" + r; };
const imports = { three: "./vendor/three/three.module.js", "three/addons/": "./vendor/three/addons/" };
for (const f of [...seen.keys()].sort()) if (!/main\.js$|\/vendor\//.test(f)) imports[url(f)] = `${url(f)}?${seen.get(f)}`;
const page = join(here, "index.html"), old = readFileSync(page, "utf8");
const now = old.replace(/(<script type="importmap">).*?(<\/script>)/s, (_, a, b) => a + JSON.stringify({ imports }) + b).replace(/\.\/main\.js(\?\w+)?"/, `./main.js?${seen.get(join(here, "main.js"))}"`);
if (now !== old) writeFileSync(page, now);
console.log(Object.keys(imports).length - 2, "scripts numbered,", now !== old ? "index.html changed" : "nothing new");

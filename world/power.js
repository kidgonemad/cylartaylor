// How strong the graphics are, by a short run of the same work on every
// device: how many million steps of a shader it does in a second. The best of
// several runs, since a phone takes a moment to wake its graphics up. 0 when
// it will not draw at all.
const VERT = `#version 300 es
void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0; gl_Position = vec4(p, 0.0, 1.0); }`;
const FRAG = `#version 300 es
precision highp float; uniform int n; uniform float s; out vec4 o;
void main() { vec4 a = vec4(gl_FragCoord.xy * 0.013, s, 0.7);
  for (int i = 0; i < n; i++) { a = a.yzwx * vec4(1.11, 0.93, 1.07, 0.89) + sin(a) * 0.5; a = fract(a * 0.37 + a.zwxy * 0.21) * 2.0 - 0.6; }
  o = vec4(fract(a.xyz), 1.0); }`;
const SIDE = 256;
export function power(ms = 350) {
  let g = null;
  try {
    const c = document.createElement("canvas"); c.width = c.height = SIDE;
    g = c.getContext("webgl2", { antialias: false, depth: false, powerPreference: "high-performance" });
    if (!g || g.isContextLost()) return 0;
    const p = g.createProgram();
    for (const [k, text] of [[g.VERTEX_SHADER, VERT], [g.FRAGMENT_SHADER, FRAG]]) { const s = g.createShader(k); g.shaderSource(s, text); g.compileShader(s); g.attachShader(p, s); }
    g.linkProgram(p); g.useProgram(p); g.viewport(0, 0, SIDE, SIDE);
    const n = g.getUniformLocation(p, "n"), s = g.getUniformLocation(p, "s"), px = new Uint8Array(4);
    let turn = 0;
    const run = (steps) => { // (the pixel read back makes the page wait until it is drawn)
      const t = performance.now(); g.uniform1i(n, steps); g.uniform1f(s, (turn += 0.01)); g.drawArrays(g.TRIANGLES, 0, 3); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px);
      return performance.now() - t;
    };
    run(1);
    // (as much work as takes some 25 ms: the clock is only good to a millisecond)
    let steps = 32, t = run(steps); const from = performance.now();
    while (t < 25 && steps < 32768) t = run((steps *= 2));
    let best = 0;
    do { best = Math.max(best, (SIDE * SIDE * steps) / Math.max(1, run(steps)) / 1000); } while (performance.now() - from < ms);
    return g.isContextLost() || !px[3] ? 0 : Math.round(best);
  } catch { return 0; } finally { g?.getExtension("WEBGL_lose_context")?.loseContext(); }
}

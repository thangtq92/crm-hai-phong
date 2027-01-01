'use strict';
/* Không gian 5D: bộ vẽ WebGL2 tự viết, không thư viện. Nhận danh sách hộp, cầu, dây, hạt từ cau-truc-5d-canh.js rồi vẽ. Cảnh có vien (0 tới 1) thì mép khối phát sáng. Đơn vị thế giới, trục y hướng lên */
const C5V = {
  tron: (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  /* Máy quay quanh điểm nhìn t */
  may: (m, ti) => { const cp = Math.cos(m.cao), e = [m.t[0] + m.xa * cp * Math.sin(m.xoay), m.t[1] + m.xa * Math.sin(m.cao), m.t[2] + m.xa * cp * Math.cos(m.xoay)], chuan = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, cheo = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const z = chuan([e[0] - m.t[0], e[1] - m.t[1], e[2] - m.t[2]]), x = chuan(cheo([0, 1, 0], z)), y = cheo(z, x), f = 1 / Math.tan(.36), g = 1, h = 900;
    const nhin = new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -cham(x, e), -cham(y, e), -cham(z, e), 1]), chieu = new Float32Array([f / ti, 0, 0, 0, 0, f, 0, 0, 0, 0, (h + g) / (g - h), -1, 0, 0, 2 * h * g / (g - h), 0]);
    return { e, x, y, z, f, ti, vp: C5V.tron(chieu, nhin) }; },
  chieu: (c, p, w, h) => { const v = c.vp, q = v[3] * p[0] + v[7] * p[1] + v[11] * p[2] + v[15]; return q <= 0 ? null : [(1 + (v[0] * p[0] + v[4] * p[1] + v[8] * p[2] + v[12]) / q) * w / 2, (1 - (v[1] * p[0] + v[5] * p[1] + v[9] * p[2] + v[13]) / q) * h / 2, q]; },
  /* Tia từ mắt qua điểm trên màn hình, để biết đang bấm vào vật nào */
  tia: (c, x, y) => [0, 1, 2].map(i => c.x[i] * x * c.ti / c.f + c.y[i] * y / c.f - c.z[i]),
  quy: (v, t) => { const g = v.pha + t * v.nhanh; return v.R ? [v.x + Math.cos(g) * v.R, v.y + Math.sin(g) * v.R * v.nghieng, v.z + Math.sin(g) * v.R] : [v.x, v.y, v.z]; },
};
const C5_CHUNG = `#version 300 es
precision highp float; uniform mat4 vp; uniform vec3 mat, px, py, suong; uniform float t, xaS, sang, tl, vien; uniform vec2 man;
vec3 mo(vec3 c, vec3 p){ return mix(suong, c, clamp(exp(-pow(distance(p, mat) / xaS, 2.)), 0., 1.)); }
vec3 cung(vec3 a, vec3 b, float l, float s){ if (l < -.5) { float g = s * 6.28319; return a + vec3(cos(g) * b.x, sin(g) * b.x * b.y, sin(g) * b.x); } vec3 p = mix(a, b, s); p.y += l * 4. * s * (1. - s); return p; }
`;
const C5_BONG = {
  hop: [`layout(location=0) in vec3 v; layout(location=1) in vec3 n; layout(location=2) in vec3 a; layout(location=3) in vec3 s; layout(location=4) in vec4 c; layout(location=5) in vec2 g; out vec3 P, N, L, S; out vec4 C; out vec2 G;
    void main(){ vec3 p = a + vec3(v.x * s.x, (v.y + .5) * s.y, v.z * s.z); P = p; N = n; L = vec3(v.x * s.x, (v.y + .5) * s.y, v.z * s.z); S = s; C = c; G = g; gl_Position = vp * vec4(p, 1.); }`,
  `in vec3 P, N, L, S; in vec4 C; in vec2 G; out vec4 o; float r(vec2 p){ return fract(sin(dot(p, vec2(12.9, 78.2))) * 43758.5); }
    void main(){ float d = max(dot(N, normalize(vec3(.45, .8, .35))), 0.); vec3 c = C.rgb * (.42 + .68 * d) * mix(.62, 1., clamp(L.y / max(S.y, .01) + step(.5, N.y), 0., 1.));
      if (G.y > .5 && N.y < .5 && S.y > 1.4) { vec2 q = vec2(abs(N.x) > .5 ? L.z : L.x, L.y) / vec2(.52, .78), i = floor(q), f = fract(q); float w = step(.22, f.x) * step(f.x, .78) * step(.25, f.y) * step(f.y, .74), den = step(1. - G.x, r(i + floor(P.xz * .13))); c = mix(c, mix(C.rgb * .32, vec3(1., .86, .55), den), w * .85); }
      if (N.y > .5) c += C.rgb * .14 * G.x;
      /* Viền sáng: nét mảnh đều theo điểm ảnh ở mép khối, thêm quầng nhẹ vào trong. Khối nhỏ quá thì tự nhạt để không rối */
      if (vien > 0.) { vec3 q = S * .5 - abs(vec3(L.x, L.y - S.y * .5, L.z)) + abs(N) * 1e4; float e = min(q.x, min(q.y, q.z)), w = max(fwidth(e), 1e-4), nho = clamp(min(min(S.x + abs(N.x) * 1e4, S.y + abs(N.y) * 1e4), S.z + abs(N.z) * 1e4) / (w * 7.), 0., 1.);
        c += mix(C.rgb, vec3(.36, .62, 1.), .3) * vien * (.3 + .7 * clamp(G.x, 0., 1.)) * nho * ((1. - smoothstep(.5 * tl, 1.5 * tl, e / w)) * .8 + exp(-e * 1.5) * .22); }
      o = vec4(mo(c, P), 1.) * C.a; }`],
  cau: [`layout(location=0) in vec2 v; layout(location=1) in vec4 a; layout(location=2) in vec4 q; layout(location=3) in vec4 c; uniform float rong; out vec2 V; out vec4 C; out vec3 P;
    void main(){ float g = q.y + t * q.z; vec3 p = a.xyz + (q.x > 0. ? vec3(cos(g) * q.x, sin(g) * q.x * q.w, sin(g) * q.x) : vec3(0.)); P = p; V = v * rong; C = c; gl_Position = vp * vec4(p + (px * v.x + py * v.y) * a.w * rong, 1.); }`,
  `in vec2 V; in vec4 C; in vec3 P; uniform float rong; out vec4 o; void main(){ float d = length(V);
      if (rong > 1.5) { if (d > rong || d < .97) discard; float h = pow(max(1. - (d - .8) / (rong - .8), 0.), 2.6) * C.a * .75; o = vec4(C.rgb * h, 0.); return; }
      if (d > 1.) discard; vec3 n = vec3(V, sqrt(1. - d * d)); float l = max(dot(n, normalize(vec3(-.45, .6, .65))), 0.); vec3 c = C.rgb * (.3 + .8 * l) + pow(l, 22.) * .45 + C.rgb * C.a * .35 * (1. - n.z); o = vec4(mo(c, P), 1.); }`],
  day: [`layout(location=0) in vec2 v; layout(location=1) in vec3 a; layout(location=2) in vec3 b; layout(location=3) in vec2 l; layout(location=4) in vec4 c; out vec4 C; out float S;
    void main(){ vec3 p = cung(a, b, l.x, v.x), k = cung(a, b, l.x, v.x + .02); vec4 A = vp * vec4(p, 1.), B = vp * vec4(k, 1.); vec2 h = normalize((B.xy / B.w - A.xy / A.w) * man + 1e-5); A.xy += vec2(-h.y, h.x) / man * v.y * l.y * tl * A.w; gl_Position = A; C = vec4(mix(c.rgb, suong, 1. - exp(-pow(distance(p, mat) / xaS, 2.))), c.a); S = v.y; }`,
  `in vec4 C; in float S; out vec4 o; void main(){ float a = C.a * (1. - pow(abs(S), 3.)); o = vec4(C.rgb * a, a); }`],
  hat: [`layout(location=0) in vec2 v; layout(location=1) in vec3 a; layout(location=2) in vec3 b; layout(location=3) in vec4 l; layout(location=4) in vec4 c; out vec2 V; out vec4 C;
    void main(){ float s = fract(l.y + t * l.z); vec3 p = cung(a, b, l.x, s); float m = l.z > 0. ? smoothstep(0., .08, s) * smoothstep(1., .92, s) : 1.; V = v; C = vec4(c.rgb, c.a * m); gl_Position = vp * vec4(p + (px * v.x + py * v.y) * l.w, 1.); }`,
  `in vec2 V; in vec4 C; out vec4 o; void main(){ float d = length(V); if (d > 1.) discard; float a = C.a * (smoothstep(.42, .2, d) + .5 * pow(1. - d, 2.)); a = min(a, 1.); vec3 k = mix(C.rgb, sang > .5 ? C.rgb : vec3(1.), smoothstep(.3, 0., d) * .7); o = vec4(k * a, a * sang); }`],
};
/* Dựng bộ vẽ cho một thẻ canvas. Trả null khi máy không có WebGL2 */
const c5Ve = cv => {
  const gl = cv.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: true }); if (!gl) return null;
  const bien = (loai, chu) => { const s = gl.createShader(loai); gl.shaderSource(s, C5_CHUNG + chu); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error('Bộ vẽ 5D: ' + gl.getShaderInfoLog(s)); return s; };
  const mat = [[[0, 1, 0], [1, 0, 0], [0, 0, 1]], [[0, -1, 0], [1, 0, 0], [0, 0, 1]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [1, 0, 0], [0, 1, 0]]];
  const khoi = mat.flatMap(([n, u, w]) => [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]].flatMap(([a, b]) => [...[0, 1, 2].map(i => (n[i] + u[i] * a + w[i] * b) / 2), ...n])), vuong = [-1, -1, 1, -1, -1, 1, 1, 1], dai = Array.from({ length: 49 }, (_, i) => [i / 48, -1, i / 48, 1]).flat();
  const P = Object.fromEntries(Object.entries({ hop: [khoi, [3, 3], [3, 3, 4, 2], gl.TRIANGLES], cau: [vuong, [2], [4, 4, 4], gl.TRIANGLE_STRIP], day: [dai, [2], [3, 3, 2, 4], gl.TRIANGLE_STRIP], hat: [vuong, [2], [3, 3, 4, 4], gl.TRIANGLE_STRIP] }).map(([k, [hinh, goc, rieng, kieu]]) => {
    const p = gl.createProgram(); gl.attachShader(p, bien(gl.VERTEX_SHADER, C5_BONG[k][0])); gl.attachShader(p, bien(gl.FRAGMENT_SHADER, C5_BONG[k][1])); gl.linkProgram(p); const u = {}; for (const n of ['vp', 'mat', 'px', 'py', 'suong', 't', 'xaS', 'sang', 'man', 'rong', 'tl', 'vien']) u[n] = gl.getUniformLocation(p, n);
    const buoc = rieng.reduce((a, b) => a + b), bg = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bg); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(hinh), gl.STATIC_DRAW);
    const tao = () => { const va = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(va); let o = 0, i = 0; gl.bindBuffer(gl.ARRAY_BUFFER, bg); const g = goc.reduce((a, c) => a + c); for (const n of goc) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i++, n, gl.FLOAT, false, g * 4, o * 4); o += n; } gl.bindBuffer(gl.ARRAY_BUFFER, b); o = 0; for (const n of rieng) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, buoc * 4, o * 4); gl.vertexAttribDivisor(i++, 1); o += n; } return { va, b, n: 0 }; };
    return [k, { p, u, kieu, dem: hinh.length / goc.reduce((a, c) => a + c), buoc, tao }]; }));
  const lo = { hop: P.hop.tao(), kinh: P.hop.tao(), cau: P.cau.tao(), day: P.day.tao(), hat: P.hat.tao() }, cua = { hop: 'hop', kinh: 'hop', cau: 'cau', day: 'day', hat: 'hat' };
  let c = { suong: [0, 0, 0], xaS: 300, sang: 0 };
  const ve1 = (k, u, them) => { const x = P[cua[k]], l = lo[k]; if (!l.n) return; gl.useProgram(x.p); gl.uniformMatrix4fv(x.u.vp, false, u.vp); gl.uniform3fv(x.u.mat, u.e); gl.uniform3fv(x.u.px, u.x); gl.uniform3fv(x.u.py, u.y); gl.uniform3fv(x.u.suong, c.suong); gl.uniform1f(x.u.t, u.t); gl.uniform1f(x.u.xaS, c.xaS); gl.uniform1f(x.u.sang, c.sang); gl.uniform1f(x.u.vien, c.vien || 0); gl.uniform2f(x.u.man, cv.width, cv.height); gl.uniform1f(x.u.tl, u.tl); gl.uniform1f(x.u.rong, them || 1); gl.bindVertexArray(l.va); gl.drawArraysInstanced(x.kieu, 0, x.dem, l.n); };
  return {
    nap: canh => { c = canh; for (const k in lo) { const d = canh[k] || []; lo[k].n = d.length / P[cua[k]].buoc; gl.bindBuffer(gl.ARRAY_BUFFER, lo[k].b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); } },
    ve: u => { gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(true); ve1('hop', u); ve1('cau', u);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); ve1('kinh', u); ve1('day', u); if (!c.sang) ve1('cau', u, 3.2); ve1('hat', u); gl.depthMask(true); },
    bo: () => gl.getExtension('WEBGL_lose_context')?.loseContext(),
  };
};

'use strict';
/* Màn Văn phòng, bối cảnh nhiều tầng, phần tô (GLSL): vỏ tòa nhà, đường phố, cây, xe, nước, trời. Trong phòng vẫn tô bằng vp-to.js.
   Nắng có bóng đổ thật (bản đồ bóng), ánh trời từng đỉnh tính một lần trên card hình lúc mở, xem vp-toa-ve.js. */
(() => {
  const VP = window.VP;
  /* Chất liệu ngoài trời, nối tiếp VP.CL */
  Object.assign(VP.CL, { duong: 20, co: 21, nuoc: 22, xa: 23, bien: 24, da: 25, guong: 26, xe: 27, via: 28, mai: 29, tran: 30, tan: 31 });

  const TROI = `
uniform vec3 uNang, uTia, uDinhTroi, uChanTroi, uDat, uSuong; uniform vec4 uMay; uniform vec2 uXa;
/* Trời theo hướng nhìn. co = 1 thì có mây */
vec3 troi(vec3 d, float co){
  float y = max(d.y, 0.); vec3 c = mix(uChanTroi, uDinhTroi, pow(clamp(y * 1.35, 0., 1.), .62)); float s = max(dot(d, uTia), 0.); c += uNang * (.05 * pow(s, 6.) + .10 * pow(s, 40.));
  if (co > .5 && d.y > .015) { vec2 q = d.xz / (d.y + .16) * uMay.x + uMay.zw; float m = may(q) * .62 + may(q * 2.7 + 11.) * .38; m = smoothstep(.5, .78, m) * smoothstep(.015, .16, d.y) * uMay.y; c = mix(c, uSuong + uNang * .1 * pow(s, 3.), m); }
  return c;
}`;

  const TO = VP.TO.CHUNG + TROI + `
precision highp sampler2DShadow;
in vec3 P, N; in vec2 U, E; in vec3 C; in float TR; in vec4 B; flat in int CL; uniform sampler2DShadow uBong; uniform sampler2D uBien; uniform vec2 uRung; uniform vec4 uNha; out vec4 ra;
/* Bóng nắng mềm: bốn điểm quanh, xê dịch theo từng khung cộng dồn nên mép bóng mịn dần khi máy quay đứng yên */
float bong(){ vec3 q = B.xyz; if (q.x < .01 || q.y < .01 || q.x > .99 || q.y > .99) return 1.; float s = 0., r = .0009; for (int i = 0; i < 4; i++) { float a = float(i) * 1.571 + uRung.x * 6.283; s += texture(uBong, vec3(q.xy + vec2(cos(a), sin(a)) * r * (.45 + uRung.y), q.z - .0012)); } return s * .25; }
/* Tọa độ mét trên mặt phẳng theo hướng mặt */
vec2 matPhang(vec3 n){ vec3 a = abs(n); return a.y > .7 ? P.xz : a.x > a.z ? P.zy : P.xy; }
void main(){
  vec3 n = normalize(N), v = normalize(MAT - P), a = trai(C), phat = vec3(0.), r0 = vec3(.04); float nham = .75, xa = length(MAT - P), net = clamp(1.5 - xa / 90., .25, 1.); vec2 m = matPhang(n);
  if (CL == 31) { // tán lá: mỗi tấm là một chùm lá
    vec2 q = U * 2. - 1.; float h = bam(floor(P.xz * 3.7) + floor(P.y * 2.9)), d = 9.; for (int i = 0; i < 6; i++) { float g = float(i) * 1.047 + h * 6.; vec2 c = vec2(cos(g), sin(g)) * .52, e = q - c; e = vec2(e.x * cos(g) + e.y * sin(g), -e.x * sin(g) + e.y * cos(g)); d = min(d, length(e / vec2(.5, .23)) - 1.); } if (d > 0.) discard; a *= .72 + h * .5; a = mix(a, a * vec3(1.3, 1.2, .6), h * h * .5); nham = .8; if (dot(n, v) < -.2) n = -n; }
  else if (CL == 25) { vec2 q = vec2(m.x / 1.3 + floor(m.y / .46) * .5, m.y / .46), f = fract(q); float k = min(min(f.x, 1. - f.x) * 1.3, min(f.y, 1. - f.y) * .46); float s = bam(floor(q)); a *= .94 + s * .09 + (may(m * 1.4 + s * 9.) - .5) * .16; a *= mix(1., .72 + .28 * smoothstep(.004, .016, k), net); nham = .7; }
  else if (CL == 28) { vec2 q = P.xz / vec2(.9, .6); q.x += mod(floor(q.y), 2.) * .5; vec2 f = fract(q); float s = bam(floor(q)), k = min(min(f.x, 1. - f.x) * .9, min(f.y, 1. - f.y) * .6); a *= .9 + s * .13 + (may(P.xz * .9) - .5) * .16; a *= mix(1., .78 + .22 * smoothstep(.003, .012, k), net); nham = .55; }
  else if (CL == 20) { a *= .9 + (nhieu(P.xz * 34.) - .5) * .18 * net + (may(P.xz * .35) - .5) * .28; nham = .5; }
  else if (CL == 21) { a *= .72 + nhieu(P.xz * 9. + P.y * 7.) * .38 + (nhieu(P.xz * 41. + P.y * 33.) - .5) * .34 * net; nham = .95; }
  else if (CL == 3) { vec2 q = P.xz / 1.2, f = fract(q); float s = bam(floor(q)), k = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y)); float w = may(P.xz * 1.3 + s * 30. + may(P.xz * 2.4) * 1.6); a *= .93 + (w - .5) * .2; a *= mix(1., .75 + .25 * smoothstep(.002, .008, k), net); nham = .24; }
  else if (CL == 1) { vec2 q = n.y > .7 ? P.xz : vec2(m.y, m.x); float t = floor(q.y / .16), g = may(vec2(q.x * 1.6 + t * 5.3, q.y * 19.)); a *= .74 + g * .42 + bam(vec2(t, 4.)) * .16; a *= mix(1., .7 + .3 * smoothstep(.0, .05, min(fract(q.y / .16), 1. - fract(q.y / .16))), net); nham = .46; }
  else if (CL == 2 || CL == 4) { a *= .92 + (nhieu(m * 90.) - .5) * .2 * net; nham = .95; r0 = vec3(.015); }
  else if (CL == 5) { r0 = a * .85; a *= .32; nham = .3; }
  else if (CL == 6) { nham = .2; }
  else if (CL == 7) { a *= .8 + .4 * U.x; if (dot(n, v) < 0.) n = -n; nham = .6; }
  else if (CL == 8) { phat = a * 2.6; a *= .3; }
  else if (CL == 26) { r0 = vec3(.1); nham = .05; }
  else if (CL == 27) { nham = .08; r0 = vec3(.05); }
  else if (CL == 29) { vec2 q = vec2(m.x / .34 + mod(floor(m.y / .3), 2.) * .5, m.y / .3), f = fract(q); a *= .84 + bam(floor(q)) * .3; a *= mix(1., .7 + .3 * smoothstep(.0, .12, f.y), net); nham = .5; }
  else if (CL == 30) { vec2 q = abs(fract(P.xz / vec2(1.9, 1.7)) - .5) * vec2(1.9, 1.7); float d = length(q); phat = vec3(1.9, 1.62, 1.22) * smoothstep(.13, .1, d) + vec3(.3, .25, .18) * exp(-d * d * 7.); nham = .8; }
  else if (CL == 13) { float k = floor(U.x + .001); vec2 f = vec2(clamp(U.x - k, 0., 1.), U.y); if (k > 4.5) { float o = k - 5.; a = trai(texture(uAnh, vec2((mod(o, 8.) + .008 + f.x * .984) * .125, (1262. + floor(o / 8.) * 350. + f.y * 336.) / 2048.)).rgb); } }
  else if (CL == 24) { vec4 t = texture(uBien, U); if (t.a < .45) discard; a = trai(C); r0 = a * .8; nham = .3; phat = a * .22; }
  else if (CL == 23) { // nhà xa: lưới cửa sổ
    if (n.y < .5) { vec2 q = m / vec2(2.1, 3.5), f = fract(q), o = floor(q); float w = smoothstep(.1, .14, f.x) * smoothstep(.9, .86, f.x) * smoothstep(.2, .25, f.y) * smoothstep(.9, .85, f.y), s = bam(o + floor(C.r * 90.)); vec3 g = mix(uChanTroi * .34, uDinhTroi * .5, s * .6); a = mix(a, vec3(.02), w); phat = g * w * E.x + vec3(1.25, .92, .55) * w * step(1. - uXa.y, s) * .8; } }
  float sk = E.x, up = n.y * .5 + .5, sang = max(dot(n, uTia), 0.), bg = bong(); if (CL == 31 || CL == 7) { sang = sang * .75 + .2; sk = sk * .85 + .1; }
  vec3 l = mix(uDat * E.y, mix(uChanTroi, uDinhTroi, .35 + .3 * up) * sk, smoothstep(0., .9, up)); if (n.y < -.5) l = uDat * E.y; l += uNang * sang * bg; l += vec3(1.18, 1.04, .86) * TR;
  float f = pow(1. - max(dot(n, v), 0.), 5.); vec3 F = r0 + (max(vec3(1. - nham), r0) - r0) * f, r = reflect(-v, n); if (CL == 27 || CL == 26) r = normalize(r + (vec3(nhieu(P.xz * .8), 0., nhieu(P.zx * .8)) - .5) * .06);
  vec3 g = (r.y > 0. ? troi(r, nham < .3 ? 1. : 0.) : mix(uChanTroi * .5, uDat, .6)) * mix(sk, 1., .25); g += uNang * bg * pow(max(dot(r, uTia), 0.), 12. / (nham * nham + .02)) * (1. - nham) * 1.6; g = mix(g, vec3(1.1, .98, .82), TR * .8);
  vec3 c = a * l * (1. - F) + g * F + phat; if (CL != 31 && CL != 7) c += a * vec3(1.2, .86, .5) * uNha.w * smoothstep(9., 0., P.z) * step(0., P.z) * step(uNha.x - 3., P.x) * step(P.x, uNha.y + 3.) * smoothstep(5., 0., P.y) * .16;
  float s = smoothstep(uXa.x, uXa.x * 4.6, length(P.xz)); s = 1. - (1. - s) * (1. - s); vec3 h = -v; h.y = max(h.y, .0); c = mix(c, troi(normalize(h + vec3(0., .012, 0.)), 0.), min(.985, s)); ra = vec4(phim(c), 1.);
}`;

  VP.TOA = {
    dinh: `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in vec3 p; layout(location=1) in vec4 n; layout(location=2) in vec2 u; layout(location=3) in vec4 c;
uniform mat4 uVP, uBongM; uniform vec2 uLech; uniform vec3 uMat; uniform vec4 uDoi; uniform sampler2D uE; flat out vec3 MAT; out vec3 P, N; out vec2 U, E; out vec3 C; out float TR; out vec4 B; flat out int CL;
void main(){ float k = cos(uDoi.w), s = sin(uDoi.w); vec3 m = n.xyz / 127.; P = vec3(p.x * k + p.z * s, p.y, -p.x * s + p.z * k) + uDoi.xyz; N = vec3(m.x * k + m.z * s, m.y, -m.x * s + m.z * k); CL = int(n.w + .5); U = u; C = c.rgb; TR = c.a; MAT = uMat;
  E = texelFetch(uE, ivec2(gl_VertexID & 1023, gl_VertexID >> 10), 0).rg; B = uBongM * vec4(P + N * .05, 1.); gl_Position = uVP * vec4(P, 1.); gl_Position.xy += uLech * gl_Position.w; }`,
    to: TO,
    /* Kính mặt ngoài: chỉ ánh lên phần phản chiếu trời, nhìn thẳng thì trong */
    kinh: VP.TO.CHUNG + TROI + `
in vec3 P, N; in vec2 U, E; in vec3 C; in float TR; in vec4 B; flat in int CL; out vec4 ra;
void main(){ vec3 n = normalize(N), v = normalize(MAT - P); if (dot(n, v) < 0.) n = -n; float f = .045 + .955 * pow(1. - dot(n, v), 5.); vec3 c = troi(reflect(-v, n), 1.); float a = f * .8; ra = vec4(phim(c) * a + trai(C) * .02, a * .7 + .015); }`,
    /* Nước: sóng nhỏ chạy, soi trời và vệt đèn của mặt nhà */
    nuoc: VP.TO.CHUNG + TROI + `
in vec3 P, N; in vec2 U, E; in vec3 C; in float TR; in vec4 B; flat in int CL; uniform vec4 uNha; out vec4 ra;
void main(){ vec3 v = normalize(MAT - P); float xa = length(MAT - P), t = uGio * .16; vec2 q = P.xz; vec2 s = vec2(nhieu(q * vec2(.5, 1.5) + t * 2.) + nhieu(q * vec2(1.3, 3.1) - t * 3.1) * .6, nhieu(q * vec2(.7, 1.9) - t * 1.7 + 5.) + nhieu(q * vec2(1.7, 4.3) + t * 2.3) * .6) - .8; s /= 1. + xa / 70.; /* xa thì sóng dịu dần, khỏi lấm tấm */
  vec3 n = normalize(vec3(s.x * .05, 1., s.y * .085) + vec3(s.x, 0., s.y) * .02), r = reflect(-v, n); r.y = abs(r.y) + .16 + s.x * .1; r = normalize(r); float f = .03 + .97 * pow(1. - max(dot(n, v), 0.), 5.); f = mix(f, .55, smoothstep(.0, .5, 1. - v.y) * .8);
  vec3 g = troi(r, 1.); /* tia soi tới mặt nhà ở z = uNha.z thì thấy đèn từng tầng, nhòe theo sóng */ if (r.z < -.02) { float k = (uNha.z - P.z) / r.z; vec3 w = P + r * k; float tang = smoothstep(.12, .3, abs(fract(w.y / 3.4) - .02)); float trong = smoothstep(uNha.x - .6, uNha.x + .6, w.x) * smoothstep(uNha.y + .6, uNha.y - .6, w.x) * smoothstep(17.5, 13., w.y); g = mix(g, mix(vec3(.5, .45, .42), vec3(1.55, 1.12, .7), tang), trong * .72); }
  vec3 c = mix(trai(C) * (.35 + .5 * dot(uChanTroi, vec3(.333))), g, f); c += uNang * pow(max(dot(r, uTia), 0.), 260.) * 1.6; float x = smoothstep(uXa.x, uXa.x * 4.6, length(P.xz)); x = 1. - (1. - x) * (1. - x); vec3 h = -v; h.y = 0.; c = mix(c, troi(normalize(h + vec3(0., .012, 0.)), 0.), min(.985, x)); ra = vec4(phim(c), 1.); }`,
    /* Trời: vẽ sau cùng, chỉ những chỗ chưa có gì */
    dinhTroi: `#version 300 es
precision highp float; uniform vec3 uX, uY, uZ, uMat; uniform vec4 uGoc; out vec3 d; flat out vec3 MAT;
void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2. - 1.; MAT = uMat; d = uX * (p.x - uGoc.z) * uGoc.x + uY * (p.y - uGoc.w) * uGoc.y - uZ; gl_Position = vec4(p, 1., 1.); }`,
    troi: VP.TO.CHUNG + TROI + `
in vec3 d; out vec4 ra; void main(){ vec3 q = normalize(d); if (q.y < .012) q = normalize(vec3(q.x, .012, q.z)); ra = vec4(phim(troi(q, 1.)), 1.); }`,
    dinhSau: `#version 300 es
precision highp float; layout(location=0) in vec3 p; uniform mat4 uVP; void main(){ gl_Position = uVP * vec4(p, 1.); }`,
    sau: `#version 300 es
precision highp float; void main(){}`,
    /* Ánh trời từng đỉnh: mỗi đỉnh là một điểm ảnh, đếm xem bao nhiêu hướng trời không bị che */
    dinhE: `#version 300 es
precision highp float; layout(location=0) in vec3 p; layout(location=1) in vec4 n; uniform vec2 uCo; flat out vec3 P, N; void main(){ P = p; N = n.xyz / 127.; gl_PointSize = 1.; gl_Position = vec4((vec2(gl_VertexID & 1023, gl_VertexID >> 10) + .5) / uCo * 2. - 1., 0., 1.); }`,
    e: n => `#version 300 es
precision highp float; precision highp sampler2DArrayShadow; flat in vec3 P, N; uniform sampler2DArrayShadow uLop; uniform mat4 uM[${n}]; uniform vec3 uH[${n}]; out vec4 ra;
void main(){ vec3 q = P + N * .09; vec4 s = vec4(0.); for (int i = 0; i < ${n}; i++) { vec4 c = uM[i] * vec4(q, 1.); float t = c.x < 0. || c.y < 0. || c.x > 1. || c.y > 1. ? 1. : texture(uLop, vec4(c.xy, float(i), c.z - .004)); float k = max(0., dot(N, uH[i])); s += vec4(t * k, k, t, 1.); }
  float g = s.z / s.w; ra = vec4(s.y > .05 ? s.x / s.y : g, g, 0., 1.); }`,
  };
})();

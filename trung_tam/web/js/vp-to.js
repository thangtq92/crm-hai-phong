'use strict';
/* Màn Văn phòng, phần 4: cách tô vật liệu (GLSL). Ánh sáng tới đã tính trước, ở đây chỉ thêm vân gỗ, thảm, gạch, phản chiếu đèn trần và nén sáng như máy ảnh. */
(() => {
  const VP = window.VP;
  const CHUNG = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uSan, uDen, uAnh; uniform float uGio; flat in vec3 MAT; /* mắt nhìn, tính theo hệ của phòng */
const vec2 NHA = vec2(32., 20.); const float TRAN = 2.75;
float bam(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float nhieu(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(bam(i), bam(i + vec2(1, 0)), f.x), mix(bam(i + vec2(0, 1)), bam(i + vec2(1, 1)), f.x), f.y); }
float may(vec2 p){ return nhieu(p) * .55 + nhieu(p * 2.13 + 7.) * .29 + nhieu(p * 4.41 + 3.) * .16; }
vec3 giai(vec3 c){ return c * c * 6.; }
vec3 trai(vec3 c){ return pow(c, vec3(2.2)); }
/* Môi trường phản chiếu: trần có đèn, ngoài cửa là trời. nham 0 bóng gương, 1 mờ hẳn */
vec3 moi(vec3 p, vec3 r, float nham){
  float t = r.y > .02 ? (TRAN - p.y) / r.y : 60.; vec2 q = (p.xz + r.xz * t) / NHA; float trong = smoothstep(-.03, .03, min(min(q.x, 1. - q.x), min(q.y, 1. - q.y)));
  vec3 tran = vec3(.42) + textureLod(uDen, q, nham * 6.).r * vec3(8.6, 8.1, 7.3), troi = mix(vec3(.55, .56, .58), vec3(1.7, 2., 2.45), smoothstep(-.05, .25, r.y)); return mix(troi, tran, trong);
}
/* Nén sáng kiểu phim, giữ màu ở vùng sáng */
vec3 phim(vec3 c){ c *= 1.18; vec3 a = c * (c * 2.51 + .03) / (c * (c * 2.43 + .59) + .14); float l = dot(a, vec3(.2126, .7152, .0722)); a = mix(vec3(l), a, 1.06); return pow(clamp(a, 0., 1.), vec3(1. / 2.2)); }
`;
  const DOI = `/* Dời phòng: mỗi phòng hai ô, ô đầu là (x, y, z, góc), ô sau là (cao trần, 0, 0, 0). Bối cảnh một mặt bằng thì mọi ô bằng 0 */
uniform vec4 uDoi[32];
vec3 raNgoai(vec3 p, int k){ vec4 d = uDoi[k * 2]; float c = cos(d.w), s = sin(d.w), h = uDoi[k * 2 + 1].x; if (h > 0. && p.y > 2.15) p.y = 2.15 + min(1., (p.y - 2.15) * 4.) * (h - 2.15); return vec3(p.x * c + p.z * s + d.x, p.y + d.y, -p.x * s + p.z * c + d.z); }
vec3 vaoPhong(vec3 w, int k){ vec4 d = uDoi[k * 2]; float c = cos(d.w), s = sin(d.w); w -= d.xyz; return vec3(w.x * c - w.z * s, w.y, w.x * s + w.z * c); }
`;
  VP.TO = {
    CHUNG, DOI,
    dinhCanh: `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
${DOI}layout(location=0) in vec3 p; layout(location=1) in vec4 n; layout(location=2) in vec2 u; layout(location=3) in vec4 c; layout(location=4) in float o;
uniform vec3 uMat; flat out vec3 MAT; uniform mat4 uVP; uniform vec2 uLech; uniform sampler2D uDinh, uBat;
out vec3 P, N, E; out vec2 U; out vec3 C; flat out int CL; flat out float BAT; flat out float SO;
void main(){ P = p; N = n.xyz / 127.; CL = int(n.w + .5); U = u; C = c.rgb; E = texelFetch(uDinh, ivec2(gl_VertexID & 1023, gl_VertexID >> 10), 0).rgb; E = E * E * 6.; int s = int(c.a * 255. + .5); SO = float(s); BAT = s == 255 ? 1. : texelFetch(uBat, ivec2(s, 0), 0).r; int k = int(o + .5); MAT = vaoPhong(uMat, k); gl_Position = uDoi[k * 2].y < -900. ? vec4(2., 2., 2., 1.) : uVP * vec4(raNgoai(p, k), 1.); gl_Position.xy += uLech * gl_Position.w; }`,
    canh: CHUNG + `
in vec3 P, N, E; in vec2 U; in vec3 C; flat in int CL; flat in float BAT; flat in float SO; out vec4 ra;
void main(){
  vec3 n = normalize(N), v = normalize(MAT - P), a = trai(C), e = E, r0 = vec3(.04), phat = vec3(0.); float nham = .6, bongDo = 1.; bool san = P.y < .02 && n.y > .9;
  if (!gl_FrontFacing && CL != 7) n = n; float xa = length(MAT - P), min_ = clamp(1.4 - xa / 34., .25, 1.);
  if (san && P.x > 0. && P.z > 0. && P.x < NHA.x && P.z < NHA.y) e = giai(texture(uSan, P.xz / NHA).rgb);
  if (CL == 1) { // gỗ
    vec2 q = U; if (san) { q = P.zx; float h = floor(q.y / .15); q.x += bam(vec2(h, 3.)) * 1.6; float t = floor(q.x / 1.5), s = bam(vec2(h, t)); a *= .8 + s * .38; vec2 k = vec2(fract(q.x / 1.5) * 1.5, fract(q.y / .15) * .15); float m = min(min(k.x, 1.5 - k.x), min(k.y, .15 - k.y)); a *= mix(1., smoothstep(0., .004, m) * .45 + .55, min_); q += s * 9.; }
    float g = may(vec2(q.x * 2.2, q.y * 26.)), w = sin((q.y * 34. + may(vec2(q.x * 1.3, q.y * 5.)) * 9.)) * .5 + .5; a *= mix(1., .72 + g * .46 + w * .1, .85); a = mix(a, a * vec3(1.04, .97, .9), g); nham = san ? .3 : .38;
  } else if (CL == 2) { // thảm
    vec2 q = P.xz, o = floor(q / .5); float s = bam(o), huong = mod(o.x + o.y, 2.); vec2 f = huong > .5 ? q.yx : q; float soi = nhieu(f * vec2(420., 90.)) * .5 + nhieu(q * 150.) * .5; a *= .86 + s * .1 + (soi - .5) * .42 * min_ + (nhieu(q * 9.) - .5) * .08; a *= mix(1., .9, huong); vec2 k = abs(fract(q / .5) - .5); a *= 1. - .14 * min_ * smoothstep(.492, .499, max(k.x, k.y)); nham = 1.; r0 = vec3(.012);
  } else if (CL == 3) { // đá lát
    vec2 q = P.xz / .8, o = floor(q), f = fract(q); float s = bam(o), m = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y)); float van_ = may(q * 1.7 + s * 30. + may(q * 3.1) * 1.4); a *= .9 + s * .06 + (van_ - .5) * .22 + (nhieu(P.xz * 130.) - .5) * .05 * min_; a *= mix(1., .7 + .3 * smoothstep(.001, .005, m), min_); nham = .2 + van_ * .12; r0 = vec3(.045);
  } else if (CL == 4) { float w = sin(U.x * 900.) * sin(U.y * 900.); a *= .93 + (nhieu(U * 260.) - .5) * .3 * min_ + w * .03 * min_ + (may(U * 7.) - .5) * .12; nham = .95; r0 = vec3(.02); float vien = pow(1. - max(dot(n, v), 0.), 3.); a += vien * .05; }
  else if (CL == 5) { r0 = mix(vec3(.05), a, .75); a *= .45; nham = .32 + nhieu(U * vec2(8., 400.)) * .08; }
  else if (CL == 6) { nham = .16; r0 = vec3(.05); }
  else if (CL == 7) { float g = abs(U.y - .5); a *= .78 + .3 * smoothstep(0., .05, g) + (nhieu(vec2(U.x * 30., g * 14. + U.x * 12.)) - .5) * .25; a = mix(a, a * vec3(1.25, 1.18, .6), U.x * .3); nham = .42; }
  else if (CL == 8) { phat = a * 5.5; a *= .3; }
  else if (CL == 9) { vec3 m = trai(texture(uAnh, U * vec2(1., .421875)).rgb); vec2 k = fract(U * vec2(4., 3.)); float song = SO < 254. ? .94 + .06 * sin(uGio * .7 + SO * 2.3) : 1.; float con = SO < 254. ? step(.5, fract(uGio * .9 + SO * .37)) * step(abs(k.x - .34 - fract(floor(uGio * 3.1 + SO * 7.) * .031) * .4), .006) * step(abs(k.y - .63), .025) : 0.; phat = (m * 1.75 * song + con) * BAT; a = vec3(.012); nham = .14; r0 = vec3(.045); }
  else if (CL == 10) { vec2 f = fract(U), o = floor(U); float m = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y)); a = mix(a * .35, a * (1.5 + bam(o) * .3), smoothstep(.06, .14, m)); a = mix(a, vec3(.5), step(length(f - .42), .12) * .5); nham = .5; }
  else if (CL == 11) { a *= .94 + (nhieu(U * 90.) - .5) * .14; nham = .8; }
  else if (CL == 13) { float k = floor(U.x + .001); vec2 f = vec2(clamp(U.x - k, 0., 1.), U.y); if (k < .5) { vec4 t = texture(uAnh, vec2(f.x * .5, .4297 + f.y * .1768)); if (t.a < .45) discard; a = trai(t.rgb / max(t.a, .01) * min(1., t.a + .3)); nham = .35; } else if (k > 4.5) { float o = k - 5.; a = trai(texture(uAnh, vec2((mod(o, 8.) + .008 + f.x * .984) * .125, (1262. + floor(o / 8.) * 350. + f.y * 336.) / 2048.)).rgb); nham = .5; } else { a = trai(texture(uAnh, vec2(.5 + (k - 1. + f.x) * .125, .4297 + f.y * .1661)).rgb); nham = .3; } }
  else if (CL == 14) { float h = bam(vec2(U.x, 2.)); phat = a * (1.2 + 5. * step(.35 + h * .3, fract(uGio * (.4 + h * 1.6) + h * 9.))); a *= .2; }
  else { a *= .97 + (may((P.xz + P.y) * 5.) - .5) * .05 + (nhieu(U * 240.) - .5) * .03 * min_; nham = .72; }
  float sang = dot(e, vec3(.3333)); vec3 r = reflect(-v, n); if (CL == 3 || CL == 1 && san) r = normalize(r + (vec3(nhieu(P.xz * 7.), 0., nhieu(P.zx * 7. + 9.)) - .5) * .035);
  float f = pow(1. - max(dot(n, v), 0.), 5.); vec3 F = r0 + (max(vec3(1. - nham), r0) - r0) * f; vec3 g = moi(P, r, nham) * F * smoothstep(0., .5, sang + .04) * (r.y < 0. ? .45 : 1.);
  if (P.y > 2.39 && n.y > .9) { a = vec3(.86, .87, .88); e = max(e, vec3(.8)); }
  vec3 c = a * e * (1. - F) + g + phat; ra = vec4(phim(c), 1.);
}`,
    /* Kính: chỉ ánh lên phần phản chiếu */
    kinh: CHUNG + `
in vec3 P, N, E; in vec2 U; in vec3 C; flat in int CL; flat in float BAT; flat in float SO; out vec4 ra;
void main(){ vec3 n = normalize(N), v = normalize(MAT - P); if (dot(n, v) < 0.) n = -n; float f = .05 + .95 * pow(1. - dot(n, v), 5.); vec3 r = reflect(-v, n), c = moi(P, r, .12) * f; float a = .035 + f * .35; ra = vec4(phim(c * 1.1 + vec3(.012, .02, .022)) * min(1., a + dot(c, vec3(.25))), a); }`,
    dinhTam: `#version 300 es
void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2. - 1., 0., 1.); }`,
    chep: `#version 300 es
precision highp float; uniform sampler2D uA; out vec4 ra; void main(){ ra = texelFetch(uA, ivec2(gl_FragCoord.xy), 0); }`,
    hien: `#version 300 es
precision highp float; precision highp sampler2D; uniform sampler2D uA, uS; uniform vec2 uCo; out vec4 ra;
void main(){ vec2 q = gl_FragCoord.xy / uCo; ra = texture(uA, q); gl_FragDepth = texture(uS, q).r; if (ra.a < .01) discard; }`,
    dinhBong: `#version 300 es
precision highp float; layout(location=0) in vec4 o; layout(location=1) in vec4 d; uniform mat4 uVP; out vec2 q; out float m;
void main(){ q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; vec2 k = q * d.xy; float c = cos(o.w), s = sin(o.w); m = d.z; gl_Position = uVP * vec4(o.x + k.x * c + k.y * s, o.y, o.z - k.x * s + k.y * c, 1.); gl_Position.z -= .0004 * gl_Position.w; }`,
    bong: `#version 300 es
precision highp float; in vec2 q; in float m; out vec4 ra; void main(){ float d = length(q); ra = vec4(0., 0., 0., m * pow(max(0., 1. - d), 1.6)); }`,
  };
})();

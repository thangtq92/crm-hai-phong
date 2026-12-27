'use strict';
/* Màn Văn phòng, phần 7: các dáng làm việc và cách vẽ nhân vật (đồ công sở: vest, sơ mi, quần âu, chân váy bút chì). */
(() => {
  const VP = window.VP, S = Math.sin, m2 = x => x * x * (3 - 2 * x), kep = x => Math.max(0, Math.min(1, x)), NHIP = VP.NHIP = 1.16; // mét đi được trong một chu kỳ hai bước
  const dung = (g, h) => { const l = S(g * .55 + h) * .5 + .5; return [(l - .5) * .035, .932, 0, 0, 0, S(g * 1.5 + h) * .008, S(g * .3 + h) * .05, (l - .5) * -.03, 0, S(g * .23 + h * 3) * .3, 0, -.235, .905, -.05, .235, .905, -.05, -.1, .085, .015, .11, .085, -.02, .1, 0, 0]; };
  const ngoi = (g, h, s) => { const y = .55 / s + .04; return [0, y, .03, .03, 0, -.05 + S(g * 1.4 + h) * .008, S(g * .21 + h) * .04, 0, -.1 + S(g * .17 + h * 2) * .05, S(g * .27 + h * 5) * .16, 0, -.14, .815 / s, -.37, .14, .815 / s, -.37, -.12, .085, -.36, .13, .085, -.4, .1, 0, 0]; };
  /* Mỗi dáng: (giờ, hạt riêng của người, tỉ lệ người, thêm) -> 26 số: hông x y z, nghiêng, xoay; lưng 3; đầu 3; tay trái 3, tay phải 3; chân trái 3, chân phải 3; cổ tay; mũi chân 2 */
  const DANG = VP.DANG = {
    dung,
    /* p: pha bước, A: độ dài bước so với đi bình thường (lúc bắt đầu, lúc dừng, lúc rẽ thì bước ngắn lại) */
    di(g, h, s, p, A = 1) {
      const a = [0, 0, 0, 0, 0, -.045, 0, 0, .03, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .15, 0, 0], F = NHIP * .58 / 2 * A, k = p * Math.PI * 2; a[0] = S(k) * .014; a[1] = .93 - .018 * A + Math.cos(k * 2 + .5) * -.016 * A; a[4] = S(k + 1.2) * .07 * A; a[7] = S(k) * -.02 * A; a[8] = .02; a[5] -= .02 * A; a[6] = -a[4] * 2.1; a[9] = -a[4] - a[6] * .8;
      for (const i of [0, 1]) { const q = (p + i * .5) % 1, o = 17 + i * 3, d = i ? 1 : -1; a[o] = d * .082; if (q < .58) { const u = q / .58; a[o + 2] = -F + 2 * F * u; a[o + 1] = .085 + .055 * m2(kep((u - .72) / .28)); a[24 + i] = .32 * A * (1 - kep(u / .16)) - .55 * m2(kep((u - .68) / .32)) * A; } else { const u = (q - .58) / .42; a[o + 2] = F - 2 * F * m2(u); a[o + 1] = .085 + .055 * (1 - u) + (.035 + .04 * A) * S(u * Math.PI); a[24 + i] = (-.55 * (1 - kep(u * 1.9)) + .32 * m2(kep((u - .6) / .4))) * A; }
        const t = 11 + i * 3, w = Math.cos(k + (i ? 0 : Math.PI)) * A; a[t] = d * (.235 - Math.abs(w) * .02); a[t + 1] = .915 + Math.max(0, w) * .07; a[t + 2] = -.03 - w * .2; } return a;
    },
    go(g, h, s) { const a = ngoi(g, h, s), n = S(g * .31 + h * 7) > -.55 ? 1 : 0; for (const i of [0, 3]) { a[11 + i] += S(g * 3.1 + h + i) * .012; a[12 + i] += Math.max(0, S(g * (13 + i) + h)) * .012 * n; a[13 + i] += S(g * 2.3 + i + h) * .008; } if (S(g * .19 + h * 3) > .35) { a[14] = .3; a[16] = -.36 + S(g * 1.7) * .012; } return a; },
    nghe(g, h, s) { const a = ngoi(g, h, s); a[5] = .04; a[8] = 0; a[9] *= 2.4; a[12] = a[15] = .8 / s; a[11] = -.09; a[14] = .1; a[13] = a[16] = -.31; return a; },
    hop(g, h, s) { const a = DANG.nghe(g, h, s), w = m2(kep(S(g * .8 + h) * 1.4)); a[5] = -.03; a[14] = .1 + w * .14; a[15] += w * (.2 + S(g * 3.4) * .035); a[16] -= w * .06; a[23] = .1 + w * .5; a[10] = S(g * 1.1 + h) * .03; return a; },
    goi(g, h, s) { const a = ngoi(g, h, s); a[5] = .03; a[14] = .135; a[15] = a[1] + .575; a[16] = -.06; a[23] = .2; a[10] = -.1; a[8] = .02; a[9] = S(g * .4 + h) * .3; a[11] = -.2; a[13] = -.36; return a; },
    noi(g, h, s) { const a = dung(g, h), w = m2(kep(S(g * .9 + h) + .25)); a[14] = .235 - w * .05; a[15] = .91 + w * (.22 + S(g * 3.1 + h) * .04); a[16] = -.05 - w * .27; a[23] = .1 + w * .5; a[11] = -.2; a[12] = 1.02; a[13] = -.2; a[9] *= .4; a[8] = S(g * 2.2 + h) * .035; return a; },
    trinh(g, h, s) { const a = DANG.noi(g, h, s), w = m2(kep(S(g * .45 + h) * 2)); a[14] += w * .22; a[15] += w * .2; a[16] -= w * .02; a[6] = w * -.25; return a; },
    uong(g, h, s) { const a = dung(g, h), w = m2(kep(S(g * .5 + h) * 3 - 1.7)); a[14] = .16 - w * .08; a[15] = 1.12 + w * .33; a[16] = -.27 + w * .06; a[8] = w * .16; return a; },
    dong(g, h, s) { const a = dung(g, h), t = g * 1.3 + h; a[5] = -.2; a[8] = -.22; a[9] *= .3; a[11] = -.2 + S(t) * .06; a[12] = a[15] = 1.02 / s; a[13] = -.38 + S(t * .7) * .05; a[14] = .2 + S(t * 1.2 + 1) * .08; a[16] = -.4 + S(t * .9) * .06; return a; },
    quay(g, h, s) { const a = dung(g, h); a[5] = -.1; a[8] = -.03; a[9] = 0; a[11] = -.09; a[12] = 1.22; a[13] = -.3; a[14] = .1; a[15] = 1.2; a[16] = -.33; return a; },
  };
  const DINH = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in vec4 p; layout(location=1) in vec4 n; layout(location=2) in uvec4 b; uniform mat4 uVP; uniform sampler2D uX; uniform int uDau;
out vec3 P, N, G; flat out vec4 A, Q, T, D; out float AO; flat out int V, NH;
void main(){ int h = gl_InstanceID + uDau; vec4 a[3], c[3]; for (int i = 0; i < 3; i++) { a[i] = texelFetch(uX, ivec2(int(b.x) * 3 + i, h), 0); c[i] = texelFetch(uX, ivec2(int(b.y) * 3 + i, h), 0); }
  vec4 q = vec4(b.w == 5u ? vec3(0., 1.52, 0.) + (p.xyz - vec3(0., 1.52, 0.)) * (1. + .09 * smoothstep(1.5, 1.56, p.y)) : p.xyz, 1.); vec3 x = mix(vec3(dot(a[0], q), dot(a[1], q), dot(a[2], q)), vec3(dot(c[0], q), dot(c[1], q), dot(c[2], q)), p.w), m = n.xyz / 127., y = mix(vec3(dot(a[0].xyz, m), dot(a[1].xyz, m), dot(a[2].xyz, m)), vec3(dot(c[0].xyz, m), dot(c[1].xyz, m), dot(c[2].xyz, m)), p.w);
  vec4 o = texelFetch(uX, ivec2(51, h), 0); A = texelFetch(uX, ivec2(52, h), 0); Q = texelFetch(uX, ivec2(53, h), 0); T = texelFetch(uX, ivec2(54, h), 0); D = texelFetch(uX, ivec2(55, h), 0); float s = sin(o.w), k = cos(o.w); x *= T.w; P = vec3(o.x + x.x * k + x.z * s, o.y + x.y, o.z - x.x * s + x.z * k); N = vec3(y.x * k + y.z * s, y.y, -y.x * s + y.z * k); G = p.xyz; AO = n.w / 127.; V = int(b.z); NH = int(b.w); gl_Position = uVP * vec4(P, 1.); }`;
  /* A: màu áo, w = loại đồng phục (VP.TEN_DO ở vp-nhan-dien.js). Q: quần, w = 1 nữ. T: tóc, w = tỉ lệ. D: da.
     Người quay về -z nên ngực trái (ghim cài, logo) là x âm */
  const TO = VP.TO.CHUNG + `
in vec3 P, N, G; flat in vec4 A, Q, T, D; in float AO; flat in int V, NH; out vec4 ra;
float khoang(vec2 a, vec2 r){ return length(a / r); }
float el(vec3 p, vec3 c, vec3 r){ vec3 q = (p - c) / r; float l = length(q); return l * (l - 1.) / max(length(q / r), 1e-4); }
float tr(float a, float b, float k){ float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float dn(vec3 p, vec3 a, vec3 b, float ra, float rb, float f){ p.z /= f; a.z /= f; b.z /= f; vec3 d = b - a, e = p - a; float t = clamp(dot(e, d) / dot(d, d), 0., 1.); return (length(e - d * t) - mix(ra, rb, t)) * min(1., (f + 1.) * .5); }
float toc(vec3 p, float kieu){ float t; if (kieu < .5) { t = tr(el(p, vec3(0., 1.642, .021), vec3(.08, .09, .094)), el(p, vec3(.012, 1.708, -.036), vec3(.06, .027, .05)), .035); t = -tr(-t, el(p, vec3(0., 1.584, -.105), vec3(.09, .096, .1)), .008); return max(t, 1.6 - p.y + max(0., -p.z) * .55 - max(0., p.z - .02) * .7); }
  t = el(p, vec3(0., 1.642, .02), vec3(.088, .098, .101)); if (kieu < 1.5) { t = tr(t, dn(p, vec3(0., 1.62, .062), vec3(0., 1.36, .092), .074, .055, .62), .04); t = tr(t, dn(vec3(abs(p.x), p.yz), vec3(.074, 1.63, .02), vec3(.088, 1.4, .02), .026, .02, 1.), .03); } else t = tr(t, el(p, vec3(0., 1.7, .092), vec3(.042, .04, .038)), .012);
  t = -tr(-t, el(p, vec3(.008, 1.582, -.105), vec3(.08, .102, .096)), .008); return kieu > 1.5 ? max(t, 1.565 - p.y - max(0., p.z) * .9) : t; }
void main(){
  vec3 n = normalize(N), v = normalize(uMat - P), a; float nham = .85, x = abs(G.x), y = G.y, truoc = step(G.z, .0); int k = V, loai = int(A.w + .5); float nu = min(Q.w, 1.); vec3 r0 = vec3(.03); vec2 lg = vec2((-.036 - G.x) / .092, (1.292 - y) / .0245);
  float px = fwidth(G.x) + fwidth(G.y) * .3, mep = 1.; /* cỡ một điểm ảnh, để viền tóc và ve áo mịn */ bool tay = NH == 1 || NH == 2; if (NH == 5) { float tc = toc(G, Q.w) - .0032; k = tc < 0. ? 5 : 0; mep = smoothstep(0., px * 1.6, tc); if (k == 0 && y < 1.5) discard; } // cổ đã có ở thân
  /* Mép cổ, gấu tay, gấu áo tính bằng công thức nên thẳng nét, không theo răng cưa của lưới */
  if (NH == 0) { float co = (loai == 0 ? 1.478 : loai == 2 ? 1.492 : loai == 1 ? 1.462 : 1.45) + min(G.z, .03) * .35; k = y > co && x < (loai == 1 ? .064 : .085) ? 0 : y > (loai == 0 ? 1. : .88) ? 1 : 3; }
  if (NH > 2 && k == 3 && loai > 0 && y > .87) k = 1; if (tay) k = y < (loai == 3 ? 1.215 : .872) ? 0 : 1;
  if (k == 1) { a = A.rgb; float vai = 0.;
    if (loai == 1) { if (NH == 0 && truoc > .5) { float ho = (y - 1.13) * (nu > .5 ? .24 : .27), g; if (x < ho && y > 1.13) { a = vec3(.84); if (nu > .5 ? length(vec2(x, (y - 1.475) * .8)) < .05 : x < (y - 1.375) * .42) k = 0; else if (nu < .5) a *= 1. - .22 * smoothstep(.0025, .0, abs(x - max((y - 1.375) * .42, .0))); }
        else if (y > 1.13) { float ve = x - ho, rv = mix(.014, .05, smoothstep(1.13, 1.35, y)) * step(y, 1.4 + x * .3), khac = abs(y - 1.338 - (x - .07) * .55); a *= ve < rv ? 1.3 : 1.; a *= 1. - .6 * smoothstep(.0045, .0, abs(ve - rv - .001)); if (ve > .018 && ve < rv) a *= 1. - .65 * smoothstep(.003, .001, khac); if (G.x < -.092 && G.x > -.135) { float tui = y - 1.268 + (G.x + .11) * .12; a *= 1. - .5 * smoothstep(.006, .004, abs(tui)); if (tui > .003 && tui < .013 + .004 * sin(G.x * 260.)) a = vec3(.82); } a = mix(vec3(.84), a, smoothstep(0., px * 1.4, ve)); } else { a *= 1. - .5 * smoothstep(.0035, .0, x); a *= 1. - .45 * smoothstep(.0035, .001, abs(y - .985 + (x - .1) * .1)) * step(.068, x) * step(x, .128); }
        g = nu > .5 ? abs(y - 1.075) : min(abs(y - 1.095), abs(y - .995)); if (y < 1.13) a = mix(a, a * .35 + .035, smoothstep(.0095, .0065, length(vec2(G.x - .014, g))));
        vec2 gh = vec2(G.x + .058, y - 1.302); float gr = length(gh); if (gr < .0125) { float tia = gh.y > 0. ? .72 + .28 * cos(atan(gh.x, gh.y) * 9.) : .75 + .25 * sin(gh.y * 1400.); a = vec3(.72, .44, .10) * tia; r0 = vec3(.5, .3, .08); nham = .25; } }
      if (tay && y < .892) a = vec3(.84); }
    else if (loai == 0) { if (NH == 0 && truoc > .5) { float cu = length(vec2(G.x, fract((y - 1.) / .075) * .075 - .037)); a *= 1. - .16 * smoothstep(.013, .011, x); a = mix(a, a * .72, smoothstep(.0055, .004, cu)); float h = x - (y - 1.4) * .5; if (h < 0.) k = 0; else if (y > 1.4 && h < .007) a = vec3(.0085, .024, .062); } if (tay && y < .9) a *= .9; }
    else if (loai == 2) { vai = smoothstep(.0015, -.0015, 1.345 - y - x * .10); a = mix(a, vec3(.079, .366, 1.) * .8, vai * (NH == 0 && y > 1.448 ? 0. : 1.)); a *= 1. - .5 * smoothstep(.004, .0, abs(1.345 - y - x * .10)); if (NH == 0 && truoc > .5) { a = mix(a, a * .35, smoothstep(.006, .004, x)); if (length(vec2(x, (y - 1.4) * .4)) < .0055) { a = vec3(.72, .44, .10); r0 = vec3(.5, .3, .08); nham = .3; } } if (tay && y < .905) a *= .7; }
    else { if (NH == 0 && truoc > .5 && length(vec2(x, (y - 1.468) * .8)) < .05) k = 0; if (tay && y < 1.222) a *= .75; }
    if (loai != 1 && k == 1 && NH == 0 && truoc > .5 && lg.x > 0. && lg.x < 1. && lg.y > 0. && lg.y < 1.) { vec4 t = loai == 0 ? texture(uAnh, vec2(22. + lg.x * 980., 930. + lg.y * 261.) / 2048.) : texture(uAnh, vec2(22. + lg.x * 292., 1964. + lg.y * 78.) / 2048.); a = mix(a, trai(t.rgb / max(t.a, .02)), t.a); }
    float nhan = (nhieu(vec2(G.x * 24. + y * 9., y * 26.)) - .5) + (nhieu(vec2(G.x * 50., y * 34. + G.z * 40.)) - .5) * .5; float khuyu = NH > 0 && NH < 3 ? smoothstep(.13, .02, abs(y - 1.13)) : smoothstep(.12, .0, abs(y - 1.1)); n = normalize(n + vec3(nhan, nhan * .7, nhan) * (.05 + khuyu * .17)); a *= .97 + (nhieu(G.xy * 420.) - .5) * .06; nham = max(nham, .8) * step(r0.r, .2) + .3 * step(.2, r0.r); }
  if (k == 3) { a = Q.rgb; float nh = nhieu(vec2(G.x * 40., y * 13.)) - .5; n = normalize(n + vec3(nh, 0., nh) * .14); a *= .97 + (nhieu(G.xy * 380.) - .5) * .05; if (NH == 0 && y > .975 && y < 1.001 && loai == 0) a = vec3(.02); }
  if (k == 4) { a = nu > .5 ? vec3(.03, .025, .025) : vec3(.035, .022, .015); nham = .22; r0 = vec3(.05); }
  if (k == 0) { a = D.rgb; nham = .5; if (NH == 0 || tay) r0 = vec3(.03); if (NH == 5) { vec2 f = vec2(x, y); if (G.z < -.03) {
        float mat = khoang(f - vec2(.031, 1.617), vec2(.0142, .0058)), trong_ = khoang(f - vec2(.031, 1.6175), vec2(.0064)); a = mix(a, a * vec3(.96, .8, .76), .5 * smoothstep(1.9, 1., khoang(f - vec2(.031, 1.62), vec2(.017, .011)))); if (mat < 1.) { a = mix(vec3(.6, .57, .55), vec3(.035, .02, .014), smoothstep(1.1, .85, trong_)); nham = .1; if (length(f - vec2(.0293, 1.6195)) < .0016) a = vec3(1.6); } a = mix(a, vec3(.03, .02, .018), smoothstep(.0021, .0009, abs(y - 1.6245 + (x - .031) * (x - .031) * 14.)) * step(abs(x - .031), .0155) * .9);
        float may_ = abs(y - (1.6405 - pow(x - .036, 2.) * 9.)); a = mix(a, T.rgb * .8 + .01, smoothstep(.0042, .0016, may_) * smoothstep(.02, .015, abs(x - .033)) * .85); float moi_ = khoang(f - vec2(0., 1.5625), vec2(.021, .0072)); a = mix(a, nu > .5 ? vec3(.52, .1, .1) : vec3(.42, .17, .14), smoothstep(1.15, .8, moi_) * .85); a *= 1. - .5 * smoothstep(.0011, .0003, abs(y - 1.5625 - x * x * 7.)) * step(x, .019); a = mix(a, a * vec3(1.06, .84, .82), smoothstep(.022, .0, length(f - vec2(.046, 1.588))) * (nu > .5 ? .5 : .2)); a *= 1. - .35 * smoothstep(.0042, .0018, length(f - vec2(.006, 1.5835))); } a = mix(T.rgb * .8, a, mep); } }
  if (k == 5) { a = T.rgb; float g = atan(G.x, G.z + .02); float soi = nhieu(vec2(g * 34., y * 5.)) * .6 + nhieu(vec2(g * 90., y * 9.)) * .4; a *= .55 + soi * .95; n = normalize(n + vec3(cos(g), 0., -sin(g)) * (soi - .5) * .3); nham = .62; r0 = vec3(.03); }
  vec2 q = P.xz / NHA; vec3 e = giai(textureLod(uSan, q, 5.2).rgb), l = normalize(vec3(-.62, .5, -.35)); vec2 bongNang = (P.xz + l.xz / -l.y * (P.y - .02) * -1. * -1.) / NHA; vec3 nang = giai(textureLod(uSan, bongNang, 1.).rgb); float coNang = smoothstep(1.7, 2.6, nang.r);
  e = min(e, vec3(1.15)) * .75 + vec3(.24, .235, .23); float tren = n.y * .5 + .5; vec3 s = e * mix(.52, 1.28, tren) * AO; s += vec3(2.3, 1.95, 1.5) * coNang * max(0., dot(n, l)) * smoothstep(.35, .8, AO); s += e * .22 * max(0., dot(n, normalize(vec3(v.x, .2, v.z))));
  if (k == 0) { s += vec3(.13, .055, .04) * (1. - tren) * AO; vec3 mt = normalize(vec3(v.x, .35, v.z)); s = mix(s, vec3(dot(s, vec3(.333))) , .3) + e * vec3(1.05, 1., .96) * .2 * smoothstep(-.3, 1., dot(n, mt)) * mix(.55, 1., AO); } vec3 r = reflect(-v, n); float f = pow(1. - max(dot(n, v), k == 0 || k == 5 ? .3 : 0.), 5.); vec3 F = r0 + (max(vec3(1. - nham), r0) - r0) * f; vec3 c = a * s + moi(P, r, nham) * F * AO * (k == 1 || k == 3 ? .35 : k == 5 ? .3 : .8); if (k == 1 || k == 3) c += a * e * pow(1. - max(dot(n, v), 0.), 2.5) * .35;
  if (k == 5 || (k == 0 && a.r < 1.)) c = min(c, a * 1.55 + .02); /* chặn đốm chói ở viền tóc, viền má */ ra = vec4(phim(c), 1.); }`;
  const RONG = 56;
  VP.Doan = class { // cả nhóm người
    constructor(may, toiDa = 72) {
      const gl = may.gl; this.toiDa = toiDa; this.ct = may.lap(DINH, TO); this.du = new Float32Array(RONG * 4 * toiDa); this.tx = may.hoa(null, { rong: RONG, cao: toiDa, kieu: gl.RGBA32F, dang: gl.RGBA, so: gl.FLOAT });
      this.may = may; this.xa = [0, 1, 2].map(k => this.nap(k, 1.8)); }
    /* Lưới mịn chỉ dựng khi lại gần; nhìn xa dùng lưới thưa cho nhẹ */
    gan() { if (this.min || this._cho) return; this._cho = 1; const m = []; const b = k => { if (k > 2) { this.min = m; return; } m.push(this.nap(k, 1)); setTimeout(b, 60, k + 1); }; setTimeout(b, 30, 0); }
    nap(k, tho) { const may = this.may, gl = may.gl; const m = VP.lamNguoi(k, tho), va = gl.createVertexArray(); gl.bindVertexArray(va); const nap = (d, i, kieu, nguyen) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); nguyen ? gl.vertexAttribIPointer(i, 4, kieu, 0, 0) : gl.vertexAttribPointer(i, 4, kieu, false, 0, 0); }; nap(m.p, 0, gl.FLOAT); nap(m.n, 1, gl.BYTE); nap(m.b, 2, gl.UNSIGNED_BYTE, 1); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.i, gl.STATIC_DRAW); gl.bindVertexArray(null); return { va, n: m.i.length, X: m.X }; }
    /* ds: [{kieu, x, y, z, r, ti, dang: 26 số, ao, quan, toc, da, loai}] */
    ve(may, ds) {
      const gl = may.gl, d = this.du, M = may.may.d < 15 && this.min || this.xa, sap = [0, 1, 2].map(k => ds.filter(p => p.kieu === k)), het = sap.flat().slice(0, this.toiDa); if (!het.length) return;
      het.forEach((p, h) => { const o = h * RONG * 4; VP.khop(M[p.kieu].X, p.dang, this._o ||= new Float32Array(204)); d.set(this._o, o); d.set([p.x, p.y || 0, p.z, p.r, ...p.ao, p.loai, ...p.quan, p.kieu, ...p.toc, p.ti, ...p.da, 0], o + 204); });
      const c = this.ct; gl.useProgram(c.p); const gan = (n, t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(c.u[n], i); }; gan('uX', this.tx, 0); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, RONG, het.length, gl.RGBA, gl.FLOAT, d); gan('uSan', may.tx.uSan, 1); gan('uDen', may.tx.uDen, 2); gan('uAnh', may.tx.uAnh, 3); gl.uniformMatrix4fv(c.u.uVP, false, may.vp); gl.uniform3fv(c.u.uMat, may.mat);
      let dau = 0; sap.forEach((s, k) => { const n = Math.min(s.length, this.toiDa - dau); if (n > 0) { gl.uniform1i(c.u.uDau, dau); gl.bindVertexArray(M[k].va); gl.drawElementsInstanced(gl.TRIANGLES, M[k].n, gl.UNSIGNED_INT, 0, n); dau += n; } });
    }
  };
})();

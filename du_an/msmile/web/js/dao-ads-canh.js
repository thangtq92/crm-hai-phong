'use strict';
/* Phần vẽ của Bản đồ chiến dịch, viết thẳng bằng WebGL2, cùng cách làm với ban-do-canh.js. Chỉ tải khi mở màn (xem dao-ads.js).
   Mặt nước là y = 0, tức ROAS hòa vốn. Mỗi đảo 8 số: x, z, bán kính, độ cao đỉnh, mức màu (0 lỗ, 1 yếu, 2 đạt, 3 tốt), mờ, đang chọn, hạt ngẫu nhiên.
   DaoCanh(canvas) trả null nếu máy không có WebGL2 */
window.DaoCanh = function (cv) {
  const gl = cv.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  const TAN = Math.tan(Math.PI / 12), NEN = [.098, .196, .290], DAY = -1.9, SO = 64;
  const D0 = '#version 300 es\nprecision highp float;precision highp int;';
  // Màu nước tính theo điểm tia nhìn cắt mặt nước, nên phần đảo chìm và nền luôn liền một màu, không lộ viền
  const NUOC = `uniform vec3 mat,phai,len_,toi;uniform vec2 res,lech;uniform float t,xa;uniform sampler2D nh;
vec2 MN(){vec2 q=gl_FragCoord.xy/res*2.-1.-lech;vec3 d=phai*q.x*${TAN.toFixed(6)}*res.x/res.y+len_*q.y*${TAN.toFixed(6)}-toi;return (mat+d*(-mat.y/min(d.y,-.02))).xz;}
vec3 NC(vec2 p){float k=length(p-mat.xz)+mat.y;vec2 u=vec2(p.x*.8+p.y*.45,p.y*.8-p.x*.45);float a=texture(nh,u*vec2(.018,.060)+t*vec2(.010,.0016)).r,b=texture(nh,u*vec2(.09,.21)+t*vec2(.022,-.006)).g,m=texture(nh,p*.012+t*.0009).r;
vec3 c=mix(vec3(.060,.150,.232),vec3(.090,.205,.300),smoothstep(.25,.75,m));c+=vec3(.045,.110,.135)*smoothstep(.52,.80,a)*(.45+.9*b);return mix(c,vec3(${NEN})*.86,smoothstep(xa*1.05,xa*1.9,k));}
float hs(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}`;
  const nap = (k, m) => { const o = gl.createShader(k); gl.shaderSource(o, m); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); return o; };
  const ct = (v, f) => { const p = gl.createProgram(); gl.attachShader(p, nap(gl.VERTEX_SHADER, D0 + v)); gl.attachShader(p, nap(gl.FRAGMENT_SHADER, D0 + f)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const x = gl.getActiveUniform(p, i).name; u[x] = gl.getUniformLocation(p, x); } return { p, u }; };
  const PB = ct('layout(location=0)in vec2 a;void main(){gl_Position=vec4(a,.9999,1.);}', NUOC + 'out vec4 o;void main(){o=vec4(NC(MN())+(hs(gl_FragCoord.xy)-.5)/180.,1.);}');
  // Quầng: vùng biển của một quần đảo (kieu 1) và ánh nước quanh từng đảo (kieu 0)
  const PQ = ct('uniform mat4 vp;layout(location=0)in vec2 a;layout(location=1)in vec4 b;layout(location=2)in vec4 c;out vec2 q;out vec4 m;void main(){q=a;m=c;gl_Position=vp*vec4(b.x+a.x*b.z,0.,b.y+a.y*b.z,1.);}',
    `in vec2 q;in vec4 m;out vec4 o;void main(){float r=length(q),a=m.w>1.5?(1.-smoothstep(.15,1.,r))*(m.w-2.):smoothstep(1.,.50,r)*smoothstep(1.,.62,r)*m.w;o=vec4(m.rgb*a,a*.25);}`);
  const PD = ct(`uniform mat4 vp;uniform sampler2D nh;layout(location=0)in vec2 a;layout(location=1)in vec4 b;layout(location=2)in vec4 c;out vec3 n;out float y,ro,cao;out vec4 m;out vec2 lo;
float H(vec2 p){float d=length(p);vec2 e=p/max(d,.001);float v=texture(nh,e*.11+c.w).r-.5,z=texture(nh,p*.13+c.w*3.1).g-.5,g=1.-abs(texture(nh,p*.075+c.w*5.7).r*2.-1.);d*=1.-v*.34*smoothstep(.1,.6,d);
float T=b.w,L=min(T-.25,.13),S=1.-smoothstep(.74,1.02,d),C=1.-smoothstep(0.,.76,d),P=pow(C,1.35);return mix(${DAY.toFixed(1)},L,S)+P*(T-L)+(g-.62)*min(max(T-L,.2),2.2)*C*(1.-C)*1.7+z*.10*S*(1.-C);}
void main(){vec2 p=a;ro=length(p);float h=H(p),e=.035,k=e*b.z;n=normalize(vec3(h-H(p+vec2(e,0.)),k,h-H(p+vec2(0.,e))));y=h;cao=max(b.w,.3);m=c;lo=p*b.z;gl_Position=vp*vec4(b.x+p.x*b.z,h,b.y+p.y*b.z,1.);}`, NUOC + `in vec3 n;in float y,ro,cao;in vec4 m;in vec2 lo;uniform float co;out vec4 o;void main(){vec3 N=normalize(n);float ng=max(0.,dot(N,normalize(vec3(-.55,.72,.30)))),as=.36+.92*ng,z=texture(nh,lo*.21+m.w).g;
vec3 yeu=vec3(.62,.58,.34),dat=vec3(.26,.58,.36),tot=vec3(.30,.62,.34),co_=mix(mix(yeu,dat,smoothstep(1.,2.,m.x)),tot,smoothstep(2.,3.,m.x));float f=clamp(y/cao,0.,1.),vang=smoothstep(2.4,3.,m.x);
vec3 c=mix(vec3(.90,.82,.62),co_*(.78+.5*z),smoothstep(.10,.24,y+z*.06));c=mix(c,vec3(.56,.55,.50),smoothstep(.62,.30,N.y)*.45*(1.-vang));c=mix(c,vec3(1.,.80,.38),vang*smoothstep(.36,.92,f)*.92);c*=as;c+=vec3(1.,.66,.22)*vang*smoothstep(.55,1.,f)*.22;
vec3 w=NC(MN()),ran=mix(vec3(.96,.40,.33),vec3(.16,.60,.64),smoothstep(.0,.9,m.x));float s=max(0.,-y);vec3 d=mix(w,ran*(.42+.75*ng),exp(-s*mix(.75,2.8,smoothstep(0.,.9,m.x)))*mix(.84,.60,smoothstep(0.,.9,m.x)));
float song=.018*sin(t*1.3+m.w*40.+lo.x*3.);c=mix(d,c,smoothstep(-.012,.012,y-song));float v=(y-song)/.030;c+=vec3(.55,.88,.95)*exp(-v*v)*.55;
float mo=m.y;c=mix(c,mix(w,vec3(dot(c,vec3(.3,.55,.15))),.55),mo*.72);if(co>.5)c=mix(c,w,(1.-m.z)*.62);c+=vec3(.10,.12,.12)*m.z*smoothstep(0.,.1,y);
o=vec4(c+(hs(gl_FragCoord.xy)-.5)/180.,smoothstep(1.,.84,ro));}`);
  const PX = ct('uniform mat4 vp;uniform float px;layout(location=0)in vec4 a;out float al,xo;void main(){gl_Position=vp*vec4(a.xyz,1.);al=fract(a.w);xo=cos(floor(a.w)*.013);gl_PointSize=clamp(px*.30/gl_Position.w,px*.0052,px*.0100);}',
    'uniform sampler2D dn;in float al,xo;out vec4 o;void main(){float k=max(.16,abs(xo));vec2 q=vec2((gl_PointCoord.x-.5)/k,gl_PointCoord.y-.5)*2.;float r=length(q);if(r>1.)discard;float c=k>.35?texture(dn,q*.5+.5).r:0.;vec3 g=mix(vec3(1.,.80,.32),vec3(1.,.93,.62),smoothstep(.5,-.9,q.x+q.y));g=mix(g,vec3(.42,.24,.02),c);o=vec4(g*(.72+.28*k),al*smoothstep(1.,.90,r));}');

  // ---------- Hình ----------
  const bo = d => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); if (d) gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW); return b; };
  const vao = ds => { const v = gl.createVertexArray(); gl.bindVertexArray(v); ds.forEach(([b, co1, chia]) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); const buoc = co1.reduce((q, c) => q + c[1], 0) * 4; let o = 0; co1.forEach(([vt, n]) => { gl.enableVertexAttribArray(vt); gl.vertexAttribPointer(vt, n, gl.FLOAT, false, buoc, o); if (chia) gl.vertexAttribDivisor(vt, 1); o += n * 4; }); }); return v; };
  const VG = 30, NH = 64, dia = [0, 0], chi = []; for (let i = 1; i <= VG; i++) for (let j = 0; j < NH; j++) { const r = i / VG, a = (j + (i % 2) * .5) / NH * 6.2831853; dia.push(Math.cos(a) * r, Math.sin(a) * r); }
  for (let j = 0; j < NH; j++) chi.push(0, 1 + (j + 1) % NH, 1 + j); for (let i = 1; i < VG; i++) for (let j = 0; j < NH; j++) { const a = 1 + (i - 1) * NH + j, b = 1 + (i - 1) * NH + (j + 1) % NH, c = 1 + i * NH + j, d = 1 + i * NH + (j + 1) % NH; chi.push(...(i % 2 ? [a, b, c, b, d, c] : [a, b, d, a, d, c])); }
  const oVuong = bo([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]), bD = bo(), bQ = bo(), bX = bo(), CD = [[1, 4], [2, 4]];
  const vB = vao([[oVuong, [[0, 2]]]]), vQ = vao([[oVuong, [[0, 2]]], [bQ, CD, 1]]), vX = vao([[bX, [[0, 4]]]]), vD = vao([[bo(dia), [[0, 2]]], [bD, CD, 1]]);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(chi), gl.STATIC_DRAW); gl.bindVertexArray(null);
  const mang = new Float32Array(SO * 8), quang = new Float32Array(SO * 2 * 8), xuA = new Float32Array(SO * 4);
  const anh = (o, f, k, d, n, lap) => { gl.activeTexture(gl.TEXTURE0 + o); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, f, n, n, 0, k, gl.UNSIGNED_BYTE, d); gl.generateMipmap(gl.TEXTURE_2D); [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, lap], [gl.TEXTURE_WRAP_T, lap]].forEach(x => gl.texParameteri(gl.TEXTURE_2D, x[0], x[1])); };
  { // Nhiễu lặp vô tận: r mây lớn, g mây nhỏ
    const n = 256, rd = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); }, o = new Uint8Array(n * n * 2), lop = (c, k) => { const v = Array.from({ length: c * c }, (_, i) => rd(i, k)), m = x => x * x * (3 - 2 * x); return (x, y) => { x *= c / n; y *= c / n; const i = x | 0, j = y | 0, a = m(x - i), b = m(y - j), q = (p, r) => v[(r % c) * c + p % c]; return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b; }; }, fb = (c, k, L) => { const l = Array.from({ length: L }, (_, i) => lop(c << i, k + i)), s = 1 - .5 ** L; return (x, y) => l.reduce((q, f, i) => q + f(x, y) * .5 ** (i + 1), 0) / s; }, A = fb(6, 1, 4), B = fb(12, 11, 4);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { o[(y * n + x) * 2] = A(x, y) * 255; o[(y * n + x) * 2 + 1] = B(x, y) * 255; } anh(0, gl.RG8, gl.RG, o, n, gl.REPEAT); }
  { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = '#000'; g.fillRect(0, 0, 64, 64); g.fillStyle = '#fff'; g.font = '700 46px "Be Vietnam Pro", "Segoe UI", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('₫', 32, 33); const d = g.getImageData(0, 0, 64, 64).data; anh(1, gl.R8, gl.RED, new Uint8Array(4096).map((_, i) => d[i * 4]), 64, gl.CLAMP_TO_EDGE); }

  // ---------- Máy quay: cùng công thức với bản đồ giao hàng ----------
  const M = new Float32Array(16); let mat, phai, len, toi, W = 1, H = 1, lx = 0, ly = 0;
  function may(c) {
    const sp = Math.sin(c.p), z = [Math.sin(c.y) * sp, Math.cos(c.p), Math.cos(c.y) * sp]; mat = [c.x + z[0] * c.d, z[1] * c.d, c.z + z[2] * c.d]; phai = [Math.cos(c.y), 0, -Math.sin(c.y)]; len = [z[1] * phai[2] - z[2] * phai[1], z[2] * phai[0] - z[0] * phai[2], z[0] * phai[1] - z[1] * phai[0]]; toi = z;
    const f = 1 / TAN, a = W / H, n = 1, x = 400, q = v => -(v[0] * mat[0] + v[1] * mat[1] + v[2] * mat[2]), A = (x + n) / (n - x), B = 2 * x * n / (n - x); for (let i = 0; i < 4; i++) { const r = i < 3 ? phai[i] : q(phai), u = i < 3 ? len[i] : q(len), w = i < 3 ? z[i] : q(z); M[i * 4] = f / a * r - lx * w; M[i * 4 + 1] = f * u - ly * w; M[i * 4 + 2] = A * w + (i === 3 ? B : 0); M[i * 4 + 3] = -w; }
  }
  const chieu = p => { const w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w + 1) / 2 * W, (1 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w) / 2 * H, w]; };
  const cham = (px, py, y = 0) => { const a = (px / W * 2 - 1 - lx) * TAN * W / H, b = (1 - py / H * 2 - ly) * TAN, d = [0, 1, 2].map(i => phai[i] * a + len[i] * b - toi[i]); if (d[1] >= -.01) return null; const k = (y - mat[1]) / d[1]; return [mat[0] + d[0] * k, mat[2] + d[2] * k]; };
  const co = (w, h, dpr, x, y) => { W = w; H = h; lx = x; ly = y; const a = Math.round(w * dpr), b = Math.round(h * dpr); if (cv.width !== a || cv.height !== b) { cv.width = a; cv.height = b; } };
  gl.clearColor(...NEN, 1);

  const MAUQ = [[.80, .26, .20], [.30, .44, .36], [.10, .50, .52], [.16, .52, .50]];
  /* st: { t, xa, chon, dao: [{x, z, r, cao, muc, mo, sang, hat}], vung: [{x, z, r}], xu: [[x, y, z, đục, xoay]] } */
  function ve(st) {
    gl.viewport(0, 0, cv.width, cv.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const bat = (c, v) => { gl.useProgram(c.p); const u = c.u; if (u.vp) gl.uniformMatrix4fv(u.vp, false, M); if (u.mat) { gl.uniform3fv(u.mat, mat); gl.uniform3fv(u.phai, phai); gl.uniform3fv(u.len_, len); gl.uniform3fv(u.toi, toi); gl.uniform2f(u.res, cv.width, cv.height); gl.uniform2f(u.lech, lx, ly); gl.uniform1f(u.t, st.t); gl.uniform1f(u.xa, st.xa); } if (u.nh) gl.uniform1i(u.nh, 0); if (u.dn) gl.uniform1i(u.dn, 1); if (u.co) gl.uniform1f(u.co, st.chon ? 1 : 0); if (u.px) gl.uniform1f(u.px, cv.height / (2 * TAN)); gl.bindVertexArray(v); };
    const day = (b, d, n) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d.subarray(0, n), gl.DYNAMIC_DRAW); };
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); bat(PB, vB); gl.drawArrays(gl.TRIANGLES, 0, 6);
    // xa vẽ trước, gần vẽ sau, để mép mờ của đảo gần nằm đúng trên đảo xa
    const ds = st.dao.filter(d => d.r > .02).slice(0, SO).map(d => [d, d.x * toi[0] + d.z * toi[2]]).sort((a, b) => a[1] - b[1]).map(d => d[0]); let n = 0;
    st.vung.slice(0, SO).forEach(v => quang.set([v.x, v.z, v.r, 0, .040, .105, .130, 2.62], n++ * 8));
    ds.forEach((d, i) => { mang.set([d.x, d.z, d.r, d.cao, d.muc, d.mo, d.sang, d.hat], i * 8); const k = Math.min(2, Math.floor(d.muc)), f = d.muc - k, m = [0, 1, 2].map(j => MAUQ[k][j] * (1 - f) + MAUQ[k + 1][j] * f); quang.set([d.x, d.z, d.r * 1.75, 0, ...m, Math.min(1, d.muc) * .55 * (1 - .7 * d.mo) * (st.chon ? .3 + .9 * d.sang : 1)], n++ * 8); });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); day(bQ, quang, n * 8); bat(PQ, vQ); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n);
    gl.enable(gl.DEPTH_TEST); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); if (ds.length) { day(bD, mang, ds.length * 8); bat(PD, vD); gl.drawElementsInstanced(gl.TRIANGLES, chi.length, gl.UNSIGNED_SHORT, 0, ds.length); }
    const x = Math.min(SO, st.xu.length); if (x) { st.xu.slice(0, x).forEach((q, i) => xuA.set([q[0], q[1], q[2], Math.floor(q[4] * 480) + Math.min(.98, Math.max(0, q[3]))], i * 4)); day(bX, xuA, x * 4); gl.depthMask(false); bat(PX, vX); gl.drawArrays(gl.POINTS, 0, x); gl.depthMask(true); }
  }
  return { ve, may, co, chieu, cham, SO, huy: () => gl.getExtension('WEBGL_lose_context')?.loseContext() };
};

'use strict';
/* Phần vẽ của Bản đồ giao hàng, viết thẳng bằng WebGL2, không dùng thư viện. Xe, tòa nhà, đồng xu chuyển động trên card hình.
   Tệp này không nằm trong gói chung: chỉ tải khi mở màn (xem ban-do.js).
   BanDoCanh(canvas, G, topo, THUOC, kh, DOI) dựng đất liền một lần; nap() đổi kho, tòa nhà; napDon() đổi đơn đang chạy; ve() vẽ một khung. null = máy không có WebGL2 */
window.BanDoCanh = function (cv, G, topo, THUOC, kh, DOI) {
  const gl = cv.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  const CAO = .3, X = l => (l - 107) * 1.92, Z = l => -(l - 16) * 2, N = G.length, NS = 64;
  // ---------- Hình bản đồ ----------
  const s = topo.transform, arcs = topo.arcs.map(q => { let x = 0, y = 0; return q.map(p => [X((x += p[0]) * s.scale[0] + s.translate[0]), Z((y += p[1]) * s.scale[1] + s.translate[1])]) });
  const vong = r => { const o = []; r.forEach(i => { const q = i < 0 ? [...arcs[~i]].reverse() : arcs[i]; o.push(...(o.length ? q.slice(1) : q)) }); return o };
  const dt = r => r.reduce((t, p, i) => { const q = r[(i + 1) % r.length]; return t + p[0] * q[1] - q[0] * p[1] }, 0) / 2;
  const trong = (r, x, z) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const a = r[i], b = r[j]; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) c = !c } return c };
  function tamGiac(r) { // cắt tai: đa giác -> tam giác
    let v = r.map((_, i) => i); if (dt(r) < 0) v.reverse(); const o = [], cr = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); let dem = 0;
    while (v.length > 3 && dem < v.length) {
      let co = false; for (let i = 0; i < v.length; i++) {
        const ia = v[(i + v.length - 1) % v.length], ib = v[i], ic = v[(i + 1) % v.length], a = r[ia], b = r[ib], c = r[ic]; if (cr(a, b, c) <= 1e-12) continue;
        if (v.some(k => k !== ia && k !== ib && k !== ic && cr(a, b, r[k]) >= 0 && cr(b, c, r[k]) >= 0 && cr(c, a, r[k]) >= 0)) continue;
        o.push(ia, ib, ic); v.splice(i, 1); co = true; break
      } if (!co) { v.splice(0, 1); dem++ }
    } if (v.length === 3) o.push(...v); return o
  }
  const DAO = [['Hoàng Sa', [[112.33, 16.83], [111.61, 16.53], [111.2, 15.78], [112.73, 16.67], [111.71, 16.45]]], ['Trường Sa', [[111.92, 8.64], [114.33, 9.88], [114.37, 10.18], [114.28, 11.42], [113.84, 9.55], [112.92, 8.86]]]].map(([t, p]) => [t, p.map(q => [X(q[0]), Z(q[1])])]);
  const dat = [], vien = [], ai = arcs.map(() => new Set()), hinh = [];
  topo.objects.vnm.geometries.forEach(g => {
    const k0 = kh(((g.properties && g.properties.name) || '').replace('?', 'ồ')), k = DOI[k0] || k0, n = THUOC[k];
    const v = (g.type === 'Polygon' ? [g.arcs] : g.arcs || []).map(p => [p[0], vong(p[0]).slice(0, -1)]).filter(x => x[1].length > 2 && Math.abs(dt(x[1])) > .0016);
    v.forEach(([a, r]) => { a.forEach(i => ai[i < 0 ? ~i : i].add(n)); hinh.push([n, r]); tamGiac(r).forEach(i => dat.push(r[i][0], CAO, r[i][1], n === undefined ? N : n, 1)) });
    if (n !== undefined && G[n].cu[0] === k && v.length) { const r = v.map(x => x[1]).reduce((p, q) => Math.abs(dt(q)) > Math.abs(dt(p)) ? q : p), A = dt(r); let cx = 0, cy = 0; r.forEach((p, i) => { const q = r[(i + 1) % r.length], f = p[0] * q[1] - q[0] * p[1]; cx += (p[0] + q[0]) * f; cy += (p[1] + q[1]) * f }); G[n].w = [cx / 6 / A, cy / 6 / A] }
  });
  [[26, 106.7, 10.82], [0, 105.8, 21.03], [20, 108.1, 16]].forEach(([i, a, b]) => G[i].w = [X(a), Z(b)]);
  // Đường biên giữa hai tỉnh cũ cùng nhóm mới thì bỏ: đếm số vùng dùng mỗi cung
  const dung = arcs.map(() => 0); topo.objects.vnm.geometries.forEach(g => (g.type === 'Polygon' ? [g.arcs] : g.arcs || []).forEach(p => p[0].forEach(i => dung[i < 0 ? ~i : i]++)));
  arcs.forEach((q, i) => { const ngoai = dung[i] === 1, giua = ai[i].size > 1; if (!ai[i].size || (!ngoai && !giua)) return; for (let j = 1; j < q.length; j++) { const a = q[j - 1], b = q[j]; vien.push(a[0], CAO + .012, a[1], ngoai ? 1 : .3, b[0], CAO + .012, b[1], ngoai ? 1 : .3); if (ngoai) dat.push(a[0], CAO, a[1], N, 0, b[0], CAO, b[1], N, 0, a[0], 0, a[1], N, 0, b[0], CAO, b[1], N, 0, b[0], 0, b[1], N, 0, a[0], 0, a[1], N, 0) } });
  const DR = .15; DAO.forEach(([, p]) => p.forEach(([x, z]) => { for (let i = 0; i < 10; i++) { const a = i * .6283, b = a + .6283, P = [x + Math.cos(a) * DR, z + Math.sin(a) * DR], Q = [x + Math.cos(b) * DR, z + Math.sin(b) * DR]; dat.push(x, .2, z, N, 2, P[0], .2, P[1], N, 2, Q[0], .2, Q[1], N, 2, P[0], .2, P[1], N, 2, Q[0], .2, Q[1], N, 2, P[0], 0, P[1], N, 0, Q[0], .2, Q[1], N, 2, Q[0], 0, Q[1], N, 0, P[0], 0, P[1], N, 0) } }));
  // Khoảng cách tới bờ, để vẽ quầng và đường sóng quanh đất liền, đảo
  const BW = 384, BH = 416, BX = -24, BZ = -26, U8 = 8, kc = new Float32Array(BW * BH);
  { const c = document.createElement('canvas'); c.width = BW; c.height = BH; const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = '#fff'; hinh.forEach(([, r]) => { g.beginPath(); r.forEach(p => g.lineTo((p[0] - BX) * U8, (p[1] - BZ) * U8)); g.fill() }); DAO.forEach(([, p]) => p.forEach(([x, z]) => { g.beginPath(); g.arc((x - BX) * U8, (z - BZ) * U8, 1.6, 0, 7); g.fill() }));
    const m = g.getImageData(0, 0, BW, BH).data, f = (i, j, w) => { if (kc[j] + w < kc[i]) kc[i] = kc[j] + w }; for (let i = 0; i < kc.length; i++) kc[i] = m[i * 4] > 100 ? 0 : 1e4;
    for (let y = 1; y < BH; y++) for (let x = 1; x < BW - 1; x++) { const i = y * BW + x; f(i, i - 1, 1); f(i, i - BW, 1); f(i, i - BW - 1, 1.414); f(i, i - BW + 1, 1.414) }
    for (let y = BH - 2; y >= 0; y--) for (let x = BW - 2; x > 0; x--) { const i = y * BW + x; f(i, i + 1, 1); f(i, i + BW, 1); f(i, i + BW + 1, 1.414); f(i, i + BW - 1, 1.414) }
    for (let l = 0; l < 3; l++) for (let y = 1; y < BH - 1; y++) for (let x = 1; x < BW - 1; x++) { const i = y * BW + x; kc[i] = (kc[i] * 2 + kc[i - 1] + kc[i + 1] + kc[i - BW] + kc[i + BW]) / 6 }
    for (let i = 0; i < kc.length; i++) { const x = i % BW, y = (i / BW) | 0; kc[i] = x < 2 || y < 2 || x > BW - 3 || y > BH - 3 ? 40 : Math.min(40, kc[i] / U8) } }
  // ---------- Đường xe: một trục chính Bắc Nam, kho và tỉnh nối vào điểm gần nhất của trục ----------
  const P = a => a.map(p => [X(p[0]), Z(p[1])]), kcg = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
  const TRUC = P([[105.85, 21], [105.92, 20.6], [105.97, 20.25], [105.78, 19.81], [105.68, 18.68], [105.9, 18.34], [106.6, 17.47], [107.1, 16.82], [107.59, 16.46], [108.15, 16.05], [108.8, 15.12], [109.12, 13.8], [109.2, 13.09], [109.1, 12.25], [108.95, 11.62], [108.1, 11], [107, 10.95], [106.7, 10.8], [106.35, 10.36], [105.77, 10.03], [105.15, 9.18]]);
  function cong(d, n) { // đường cong mượt qua các điểm, chia đều theo độ dài
    const L = d.length, Q = [[2 * d[0][0] - d[1][0], 2 * d[0][1] - d[1][1]], ...d, [2 * d[L - 1][0] - d[L - 2][0], 2 * d[L - 1][1] - d[L - 2][1]]], o = [d[0]], tr = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
    for (let i = 1; i < L; i++) { const [a, b, c, e] = Q.slice(i - 1, i + 3), g = (p, q) => Math.max(1e-3, Math.sqrt(kcg(p, q))), t1 = g(a, b), t2 = t1 + g(b, c), t3 = t2 + g(c, e); for (let k = 1; k <= 16; k++) { const t = t1 + (t2 - t1) * k / 16, A = tr(a, b, t / t1), B = tr(b, c, (t - t1) / (t2 - t1)), C = tr(c, e, (t - t2) / (t3 - t2)); o.push(tr(tr(A, B, t / t2), tr(B, C, (t - t1) / (t3 - t1)), (t - t1) / (t2 - t1))) } }
    const l = [0]; for (let i = 1; i < o.length; i++) l.push(l[i - 1] + kcg(o[i - 1], o[i])); const D = l[l.length - 1], r = []; let j = 1; for (let i = 0; i < n; i++) { const t = D * i / (n - 1); while (j < l.length - 1 && l[j] < t) j++; r.push(tr(o[j - 1], o[j], (t - l[j - 1]) / (l[j] - l[j - 1] || 1))) } return { r, D }
  }
  const gan = c => TRUC.reduce((j, p, k) => kcg(p, c) < kcg(TRUC[j], c) ? k : j, 0);
  const giai = (lo, r, w, a) => { for (let i = 1; i < r.length; i++) { const t = (k) => { const u = r[Math.max(0, k - 1)], v = r[Math.min(r.length - 1, k + 1)], x = v[0] - u[0], z = v[1] - u[1], l = Math.hypot(x, z) || 1; return [-z / l * w, x / l * w] }, m = t(i - 1), n = t(i), A = r[i - 1], B = r[i], y = CAO + .02, p = (q, k, e) => [q[0] + k[0] * e, y, q[1] + k[1] * e, e * 100 + a]; lo.push(...p(A, m, 1), ...p(A, m, -1), ...p(B, n, 1), ...p(B, n, 1), ...p(A, m, -1), ...p(B, n, -1)) } };
  const rd = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x) };
  let HX = [12, -8.2], KHO = [], nNha = 0, nLo = 0, nDon = 0;
  const XU = .125, NK = 8, khoA = new Float32Array(NK * 2), mdA = new Float32Array(NK * 3).fill(1);

  const hop = (x0, x1, y0, y1, z0, z1, t) => { const o = []; [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, -1]].forEach(n => { const q = n[0] ? [[n[0] > 0 ? x1 : x0, y0, z0], [n[0] > 0 ? x1 : x0, y1, z0], [n[0] > 0 ? x1 : x0, y1, z1], [n[0] > 0 ? x1 : x0, y0, z1]] : n[1] ? [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]] : [[x0, y0, n[2] > 0 ? z1 : z0], [x1, y0, n[2] > 0 ? z1 : z0], [x1, y1, n[2] > 0 ? z1 : z0], [x0, y1, n[2] > 0 ? z1 : z0]]; [0, 1, 2, 0, 2, 3].forEach(i => o.push(...q[i], ...n, t)) }); return o };
  const xuG = []; for (let i = 0; i < 40; i++) { const a = i / 40 * 6.28319, b = (i + 1) / 40 * 6.28319, A = [Math.cos(a), Math.sin(a)], B = [Math.cos(b), Math.sin(b)]; xuG.push(0, 1, 0, 0, 1, 0, A[0], 1, A[1], 0, 1, 0, B[0], 1, B[1], 0, 1, 0, A[0], 0, A[1], A[0], 0, A[1], B[0], 0, B[1], B[0], 0, B[1], A[0], 1, A[1], A[0], 0, A[1], A[0], 1, A[1], A[0], 0, A[1], B[0], 0, B[1], B[0], 0, B[1], B[0], 1, B[1], B[0], 0, B[1]) }
  // ---------- Chương trình trên card hình ----------
  const D0 = '#version 300 es\nprecision highp float;precision highp int;', CV = 'uniform mat4 vp;uniform float t,T,ch,mo,ti;', NHIEU = 'float hs(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}', SG = 6;
  const XE = CV + `uniform highp sampler2D dg;layout(location=0)in vec4 a;layout(location=1)in vec3 b;
#define HG (a.x+b.z*${N}.)
vec4 D(float p,float u){float f=clamp(u,0.,.9999)*${NS - 1}.;int j=int(f);return mix(texelFetch(dg,ivec2(j,int(p)),0),texelFetch(dg,ivec2(j+1,int(p)),0),f-float(j));}
float ve;bool ch_(out float u){float s=a.z,q=a.w,e=b.x;ve=1.;if(T<s||T>e||(ch>=0.&&a.x!=ch))return false;
if(a.y>1.5)u=min(.92,(T-s)/(e-s));else if(a.y>.5){if(T>=q){ve=-1.;u=1.-(T-q)/max(1.,e-q);}else u=(T-s)/max(1.,q-s);}else u=(T-s)/max(1.,e-s);return true;}
vec3 L(float u,out vec2 h){vec3 p=D(HG,u).xyz;vec2 d=D(HG,u+.008).xz-D(HG,u-.008).xz;h=normalize(d+1e-6);p.xz+=vec2(-h.y,h.x)*(b.y-.5)*.24*sin(3.1416*clamp(u,0.,1.));return p;}`;
  const nap = (k, m) => { const o = gl.createShader(k); gl.shaderSource(o, m); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); return o };
  const ct = (v, f) => { const p = gl.createProgram(); gl.attachShader(p, nap(gl.VERTEX_SHADER, D0 + v)); gl.attachShader(p, nap(gl.FRAGMENT_SHADER, D0 + f)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const x = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[x] = gl.getUniformLocation(p, x) } return { p, u } };
  const bo = d => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW); return b };
  const vao = ds => { const v = gl.createVertexArray(); gl.bindVertexArray(v); ds.forEach(([b, co, chia]) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); const buoc = co.reduce((q, c) => q + c[1], 0) * 4; let o = 0; co.forEach(([vt, n]) => { gl.enableVertexAttribArray(vt); gl.vertexAttribPointer(vt, n, gl.FLOAT, false, buoc, o); if (chia) gl.vertexAttribDivisor(vt, 1); o += n * 4 }) }); gl.bindVertexArray(null); return v };
  const PB = ct(CV + 'layout(location=0)in vec2 a;out vec2 w;out float k;void main(){w=a;gl_Position=vp*vec4(a.x,0.,a.y,1.);k=gl_Position.w;}', NHIEU + `uniform sampler2D kc;uniform vec4 nen;uniform vec2 hx;uniform float t;in vec2 w;in float k;out vec4 o;void main(){float d=texture(kc,(w-vec2(${BX}.,${BZ}.))/vec2(${BW / U8}.,${BH / U8}.)).r;
vec3 c=mix(vec3(.034,.088,.115),nen.rgb,smoothstep(2.,30.,length(w-vec2(1.,0.))));c+=vec3(.05,.21,.25)*exp(-d*1.15)*.75;float f=d*1.55-.35,l=1.-smoothstep(0.,1.6*fwidth(f),abs(fract(f+.5)-.5));c+=vec3(.20,.46,.50)*l*exp(-d*.7)*(.34+.16*sin(d*1.4-t*.9))*step(.06,d);
float r=length(w-hx);c+=vec3(1.,.78,.38)*(.5*(1.-smoothstep(.015,.045,abs(r-1.5)))+.16*exp(-max(0.,r-.95)*2.6));o=vec4(mix(c,nen.rgb,smoothstep(nen.a,nen.a*2.,k))+(hs(gl_FragCoord.xy)-.5)/200.,1.);}`);
  const PD = ct(CV + `uniform vec3 mau[${N + 1}];layout(location=0)in vec3 a;layout(location=1)in vec2 b;out vec3 w,m;out float s;void main(){w=a;s=b.y;m=b.y>1.5?vec3(.25,.66,.74):b.y<.5?vec3(.05,.13,.16)*(a.y>.1?1.9:.6):mau[int(b.x)];gl_Position=vp*vec4(a,1.);}`, NHIEU + `uniform vec4 tp[${N}];uniform vec2 kho[${NK}];uniform int nk;uniform float t,mo;in vec3 w,m;in float s;out vec4 o;void main(){vec3 c=m;if(s>.5&&s<1.5){float g=0.;for(int i=0;i<${N};i++){vec2 q=w.xz-tp[i].xy;float d=1.+dot(q,q)*tp[i].w;g+=tp[i].z/(d*d);}c+=vec3(1.,.60,.24)*g*(1.-.35*mo);float x=fract(t*.4);for(int i=0;i<nk;i++){float r=length(w.xz-kho[i]);c+=vec3(.9)*(1.-x)*(1.-smoothstep(.0,.05,abs(r-.25-x*.95)));}}o=vec4(c+(hs(gl_FragCoord.xy)-.5)/200.,1.);}`);
  const PV = ct(CV + 'layout(location=0)in vec4 a;out float s;void main(){s=a.w;gl_Position=vp*vec4(a.xyz,1.);}', 'in float s;out vec4 o;void main(){o=vec4(vec3(.52,.86,.92),s*.62);}');
  const PL = ct(CV + 'layout(location=0)in vec4 a;out float e,s;void main(){e=a.w<0.?-1.:1.;s=abs(a.w-e*100.);gl_Position=vp*vec4(a.xyz,1.);}', 'in float e,s;out vec4 o;void main(){o=vec4(vec3(1.,.80,.50)*s*(1.-e*e*.7),1.);}');
  const PN = ct(CV + `uniform float cao,tien[${N + 1}];layout(location=0)in vec3 v;layout(location=1)in vec3 n;layout(location=2)in float g;layout(location=3)in vec4 a;layout(location=4)in vec4 b;out vec3 q,nn;out vec2 r;out float hh,m;void main(){float k=clamp(tien[int(b.x)]-b.y,0.,1.);hh=a.w*k*(b.z<0.?1.:cao);vec3 p=v;if(b.w<.5&&g>.5)p.xz/=.62;p*=vec3(a.z,hh,a.z);q=p;nn=n;r=b.zw;m=(ch<-.5||abs(ch-b.x)<.5||b.z<0.)?1.:1.-mo*.74;if(k<.002)p*=0.;gl_Position=vp*vec4(p.x+a.x,p.y+${CAO},p.z+a.y,1.);}`, NHIEU + `in vec3 q,nn;in vec2 r;in float hh,m;out vec4 o;void main(){if(r.x<0.){o=vec4(vec3(nn.y>.5?1.:nn.z>.5?.8:.62)*vec3(1.,.98,.94),1.);return;}
vec3 am=mix(vec3(1.,.70,.30),vec3(1.,.90,.70),step(.66,r.x)),nen=vec3(.045,.075,.105);float mat=nn.x>.5?1.:nn.z>.5?.66:.34,y=q.y/max(hh,.01);vec3 c;if(nn.y>.5)c=nen*1.7+am*.62;else{vec2 u=vec2((abs(nn.x)>.5?q.z:q.x)/.036+.5,q.y/.05),i=floor(u),f=fract(u);float s=step(.36,hs(i+r.x*91.)),k=step(.2,f.x)*step(f.x,.8)*step(.24,f.y)*step(f.y,.78),xa=smoothstep(.22,.6,max(fwidth(u.x),fwidth(u.y)));
vec3 gan=nen+am*mix(.5,1.25,hs(i+7.3))*s*k,xaa=nen+am*(.50+.55*exp(-q.y*2.2)+.42*smoothstep(.6,1.,y));c=mix(gan,xaa,xa)*mat+am*.22*exp(-q.y*5.);}o=vec4(c*m,1.);}`);
  const PX = ct(CV + `uniform float so;uniform vec2 hx;layout(location=0)in vec3 v;layout(location=1)in vec3 n;out vec3 nn;out float tr_;out vec2 z;void main(){float i=float(gl_InstanceID),k=clamp(so-i,0.,1.);vec2 l=vec2(sin(i*2.4),cos(i*3.7))*.025;tr_=(i+v.y*k)*10.;nn=n;z=v.xz;gl_Position=vp*vec4(v.x*.95+hx.x+l.x,.06+(i+v.y*k*.8)*${XU},v.z*.95+hx.y+l.y,1.);}`, 'uniform vec2 ng;in vec3 nn;in float tr_;in vec2 z;out vec4 o;void main(){float v=tr_-.01;vec3 c=v<ng.x?vec3(.50,.68,1.):v<ng.y?vec3(1.,.58,.32):vec3(.33,.86,.63);float a=atan(z.y,z.x),s;if(nn.y>.5){float r=length(z);s=.80+.25*smoothstep(.80,.84,r)-.12*smoothstep(.60,.64,r)*(1.-smoothstep(.68,.72,r));}else s=.36+.5*max(0.,dot(nn,normalize(vec3(.6,0.,.8))))+.10*step(0.,sin(a*60.));o=vec4(c*s,1.);}');
  const PR = ct(XE + `layout(location=2)in vec2 g;uniform vec3 md[${NK}];uniform float ph,nd;out vec3 c;out vec2 z;void main(){float u;gl_Position=vec4(2.,2.,2.,1.);if(!ch_(u))return;float d=D(HG,0.).w,k=g.x/${SG}.;vec2 h;vec3 p=L(u-ve*k*1.25*ph/d,h);p.xz+=vec2(-h.y,h.x)*g.y*.055*ph*(1.-.6*k);p.y+=.035;z=vec2(k,g.y);c=ve<0.?vec3(1.,.27,.19):mix(vec3(1.,.80,.50),md[int(b.z)],nd);c*=smoothstep(0.,.02,u);gl_Position=vp*vec4(p,1.);}`, 'in vec3 c;in vec2 z;out vec4 o;void main(){float a=(1.-z.x);o=vec4(c*a*a*(1.-z.y*z.y)*.95,1.);}');
  const PT = ct(XE + `layout(location=2)in vec3 v;layout(location=3)in vec3 n;layout(location=4)in float g;uniform vec3 md[${NK}];uniform float ph;out vec3 c;void main(){float u;gl_Position=vec4(2.,2.,2.,1.);if(!ch_(u))return;vec2 h;vec3 p=L(u,h);h*=ve;vec3 q=v*ph;vec2 s=vec2(-h.y,h.x);p+=vec3(h.x*q.x+s.x*q.z,q.y,h.y*q.x+s.y*q.z);vec2 m=h*n.x+s*n.z;float l=n.y>.5?1.:.62+.24*dot(m,vec2(.5,.8));c=(g>.5?vec3(.95,.72,.30):ve<0.?vec3(1.,.34,.26):md[int(b.z)])*l;gl_Position=vp*vec4(p,1.);}`, 'in vec3 c;out vec4 o;void main(){o=vec4(c,1.);}');
  const PC = ct(XE + `uniform vec4 tp[${N}];uniform vec2 hx;uniform float ho,px;out float al;void main(){gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;float s=(T-b.x)/ho;if(a.y>.5||s<=0.||s>=1.||(ch>=0.&&a.x!=ch))return;vec3 p=vec3(tp[int(a.x)].x,.8,tp[int(a.x)].y),q=vec3(hx.x,.5+ti,hx.y),m=(p+q)*.5+vec3(0.,2.2+distance(p,q)*.2,0.);float w=1.-s;vec3 r=w*w*p+2.*w*s*m+s*s*q;r.xz+=(vec2(b.y,fract(b.y*7.3))-.5)*.8*sin(3.1416*s);al=min(1.,min(s,1.-s)*8.);gl_Position=vp*vec4(r,1.);gl_PointSize=px*.2/gl_Position.w;}`, 'in float al;out vec4 o;void main(){float r=length(gl_PointCoord-.5)*2.;if(r>1.)discard;float a=1.-r;o=vec4(vec3(1.,.78,.36)*al*(a*a*1.1+step(r,.35)*.6),1.);}');
  // ---------- Nạp dữ liệu ----------
  const dem = () => gl.createBuffer(), do_ = (b, d, k) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d instanceof Float32Array ? d : new Float32Array(d), k || gl.STATIC_DRAW) };
  const bDon = dem(), bNha = dem(), bLo = dem(), CD = [[0, 4], [1, 3]], DN = [bDon, CD, 1], R2 = []; for (let i = 0; i < SG; i++) R2.push(i, -1, i, 1, i + 1, -1, i + 1, -1, i, 1, i + 1, 1);
  const vB = vao([[bo([-150, -150, 150, -150, 150, 150, -150, -150, 150, 150, -150, 150]), [[0, 2]]]]), vD = vao([[bo(dat), [[0, 3], [1, 2]]]]), vV = vao([[bo(vien), [[0, 4]]]]), vL = vao([[bLo, [[0, 4]]]]);
  const nhaG = [...hop(-.5, .5, 0, .7, -.5, .5, 0), ...hop(-.31, .31, .7, 1, -.31, .31, 1)], vN = vao([[bo(nhaG), [[0, 3], [1, 3], [2, 1]]], [bNha, [[3, 4], [4, 4]], 1]]), vX = vao([[bo(xuG), [[0, 3], [1, 3]]]]);
  const xeG = [...hop(-.15, .07, .03, .17, -.055, .055, 0), ...hop(.085, .15, .02, .12, -.05, .05, 1)], vR = vao([[bo(R2), [[2, 2]]], DN]), vT = vao([[bo(xeG), [[2, 3], [3, 3], [4, 1]]], DN]), vC = vao([[bDon, CD]]);
  const HA = [], anh = (o, f, w, h, d, k, loc) => { gl.activeTexture(gl.TEXTURE0 + o); gl.bindTexture(gl.TEXTURE_2D, HA[o] ||= gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, f, w, h, 0, k, gl.FLOAT, d); [[gl.TEXTURE_MIN_FILTER, loc], [gl.TEXTURE_MAG_FILTER, loc], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(x => gl.texParameteri(gl.TEXTURE_2D, x[0], x[1])) };
  anh(0, gl.R16F, BW, BH, kc, gl.RED, gl.LINEAR);
  // Kho, đường, tòa nhà theo dữ liệu mới. khos: [[kinh độ, vĩ độ]], mau: màu xe từng dự án. G[i].nha = số tòa nhà
  let khoCu = '';
  function napCanh({ khos, mau }) {
    mdA.fill(1); mau.slice(0, NK).forEach((m, i) => mdA.set(m, i * 3));
    if (JSON.stringify(khos) !== khoCu) {
      khoCu = JSON.stringify(khos); KHO = P(khos.slice(0, NK)); khoA.fill(0); KHO.forEach((k, i) => khoA.set(k, i * 2));
      const n = Math.max(1, KHO.length), tex = new Float32Array(N * n * NS * 4), lo = []; giai(lo, cong(TRUC, 260).r, .06, .5); G.forEach(g => g.dai = 1e9);
      KHO.forEach((K, h) => { const jk = gan(K); if (kcg(K, TRUC[jk]) > .1) giai(lo, cong([K, TRUC[jk]], 24).r, .05, .4); G.forEach((g, i) => {
        const c = g.w, j = gan(c), giua = jk <= j ? TRUC.slice(jk, j + 1) : TRUC.slice(j, jk + 1).reverse(); let d = [K, [(K[0] + c[0]) / 2 + .1, (K[1] + c[1]) / 2], c], m = -1;
        if (kcg(K, c) >= 1.5) { d = [...(kcg(K, giua[0]) > .1 ? [K] : []), ...giua, ...(kcg(TRUC[j], c) > .24 ? [c] : [])]; m = d.length - 2; if (d.length < 2) d = [K, c] }
        const q = cong(d, NS); g.dai = Math.min(g.dai, q.D); q.r.forEach((p, k) => tex.set([p[0], CAO + .03, p[1], q.D], ((h * N + i) * NS + k) * 4));
        if (m > 0 && kcg(d[m], c) > .3) { const x = cong(d, NS * 3).r; let k = 0; x.forEach((p, y) => { if (kcg(p, d[m]) < kcg(x[k], d[m])) k = y }); giai(lo, x.slice(k), .035, .2 / KHO.length) } else if (m < 0) giai(lo, q.r, .035, .2 / KHO.length)
      }) });
      do_(bLo, lo); nLo = lo.length / 4; anh(1, gl.RGBA32F, NS, N * n, tex, gl.RGBA, gl.NEAREST);
    }
    const nha = []; G.forEach((g, p) => { g.cao = 0; for (let i = 0; i < g.nha; i++) { const r = .125 * Math.sqrt(i + .35), t = i * 2.39996, z = rd(p * 400 + i, 3), h = (.3 + 2.3 * Math.exp(-i / 12) * Math.min(1, .16 + g.nha / 45)) * (.7 + .6 * z); g.cao = Math.max(g.cao, h); nha.push(g.w[0] + Math.cos(t) * r, g.w[1] + Math.sin(t) * r, .13 + .05 * rd(i, p), h, p, i, z, h > .9 ? 1 : 0) } });
    KHO.forEach(k => nha.push(k[0], k[1], .34, .2, N, 0, -1, 0)); do_(bNha, nha); nNha = nha.length / 8
  }
  // Chỉ những đơn đang chạy hoặc vừa giao mới nằm trong bộ nhớ hình. 7 số một đơn: tỉnh, trạng thái, gửi, quay đầu, xong, ngẫu nhiên, dự án
  const napDon = (d, n) => { nDon = n; if (n) do_(bDon, d.subarray(0, n * 7), gl.DYNAMIC_DRAW) };

  // ---------- Máy quay ----------
  const TAN = Math.tan(Math.PI / 12), M = new Float32Array(16); let mat, phai, len, toi, W = 1, H = 1, lx = 0, ly = 0;
  function may(c) {
    const sp = Math.sin(c.p), z = [Math.sin(c.y) * sp, Math.cos(c.p), Math.cos(c.y) * sp]; mat = [c.x + z[0] * c.d, z[1] * c.d, c.z + z[2] * c.d]; phai = [Math.cos(c.y), 0, -Math.sin(c.y)]; len = [z[1] * phai[2] - z[2] * phai[1], z[2] * phai[0] - z[0] * phai[2], z[0] * phai[1] - z[1] * phai[0]]; toi = z;
    const f = 1 / TAN, a = W / H, n = 1, x = 400, q = v => -(v[0] * mat[0] + v[1] * mat[1] + v[2] * mat[2]), A = (x + n) / (n - x), B = 2 * x * n / (n - x); for (let i = 0; i < 4; i++) { const r = i < 3 ? phai[i] : q(phai), u = i < 3 ? len[i] : q(len), w = i < 3 ? z[i] : q(z); M[i * 4] = f / a * r - lx * w; M[i * 4 + 1] = f * u - ly * w; M[i * 4 + 2] = A * w + (i === 3 ? B : 0); M[i * 4 + 3] = -w }
  }
  const chieu = p => { const w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w + 1) / 2 * W, (1 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w) / 2 * H, w] };
  const cham = (px, py) => { const a = (px / W * 2 - 1 - lx) * TAN * W / H, b = (1 - py / H * 2 - ly) * TAN, d = [0, 1, 2].map(i => phai[i] * a + len[i] * b - toi[i]); if (d[1] >= 0) return null; const k = (CAO - mat[1]) / d[1]; return [mat[0] + d[0] * k, mat[2] + d[2] * k] }, tinh = (px, py) => { const q = cham(px, py); if (!q) return -1; const h = hinh.find(x => trong(x[1], q[0], q[1])); return h && h[0] !== undefined ? h[0] : -1 };
  const tp = new Float32Array(N * 4), NEN = [.0196, .0392, .0588];
  gl.enable(gl.DEPTH_TEST); gl.clearColor(...NEN, 1);
  function ve(st) { // st: {t,T,ch,mo,tien,mau,cao,so,ng,ph,ho}
    G.forEach((g, i) => { const v = st.tien[i], q = Math.sqrt(v); tp.set([g.w[0], g.w[1], v > .01 ? Math.min(1.25, .2 + q * .12) * st.quang : 0, 1.7 / (.5 + q * .25)], i * 4) });
    gl.viewport(0, 0, cv.width, cv.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const bat = (c, v) => { gl.useProgram(c.p); const u = c.u, f = (k, x) => u[k] && gl.uniform1f(u[k], x); gl.uniformMatrix4fv(u.vp, false, M); f('t', st.t); f('nd', st.nd); f('T', st.T); f('ch', st.ch); f('mo', st.mo); f('ti', st.so * XU); f('ph', st.ph); f('ho', st.ho); f('cao', st.cao); f('so', st.so); f('px', cv.height / (2 * TAN)); if (u.hx) gl.uniform2f(u.hx, HX[0], HX[1]); if (u.kho) gl.uniform2fv(u.kho, khoA); if (u.nk) gl.uniform1i(u.nk, KHO.length); if (u.md) gl.uniform3fv(u.md, mdA); if (u.nen) gl.uniform4f(u.nen, ...NEN, st.xa); if (u.ng) gl.uniform2f(u.ng, st.ng[0], st.ng[1]); if (u.tp) gl.uniform4fv(u.tp, tp); if (u.tien) gl.uniform1fv(u.tien, st.tien); if (u.mau) gl.uniform3fv(u.mau, st.mau); if (u.dg) gl.uniform1i(u.dg, 1); if (u.kc) gl.uniform1i(u.kc, 0); gl.bindVertexArray(v) }, V = gl.TRIANGLES;
    gl.disable(gl.BLEND); gl.depthMask(true); bat(PN, vN); gl.drawArraysInstanced(V, 0, nhaG.length / 7, nNha); if (st.so > .001) { bat(PX, vX); gl.drawArraysInstanced(V, 0, xuG.length / 6, Math.ceil(st.so)) } if (nDon) { bat(PT, vT); gl.drawArraysInstanced(V, 0, xeG.length / 7, nDon) } bat(PD, vD); gl.drawArrays(V, 0, dat.length / 5); bat(PB, vB); gl.drawArrays(V, 0, 6);
    gl.enable(gl.BLEND); gl.depthMask(false); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); bat(PV, vV); gl.drawArrays(gl.LINES, 0, vien.length / 4); gl.blendFunc(gl.ONE, gl.ONE); bat(PL, vL); gl.drawArrays(V, 0, nLo); if (nDon) { bat(PR, vR); gl.drawArraysInstanced(V, 0, R2.length / 2, nDon); bat(PC, vC); gl.drawArrays(gl.POINTS, 0, nDon) } gl.depthMask(true)
  }
  const co = (w, h, dpr, x, y) => { W = w; H = h; lx = x; ly = y; const a = Math.round(w * dpr), b = Math.round(h * dpr); if (cv.width !== a || cv.height !== b) { cv.width = a; cv.height = b } };
  return { ve, may, co, chieu, cham, tinh, nap: napCanh, napDon, DAO, XU, CAO, get HX() { return HX }, get KHO() { return KHO }, doc(v) { HX = v ? [10.8, -5.9] : [12, -8.2] }, huy: () => gl.getExtension('WEBGL_lose_context')?.loseContext() }
};

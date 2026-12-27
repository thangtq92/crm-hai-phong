'use strict';
/* Bộ não 3D của màn Bản đồ bộ não: WebGL2 tự viết, không thư viện ngoài. Vỏ não là lưới trong suốt có nếp gấp, sáng ở viền; vùng và mục là các điểm sáng nằm bên trong, dòng sáng chạy theo đường nối.
   NaoCanh(khung, { chonVung, chonMuc, re }) trả { dat(bản đồ), hien({ vung, muc, thay }), quay, gan, huy } hoặc null nếu máy không vẽ được: khi đó bo-nao.js chỉ dùng phần danh sách. */
window.NaoCanh = (khung, goi) => {
  const cv = document.createElement('canvas'), gl = cv.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true, powerPreference: 'high-performance' });
  if (!gl) return null;
  const nhan = document.createElement('div'); nhan.className = 'bn-nhan'; cv.setAttribute('aria-hidden', 'true'); khung.append(cv, nhan);
  const YEN = matchMedia('(prefers-reduced-motion: reduce)').matches, NHE = matchMedia('(max-width: 860px)').matches || (navigator.hardwareConcurrency || 8) < 5;
  const MAU = { c: [.96, .77, .36], d: [.42, .78, 1], t: [1, .50, .42] };

  /* ===== Hình vỏ não ===== */
  const hs = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
  const nh = (x, y, z) => {
    const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), m = v => v * v * (3 - 2 * v), a = m(x - i), b = m(y - j), c = m(z - k), t = (p, q, r) => p + (q - p) * r;
    return t(t(t(hs(i, j, k), hs(i + 1, j, k), a), t(hs(i, j + 1, k), hs(i + 1, j + 1, k), a), b), t(t(hs(i, j, k + 1), hs(i + 1, j, k + 1), a), t(hs(i, j + 1, k + 1), hs(i + 1, j + 1, k + 1), a), b), c);
  };
  /* Nếp gấp: 1 ở sống nếp, 0 ở rãnh */
  const nep = (x, y, z) => { const w = nh(x * 2.1 + 9, y * 2.1, z * 2.1) * 3.2, g = Math.abs(2 * nh(x * 4.2 + w, y * 4.2 + w * .8, z * 4.2 - w) - 1); const k = Math.min(1, g * 1.9); return k * k * (3 - 2 * k); };
  const VX = .98, VY = .80, VZ = 1.30;
  const vo = (th, ph) => { // một nửa não bên phải: th vòng quanh trục dọc, ph từ đỉnh xuống đáy
    const sx = Math.sin(ph) * Math.cos(th), sy = Math.cos(ph), sz = Math.sin(ph) * Math.sin(th), n = nep(sx * 1.05 + 4, sy * 1.05, sz * 1.3), r = .905 + n * .095;
    let x = sx * VX * r, y = sy * VY * r, z = sz * VZ * r;
    if (y < 0) y *= .62; z *= 1 - .10 * Math.max(0, sz) * Math.abs(sx); if (z < 0) x *= 1 + .05 * z; /* trán hẹp hơn gáy một chút */
    return [Math.max(.035 + .05 * Math.max(0, sy), Math.abs(x)), y, z, n];
  };
  const luoi = () => {
    const A = NHE ? 92 : 150, B = NHE ? 70 : 112, d = [], chi = [];
    for (const s of [1, -1]) {
      const goc = d.length / 7, P = [];
      for (let j = 0; j <= B; j++) for (let i = 0; i <= A; i++) P.push(vo(-Math.PI / 2 + Math.PI * i / A, Math.PI * (.004 + .992 * j / B)));
      const lay = (i, j) => P[Math.min(B, Math.max(0, j)) * (A + 1) + Math.min(A, Math.max(0, i))];
      for (let j = 0; j <= B; j++) for (let i = 0; i <= A; i++) {
        const p = lay(i, j), a = lay(i + 1, j), b = lay(i - 1, j), c = lay(i, j + 1), e = lay(i, j - 1), u = [a[0] - b[0], a[1] - b[1], a[2] - b[2]], v = [c[0] - e[0], c[1] - e[1], c[2] - e[2]];
        let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n) || 1; n = n.map(q => q / l); if (n[0] * p[0] + n[1] * p[1] + n[2] * p[2] < 0) n = n.map(q => -q);
        d.push(p[0] * s, p[1], p[2], n[0] * s, n[1], n[2], p[3]);
      }
      for (let j = 0; j < B; j++) for (let i = 0; i < A; i++) { const o = goc + j * (A + 1) + i; chi.push(o, o + 1, o + A + 1, o + 1, o + A + 2, o + A + 1); }
    }
    /* Tiểu não: khối nhỏ phía sau, dưới, có vân ngang */
    const goc = d.length / 7, C = 48, D = 26;
    for (let j = 0; j <= D; j++) for (let i = 0; i <= C; i++) { const th = i / C * Math.PI * 2, ph = Math.PI * j / D, n = [Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th)], v = .5 + .5 * Math.sin(ph * 26); d.push(n[0] * .54 * (.96 + v * .04), -.50 + n[1] * .23, .92 + n[2] * .33, ...n, v * .9); }
    for (let j = 0; j < D; j++) for (let i = 0; i < C; i++) { const o = goc + j * (C + 1) + i; chi.push(o, o + 1, o + C + 1, o + 1, o + C + 2, o + C + 1); }
    return [new Float32Array(d), new Uint32Array(chi)];
  };

  /* ===== Bộ đổ bóng ===== */
  const dung = (v, f) => {
    const p = gl.createProgram();
    for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const x = gl.createShader(k); gl.shaderSource(x, '#version 300 es\nprecision highp float;\n' + s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error('Bộ não 3D: ' + gl.getShaderInfoLog(x)); gl.attachShader(p, x); }
    gl.linkProgram(p); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i).name; u[a] = gl.getUniformLocation(p, a); } return { p, u };
  };
  const mVo = dung(`layout(location=0)in vec3 a;layout(location=1)in vec3 b;layout(location=2)in float c;uniform mat4 vp;out vec3 w,n;out float g;void main(){w=a;n=b;g=c;gl_Position=vp*vec4(a,1.);}`,
    `in vec3 w,n;in float g;out vec4 o;uniform vec3 mat,tam;uniform float t,ro;
    void main(){vec3 v=normalize(mat-w);float k=abs(dot(normalize(n),v)),vien=pow(1.-k,2.6),song=smoothstep(.45,1.,g),ranh=smoothstep(.62,.1,g),sang=max(dot(normalize(n),normalize(vec3(.35,.85,.45))),0.);
      float quet=exp(-pow((w.z+1.7-mod(t*.42,4.6))*3.2,2.)),gan=exp(-dot(w-tam,w-tam)*3.4)*ro,truoc=dot(normalize(n),v)>0.?1.:.45;
      vec3 c=vec3(.16,.42,.86)*(vien*.80+.04)+vec3(.26,.62,1.)*song*(.04+sang*.17+vien*.26+quet*.26)+vec3(.20,.72,1.)*ranh*(.10+vien*.12+quet*.22)+vec3(1.,.78,.38)*gan*(song*.34+vien*.30+.03);
      o=vec4(max(c,0.)*truoc,0.);}`);
  const mBui = dung(`layout(location=0)in vec4 a;uniform mat4 vp;uniform float t,co;out float s;void main(){gl_Position=vp*vec4(a.xyz,1.);s=.35+.65*pow(.5+.5*sin(t*(.6+a.w*1.7)+a.w*80.),3.);gl_PointSize=co*(1.+a.w*1.6)/gl_Position.w;}`,
    `in float s;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;o=vec4(vec3(.42,.76,1.)*smoothstep(1.,0.,d)*s*.55,0.);}`);
  /* Đường nối cong: dòng sáng chạy từ mục này sang mục kia */
  const mNoi = dung(`layout(location=0)in vec3 a;layout(location=1)in vec4 b;uniform mat4 vp;out vec4 k;void main(){k=b;gl_Position=vp*vec4(a,1.);}`,
    `in vec4 k;out vec4 o;uniform float t;void main(){float f=fract(k.x-t*(.16+k.y*.10)+k.y*7.),v=pow(f,14.);vec3 m=mix(vec3(.34,.60,.98),vec3(1.,.82,.45),k.w);o=vec4(m*(k.z*(.30+.35*k.w)+v*k.z*1.5),0.);}`);
  const mDiem = dung(`layout(location=0)in vec4 a;layout(location=1)in vec4 b;layout(location=2)in vec2 c;uniform mat4 vp;uniform float co;out vec4 m;out vec2 l;void main(){gl_Position=vp*vec4(a.xyz,1.);gl_PointSize=min(a.w*co/gl_Position.w,190.);m=b;l=c;}`,
    `in vec4 m;in vec2 l;out vec4 o;uniform float t;
    void main(){vec2 p=(gl_PointCoord-.5)*2.;float d=length(p),a=atan(p.y,p.x),e=.025;vec3 c=vec3(0.);float s=0.;
      float quang=exp(-d*d*5.)*.55*smoothstep(1.,.7,d);
      if(l.x<.5){float r=smoothstep(.34+e,.34-e,d);float cau=sqrt(max(0.,1.-d*d/.1156));c=m.rgb*r*(.55+.65*cau)+vec3(1.,.97,.88)*exp(-dot(p-vec2(-.11,-.12),p-vec2(-.11,-.12))*90.)*.9*r;s=r;}
      else if(l.x<1.5){float v=smoothstep(.055,.02,abs(d-.31)),r=smoothstep(.13,.09,d);c=m.rgb*(v+r);s=max(v,smoothstep(.31,.29,d)*.55);}
      else if(l.x<2.5){float v=smoothstep(.055,.02,abs(d-.31))*smoothstep(-.1,.25,sin(a*5.+t*1.3));c=m.rgb*v*1.15;s=max(v,smoothstep(.31,.29,d)*.5);}
      else{float r=smoothstep(.40+e,.40-e,d),v=smoothstep(.04,.012,abs(d-.52))*(.35+.65*smoothstep(0.,1.,sin(a*3.-t*1.6)));c=mix(m.rgb,vec3(1.),.18)*r*(.55+.5*sqrt(max(0.,1.-d*d/.16)))+m.rgb*v;s=max(r,v*.6);}
      if(l.y>.5){float f=fract(t*.5);c+=vec3(1.,.93,.7)*smoothstep(.06,0.,abs(d-(.34+f*.6)))*(1.-f)*.9;}
      if(l.y>1.5)c+=vec3(1.)*smoothstep(.045,.01,abs(d-.46));
      c+=m.rgb*quang;o=vec4(c*m.a,s*m.a*.9);}`);

  const dem = (tt, du, dong) => { const v = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, du, dong ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); const buoc = tt.reduce((s, n) => s + n, 0) * 4; let o = 0; tt.forEach((n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, buoc, o); o += n * 4; }); return { v, b }; };
  const [dV, dC] = luoi(), bVo = dem([3, 3, 1], dV); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, dC, gl.STATIC_DRAW);
  const nB = NHE ? 500 : 1300, bui = new Float32Array(nB * 4); for (let i = 0; i < nB; i++) { const k = (Math.random() * dV.length / 7 | 0) * 7, r = i % 3 ? 1.005 : 1.1 + Math.random() * .8; for (let j = 0; j < 3; j++) bui[i * 4 + j] = dV[k + j] * r; bui[i * 4 + 3] = Math.random(); }
  const bBui = dem([4], bui); let bNoi = null, bDiem = null;

  /* ===== Bản đồ đang xem ===== */
  let D = [], N = [], du = null, noiDu = null, T = { vung: '', muc: '', thay: null };
  const cao = (x, z) => Math.sqrt(Math.max(.06, 1 - (x / 1.04) ** 2 - (z / 1.4) ** 2)) * VY, DOAN = 22;
  const dat = b => {
    D = []; N = [];
    for (const v of b.vung) {
      const x = (v.x - .5) * 2.05, z = (v.y - .5) * 2.35, h = cao(x, z) * .50 - .10, H = { id: v.id, vung: v.id, la: 'v', ten: v.ten, p: [x, h, z], co: .30, mau: [.50, .74, 1], a: 0 };
      D.push(H); const huong = [x * .9, .55 + h * .4, z * .7], l = Math.hypot(...huong), u = huong.map(q => q / l), e1 = (([a, , c]) => { const m = Math.hypot(a, c) || 1; return [c / m, 0, -a / m]; })(u), e2 = [u[1] * e1[2] - u[2] * e1[1], u[2] * e1[0] - u[0] * e1[2], u[0] * e1[1] - u[1] * e1[0]];
      v.muc.forEach((m, i) => { const n = v.muc.length, g = i / n * Math.PI * 2 + v.x * 9, len = .16 + (i % 2) * .09, r = .27; D.push({ id: m.id, vung: v.id, la: 'm', tt: m.tt, ten: m.ten, moi: !!(m.them_luc || m.doi_luc), p: [0, 1, 2].map(k => H.p[k] + u[k] * len + (e1[k] * Math.cos(g) + e2[k] * Math.sin(g)) * r), co: .155, mau: MAU[m.tt], a: 0 }); });
    }
    const tim = Object.fromEntries(D.map((d, i) => [d.la + d.id, i])), co = new Set();
    for (const v of b.vung) for (const m of v.muc) { N.push({ a: tim['v' + v.id], b: tim['m' + m.id], g: 0 }); for (const n of m.noi) { const k = [m.id, n].sort().join('|'); if (!co.has(k) && tim['m' + n] != null) { co.add(k); N.push({ a: tim['m' + m.id], b: tim['m' + n], g: 1 }); } } }
    du = new Float32Array(D.length * 10); noiDu = new Float32Array(N.length * DOAN * 2 * 7);
    N.forEach((n, i) => {
      const p = D[n.a].p, q = D[n.b].p, c = n.g ? [(p[0] + q[0]) * .28, (p[1] + q[1]) / 2 + .10, (p[2] + q[2]) * .36] : p.map((x, k) => (x + q[k]) / 2), hat = Math.random();
      const diem = t => [0, 1, 2].map(k => (1 - t) ** 2 * p[k] + 2 * t * (1 - t) * c[k] + t * t * q[k]);
      for (let j = 0; j < DOAN; j++) for (let e = 0; e < 2; e++) { const t = (j + e) / DOAN, o = (i * DOAN * 2 + j * 2 + e) * 7; noiDu.set(diem(t), o); noiDu[o + 3] = t; noiDu[o + 4] = hat; }
      n.sang = n.ro = 0;
    });
    for (const x of [bNoi, bDiem]) if (x) { gl.deleteBuffer(x.b); gl.deleteVertexArray(x.v); }
    bNoi = dem([3, 4], noiDu, true); bDiem = dem([4, 4, 2], du, true);
    nhan.replaceChildren(...D.map(d => { const e = document.createElement('button'); e.type = 'button'; e.className = d.la === 'v' ? 'bn-v' : 'bn-m ' + d.tt; e.textContent = d.ten; e.dataset[d.la === 'v' ? 'v' : 'm'] = d.id; if (d.la === 'm') { e.tabIndex = -1; e.hidden = true; } d.el = e; return e; }));
    hien({ vung: '', muc: '', thay: null }); if (YEN) D.forEach(d => { d.a = d.dich; }); M.q = -1.7; DI.q = -.92; M.d = goc() * 1.45; canVe();
  };

  /* ===== Máy quay ===== */
  let W = 1, H = 1, DPR = 1; const goc = () => W < 560 ? Math.min(5.6, 3.5 * Math.max(1, 1.18 * H / W)) : 3.55;
  const M = { q: -.5, n: .62, d: 5, t: [0, 0, 0] }, DI = { q: -.35, n: .62, d: 3.6, t: [0, 0, 0] }; let phong = 1, tu = !YEN, nghi = 0;
  const vpTinh = () => {
    const cn = Math.cos(M.n), e = [M.t[0] + Math.sin(M.q) * cn * M.d, M.t[1] + Math.sin(M.n) * M.d, M.t[2] + Math.cos(M.q) * cn * M.d], z = [Math.sin(M.q) * cn, Math.sin(M.n), Math.cos(M.q) * cn], x = [Math.cos(M.q), 0, -Math.sin(M.q)], y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
    const f = 1 / Math.tan(.42), as = W / H, n = .1, xa = 20, c = v => -(v[0] * e[0] + v[1] * e[1] + v[2] * e[2]), a = f / as, k = (xa + n) / (n - xa), l = 2 * xa * n / (n - xa), tz = c(z);
    return [new Float32Array([a * x[0], f * y[0], k * z[0], -z[0], a * x[1], f * y[1], k * z[1], -z[1], a * x[2], f * y[2], k * z[2], -z[2], a * c(x), f * c(y), k * tz + l, -tz]), e];
  };
  const hien = o => {
    const cu = T.vung + '|' + T.muc; T = { ...T, ...o }; const m = T.muc && D.find(d => d.la === 'm' && d.id === T.muc), ke = new Set();
    if (m) for (const n of N) if (n.g && (D[n.a] === m || D[n.b] === m)) ke.add(D[n.a]).add(D[n.b]);
    for (const d of D) {
      const co = d.la === 'v' ? !T.thay || D.some(x => x.vung === d.vung && x.la === 'm' && T.thay.has(x.id)) : !T.thay || T.thay.has(d.id), lq = !T.vung || d.vung === T.vung || ke.has(d);
      d.co_ = co; d.dich = !co ? .05 : lq ? 1 : .30; d.chon = d === m; d.ke = ke.has(d); d.ro = m ? d === m || ke.has(d) : T.vung && d.vung === T.vung;
    }
    for (const n of N) { const a = D[n.a], b = D[n.b], on = m ? n.g && (a === m || b === m) : T.vung && (a.vung === T.vung || b.vung === T.vung); n.dich = !(a.co_ && b.co_) ? .02 : on ? 1 : T.vung ? .10 : n.g ? .42 : .30; n.dro = on ? 1 : 0; }
    if (cu !== T.vung + '|' + T.muc || !cu) {
      const v = D.find(d => d.la === 'v' && d.id === T.vung), g = m || v;
      if (g) { const h = Math.atan2(g.p[0], g.p[2]); let q = Math.abs(g.p[2]) > .9 || Math.abs(g.p[0]) > .35 ? h * .62 : h * .4; if (g.p[2] < 0) q = Math.sign(g.p[0] || 1) * Math.min(1.25, Math.abs(q)); DI.q = q + Math.round((M.q - q) / 6.2832) * 6.2832; DI.n = .74; DI.t = g.p.map((x, k) => x * (k === 1 ? .8 : .82)); DI.d = goc() * .60; }
      else { DI.t = [0, .02, 0]; DI.d = goc(); DI.n = .52; }
      nghi = performance.now() + 9000; phong = 1;
    }
    canVe();
  };

  /* ===== Vẽ ===== */
  let chay = 0, truoc = 0, t = 0, song = true, thay = true, cham = 0, re = null, giuTay = null; const bat = new Map();
  const canVe = () => { if (!chay && song && thay && !document.hidden) { truoc = 0; chay = requestAnimationFrame(khungHinh); } };
  const chieu = (vp, p) => { const w = vp[3] * p[0] + vp[7] * p[1] + vp[11] * p[2] + vp[15]; return [(vp[0] * p[0] + vp[4] * p[1] + vp[8] * p[2] + vp[12]) / w * .5 * W + W / 2, H / 2 - (vp[1] * p[0] + vp[5] * p[1] + vp[9] * p[2] + vp[13]) / w * .5 * H, w]; };
  const chuNhan = vp => {
    const ds = [];
    for (const d of D) {
      const [x, y, w] = chieu(vp, d.p); d.sx = x; d.sy = y; d.sw = w;
      const co = d.la === 'v' ? d.co_ && (!T.vung || d.vung === T.vung || d === re) : d === re || d.co_ && (d.chon || W > 620 && d.ro); if (d.el.hidden === co) d.el.hidden = !co; if (!co) continue;
      const rong = d.rong ||= d.el.offsetWidth, ca = d.caoN ||= d.el.offsetHeight, xuong = d.la === 'v' ? 26 * 3 / w : 13 * 3 / w; ds.push({ d, x: Math.min(W - rong / 2 - 6, Math.max(rong / 2 + 6, x)), y: Math.min(H - ca - 4, Math.max(4, y + xuong)), rong, cao: ca, uu: d.chon || d === re ? 0 : d.ro ? 1 : 2, w });
    }
    /* Chữ không đè nhau: chữ quan trọng và gần đứng trước, chữ sau tránh xuống dưới; hết chỗ thì mờ đi */
    ds.sort((a, b) => a.uu - b.uu || a.w - b.w); const da = [];
    for (const o of ds) {
      let lan = 0, dung; while ((dung = da.find(k => Math.abs(k.x - o.x) < (k.rong + o.rong) / 2 + 4 && o.y < k.y + k.cao + 2 && k.y < o.y + o.cao + 2)) && lan++ < 7) o.y = lan % 2 && dung.y - o.cao - 3 > 4 && lan < 3 ? dung.y - o.cao - 3 : dung.y + dung.cao + 3;
      const het = dung || o.y + o.cao > H; if (!het) da.push(o);
      const s = o.d.el.style; o.d.ty = o.d.ty == null || YEN ? o.y : o.d.ty + (o.y - o.d.ty) * .3; s.transform = `translate(${(o.x - o.rong / 2).toFixed(1)}px,${o.d.ty.toFixed(1)}px)`; s.opacity = het ? 0 : (o.d.a * (o.uu < 2 ? 1 : Math.max(.45, Math.min(1, 1.9 - (o.w - M.d + 1) * .55)))).toFixed(2); s.pointerEvents = het ? 'none' : ''; o.d.el.classList.toggle('on', o.d.chon || o.d.la === 'v' && o.d.vung === T.vung);
    }
  };
  function khungHinh(luc) {
    chay = 0; const dt = truoc ? Math.min(.05, (luc - truoc) / 1000) : .016;
    if (truoc && !YEN) { cham = luc - truoc > 34 ? cham + 1 : Math.max(0, cham - .5); if (cham > 40 && DPR > .8) { DPR = Math.max(.75, DPR * .78); cham = 0; co(); } } /* máy đuối thì giảm độ nét, giữ mượt */
    truoc = luc; t += dt; if (tu && !T.vung && !giuTay && luc > nghi) DI.q += dt * .085;
    const k = YEN ? 1 : 1 - Math.exp(-dt * 4.2); let dong = 0; for (const c of ['q', 'n']) { const l = DI[c] - M[c]; M[c] += l * k; dong += Math.abs(l); } { const l = DI.d * phong - M.d; M.d += l * k; dong += Math.abs(l); } for (let i = 0; i < 3; i++) M.t[i] += (DI.t[i] - M.t[i]) * k;
    D.forEach((d, i) => { const l = d.dich - d.a; d.a += l * k; dong += Math.abs(l); const to = d.chon ? 1.7 : d === re ? 1.5 : d.ro ? 1.22 : 1; d.to = (d.to || 1) + (to - (d.to || 1)) * k; du.set([...d.p, d.co * d.to, ...d.mau, d.a, d.la === 'v' ? 3 : 'cdt'.indexOf(d.tt), d.chon ? 2 : d.moi ? 1 : 0], i * 10); });
    N.forEach((n, i) => { const l = n.dich - n.sang; n.sang += l * k; n.ro += (n.dro - n.ro) * k; for (let j = 0; j < DOAN * 2; j++) { const o = (i * DOAN * 2 + j) * 7; noiDu[o + 5] = n.sang; noiDu[o + 6] = n.ro; } });
    const [vp, e] = vpTinh(), dat_ = (m, them) => { gl.useProgram(m.p); gl.uniformMatrix4fv(m.u.vp, false, vp); if (m.u.t) gl.uniform1f(m.u.t, t); if (m.u.co) gl.uniform1f(m.u.co, them || 0); };
    gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const g = D.find(d => d.chon) || D.find(d => d.la === 'v' && d.id === T.vung); dat_(mVo); gl.uniform3fv(mVo.u.mat, e); gl.uniform3fv(mVo.u.tam, g ? g.p : [0, 9, 0]); gl.uniform1f(mVo.u.ro, g ? 1 : 0); gl.bindVertexArray(bVo.v); gl.drawElements(gl.TRIANGLES, dC.length, gl.UNSIGNED_INT, 0);
    dat_(mBui, cv.height * .010); gl.bindVertexArray(bBui.v); gl.drawArrays(gl.POINTS, 0, nB);
    if (D.length) {
      dat_(mNoi); gl.bindVertexArray(bNoi.v); gl.bindBuffer(gl.ARRAY_BUFFER, bNoi.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, noiDu); gl.drawArrays(gl.LINES, 0, N.length * DOAN * 2);
      dat_(mDiem, cv.height * 1.12); gl.bindVertexArray(bDiem.v); gl.bindBuffer(gl.ARRAY_BUFFER, bDiem.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, du); gl.drawArrays(gl.POINTS, 0, D.length); chuNhan(vp);
    }
    if (!YEN || dong > .01) canVe(); else truoc = 0;
  }

  /* ===== Tay người: kéo để xoay, chụm hoặc Ctrl + lăn để phóng ===== */
  const co = () => { W = khung.clientWidth || 1; H = khung.clientHeight || 1; cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR); D.forEach(d => { d.rong = d.caoN = 0; }); if (!T.vung) DI.d = goc(); canVe(); };
  const gan = (x, y, r) => { let tot = null, gn = r; for (const d of D) if (d.co_ && d.sw > 0) { const l = Math.hypot(d.sx - x, d.sy - y) - (d.la === 'v' ? 8 : 0); if (l < gn) { gn = l; tot = d; } } return tot; };
  const toi = e => { const b = cv.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; }, chon = d => d.la === 'v' ? goi.chonVung(d.id) : goi.chonMuc(d.id);
  const nghe = [
    [cv, 'pointerdown', e => { bat.set(e.pointerId, [e.clientX, e.clientY]); giuTay = { x: e.clientX, y: e.clientY, di: 0, xa: 0 }; cv.setPointerCapture?.(e.pointerId); }],
    [cv, 'pointermove', e => {
      if (bat.has(e.pointerId)) {
        const tr = bat.get(e.pointerId); bat.set(e.pointerId, [e.clientX, e.clientY]);
        if (bat.size === 2) { const [a, b] = [...bat.values()], xa = Math.hypot(a[0] - b[0], a[1] - b[1]); if (giuTay.xa) phong = Math.min(1.5, Math.max(.45, phong * giuTay.xa / xa)); giuTay.xa = xa; giuTay.di = 99; }
        else { const dx = e.clientX - tr[0], dy = e.clientY - tr[1]; giuTay.di += Math.abs(dx) + Math.abs(dy); if (giuTay.di > 5) { DI.q -= dx * .0075; DI.n = Math.min(1.45, Math.max(-.25, DI.n + dy * .006)); nghi = performance.now() + 6000; } }
        return canVe();
      }
      if (e.pointerType === 'touch') return; const d = gan(...toi(e), 20); if (d !== re) { re = d; cv.style.cursor = d ? 'pointer' : ''; goi.re?.(d && d.la === 'm' ? d.id : ''); canVe(); }
    }],
    ...['pointerup', 'pointercancel'].map(k => [cv, k, e => { bat.delete(e.pointerId); if (giuTay && giuTay.di <= 5 && k === 'pointerup') { const d = gan(...toi(e), e.pointerType === 'touch' ? 30 : 20); if (d) chon(d); else if (T.vung) goi.chonVung(''); } if (!bat.size) giuTay = null; }]),
    [cv, 'pointerleave', () => { if (re) { re = null; goi.re?.(''); canVe(); } }], [cv, 'wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); phong = Math.min(1.5, Math.max(.45, phong * Math.exp(e.deltaY * .0022))); nghi = performance.now() + 6000; canVe(); }],
    [nhan, 'click', e => { const b = e.target.closest('button'); if (b) chon(D.find(d => d.el === b)); }], [document, 'visibilitychange', canVe],
    [cv, 'webglcontextlost', e => { e.preventDefault(); huy(); goi.mat?.(); }],
  ];
  for (const [a, b, c] of nghe) a.addEventListener(b, c, b === 'wheel' ? { passive: false } : undefined);
  const roE = new ResizeObserver(co), ioE = new IntersectionObserver(([x]) => { thay = x.isIntersecting; canVe(); }); roE.observe(khung); ioE.observe(khung);
  function huy() { if (!song) return; song = false; cancelAnimationFrame(chay); roE.disconnect(); ioE.disconnect(); for (const [a, b, c] of nghe) a.removeEventListener(b, c); gl.getExtension('WEBGL_lose_context')?.loseContext(); cv.remove(); nhan.remove(); }
  DPR = Math.min(NHE ? 1.5 : 1.75, devicePixelRatio || 1); co();
  return { dat, hien, huy, canVe, quay: () => { tu = !tu; nghi = 0; canVe(); return tu; }, dangQuay: () => tu, gan: k => { phong = Math.min(1.5, Math.max(.45, phong * k)); nghi = performance.now() + 6000; canVe(); }, thang: () => { DI.q = Math.round(M.q / 6.2832) * 6.2832; DI.n = 1.32; nghi = performance.now() + 9000; canVe(); } };
};

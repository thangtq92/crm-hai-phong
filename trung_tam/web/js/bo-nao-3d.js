'use strict';
/* Bộ não 3D của màn Bản đồ bộ não: WebGL2 tự viết, không thư viện. Nền sáng, nhìn từ trên hơi chéo, mỗi vùng một màu, đậm dần theo phần đã có. Nếp gấp là ảnh tính sẵn nao-nep.jpg (ban-cat/ve-nep-nao.py).
   Chỉ vẽ khi có gì đổi, đứng yên thì không tốn máy.
   NaoCanh(khung, { chon(id), neo([{id, x, y}]), mat() }) trả { dat([{id, x, y, mau, pt}]), hien({chon, mo}), xoay(ngang, dọc), ve0, huy } hoặc null nếu máy không vẽ được: khi đó màn dùng danh sách.
   neo: chỗ của từng vùng trên màn, tính bằng điểm ảnh trong khung, để nối đường tới thẻ tên. */
window.NaoCanh = (khung, goi) => {
  const cv = document.createElement('canvas'), gl = cv.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true });
  if (!gl) return null;
  cv.setAttribute('aria-hidden', 'true');
  const YEN = matchMedia('(prefers-reduced-motion: reduce)').matches, NHE = matchMedia('(max-width: 860px)').matches, MAX = 14;

  /* Hình não: q là điểm trong vòng tròn đơn vị (não trải phẳng từ đỉnh xuống), h là cao thấp của nếp */
  const HINH = `const float PM=2.05;
    vec3 hinh(vec2 q,float h){float r=length(q),f=r*PM;vec2 u=r>1e-4?q/r:vec2(0.);vec3 d=vec3(sin(f)*u.x,cos(f),sin(f)*u.y);
      vec3 p=d*vec3(.80,.60,1.02);p.x*=1.+.10*d.z;p.z*=1.-.05*abs(d.x);if(p.y<0.)p.y*=.55;
      float k=exp(-pow(p.x/.055,2.));p.y-=.15*k*max(d.y,0.);p.z*=1.-.05*k;return p+d*(h-.5)*.085*(1.-.5*k)*(1.-.65*r*r*r);}`;
  const phang = (x, y) => [(x - .5) * 1.42, (y - .5) * 1.28]; // chỗ của vùng trên bản đồ gốc -> q
  const hinh = ([a, b]) => { const r = Math.hypot(a, b), f = r * 2.05, u = r ? [a / r, b / r] : [0, 0], d = [Math.sin(f) * u[0], Math.cos(f), Math.sin(f) * u[1]]; return [d[0] * .8 * (1 + .1 * d[2]), d[1] * .6 + .03, d[2] * 1.02 * (1 - .05 * Math.abs(d[0]))]; };

  let P, U = {}, luoiSo = 0;
  const dung = () => {
    P = gl.createProgram();
    for (const [k, s] of [[gl.VERTEX_SHADER, `in vec2 a;uniform mat4 vp;uniform sampler2D anh;uniform float lon;out vec2 q;${HINH}
      void main(){q=a;float h=texture(anh,a*.5+.5).r;gl_Position=vp*vec4(hinh(a,h)*lon,1.);}`],
    [gl.FRAGMENT_SHADER, `in vec2 q;out vec4 o;uniform sampler2D anh;uniform vec3 mat;uniform int n;uniform vec4 vg[${MAX}];uniform vec4 mv[${MAX}];${HINH}
      float cao(vec2 p){return texture(anh,p*.5+.5).r;}
      void main(){float e=.0075,h=cao(q);vec3 p=hinh(q,h),N=normalize(cross(hinh(q+vec2(0.,e),cao(q+vec2(0.,e)))-p,hinh(q+vec2(e,0.),cao(q+vec2(e,0.)))-p));if(dot(N,p)<0.)N=-N;
        float khuat=texture(anh,q*.5+.5).g;vec2 l=q+(vec2(cao(q*.55+.21),cao(q*.55-.33))-.5)*.10;
        float d1=9.,d2=9.;int k=0;for(int i=0;i<n;i++){vec2 g=l-vg[i].xy;float d=length(g)+(g.x!=0.&&abs(vg[i].x)>.05&&q.x*vg[i].x<0.?.6:0.);if(d<d1){d2=d1;d1=d;k=i;}else if(d<d2)d2=d;}
        vec3 su=vec3(.965,.950,.935),m=n>0?mv[k].rgb:vec3(.6,.7,.85);float ro=n>0?mv[k].a:.4,sang=n>0?vg[k].z:0.,mo=n>0?vg[k].w:0.;
        vec3 c=mix(su,m,max(mix(.34,.88,ro),sang*.80)*mix(1.,.30,mo));c=mix(c,su,smoothstep(.030,.006,d2-d1)*.75);
        vec3 V=normalize(mat-p),L=normalize(vec3(-.45,.95,-.35)),H=normalize(L+V);float df=max(dot(N,L),0.),tr=.5+.5*N.y,sp=pow(max(dot(N,H),0.),38.)*.20,vien=pow(1.-max(dot(N,V),0.),3.);
        vec3 bong=mix(vec3(.62,.60,.64),vec3(1.),khuat)*mix(vec3(.80,.80,.86),vec3(1.),smoothstep(.0,.5,h));
        vec3 r=c*bong*(vec3(.37,.39,.44)*tr+vec3(.70,.675,.64)*df+.08)+sp*khuat+vien*vec3(.05,.07,.11);r+=sang*(.03+m*.07);
        o=vec4(pow(clamp(r,0.,1.),vec3(.94)),1.);}`]]) {
      const x = gl.createShader(k); gl.shaderSource(x, '#version 300 es\nprecision highp float;\nprecision highp int;\n' + s); gl.compileShader(x);
      if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error('Não 3D: ' + gl.getShaderInfoLog(x)); gl.attachShader(P, x);
    }
    gl.bindAttribLocation(P, 0, 'a'); gl.linkProgram(P); if (!gl.getProgramParameter(P, gl.LINK_STATUS)) throw new Error('Não 3D: ' + gl.getProgramInfoLog(P));
    U = {}; for (const t of ['vp', 'anh', 'lon', 'mat', 'n', 'vg', 'mv']) U[t] = gl.getUniformLocation(P, t);
    /* Lưới tròn: vòng dày dần ra ngoài */
    const A = NHE ? 200 : 300, B = NHE ? 90 : 130, d = new Float32Array((A + 1) * (B + 1) * 2), chi = new Uint32Array(A * B * 6); let i = 0;
    for (let j = 0; j <= B; j++) for (let k = 0; k <= A; k++) { const r = j / B, t = k / A * Math.PI * 2; d[i++] = r * Math.cos(t); d[i++] = r * Math.sin(t); }
    i = 0; for (let j = 0; j < B; j++) for (let k = 0; k < A; k++) { const g = j * (A + 1) + k; chi.set([g, g + 1, g + A + 1, g + 1, g + A + 2, g + A + 1], i); i += 6; }
    luoiSo = chi.length; gl.bindVertexArray(gl.createVertexArray());
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, chi, gl.STATIC_DRAW);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([128, 230, 128]));
  };

  /* ===== Trạng thái, máy quay ===== */
  const Q0 = 0, N0 = 1.2, tron = t => 1 - (1 - t) ** 3; let W = 1, H = 1, V = [], q = Q0, n = N0, re = '', chon = '', mo = null, khung1 = 0, chay = null, co = false, song = true;
  const mau3 = m => [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16) / 255);
  const nhin = () => {
    const f = 1 / Math.tan(.24), as = W / H, xa = Math.max(4.75, 4.0 / Math.min(1, as * 1.06)), z = [Math.sin(q) * Math.cos(n), Math.sin(n), Math.cos(q) * Math.cos(n)], x = [Math.cos(q), 0, -Math.sin(q)], y = [z[1] * x[2], z[2] * x[0] - z[0] * x[2], -z[1] * x[0]], e = z.map(i => i * xa), c = v => -(v[0] * e[0] + v[1] * e[1] + v[2] * e[2]), a = f / as, g = .5, k = 20, m = (k + g) / (g - k), l = 2 * k * g / (g - k), tz = c(z);
    return [new Float32Array([a * x[0], f * y[0], m * z[0], -z[0], a * x[1], f * y[1], m * z[1], -z[1], a * x[2], f * y[2], m * z[2], -z[2], a * c(x), f * c(y), m * tz + l, -tz]), e];
  };
  const chieu = (M, p) => { const w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w * .5 + .5) * W, (.5 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w * .5) * H]; };
  const neo = () => { const [M] = nhin(); return V.map(v => { const [x, y] = chieu(M, hinh(v.q)); return { id: v.id, x, y }; }); };
  const ve = t => {
    khung1 = 0; if (!song || !co || gl.isContextLost()) return;
    let lon = 1; if (chay) { const k = Math.min(1, (t - chay.t) / chay.lau), s = tron(k); q = chay.q[0] + (chay.q[1] - chay.q[0]) * s; n = chay.n[0] + (chay.n[1] - chay.n[0]) * s; lon = chay.lon + (1 - chay.lon) * s; if (k >= 1) chay = null; }
    const dpr = Math.min(devicePixelRatio || 1, NHE ? 2 : 1.75), w = Math.round(W * dpr), h = Math.round(H * dpr); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(P);
    const [M, e] = nhin(), vg = new Float32Array(MAX * 4), mv = new Float32Array(MAX * 4);
    V.forEach((v, i) => { vg.set([...v.q, v.id === re || v.id === chon ? 1 : 0, chon && v.id !== chon || mo && !mo.has(v.id) ? 1 : 0], i * 4); mv.set([...v.m, v.pt], i * 4); });
    gl.uniformMatrix4fv(U.vp, false, M); gl.uniform3fv(U.mat, e); gl.uniform1f(U.lon, lon); gl.uniform1i(U.n, V.length); gl.uniform4fv(U.vg, vg); gl.uniform4fv(U.mv, mv); gl.uniform1i(U.anh, 0);
    gl.drawElements(gl.TRIANGLES, luoiSo, gl.UNSIGNED_INT, 0); goi.neo(neo()); if (chay) canVe();
  };
  const canVe = () => { if (!khung1 && song) khung1 = requestAnimationFrame(ve); };
  const toi = (q1, n1, lon = 1, lau = 520) => { chay = YEN ? null : { t: performance.now(), lau, q: [q, q1], n: [n, n1], lon }; if (YEN) { q = q1; n = n1; } canVe(); };

  /* ===== Tay, chuột ===== */
  const gan = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let g = Math.min(W, H) * .23, i = ''; for (const v of neo()) { const d = Math.hypot(v.x - x, v.y - y); if (d < g) { g = d; i = v.id; } } return i; };
  let keo = null;
  cv.addEventListener('pointerdown', e => { if (e.button) return; keo = { x: e.clientX, y: e.clientY, q, n, di: false }; });
  cv.addEventListener('pointermove', e => {
    if (!keo) { if (e.pointerType === 'mouse') { const i = gan(e); if (i !== re) { re = i; cv.style.cursor = i ? 'pointer' : 'grab'; goi.re?.(i); canVe(); } } return; }
    const dx = e.clientX - keo.x, dy = e.clientY - keo.y; if (!keo.di && Math.hypot(dx, dy) < 6) return;
    if (!keo.di) { keo.di = true; cv.setPointerCapture(e.pointerId); } chay = null; q = Math.max(-1.1, Math.min(1.1, keo.q - dx * .007)); if (e.pointerType === 'mouse') n = Math.max(.55, Math.min(1.45, keo.n + dy * .006)); canVe();
  });
  cv.addEventListener('pointerup', e => { const k = keo; keo = null; if (k && !k.di) { const i = gan(e); if (i) goi.chon(i); } });
  cv.addEventListener('pointercancel', () => { keo = null; }); cv.addEventListener('pointerleave', () => { if (re && !keo) { re = ''; goi.re?.(''); canVe(); } });
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); if (song) { huy(); goi.mat?.(); } });

  const quan = new ResizeObserver(() => { if (!khung.isConnected) return huy(); const r = khung.getBoundingClientRect(); if (r.width > 1 && r.height > 1) { W = r.width; H = r.height; canVe(); } });
  const huy = () => { song = false; cancelAnimationFrame(khung1); quan.disconnect(); cv.remove(); gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  dung(); khung.append(cv); quan.observe(khung);
  const anh = new Image(); anh.onload = () => { if (!song) return; gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, anh); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); co = true; toi(Q0, N0, .9); };
  anh.onerror = () => { if (song) { huy(); goi.mat?.(); } }; anh.src = '/tt/img/nao-nep.jpg?v=2';
  return {
    dat: ds => { V = ds.slice(0, MAX).map(v => ({ id: v.id, q: phang(v.x, v.y), m: mau3(v.mau), pt: v.pt })); canVe(); },
    hien: o => { chon = o.chon ?? chon; mo = o.mo === undefined ? mo : o.mo; canVe(); }, re: i => { if (i !== re) { re = i; canVe(); } },
    xoay: (a, b) => toi(Math.max(-1.1, Math.min(1.1, q + a)), Math.max(.55, Math.min(1.45, n + b))), ve0: () => toi(Q0, N0), huy,
  };
};

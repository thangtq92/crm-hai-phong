'use strict';
/* Máy vẽ hai cảnh vũ trụ. Cách làm: trung_tam/DOC.md, mục Bản đồ bộ não */
window.NaoVuTru = (khung, goi) => {
  const cv = document.createElement('canvas'), gl = cv.getContext('webgl2', { alpha: false, antialias: false, depth: false }); if (!gl) return null;
  const T = window.NaoTroi, H3 = window.NaoHinh, ten = document.createElement('div'); ten.className = 'bn-nhan-muc'; ten.hidden = true; cv.setAttribute('aria-hidden', 'true');
  const YEN = matchMedia('(prefers-reduced-motion: reduce)').matches, NHE = matchMedia('(max-width: 860px)').matches, rong = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
  const kep = (v, a, b) => Math.max(a, Math.min(b, v)), em = k => k < .5 ? 4 * k * k * k : 1 - (2 - 2 * k) ** 3 / 2, ra = k => 1 - (1 - k) ** 3;

  /* ===== Đồ dùng chung: nhiễu, ảnh nếp não, nhòe, ghép ===== */
  const KG = T.kho(gl), nh = T.khoiNhieu(gl, KG), nep = KG.giu(gl.createTexture(), 'deleteTexture'); gl.bindTexture(gl.TEXTURE_2D, nep); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([128, 230, 128]));
  const xuong = KG.ct(T.PHU, 'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec2 b;uniform float dau;void main(){vec3 s=vec3(0.);float w=0.;for(int i=0;i<4;i++){vec2 d=vec2(i%2==0?-1.:1.,i<2?-1.:1.);vec3 c=min(texture(a,q+d*b).rgb,vec3(24.));float k=dau>.5?1./(1.+max(c.r,max(c.g,c.b))):1.;s+=c*k;w+=k;}o=vec4(s/w,1.);}');
  const len = KG.ct(T.PHU, 'in vec2 q;out vec4 o;uniform sampler2D a;uniform vec2 b;uniform float k;void main(){vec3 s=texture(a,q).rgb*4.;for(int i=0;i<4;i++){vec2 d=vec2(i%2==0?-1.:1.,i<2?-1.:1.);s+=texture(a,q+d*b).rgb;s+=texture(a,q+(i<2?vec2(d.x,0.):vec2(0.,d.x))*b).rgb*2.;}o=vec4(s/16.*k,1.);}');
  const ghep = KG.ct(T.PHU, T.RUNG + 'in vec2 q;out vec4 o;uniform sampler2D a,b;uniform float k,sang;void main(){vec3 c=texture(a,q).rgb+texture(b,q).rgb*k;vec2 v=(q-.5)*vec2(1.,1.06);c*=1.-.62*smoothstep(.10,.62,dot(v,v)*1.9);c*=sang;c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));o=vec4(c+rung(gl_FragCoord.xy)/200.,1.);}');
  let F = null; const TANG = NHE ? 4 : 5;
  const taoKhung = (w, h) => {
    F?.K.huy(); const K = T.kho(gl), [trong, dang, kieu] = rong ? [gl.R11F_G11F_B10F, gl.RGB, gl.HALF_FLOAT] : [gl.RGBA8], t = [], fb = [];
    for (let i = 0; i <= TANG; i++) { const a = Math.max(2, w >> i), b = Math.max(2, h >> i), x = K.giu(gl.createTexture(), 'deleteTexture'), y = K.giu(gl.createFramebuffer(), 'deleteFramebuffer'); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, 1, trong, a, b); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.bindFramebuffer(gl.FRAMEBUFFER, y); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); t.push({ x, w: a, h: b }); fb.push(y); }
    const r = K.giu(gl.createRenderbuffer(), 'deleteRenderbuffer'); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, t[0].w, t[0].h); gl.bindFramebuffer(gl.FRAMEBUFFER, fb[0]); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('Não 3D: máy không có khung vẽ sáng rộng'); F = { K, t, fb, w, h };
  };

  /* ===== Trạng thái ===== */
  let C = null, KC = null, canh = null, troi = null, V = [], ds = [], W = 1, H = 1, q = 0, n = .9, lac = 0, xa = 1, nh1 = [0, 0, 0], re = '', reMuc = null, chon = '', mo = null, chay = null, co = false, song = true, thay = true, hen = 0, truoc = 0, t = 11, vao = 0, keo = null, chuot = [0, 0], lech = [0, 0], dong = 0, cham = 0, bac = window.NaoVuTru._bac || 0, gocNhin = null, daVe = 0, khoang = [0, 0];
  const BAC = [[1, 1], [.82, .8], [.7, .55], [.56, .38]], mau3 = m => [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16) / 255);
  const mauSang = m => { const d = Math.max(...m); return m.map(x => Math.min(1, (x / d) ** 1.25 * .92 + .08)); };
  let luot = 0; const datCanh = async ma => {
    const l = ++luot, K = T.kho(gl), c = window.NaoBoiCanh.lay(ma), tr = T.troi(gl, K, nh, NHE, ma === 'hanh-tinh' ? 1 : 0), moi = window.NaoVuTruCanh[ma]({ gl, K, nh, nep, NHE, YEN, goi: () => goi });
    try { await Promise.all([K.san(), KG.san()]); } catch (e) { K.huy(); throw e; } if (!song || l !== luot) { if (song) K.huy(); return false; }
    canh?.huy(); KC?.huy(); KC = K; C = c; troi = tr; canh = moi; q = lac = 0; n = canh.N0; xa = 1; nh1 = [0, 0, 0]; chay = null; gocNhin = null; daVe = 0; canh.nap(V); return true;
  };

  /* Máy quay: nhìn vào nh1, đứng xa bao nhiêu do cảnh tính, xa là hệ số lại gần */
  const nhin = () => {
    const q1 = q + lac + lech[0] * .035, n1 = n - lech[1] * .025, f = 1 / Math.tan(.24), as = W / H, [tr, du] = khoang, d0 = canh.xa(W, H, kep(goi.giua?.() ?? 1, .3, 1)) * kep(.84 / (1 - (tr + du) / H), 1, 1.4), d = d0 * xa, z = [Math.sin(q1) * Math.cos(n1), Math.sin(n1), Math.cos(q1) * Math.cos(n1)], x = [Math.cos(q1), 0, -Math.sin(q1)], y = [z[1] * x[2], z[2] * x[0] - z[0] * x[2], -z[1] * x[0]];
    const e = z.map((v, k) => v * d + nh1[k]), c = v => -(v[0] * e[0] + v[1] * e[1] + v[2] * e[2]), a = f / as, g = .2, k = 30, m = (k + g) / (g - k), l = 2 * k * g / (g - k), tz = c(z), s = (tr - du) / H; /* s: đẩy cảnh vào khoảng trống giữa đầu và chân sân khấu */
    return { P: new Float32Array([a * x[0], f * y[0] + s * z[0], m * z[0], -z[0], a * x[1], f * y[1] + s * z[1], m * z[1], -z[1], a * x[2], f * y[2] + s * z[2], m * z[2], -z[2], a * c(x), f * c(y) + s * tz, m * tz + l, -tz]), e, x, y, z, d, px: H / (2 * d * Math.tan(.24)), d0, px0: H / (2 * d0 * Math.tan(.24)) }; /* d0, px0: chưa tính lại gần, để xếp chỗ cho các vật */
  };
  const chieu = (P, p) => { const w = P[3] * p[0] + P[7] * p[1] + P[11] * p[2] + P[15]; return [((P[0] * p[0] + P[4] * p[1] + P[8] * p[2] + P[12]) / w * .5 + .5) * W, (.5 - (P[1] * p[0] + P[5] * p[1] + P[9] * p[2] + P[13]) / w * .5) * H, w]; };
  const khungHinh = () => { const m = nhin(), b = BAC[bac], net = Math.min(devicePixelRatio || 1, NHE ? 1.75 : 1.5) * b[0], w = Math.max(2, Math.round(W * net)), h = Math.max(2, Math.round(H * net)); return { ...m, tamNhin: nh1, W, H, w, h, net, muc: b[1], bac, t, vao, V, re, chon, mo, reMuc, yen: YEN, gan: 1 / xa, dich: [(q + lac) * 1.6 + lech[0] * .55, (n - canh.N0) * 1.6 - lech[1] * .4], chieu: p => chieu(m.P, p), giua: kep(goi.giua?.() ?? 1, .3, 1), dem: daVe }; };

  const ve = luc => {
    hen = 0; if (!song || !co || !khung.isConnected || gl.isContextLost()) return;
    const ban = chay || keo || luc < dong; if (!ban && !YEN && luc - truoc < 30) return canVe();
    const dt = truoc ? Math.min(.1, (luc - truoc) / 1000) : .016; if (truoc && !YEN && daVe > 12) { cham = luc - truoc > (ban ? 27 : 50) ? cham + 1 : Math.max(0, cham - .4); if (cham > 16 && bac < BAC.length - 1) { cham = -20; window.NaoVuTru._bac = ++bac; } } truoc = luc; if (!YEN) t += dt;
    if (chay) { const k = Math.min(1, (luc - chay.t) / chay.lau), s = (chay.em || ra)(k); q = chay.q[0] + (chay.q[1] - chay.q[0]) * s; n = chay.n[0] + (chay.n[1] - chay.n[0]) * s; xa = chay.xa[0] * (chay.xa[1] / chay.xa[0]) ** s; const dc = chay.toi?.() || chay.nh[1]; nh1 = chay.nh[0].map((v, i) => v + (dc[i] - v) * s); if (k >= 1) { const x = chay.xong; chay = null; if (x) return x(); } }
    vao = YEN ? 1 : Math.min(1, vao + dt * .7); const kl = Math.min(1, dt * 3.2); lech = lech.map((v, i) => YEN || keo ? 0 : v + (chuot[i] - v) * kl); if (!YEN && !keo) lac += (Math.sin(t * .16) * .10 * (luc > dong ? 1 : 0) - lac) * Math.min(1, dt * .8);
    V.forEach(v => { const s = v.id === re || v.id === chon ? 1 : 0, m = chon && v.id !== chon || mo && !mo.has(v.id) ? 1 : 0, k = YEN ? 1 : Math.min(1, dt * 8); v.sang += (s - v.sang) * k; v.mo += (m - v.mo) * k; });
    const z = khungHinh(); daVe++; if (cv.width !== z.w || cv.height !== z.h) { cv.width = z.w; cv.height = z.h; } if (!F || F.w !== z.w || F.h !== z.h) taoKhung(z.w, z.h); z.bay = 0; if (chay?.bay || chay?.lui) { const k = Math.min(1, (luc - chay.t) / chay.lau); z.bay = chay.bay ? k : 1 - k; z.bayId = chay.bay || chay.lui; } canh.xep(z);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, nh); gl.activeTexture(gl.TEXTURE0); gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb[0]); gl.viewport(0, 0, z.w, z.h); gl.depthMask(true); gl.disable(gl.DEPTH_TEST); gl.clear(gl.DEPTH_BUFFER_BIT); gl.depthMask(false);
    troi.nen(z); troi.sao(z); canh.than(z); troi.bang(z);
    /* Quầng sáng: thu nhỏ dần rồi cộng ngược lên */
    gl.disable(gl.BLEND); gl.useProgram(xuong.p); for (let i = 1; i <= TANG; i++) { gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb[i]); gl.viewport(0, 0, F.t[i].w, F.t[i].h); gl.bindTexture(gl.TEXTURE_2D, F.t[i - 1].x); gl.uniform2f(xuong.u.b, .5 / F.t[i].w, .5 / F.t[i].h); gl.uniform1f(xuong.u.dau, i === 1 ? 1 : 0); KG.o(); }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(len.p); for (let i = TANG; i > 1; i--) { gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb[i - 1]); gl.viewport(0, 0, F.t[i - 1].w, F.t[i - 1].h); gl.bindTexture(gl.TEXTURE_2D, F.t[i].x); gl.uniform2f(len.u.b, 1 / F.t[i].w, 1 / F.t[i].h); gl.uniform1f(len.u.k, .92); KG.o(); }
    gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, z.w, z.h); gl.useProgram(ghep.p); gl.bindTexture(gl.TEXTURE_2D, F.t[0].x); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, F.t[1].x); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(ghep.u.a, 0); gl.uniform1i(ghep.u.b, 1); gl.uniform1f(ghep.u.k, canh.QUANG / TANG); gl.uniform1f(ghep.u.sang, canh.SANG); KG.o();
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); canh.tren(z);
    goi.neo(z.bay > .02 || z.vao < .45 ? [] : canh.neo(z)); /* đang bay thì đường nối tạm ẩn */ if (reMuc) { const [x, y] = chieu(z.P, reMuc.p); ten.style.transform = `translate(${kep(x, 90, W - 90).toFixed(1)}px,${(y - 14).toFixed(1)}px) translate(-50%,-100%)`; }
    if (!YEN || chay) canVe(); else truoc = 0;
  };
  const canVe = () => { if (!hen && song && thay && !document.hidden) hen = requestAnimationFrame(ve); }, dungLai = () => { truoc = 0; canVe(); }, thuc = lau => { dong = Math.max(dong, performance.now() + lau); canVe(); };
  /* Máy quay chạy tới: q ngang, n dọc, xa hệ số lại gần, nh điểm nhìn */
  const toi = o => { const c = { q: q, n: n, xa: 1, nh: [0, 0, 0], ...o }; if (YEN) { q = c.q; n = c.n; xa = c.xa; nh1 = c.toi?.() || c.nh; canVe(); return c.xong?.(); } thuc((c.lau || 620) + 6000); chay = { t: performance.now(), lau: c.lau || 620, em: c.em, q: [q, c.q], n: [n, c.n], xa: [xa, c.xa], nh: [nh1, c.nh], toi: c.toi, xong: c.xong, bay: c.bay, lui: c.lui }; canVe(); };
  const gocChon = () => { const g = chon && canh?.gan(chon, false, khungHinh()); return g ? { xa: g.xa, nh: g.p } : { xa: 1, nh: [0, 0, 0] }; };

  /* ===== Tay, chuột ===== */
  const gan = e => { if (!co) return ['', null]; /* cảnh còn đang tải mà đã rê chuột */
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, z = khungHinh(); let g = e.pointerType === 'touch' ? 18 : 12, m = null, i = '';
    if (goi.muc) for (const d of canh.muc) { if (d.an || chon && d.vung !== chon) continue; const [a, b] = z.chieu(d.p), l = Math.hypot(a - x, b - y); if (l < g) { g = l; m = d; } }
    let k = 1; for (const v of canh.vung(z)) { const l = Math.hypot(v.x - x, v.y - y) / v.r; if (l < k) { k = l; i = v.id; } } return [m ? m.vung : i, m];
  };
  const datRe = (i, m) => { if (m !== reMuc) { reMuc = m; ten.hidden = !m; if (m) ten.textContent = m.ten; } if (i !== re) { re = i; goi.re?.(i); } cv.style.cursor = i ? 'pointer' : 'grab'; canVe(); };
  const bay = (id, xong) => { if (!co || !canh) return xong(); const g = !chay?.bay && canh.gan(id, true, khungHinh()); if (chay?.bay) return; if (YEN || !g || !song || !khung.isConnected) return xong(); datRe('', null); gocNhin = { id, q, n }; toi({ q: g.q ?? q, n: g.n ?? n, xa: g.xa, nh: g.p, toi: g.toi, lau: g.lau, em, xong, bay: id }); /* tab bị ẩn giữa chừng thì vẫn mở */ setTimeout(() => { if (chay?.bay && chay.xong === xong) { chay = null; xong(); } }, g.lau + 900); };
  cv.addEventListener('pointerdown', e => { if (e.button || !co || chay?.bay) return; keo = { x: e.clientX, y: e.clientY, q: q + lac, n, di: false }; });
  cv.addEventListener('pointermove', e => {
    if (e.pointerType === 'mouse') { const r = cv.getBoundingClientRect(); chuot = [(e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2]; } thuc(9000);
    if (!keo) { if (e.pointerType === 'mouse' && !chay?.bay) datRe(...gan(e)); return; }
    const dx = e.clientX - keo.x, dy = e.clientY - keo.y; if (!keo.di && Math.hypot(dx, dy) < 6) return;
    if (!keo.di) { keo.di = true; cv.setPointerCapture(e.pointerId); lac = 0; } chay = null; q = kep(keo.q - dx * .006, -1.3, 1.3); if (e.pointerType === 'mouse') n = kep(keo.n + dy * .005, canh.N[0], canh.N[1]); canVe();
  });
  cv.addEventListener('pointerup', e => { const k = keo; keo = null; if (k && !k.di) { const [i, m] = gan(e); if (m) goi.muc(m.k); else if (i) goi.chon(i); } });
  window.TenNhanh?.giu(cv, e => { const [i, m] = gan(e); if (!i && !m) return false; datRe(i, m); }, () => datRe('', null)); // chạm giữ: xem tên, không mở
  cv.addEventListener('pointercancel', () => { keo = null; }); cv.addEventListener('pointerleave', () => { chuot = [0, 0]; if (!keo) datRe('', null); });
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); if (song) { huy(); goi.mat?.(); } });

  /* ===== Gắn vào khung, dời khung, dọn ===== */
  const nhinThay = new IntersectionObserver(([x]) => { thay = x.isIntersecting; if (thay) dungLai(); });
  const quan = new ResizeObserver(() => { if (!khung.isConnected) { setTimeout(() => { if (song && !khung.isConnected) huy(); }, 1500); return; } const r = khung.getBoundingClientRect(); if (r.width > 1 && r.height > 1) { W = r.width; H = r.height; khoang = goi.khoang?.() || khoang; canVe(); } });
  const huy = () => { if (!song) return; song = false; khung.classList.remove('cho'); cancelAnimationFrame(hen); quan.disconnect(); nhinThay.disconnect(); document.removeEventListener('visibilitychange', dungLai); if (!gl.isContextLost()) { canh?.huy(); KC?.huy(); F?.K.huy(); KG.huy(); } cv.remove(); ten.remove(); gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  const gan1 = () => { khung.append(cv, ten); const r = khung.getBoundingClientRect(); W = Math.max(2, r.width); H = Math.max(2, r.height); khoang = goi.khoang?.() || [0, 0]; quan.observe(khung); nhinThay.observe(khung); };
  gan1(); document.addEventListener('visibilitychange', dungLai);
  const hong = e => { window.baoLoi?.(e); if (song) { huy(); goi.mat?.(); } };
  const moDau = () => { co = true; khung.classList.remove('cho'); q = -.35; n = canh.N0; xa = 1.18; vao = 0; toi({ q: 0, n: canh.N0, xa: 1, lau: 1500 }); };
  let coAnh; const anh = new Image(); anh.onload = () => { if (!song) return; gl.bindTexture(gl.TEXTURE_2D, nep); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, anh); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); coAnh(); };
  const doiAnh = new Promise((r, x) => { coAnh = r; anh.onerror = () => x(new Error('Não 3D: không tải được ảnh nếp não')); }); anh.src = '/tt/img/nao-nep.jpg?v=2';
  khung.classList.add('cho'); try { Promise.all([datCanh(goi.canh), doiAnh]).then(() => { if (song && canh && !co) moDau(); }).catch(hong); } catch (e) { huy(); throw e; }
  cv.doNet = () => ({ bac, khung: daVe, w: cv.width, h: cv.height }); // cho phép kiểm đo tốc độ
  let dau = '';
  const dat = d => {
    ds = d; const cu = Object.fromEntries(V.map(v => [v.id, v])); V = d.slice(0, H3.MAX).map((v, i) => ({ id: v.id, i, x: v.x, y: v.y, q: H3.phang(v.x, v.y), m: mauSang(mau3(v.mau)), g: mau3(v.mau), pt: v.pt, sang: cu[v.id]?.sang || 0, mo: cu[v.id]?.mo || 0, muc: v.muc || [] }));
    const k = JSON.stringify(V.map(v => [v.id, v.muc.map(m => m.k + m.tt + (m.an ? 1 : 0) + (m.gap ? 1 : 0))])); if (k !== dau) { dau = k; canh?.nap(V); reMuc = null; ten.hidden = true; } canVe();
  };
  return {
    vu: true, dat, bay, huy, song: () => song,
    async doiCanh(ma) { if (await datCanh(ma)) { vao = YEN ? 1 : 0; reMuc = null; ten.hidden = true; if (co) { xa = 1.12; toi({ q: 0, n: canh.N0, xa: 1, lau: 1100 }); } else doiAnh.then(() => { if (song && canh && !co) moDau(); }, () => { }); /* đổi lúc cảnh đầu còn đang tải */ dungLai(); } },
    chuyen(khungMoi, goiMoi) {
      const tuTam = goi.tam?.id; quan.disconnect(); nhinThay.disconnect(); cancelAnimationFrame(hen); hen = 0; khung = khungMoi; goi = goiMoi; chay = null; re = chon = ''; reMuc = null; mo = null; keo = null; dau = ''; V = []; gan1();
      if (goi.canh !== C?.ma) this.doiCanh(goi.canh).catch(hong); this._ve = () => { vao = 0; const g = !goi.tam && tuTam && canh.gan(tuTam, true, khungHinh()); if (goi.tam) { const v = gocNhin || { q, n }; q = v.q; n = v.n; nh1 = [0, 0, 0]; xa = canh.VAO || 1; } else if (g) { xa = g.xa; nh1 = g.p; vao = .72; } gocNhin = null; toi({ q: 0, n: canh.N0, xa: 1, lau: 1300, em, lui: g ? tuTam : '' }); };
    },
    xong() { if (this._ve && co) this._ve(); this._ve = null; },
    hien: o => { chon = o.chon ?? chon; mo = o.mo === undefined ? mo : o.mo; const g = gocChon(); if (co && !chay?.bay && o.chon !== undefined) toi({ ...g, lau: 900, em }); canVe(); },
    re: i => { if (i !== re) { re = i; thuc(1500); } }, xoay: (a, b) => co && toi({ ...gocChon(), q: kep(q + a, -1.3, 1.3), n: kep(n + b, canh.N[0], canh.N[1]) }), ve0: () => co && toi({ ...gocChon(), q: 0, n: canh.N0 }),
  };
};

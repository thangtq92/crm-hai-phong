'use strict';
/* Bộ não 3D của màn Bản đồ bộ não: WebGL2 tự viết, không thư viện. Vỏ não bằng kính trên nền xanh đêm, nếp gấp là đường sáng theo màu từng vùng, vùng có nhiều tri thức thì sáng hơn.
   Mỗi mục là một điểm sáng (đã có: đặc, đề xuất: vòng, còn trống: vòng đứt), mục liên quan nối bằng cung sáng chạy. Nếp gấp là ảnh tính sẵn nao-nep.jpg (ban-cat/ve-nep-nao.py); hình các khối ở bo-nao-hinh.js.
   Đứng yên vẽ 30 hình một giây, khuất màn thì dừng; máy yếu tự bớt nét rồi bớt quầng sáng.
   Bối cảnh (nền sáng, hạt, màu nước) ở bo-nao-canh.js: goi.canh là mã lúc mở, doiCanh(mã) đổi tại chỗ.
   NaoCanh(khung, { canh, chon(id), muc(khóa), re(id), neo([{id, x, y}]), mat() }) trả { dat([{id, x, y, mau, pt, muc: [{k, ten, tt, noi}]}]), hien({chon, mo}), re, doiCanh(mã), xoay(ngang, dọc), ve0, huy } hoặc null nếu máy không vẽ được: khi đó màn dùng danh sách.
   giua(): phần bề ngang trống ở giữa (0 đến 1) để não không nằm dưới hai cột thẻ.
   neo: chỗ của từng vùng trên màn, tính bằng điểm ảnh trong khung, để nối đường tới thẻ tên. */
window.NaoCanh = (khung, goi) => {
  const cv = document.createElement('canvas'), gl = cv.getContext('webgl2', { alpha: true, antialias: false, premultipliedAlpha: true });
  if (!gl) return null;
  const ten = document.createElement('div'); ten.className = 'bn-nhan-muc'; ten.hidden = true; cv.setAttribute('aria-hidden', 'true');
  const YEN = matchMedia('(prefers-reduced-motion: reduce)').matches, NHE = matchMedia('(max-width: 860px)').matches, H3 = window.NaoHinh, MAX = H3.MAX;
  const boM = {}; let C, M, hat = null, dsCu = [];
  const datCanh = ma => { C = window.NaoBoiCanh.lay(ma); M = boM[C.ma] ||= H3.chuongTrinh(gl, C); if (C.hat) hat ||= H3.hat(gl, NHE ? 9000 : 20000); }; datCanh(goi.canh);
  const vo = H3.vo(gl, NHE), tam = H3.vuong(gl), bui = H3.bui(gl, NHE ? 160 : 420);
  const anhNep = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, anhNep); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([128, 230, 128]));

  /* ===== Trạng thái, máy quay ===== */
  const Q0 = 0, N0 = NHE ? 1.12 : 1.02, NMIN = .62, NMAX = 1.45, tron = t => 1 - (1 - t) ** 3, kep = (v, a, b) => Math.max(a, Math.min(b, v));
  let W = 1, H = 1, V = [], D = [], diem = null, noi = null, q = Q0, n = N0, lac = 0, re = '', reMuc = null, chon = '', mo = null, chay = null, co = false, song = true, thay = true, khung1 = 0, truoc = 0, veLuc = 0, t = 0, nghi = 0, net = 1, quang = true, cham = 0, vao = 0, keo = null;
  const mau3 = m => [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16) / 255), sangLen = m => { if (C.sang) return m; const d = Math.max(...m); return m.map(x => Math.min(1, (x / d) ** 1.25 * .92 + .08)); };
  const nhin = () => {
    const q1 = q + lac, f = 1 / Math.tan(.24), as = W / H, xa = Math.max(5.35, 4.35 / Math.min(1, as * (goi.giua?.() ?? 1) * 1.06)), z = [Math.sin(q1) * Math.cos(n), Math.sin(n), Math.cos(q1) * Math.cos(n)], x = [Math.cos(q1), 0, -Math.sin(q1)], y = [z[1] * x[2], z[2] * x[0] - z[0] * x[2], -z[1] * x[0]], e = z.map((i, k) => i * xa + (k === 1 ? .06 : 0)), c = v => -(v[0] * e[0] + v[1] * e[1] + v[2] * e[2]), a = f / as, g = .5, k = 20, m = (k + g) / (g - k), l = 2 * k * g / (g - k), tz = c(z);
    return [new Float32Array([a * x[0], f * y[0], m * z[0], -z[0], a * x[1], f * y[1], m * z[1], -z[1], a * x[2], f * y[2], m * z[2], -z[2], a * c(x), f * c(y), m * tz + l, -tz]), e];
  };
  const chieu = (P, p) => { const w = P[3] * p[0] + P[7] * p[1] + P[11] * p[2] + P[15]; return [((P[0] * p[0] + P[4] * p[1] + P[8] * p[2] + P[12]) / w * .5 + .5) * W, (.5 - (P[1] * p[0] + P[5] * p[1] + P[9] * p[2] + P[13]) / w * .5) * H]; };
  const neo = P => V.map(v => { const [x, y] = chieu(P, H3.hinh(v.q, .05)); return { id: v.id, x, y }; });

  /* ===== Khung vẽ phụ: khử răng cưa rồi nhòe phần sáng thành quầng ===== */
  let F = null;
  const taoKhung = (w, h) => {
    if (F) { for (const x of F.tex) gl.deleteTexture(x); for (const x of F.fb) gl.deleteFramebuffer(x); for (const x of F.rb) gl.deleteRenderbuffer(x); }
    const mau = Math.min(4, gl.getParameter(gl.MAX_SAMPLES)), rb = [gl.RGBA8, gl.DEPTH_COMPONENT24].map(l => { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, mau, l, w, h); return r; });
    const f0 = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, rb[0]); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb[1]);
    const w4 = Math.max(1, w >> 2), h4 = Math.max(1, h >> 2), tex = [], fb = [f0];
    for (const [a, b] of [[w, h], [w4, h4], [w4, h4]]) { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, a, b); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const y = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, y); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); tex.push(x); fb.push(y); }
    F = { w, h, w4, h4, tex, fb, rb };
  };
  const dung = (m, P) => { gl.useProgram(m.p); if (m.u.vp) gl.uniformMatrix4fv(m.u.vp, false, P); if (m.u.t) gl.uniform1f(m.u.t, t); if (m.u.vao) gl.uniform1f(m.u.vao, vao); };
  const phu = (m, fb, w, h, tex) => { gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, w, h); gl.useProgram(m.p); tex.forEach((x, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); }); gl.activeTexture(gl.TEXTURE0); };

  const ve = luc => {
    khung1 = 0; if (!song || !co || !khung.isConnected || gl.isContextLost()) return;
    const yen = !chay && !keo && luc > nghi - 4200; if (yen && !YEN && luc - veLuc < 30) return canVe();
    const dt = veLuc ? Math.min(.1, (luc - veLuc) / 1000) : .016; veLuc = luc; t += dt;
    if (truoc && !YEN) { cham = luc - truoc > 60 ? cham + 1 : Math.max(0, cham - .5); if (cham > 14) { cham = 0; if (net > .62) net *= .8; else quang = false; } } truoc = luc;
    let lon = 1; if (chay) { const k = Math.min(1, (luc - chay.t) / chay.lau), s = tron(k); q = chay.q[0] + (chay.q[1] - chay.q[0]) * s; n = chay.n[0] + (chay.n[1] - chay.n[0]) * s; lon = chay.lon + (1 - chay.lon) * s; if (k >= 1) chay = null; }
    vao = YEN ? 1 : Math.min(1, vao + dt * .75); if (!YEN && !keo) lac += (Math.sin(t * .24) * .30 * (luc > nghi ? 1 : 0) - lac) * Math.min(1, dt * 1.1);
    const dpr = Math.min(devicePixelRatio || 1, NHE ? 2 : 1.6) * net, w = Math.max(2, Math.round(W * dpr)), h = Math.max(2, Math.round(H * dpr)); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } if (!F || F.w !== w || F.h !== h) taoKhung(w, h);
    const [P, e] = nhin(), vg = new Float32Array(MAX * 4), mv = new Float32Array(MAX * 4);
    V.forEach((v, i) => { const s = v.id === re || v.id === chon ? 1 : 0; v.sang += (s - v.sang) * (YEN ? 1 : Math.min(1, dt * 9)); vg.set([...v.q, v.sang, chon && v.id !== chon || mo && !mo.has(v.id) ? 1 : 0], i * 4); mv.set([...v.m, v.pt], i * 4); });
    gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb[0]); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindTexture(gl.TEXTURE_2D, anhNep);
    gl.disable(gl.DEPTH_TEST); dung(M.de, P); gl.bindVertexArray(tam); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    const mv_ = C.hat ? M.hat : M.vo; dung(mv_, P); gl.uniform3fv(mv_.u.mat, e); gl.uniform1f(mv_.u.lon, lon); gl.uniform1i(mv_.u.n, V.length); gl.uniform4fv(mv_.u.vg, vg); gl.uniform4fv(mv_.u.mv, mv);
    gl.enable(gl.DEPTH_TEST); if (C.hat) { gl.depthMask(false); gl.uniform1f(mv_.u.co, h * .0062); gl.bindVertexArray(hat.v); gl.drawArrays(gl.POINTS, 0, hat.so); } else { gl.bindVertexArray(vo.v); gl.drawElements(gl.TRIANGLES, vo.so, gl.UNSIGNED_INT, 0); gl.depthMask(false); }
    if (noi?.so) { dung(M.noi, P); gl.uniform2f(M.noi.u.co, w, h); gl.uniform1f(M.noi.u.day, dpr * 1.15); gl.uniform1f(M.noi.u.chon, V.findIndex(v => v.id === (chon || re))); gl.bindVertexArray(noi.v); gl.drawArrays(gl.TRIANGLES, 0, noi.so); }
    if (diem?.so) { dung(M.diem, P); gl.uniform1f(M.diem.u.co, h * (NHE ? .105 : .094) * Math.max(.5, Math.min(1, Math.sqrt(64 / Math.max(1, D.length))))); gl.uniform1f(M.diem.u.chon, V.findIndex(v => v.id === (chon || re))); gl.uniform1f(M.diem.u.re, reMuc ? D.indexOf(reMuc) : -1); gl.bindVertexArray(diem.v); gl.drawArrays(gl.POINTS, 0, diem.so); }
    if (C.bui) { dung(M.bui, P); gl.uniform1f(M.bui.u.co, h * .011); gl.bindVertexArray(bui.v); gl.drawArrays(gl.POINTS, 0, bui.so); }
    gl.depthMask(true); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, F.fb[0]); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, F.fb[1]); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.bindVertexArray(tam);
    const loe = quang && C.quang; if (loe) { phu(M.loc, F.fb[2], F.w4, F.h4, [F.tex[0]]); gl.uniform2f(M.loc.u.b, 1 / w, 1 / h); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); for (const s of [1, 2.4]) for (const [a, b, x, y] of [[1, 3, s, 0], [2, 2, 0, s]]) { phu(M.nhoe, F.fb[b], F.w4, F.h4, [F.tex[a]]); gl.uniform2f(M.nhoe.u.b, x / F.w4, y / F.h4); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); } }
    phu(M.ghep, null, w, h, [F.tex[0], F.tex[1]]); gl.uniform1i(M.ghep.u.a1, 0); gl.uniform1i(M.ghep.u.a2, 1); gl.uniform1f(M.ghep.u.k, loe ? 1 : 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    goi.neo(neo(P)); if (reMuc) { const [x, y] = chieu(P, reMuc.p); ten.style.transform = `translate(${kep(x, 90, W - 90).toFixed(1)}px,${(y - 16).toFixed(1)}px) translate(-50%,-100%)`; }
    if (!YEN || chay) canVe(); else truoc = 0;
  };
  const canVe = () => { if (!khung1 && song && thay && !document.hidden) khung1 = requestAnimationFrame(ve); }, dungLai = () => { truoc = veLuc = 0; canVe(); };
  const toi = (q1, n1, lon = 1, lau = 620) => { nghi = performance.now() + 5000; chay = YEN ? null : { t: performance.now(), lau, q: [q, q1], n: [n, n1], lon }; if (YEN) { q = q1; n = n1; } canVe(); };

  /* ===== Tay, chuột ===== */
  const gan = e => {
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, [P] = nhin(); let g = e.pointerType === 'touch' ? 18 : 13, m = null, i = '';
    if (goi.muc) for (const d of D) { if (d.an || chon && d.vung !== chon) continue; const [a, b] = chieu(P, d.p), l = Math.hypot(a - x, b - y); if (l < g) { g = l; m = d; } }
    g = Math.min(W, H) * .23; for (const v of neo(P)) { const l = Math.hypot(v.x - x, v.y - y); if (l < g) { g = l; i = v.id; } } return [m ? m.vung : i, m];
  };
  const datRe = (i, m) => { if (m !== reMuc) { reMuc = m; ten.hidden = !m; if (m) ten.textContent = m.ten; } if (i !== re) { re = i; goi.re?.(i); } cv.style.cursor = i ? 'pointer' : 'grab'; canVe(); };
  cv.addEventListener('pointerdown', e => { if (e.button) return; keo = { x: e.clientX, y: e.clientY, q: q + lac, n, di: false }; });
  cv.addEventListener('pointermove', e => {
    if (!keo) { if (e.pointerType === 'mouse') datRe(...gan(e)); return; }
    const dx = e.clientX - keo.x, dy = e.clientY - keo.y; if (!keo.di && Math.hypot(dx, dy) < 6) return;
    if (!keo.di) { keo.di = true; cv.setPointerCapture(e.pointerId); lac = 0; } chay = null; nghi = performance.now() + 5000; q = kep(keo.q - dx * .007, -1.3, 1.3); if (e.pointerType === 'mouse') n = kep(keo.n + dy * .006, NMIN, NMAX); canVe();
  });
  cv.addEventListener('pointerup', e => { const k = keo; keo = null; if (k && !k.di) { const [i, m] = gan(e); if (m) goi.muc(m.k); else if (i) goi.chon(i); } });
  window.TenNhanh?.giu(cv, e => { const [i, m] = gan(e); if (!i && !m) return false; datRe(i, m); }, () => datRe('', null)); // chạm giữ: xem tên, không mở
  cv.addEventListener('pointercancel', () => { keo = null; }); cv.addEventListener('pointerleave', () => { if (!keo) datRe('', null); });
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); if (song) { huy(); goi.mat?.(); } });

  const quan = new ResizeObserver(() => { if (!khung.isConnected) return huy(); const r = khung.getBoundingClientRect(); if (r.width > 1 && r.height > 1) { W = r.width; H = r.height; canVe(); } }), nhinThay = new IntersectionObserver(([x]) => { thay = x.isIntersecting; if (thay) dungLai(); });
  const huy = () => { song = false; cancelAnimationFrame(khung1); quan.disconnect(); nhinThay.disconnect(); document.removeEventListener('visibilitychange', dungLai); cv.remove(); ten.remove(); gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  khung.append(cv, ten); quan.observe(khung); nhinThay.observe(khung); document.addEventListener('visibilitychange', dungLai);
  const anh = new Image(); anh.onload = () => { if (!song) return; gl.bindTexture(gl.TEXTURE_2D, anhNep); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, anh); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); co = true; q = Q0 - .5; toi(Q0, N0, .86, 1100); };
  anh.onerror = () => { if (song) { huy(); goi.mat?.(); } }; anh.src = '/tt/img/nao-nep.jpg?v=2';
  let dau = '';
  return {
    dat: ds => {
      dsCu = ds;
      const cu = Object.fromEntries(V.map(v => [v.id, v.sang])); V = ds.slice(0, MAX).map(v => ({ id: v.id, q: H3.phang(v.x, v.y), m: sangLen(mau3(v.mau)), pt: v.pt, sang: cu[v.id] || 0, muc: v.muc || [] }));
      const k = JSON.stringify([C.sang, V.map(v => [v.id, v.muc.map(m => m.k + m.tt + (m.an ? 1 : 0))])]); if (k !== dau) { dau = k; D = H3.xepMuc(V); diem = H3.diem(gl, D, V, diem); noi = H3.noi(gl, D, V, noi); reMuc = null; ten.hidden = true; } canVe();
    },
    doiCanh(ma) { datCanh(ma); this.dat(dsCu); if (!YEN) vao = .25; dungLai(); },
    hien: o => { chon = o.chon ?? chon; mo = o.mo === undefined ? mo : o.mo; canVe(); }, re: i => { if (i !== re) { re = i; canVe(); } },
    xoay: (a, b) => toi(kep(q + a, -1.3, 1.3), kep(n + b, NMIN, NMAX)), ve0: () => toi(Q0, N0), huy,
  };
};

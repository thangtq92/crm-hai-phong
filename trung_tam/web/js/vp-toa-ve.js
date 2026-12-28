'use strict';
/* Màn Văn phòng, bối cảnh nhiều tầng, phần vẽ: đưa vỏ tòa nhà lên card hình, tính bóng nắng và ánh trời một lần lúc mở (không cần ảnh tính sẵn),
   rồi vẽ chung khung với các phòng trong vp-canh.js. Đổi bối cảnh thì bo() trả hết bộ nhớ card hình. */
(() => {
  const VP = window.VP, HUONG = 18, CO_LOP = 512, CO_BONG = 2048;
  const don = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cheo = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  /* Máy chiếu song song nhìn theo hướng -h, trùm quả cầu tâm t bán kính R. Trả ma trận ra tọa độ cắt */
  const songSong = (h, t, R) => { const Z = don(h), X = don(cheo(Math.abs(Z[1]) > .95 ? [1, 0, 0] : [0, 1, 0], Z)), Y = cheo(Z, X), k = 1 / R, o = new Float32Array(16); [X, Y, Z.map(v => -v)].forEach((a, r) => { for (let c = 0; c < 3; c++) o[c * 4 + r] = a[c] * k; o[12 + r] = -cham(a, t) * k; }); o[15] = 1; return o; };
  const NUA = new Float32Array([.5, 0, 0, 0, 0, .5, 0, 0, 0, 0, .5, 0, .5, .5, .5, 1]), roi = m => VP.nhan(NUA, m);

  /* Chương trình GLSL dùng lại giữa các bối cảnh. Biên dịch cùng lúc và chờ không chặn màn, vì lần đầu mất chừng hai, ba giây */
  VP.nauToa = async may => {
    if (may._ctToa) return; const T = VP.TOA, gl = may.gl, x = gl.getExtension('KHR_parallel_shader_compile'), mo = [['vo', T.dinh, T.to], ['kinh', T.dinh, T.kinh], ['nuoc', T.dinh, T.nuoc], ['troi', T.dinhTroi, T.troi], ['sau', T.dinhSau, T.sau], ['e', T.dinhE, T.e(HUONG)]].map(([k, a, b]) => [k, may.lapMo(a, b)]);
    for (let i = 0; x && i < 400 && !gl.isContextLost() && mo.some(([, m]) => !gl.getProgramParameter(m.p, x.COMPLETION_STATUS_KHR)); i++) await new Promise(r => setTimeout(r, 30)); may._ctToa = Object.fromEntries(mo.map(([k, m]) => [k, may.lapXong(m)]));
  };

  VP.Vo = class {
    /* h: hình khối từ VP.Toa.xong(); bc: khai báo bối cảnh (nắng, trời, tâm...) */
    constructor(may, h, bc) {
      this.may = may; this.bc = bc; this.ct = may._ctToa; this.tx = []; const gl = this.gl = may.gl; this.dem = []; const vb = d => { const b = gl.createBuffer(); this.dem.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); };
      this.va = gl.createVertexArray(); gl.bindVertexArray(this.va); const nap = (d, i, n, k, c) => { vb(d); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, k, c, 0, 0); }; nap(h.p, 0, 3, gl.FLOAT, false); nap(h.n, 1, 4, gl.BYTE, false); nap(h.u, 2, 2, gl.FLOAT, false); nap(h.c, 3, 4, gl.UNSIGNED_BYTE, true);
      const N = VP.CL.nuoc, tinh = [], nuoc = []; for (let k = 0; k < h.i.length; k += 3) (h.n[h.i[k] * 4 + 3] === N ? nuoc : tinh).push(h.i[k], h.i[k + 1], h.i[k + 2]); this.nv = h.nv; this.nT = tinh.length; this.nN = nuoc.length; this.nK = h.g.length; this.vat = []; let dau = this.nT + this.nN + this.nK; const phu = []; for (const v of h.vat) { this.vat.push({ ...v, dau, so: v.i.length }); dau += v.i.length; phu.push(v.i); }
      const ix = new Uint32Array(dau); ix.set(tinh); ix.set(nuoc, this.nT); ix.set(h.g, this.nT + this.nN); this.vat.forEach((v, k) => ix.set(phu[k], v.dau)); const eb = gl.createBuffer(); this.dem.push(eb); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, eb); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW); gl.bindVertexArray(null);
      this.nang = don(bc.nang.huong); this.lan = 0; this.uBien = this.giu(may.hoa(bc.bien(), { muot: 1, mip: 1, a: 1 })); this.tinhSang();
    }
    giu(t) { this.tx.push(t); return t; }
    /* Bản đồ bóng của nắng và phần trời nhìn thấy từ từng đỉnh */
    tinhSang() {
      const gl = this.gl, bc = this.bc, c = this.ct, f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.va);
      const soi = t => { for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(t, k, v); };
      const sau = (m, co) => { gl.viewport(0, 0, co, co); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(c.sau.p); gl.uniformMatrix4fv(c.sau.u.uVP, false, m); gl.drawElements(gl.TRIANGLES, this.nT, gl.UNSIGNED_INT, 0); };
      this.uBong = this.giu(gl.createTexture()); gl.bindTexture(gl.TEXTURE_2D, this.uBong); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, CO_BONG, CO_BONG); soi(gl.TEXTURE_2D); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.uBong, 0); gl.drawBuffers([gl.NONE]); const mb = songSong(this.nang, bc.tam, bc.tamR); sau(mb, CO_BONG); this.mBong = roi(mb);
      const lop = gl.createTexture(), M = new Float32Array(16 * HUONG), H = new Float32Array(3 * HUONG); gl.bindTexture(gl.TEXTURE_2D_ARRAY, lop); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.DEPTH_COMPONENT16, CO_LOP, CO_LOP, HUONG); soi(gl.TEXTURE_2D_ARRAY);
      for (let i = 0; i < HUONG; i++) { const y = .1 + .88 * (i + .5) / HUONG, r = Math.sqrt(1 - y * y), a = i * 2.39996, h = [Math.cos(a) * r, y, Math.sin(a) * r], m = songSong(h, bc.tam, bc.tamR); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, lop, 0, i); sau(m, CO_LOP); M.set(roi(m), i * 16); H.set(h, i * 3); }
      const cao = Math.ceil(this.nv / 1024); this.uE = this.giu(this.may.hoa(null, { rong: 1024, cao })); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, null, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.uE, 0); gl.drawBuffers([gl.COLOR_ATTACHMENT0]); gl.viewport(0, 0, 1024, cao); gl.disable(gl.DEPTH_TEST); gl.useProgram(c.e.p);
      gl.uniformMatrix4fv(c.e.u['uM[0]'], false, M); gl.uniform3fv(c.e.u['uH[0]'], H); gl.uniform2f(c.e.u.uCo, 1024, cao); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, lop); gl.uniform1i(c.e.u.uLop, 0); gl.drawArrays(gl.POINTS, 0, this.nv);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteTexture(lop); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
    }
    dung(k, gio, lech = [0, 0]) {
      const gl = this.gl, m = this.may, { p, u } = this.ct[k], b = this.bc, t = b.troi; gl.useProgram(p); const tx = (ten, x, i) => { if (u[ten]) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); gl.uniform1i(u[ten], i); } }; tx('uE', this.uE, 0); tx('uBong', this.uBong, 1); tx('uBien', this.uBien, 2); tx('uAnh', m.tx.uAnh, 3);
      if (u.uVP) gl.uniformMatrix4fv(u.uVP, false, m.vp); if (u.uBongM) gl.uniformMatrix4fv(u.uBongM, false, this.mBong); if (u.uLech) gl.uniform2f(u.uLech, ...lech); if (u.uGio) gl.uniform1f(u.uGio, gio); if (u.uDoi) gl.uniform4f(u.uDoi, 0, 0, 0, 0); if (u.uXa) gl.uniform2f(u.uXa, b.xa || 34, b.sang ?? .1); if (u.uNha) gl.uniform4f(u.uNha, b.khung[0], b.khung[1], b.matNuoc ?? 0, b.den ?? 0); if (u.uRung) { const a = this.lan * .618; gl.uniform2f(u.uRung, a % 1, (this.lan * .37) % 1); } if (u.uMay) gl.uniform4f(u.uMay, ...t.may);
      for (const [ten, v] of [['uMat', m.mat], ['uTia', this.nang], ['uNang', b.nang.mau], ['uDinhTroi', t.dinh], ['uChanTroi', t.chan], ['uSuong', t.suong], ['uDat', t.dat]]) if (u[ten]) gl.uniform3fv(u[ten], v); return u;
    }
    /* Phần đứng yên, vẽ vào bộ đệm cộng dồn cùng các phòng */
    tinh(l) {
      const gl = this.gl, m = this.may, [W, H] = m.co; this.lan = m.k; const u = this.dung('vo', 0, [l[0] * 2 / W, l[1] * 2 / H]); gl.uniform1f(u.uGio, 0); gl.bindVertexArray(this.va); gl.drawElements(gl.TRIANGLES, this.nT, gl.UNSIGNED_INT, 0);
      const c = m.may, k = this.dung('troi', 0), ca = Math.cos(c.nga), sa = Math.sin(c.nga), a = Math.sin(c.xoay), b = Math.cos(c.xoay), t = Math.tan(.25), [lx, ly] = m.le || [0, 0]; gl.uniform3f(k.uX, b, 0, -a); gl.uniform3f(k.uY, -a * sa, ca, -b * sa); gl.uniform3f(k.uZ, a * ca, sa, b * ca); gl.uniform4f(k.uGoc, t * m.rong / m.cao, t, lx, ly); gl.bindVertexArray(m.trong); gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    /* Phần chuyển động: xe, thuyền, buồng thang máy, mặt nước */
    dong(gio) {
      const gl = this.gl; this.lan = 0; gl.bindVertexArray(this.va); const u = this.dung('vo', gio); for (const v of this.vat) for (const q of v.o(gio)) { gl.uniform4f(u.uDoi, ...q); gl.drawElements(gl.TRIANGLES, v.so, gl.UNSIGNED_INT, v.dau * 4); }
      if (this.nN) { this.dung('nuoc', gio); gl.drawElements(gl.TRIANGLES, this.nN, gl.UNSIGNED_INT, this.nT * 4); }
    }
    kinh(gio) { const gl = this.gl; this.dung('kinh', gio); gl.bindVertexArray(this.va); gl.drawElements(gl.TRIANGLES, this.nK, gl.UNSIGNED_INT, (this.nT + this.nN) * 4); }
    /* Bóng dưới gầm xe, cùng dạng với bóng dưới chân người */
    bong(gio) { const o = []; for (const v of this.vat) if (v.bong) for (const q of v.o(gio)) o.push(q[0], q[1] + .03, q[2], q[3], ...v.bong, .62, 0); return o; }
    bo() { const gl = this.gl; for (const t of this.tx) gl.deleteTexture(t); for (const b of this.dem) gl.deleteBuffer(b); gl.deleteVertexArray(this.va); this.tx = []; this.dem = []; }
  };
})();

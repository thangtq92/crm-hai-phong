'use strict';
/* Màn Văn phòng, phần 5: máy vẽ. Cảnh tĩnh vẽ vào bộ đệm, máy quay đứng yên thì cộng dồn 16 khung lệch nhau cho nét như ảnh chụp;
   mỗi khung hình sau đó chỉ vẽ màn hình máy tính, người, bóng và kính nên máy yếu vẫn mượt. */
(() => {
  const VP = window.VP, LECH = Array.from({ length: 16 }, (_, i) => { const h = (k, b) => { let f = 1, r = 0; while (k) { f /= b; r += f * (k % b); k = k / b | 0; } return r; }; return [h(i + 1, 2) - .5, h(i + 1, 3) - .5]; });
  VP.nhan = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) o[i * 4 + j] = a[j] * b[i * 4] + a[4 + j] * b[i * 4 + 1] + a[8 + j] * b[i * 4 + 2] + a[12 + j] * b[i * 4 + 3]; return o; };
  const phoiCanh = (f, ti, n, x) => { const t = 1 / Math.tan(f / 2); return [t / ti, 0, 0, 0, 0, t, 0, 0, 0, 0, (x + n) / (n - x), -1, 0, 0, 2 * x * n / (n - x), 0]; };
  VP.May = class {
    constructor(cv, anh, canh) {
      this.cv = cv; const gl = this.gl = cv.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('Trình duyệt này chưa vẽ được 3D. Hãy mở bằng Chrome hoặc Edge bản mới');
      this.dong = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float'); this.ct = {}; const T = VP.TO;
      for (const [k, a, b] of [['canh', T.dinhCanh, T.canh], ['kinh', T.dinhCanh, T.kinh], ['chep', T.dinhTam, T.chep], ['hien', T.dinhTam, T.hien], ['bong', T.dinhBong, T.bong]]) this.ct[k] = this.lap(a, b);
      this.va = gl.createVertexArray(); gl.bindVertexArray(this.va); const nap = (d, i, n, kieu, chuan) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, kieu, chuan, 0, 0); };
      nap(canh.p, 0, 3, gl.FLOAT); nap(canh.n, 1, 4, gl.BYTE); nap(canh.u, 2, 2, gl.FLOAT); nap(canh.c, 3, 4, gl.UNSIGNED_BYTE, true); nap(canh.o, 4, 1, gl.UNSIGNED_BYTE); this.doiPhong = new Float32Array(128); // bảng dời phòng, xem VP.TO.DOI
      const tinh = [], man = []; for (let k = 0; k < canh.i.length; k += 3) { const c = canh.n[canh.i[k] * 4 + 3]; (c === 9 || c === 14 ? man : tinh).push(canh.i[k], canh.i[k + 1], canh.i[k + 2]); } this.nT = tinh.length; this.nM = man.length; this.nK = canh.g.length;
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); const ix = new Uint32Array(this.nT + this.nM + this.nK); ix.set(tinh); ix.set(man, this.nT); ix.set(canh.g, this.nT + this.nM); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW);
      this.tx = { uSan: this.hoa(anh.san, { muot: 1, mip: 1 }), uDinh: this.hoa(anh.dinh), uAnh: this.hoa(anh.man, { muot: 1, mip: 1, a: 1 }), uDen: this.hoa(this.denTran(), { muot: 1, mip: 1 }), uBat: this.hoa(null, { rong: 256, cao: 1, mot: 1, du: new Uint8Array(256).fill(255) }) };
      this.bongVa = gl.createVertexArray(); gl.bindVertexArray(this.bongVa); this.bongDem = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.bongDem); for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null);
      this.trong = gl.createVertexArray(); this.may = { x: 16, y: 0, z: 10.2, d: 42, nga: .92, xoay: 0 }; this.k = 0; this.co = [0, 0]; this.ti = 1;
    }
    lap(a, b) { return this.lapXong(this.lapMo(a, b)); }
    /* Chia hai bước để nhiều phần tô biên dịch cùng lúc (vp-toa-ve.js) */
    lapMo(a, b) { const gl = this.gl, p = gl.createProgram(), s = [[gl.VERTEX_SHADER, a], [gl.FRAGMENT_SHADER, b]].map(([k, m]) => { const o = gl.createShader(k); gl.shaderSource(o, m); gl.compileShader(o); gl.attachShader(p, o); return o; }); gl.linkProgram(p); return { p, s }; }
    lapXong({ p, s }) { const gl = this.gl; if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error('GLSL ' + s.map(o => gl.getShaderInfoLog(o)).join('') + gl.getProgramInfoLog(p)); const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const t = gl.getActiveUniform(p, i).name; u[t] = gl.getUniformLocation(p, t); } return { p, u }; }
    hoa(anh, o = {}) {
      const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      if (anh) gl.texImage2D(gl.TEXTURE_2D, 0, o.a ? gl.RGBA : gl.RGB8, o.a ? gl.RGBA : gl.RGB, gl.UNSIGNED_BYTE, anh); else gl.texImage2D(gl.TEXTURE_2D, 0, o.kieu || (o.mot ? gl.R8 : gl.RGBA8), o.rong, o.cao, 0, o.dang || (o.mot ? gl.RED : gl.RGBA), o.so || gl.UNSIGNED_BYTE, o.du || null);
      const M = o.muot ? gl.LINEAR : gl.NEAREST; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, M); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, o.mip ? gl.LINEAR_MIPMAP_LINEAR : M); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); if (o.mip) gl.generateMipmap(gl.TEXTURE_2D); return t;
    }
    denTran() { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 1024; c.height = 512; g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 512); g.fillStyle = '#fff'; for (const [x, z, a, b] of VP.DEN) g.fillRect((x - a / 2) * 32, (z - b / 2) * 25.6, a * 32, b * 25.6); return c; }
    /* Bật tắt màn hình ở từng ghế: 0..255 */
    bat(ds) { const s = ds.join(); if (s === this._bat) return; this._bat = s; const gl = this.gl, a = new Uint8Array(256); a.set(ds); gl.bindTexture(gl.TEXTURE_2D, this.tx.uBat); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 1, gl.RED, gl.UNSIGNED_BYTE, a); }
    coLai(w, h) {
      const gl = this.gl, dpr = Math.min(devicePixelRatio || 1, 2) * this.ti, W = Math.max(2, Math.round(w * dpr)), H = Math.max(2, Math.round(h * dpr)); if (this.co[0] === W && this.co[1] === H) return; this.co = [W, H]; this.rong = w; this.cao = h; this.cv.width = W; this.cv.height = H; for (const k of ['f1', 'f2']) { if (this[k]) { gl.deleteFramebuffer(this[k].f); gl.deleteTexture(this[k].t); gl.deleteTexture(this[k].s || null); } }
      const tao = (dong, sau) => { const f = gl.createFramebuffer(), t = this.hoa(null, { rong: W, cao: H, muot: 1, ...(dong ? { kieu: gl.RGBA16F, dang: gl.RGBA, so: gl.HALF_FLOAT } : {}) }), s = sau && this.hoa(null, { rong: W, cao: H, kieu: gl.DEPTH_COMPONENT24, dang: gl.DEPTH_COMPONENT, so: gl.UNSIGNED_INT }); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); if (s) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, s, 0); return { f, t, s }; };
      this.f1 = tao(false, true); this.f2 = tao(this.dong, false); gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.k = 0;
    }
    tinhMay() { const m = this.may, c = Math.cos(m.nga), s = Math.sin(m.nga), a = Math.sin(m.xoay), b = Math.cos(m.xoay), mat = this.mat = [m.x + a * c * m.d, (m.y || 0) + s * m.d, m.z + b * c * m.d], X = [b, 0, -a], Z = [a * c, s, b * c], Y = [-a * s, c, -b * s], d = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2], V = [X[0], Y[0], Z[0], 0, X[1], Y[1], Z[1], 0, X[2], Y[2], Z[2], 0, -d(X, mat), -d(Y, mat), -d(Z, mat), 1]; const P = phoiCanh(.5, this.rong / this.cao, Math.max(.3, m.d * .25), m.d + (this.vo ? 520 : 60)), [lx, ly] = this.le || [0, 0]; P[8] = -lx; P[9] = -ly; this.vp = VP.nhan(P, V); } // le: dời tâm hình để chừa chỗ bảng số
    /* Điểm trong nhà -> điểm trên màn (px) */
    chieu(x, y, z) { const v = this.vp, w = v[3] * x + v[7] * y + v[11] * z + v[15]; return [(v[0] * x + v[4] * y + v[8] * z + v[12]) / w * .5 * this.rong + this.rong / 2, this.cao / 2 - (v[1] * x + v[5] * y + v[9] * z + v[13]) / w * .5 * this.cao, w]; }
    /* Điểm trên màn -> điểm trên sàn */
    san(px, py, y = 0) { const m = this.may, c = Math.cos(m.nga), s = Math.sin(m.nga), a = Math.sin(m.xoay), b = Math.cos(m.xoay), t = Math.tan(.25), [lx, ly] = this.le || [0, 0], u = (px / this.rong * 2 - 1 - lx) * t * this.rong / this.cao, v = (1 - py / this.cao * 2 - ly) * t, d = [b * u - a * s * v - a * c, c * v - s, -a * u - b * s * v - b * c], k = (y - this.mat[1]) / d[1]; return [this.mat[0] + d[0] * k, this.mat[2] + d[2] * k]; }
    dung(k, gio) { const gl = this.gl, c = this.ct[k] || k; gl.useProgram(c.p); let i = 0; for (const t of ['uSan', 'uDinh', 'uAnh', 'uDen', 'uBat']) if (c.u[t] !== undefined) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, this.tx[t]); gl.uniform1i(c.u[t], i++); } if (c.u.uVP) gl.uniformMatrix4fv(c.u.uVP, false, this.vp); if (c.u.uMat) gl.uniform3fv(c.u.uMat, this.mat); if (c.u['uDoi[0]']) gl.uniform4fv(c.u['uDoi[0]'], this.doiPhong); if (c.u.uGio) gl.uniform1f(c.u.uGio, gio); if (c.u.uLech) gl.uniform2f(c.u.uLech, 0, 0); return c; }
    doi() { this.k = 0; }
    ve(gio, nguoi, bong) {
      const gl = this.gl, [W, H] = this.co; if (gl.isContextLost() || W < 3) return; if (!this.k) this.tinhMay(); gl.viewport(0, 0, W, H); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.enable(gl.CULL_FACE);
      if (this.k < 16) { // cảnh tĩnh
        const c = this.dung('canh', 0); gl.bindFramebuffer(gl.FRAMEBUFFER, this.f1.f); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const l = this.k ? LECH[this.k] : [0, 0]; gl.uniform2f(c.u.uLech, l[0] * 2 / W, l[1] * 2 / H); gl.bindVertexArray(this.va); gl.drawElements(gl.TRIANGLES, this.nT, gl.UNSIGNED_INT, 0); this.vo?.tinh(l);
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.f2.f); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendColor(0, 0, 0, 1 / (this.k + 1)); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); if (!this.k) gl.disable(gl.BLEND); const h = this.ct.chep; gl.useProgram(h.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.f1.t); gl.uniform1i(h.u.uA, 0); gl.bindVertexArray(this.trong); gl.drawArrays(gl.TRIANGLES, 0, 3); this.k++;
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.ALWAYS); const h = this.ct.hien; gl.useProgram(h.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.f2.t); gl.uniform1i(h.u.uA, 0); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.f1.s); gl.uniform1i(h.u.uS, 1); gl.uniform2f(h.u.uCo, W, H); gl.bindVertexArray(this.trong); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LEQUAL);
      this.dung('canh', gio); gl.bindVertexArray(this.va); gl.drawElements(gl.TRIANGLES, this.nM, gl.UNSIGNED_INT, this.nT * 4); this.vo?.dong(gio);
      if (bong?.length) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.disable(gl.CULL_FACE); this.dung('bong'); gl.bindVertexArray(this.bongVa); gl.bindBuffer(gl.ARRAY_BUFFER, this.bongDem); gl.bufferData(gl.ARRAY_BUFFER, bong, gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, bong.length / 8); gl.depthMask(true); gl.disable(gl.BLEND); }
      gl.enable(gl.CULL_FACE); nguoi?.(this, gio);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.disable(gl.CULL_FACE); this.dung('kinh', gio); gl.bindVertexArray(this.va); gl.drawElements(gl.TRIANGLES, this.nK, gl.UNSIGNED_INT, (this.nT + this.nM) * 4); this.vo?.kinh(gio); gl.depthMask(true); gl.bindVertexArray(null);
    }
    /* Đổi bối cảnh: vỏ tòa nhà (vp-toa-ve.js) và chỗ đứng mới của từng phòng; null là mặt bằng một tầng */
    datVo(vo, doi) { this.vo?.bo(); this.vo = vo; this.doiPhong.fill(0); if (doi) this.doiPhong.set(doi); this.doi(); }
    bo() { this.vo = null; this.gl.getExtension('WEBGL_lose_context')?.loseContext(); }
  };
})();

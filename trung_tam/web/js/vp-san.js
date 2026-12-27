'use strict';
/* Màn Văn phòng, phần 10: sân khấu. Máy quay (chuột trái kéo dời, chuột phải xoay, lăn để lại gần), nhãn mặt người, bong bóng đơn mới. Dựng một lần, mở lại màn thì gắn lại. */
(() => {
  const VP = window.VP, kep = (x, a, b) => Math.max(a, Math.min(b, x)), nhuong = () => new Promise(r => setTimeout(r, 0)), yen = matchMedia('(prefers-reduced-motion: reduce)').matches;
  /* bao: {chon(id), phong(id), nhan(p) -> {ten, chuc, viec, mat (html), that, tt}, tien(k)} */
  const NE = [0, 1].flatMap(i => [0, 14, -14, 28, -28].map(dx => [i, dx])); // cách đặt nhãn phòng, thử lần lượt
  VP.San = async (goc, bao, buoc) => {
    buoc('Đang dựng bàn ghế, vách kính'); await nhuong(); const canh = VP.canh ||= VP.dungCanh(), cv = document.createElement('canvas'); cv.setAttribute('aria-label', 'Văn phòng Hải Phong nhìn từ trên cao'); goc.prepend(cv);
    buoc('Đang bật đèn'); await nhuong(); const may = new VP.May(cv, { san: VP.ANH.san, dinh: VP.ANH.dinh, man: VP.anhMan(VP.ANH) }, canh); buoc('Đang mời mọi người vào'); await nhuong();
    const doan = new VP.Doan(may), luat = new VP.Luat(canh), lop = document.createElement('div'); lop.className = 'vp-nhan'; cv.after(lop);
    const M = may.may, dich = { ...M }, the = new Map(), bong = []; let theo = null, chon = null, laToan = true, chay = false, truoc = 0, W = 0, H = 0, tre = 0, xepLuc = 0, cham = 0, dem = 0, gio = 0, veLuc = 0, hut = 0, nhanh = !yen && (navigator.hardwareConcurrency || 4) >= 4 && (navigator.deviceMemory || 4) >= 4, dtMuot = 0;
    /* Phần sân khấu còn trống sau khi trừ bảng số bên trái và trục giờ. Máy quay lùi vừa đủ để cả văn phòng nằm gọn trong đó */
    const trong = () => W > 700 ? [W > 1100 ? 300 : 250, 54, 20, 92] : [8, 118, 8, 104], datLe = () => { const [a, b, c, d] = trong(); may.le = [(a - c) / W, (d - b) / H]; };
    const toan = (nga = 0) => {
      const [a, b, c, d] = trong(), dung = H - b - d > (W - a - c) * 1.05, cu = { ...M }, w = W - a - c, h = H - b - d; Object.assign(M, { x: 16, z: 10, d: 40, nga: nga || (W > 700 ? .98 : 1.3), xoay: dung ? Math.PI / 2 : 0 });
      for (let i = 0; i < 9; i++) { may.tinhMay(); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const x of [-.4, 32.4]) for (const y of [-.3, 2.5]) for (const z of [-.4, 20.4]) { const p = may.chieu(x, y, z); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); } const g = may.san((x0 + x1) / 2, (y0 + y1) / 2), o = may.san(a + w / 2, b + h / 2); M.x += g[0] - o[0]; M.z += g[1] - o[1]; M.d = kep(M.d * (1 + (Math.max((x1 - x0) / w, (y1 - y0) / h) - 1) * .9), 14, 120); }
      const kq = { ...M }; Object.assign(M, cu); may.tinhMay(); return kq;
    };
    const phongTen = VP.PHONG.map(p => { const e = document.createElement('button'); e.type = 'button'; e.className = 'vp-p'; e.onclick = () => bao.phong(p.id); lop.append(e); return { p, e, x: (p.o[0] + p.o[2]) / 2, z: p.o[1] }; });
    const toi = v => { Object.assign(dich, v); if (yen) { Object.assign(M, dich); may.doi(); } }, gioiHan = () => { dich.d = kep(dich.d, 5, 110); dich.nga = kep(dich.nga, .32, 1.45); dich.x = kep(dich.x, 0, 32); dich.z = kep(dich.z, 0, 20); };
    /* ---- Chuột, ngón tay ---- */
    const tay = new Map(); let keo = null, xa0 = 0, goc0 = 0, di = 0;
    cv.oncontextmenu = e => e.preventDefault();
    cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); tay.set(e.pointerId, [e.offsetX, e.offsetY]); di = 0; keo = e.button === 2 || e.ctrlKey || e.shiftKey ? 'xoay' : 'doi'; if (tay.size === 2) { const [a, b] = [...tay.values()]; xa0 = Math.hypot(a[0] - b[0], a[1] - b[1]); goc0 = Math.atan2(b[1] - a[1], b[0] - a[0]); } };
    cv.onpointermove = e => {
      const c = tay.get(e.pointerId); if (!c) return; const dx = e.offsetX - c[0], dy = e.offsetY - c[1]; di += Math.abs(dx) + Math.abs(dy); if (di < 5) return;
      if (tay.size >= 2) { c[0] = e.offsetX; c[1] = e.offsetY; const [a, b] = [...tay.values()], x = Math.hypot(a[0] - b[0], a[1] - b[1]), g = Math.atan2(b[1] - a[1], b[0] - a[0]); if (xa0) { dich.d *= xa0 / x; let k = g - goc0; if (k > 3.14) k -= 6.283; if (k < -3.14) k += 6.283; dich.xoay += k; dich.nga += dy / H * .8; } xa0 = x; goc0 = g; }
      else if (keo === 'xoay') { dich.xoay -= dx / W * 3.4; dich.nga += dy / H * 2; c[0] = e.offsetX; c[1] = e.offsetY; } else { const [x0, z0] = may.san(c[0], c[1]), [x1, z1] = may.san(e.offsetX, e.offsetY); dich.x += kep(x0 - x1, -4, 4); dich.z += kep(z0 - z1, -4, 4); M.x = dich.x; M.z = dich.z; may.doi(); may.tinhMay(); theo = null; c[0] = e.offsetX; c[1] = e.offsetY; } gioiHan(); laToan = false; goc.classList.remove('meo');
    };
    const gan1 = (mx, my) => { let m = 34, c = null; for (const p of luat.hien) { const [x, y] = may.chieu(p.x, 1, p.z), [u, v] = moc(p), d = Math.min(Math.hypot(x - mx, (y - my) * .7), Math.hypot(u - mx, v - 16 - my) + 6); if (d < m) { m = d; c = p; } } return c?.id || null; }, duoi = e => gan1(e.offsetX, e.offsetY);
    const tha = e => { if (!tay.delete(e.pointerId)) return; xa0 = 0; if (di < 5 && e.type === 'pointerup') { re(null); bao.chon(duoi(e)); } }; cv.onpointerup = cv.onpointercancel = tha;
    /* ---- Rê chuột vào một người: thẻ nhỏ đi theo người đó. Màn chạm không có rê, bấm vào người thì mở thẻ đầy đủ ---- */
    const theRe = document.createElement('div'); theRe.className = 'vp-re'; theRe.setAttribute('role', 'status'); theRe.hidden = true; lop.after(theRe); let reId = null, reNeo = null, reCho = 0, reToi = null, reX = 0, reY = 0, reDau = false, reToiNeo = null;
    function re(id, neo = null) { if (reCho && id === reToi) { reToiNeo = neo; return; } if (id === reId && !reCho) { reNeo = neo; return; } clearTimeout(reCho); reToi = id; reToiNeo = neo; reCho = setTimeout(() => { reCho = 0; if (id && (id === chon || !bao.the(id, theRe))) id = null; neo = reToiNeo; reDau = !reId; reId = id; reNeo = neo; theRe.hidden = !id; if (id) datRe(1); }, id ? reId ? 40 : 110 : 90); }
    function datRe(dt) {
      if (!reId) return; let x, y, w = theRe.offsetWidth, h = theRe.offsetHeight, k = 26; if (reNeo) { if (!reNeo.isConnected) return re(null); const a = reNeo.getBoundingClientRect(), b = goc.getBoundingClientRect(); x = a.right - b.left; y = a.top - b.top + a.height / 2; k = 14; } else { const p = luat.ds.find(q => q.id === reId); if (!p) return re(null); [x, y] = moc(p); }
      let gx = x + k, gy = y - h * .4; if (gx + w > W - 10) gx = x - k - w; gx = kep(gx, 10, Math.max(10, W - w - 10)); gy = kep(gy, 10, Math.max(10, H - h - 10)); const f = reDau || yen ? 1 : 1 - Math.exp(-dt * 14); reDau = false; reX += (gx - reX) * f; reY += (gy - reY) * f; theRe.style.transform = `translate(${reX.toFixed(1)}px,${reY.toFixed(1)}px)`;
    }
    cv.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; if (tay.size) { if (di >= 5) re(null); return; } const id = duoi(e); cv.style.cursor = id ? 'pointer' : ''; re(id); }); cv.addEventListener('pointerleave', () => re(null));
    cv.addEventListener('wheel', e => { e.preventDefault(); const k = Math.exp(kep(e.deltaY, -120, 120) * .0016), [x, z] = may.san(e.offsetX, e.offsetY); if (k < 1) { dich.x += (x - dich.x) * (1 - k); dich.z += (z - dich.z) * (1 - k); } dich.d *= k; laToan = false; gioiHan(); }, { passive: false });
    cv.ondblclick = e => { const [x, z] = may.san(e.offsetX, e.offsetY); toi({ x, z, d: Math.max(7, dich.d * .5) }); gioiHan(); };
    /* ---- Nhãn ---- */
    const moc = p => { const y = p.ngoi ? 1.36 : 1.8; return may.chieu(p.x, y, p.z); };
    function xepNhan(ds) {
      const o = [], cham_ = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1], gan = M.d < 17; for (const e of [...phongTen].sort((a, b) => !!b.e.querySelector('b') - !!a.e.querySelector('b'))) { const [x, y] = may.chieu(e.x, 2.45, e.z), trong_ = M.d > 11 && x > 0 && x < W && y > 0 && y < H; e.hien = false; if (!e.rong) { e.e.classList.add('gon'); const n = e.e.offsetWidth; e.e.classList.remove('gon'); e.rong = [e.e.offsetWidth, n]; } /* chật thì né sang bên, chật nữa thì bớt con số, vẫn giữ tên phòng */ for (const [i, dx] of trong_ ? NE : []) { const w = e.rong[i] / 2 + 2, k = [x + dx - w, y - 12, x + dx + w, y + 12]; if (o.some(b => cham_(k, b))) continue; o.push(k); e.hien = true; e.dx = dx; e.e.classList.toggle('gon', !!i); break; } }
      for (const t of the.values()) t.w = t.chu.offsetWidth; const cham0 = [...ds].map(p => { const [x, y] = moc(p); return [x - 9, y - 22, x + 9, y - 2, p.id]; }); const xep = [...ds].map(p => [p, (p.id === chon ? 0 : p.that ? 1 : p.kd === 'di' ? 3 : 2) * 1e4 - p.z * 100]).sort((a, b) => a[1] - b[1]); for (const [p] of xep) { const t = the.get(p.id); if (!t) continue; const [x, y] = moc(p), r = gan ? 21 : 13, day = [x - r, y - r * 2 - 4, x + 8 + t.w, y]; t.day = (p.that || gan || p.id === chon) && x > -40 && x < W + 40 && (p.id === chon || !o.some(b => cham_(day, b)) && !cham0.some(b => b[4] !== p.id && cham_(day, b))); t.mo = !t.day && p.id !== chon && o.filter(b => cham_([x - 9, y - 22, x + 9, y], b)).length > 1; if (t.day) o.push(day); else o.push([x - 8, y - 20, x + 8, y]); t.e.className = `vp-n ${p.that ? 'that' : 'mau'} ${t.day ? 'day' : ''} ${gan ? 'gan' : ''} ${p.id === chon ? 'c' : ''} ${t.mo ? 'mo-di' : ''} ${t.d?.tt || ''}`; }
    }
    function nhan(ds) {
      const co = new Set(); for (const p of ds) { co.add(p.id); let t = the.get(p.id); if (!t) { const e = document.createElement('button'); e.type = 'button'; e.onclick = () => { re(null); bao.chon(p.id); }; e.onpointerenter = v => { if (v.pointerType === 'mouse' && !tay.size) re(p.id); }; e.onpointerleave = v => { const g = goc.getBoundingClientRect(), n = document.elementFromPoint(v.clientX, v.clientY); re(n === cv ? gan1(v.clientX - g.left, v.clientY - g.top) : null); }; /* người đi khỏi con trỏ thì vẫn giữ thẻ nếu còn ở gần */ e.onfocus = () => { if (e.matches(':focus-visible')) re(p.id); }; e.onblur = () => re(null); lop.append(e); the.set(p.id, t = { e, chu: e, khoa: '' }); } if (!t.luc || gio - t.luc > .7) { t.luc = gio; const d = bao.nhan(p), k = d.ten + d.viec + d.tt + d.khoa; if (k !== t.khoa) { t.khoa = k; t.d = d; ve(t.e, html`<i>${d.mat}</i><span><b>${d.ten}</b><small>${d.viec}</small></span>`); t.chu = t.e.lastElementChild; } } const [x, y] = moc(p); t.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; t.e.style.zIndex = p.id === chon ? 999 : 10 + (p.z * 10 | 0); }
      for (const [k, t] of the) if (!co.has(k)) { t.e.remove(); the.delete(k); } for (const e of phongTen) { const [x, y] = may.chieu(e.x, 2.45, e.z); e.e.style.transform = `translate(${Math.round(x + (e.dx || 0))}px,${Math.round(y)}px) translate(-50%,-50%)`; e.e.style.opacity = e.hien ? 1 : 0; e.e.style.pointerEvents = e.hien ? '' : 'none'; }
      for (let i = bong.length; i--;) { const b = bong[i], t = (gio - b.luc) / 3.6; if (t >= 1) { b.e.remove(); bong.splice(i, 1); continue; } const p = luat.ds.find(q => q.id === b.id), [x, y] = p ? moc(p) : may.chieu(b.x, 1.4, b.z); b.e.style.transform = `translate(${x.toFixed(1)}px,${(y - 46 - 44 * (1 - (1 - t) ** 3)).toFixed(1)}px) translateX(-50%)`; b.e.style.opacity = t < .1 ? t * 10 : t > .75 ? (1 - t) * 4 : 1; }
    }
    /* ---- Vòng vẽ ---- */
    function vong(t) {
      if (!goc.isConnected || !W) { chay = false; tre ||= setTimeout(bo, 60000); return; } requestAnimationFrame(vong); const dong = Object.keys(dich).some(k => Math.abs(dich[k] - M[k]) > (k === 'd' ? .01 : .0008)); if (document.hidden || t - veLuc < (dong || nhanh ? 12 : 31)) return; const dt = Math.min(.1, (t - (truoc || t)) / 1000); truoc = t; veLuc = t; gio += dt; dtMuot = dtMuot ? dtMuot + (dt - dtMuot) * .2 : dt; luat.buoc(Math.abs(dt - dtMuot) < .02 ? dtMuot : dt); /* lấy nhịp trung bình để bước chân không khựng khi một khung hình đến trễ */
      if (theo) { const p = luat.ds.find(q => q.id === theo); if (p) { dich.x = p.x; dich.z = p.z; } else theo = null; } if (dong) { const k = 1 - Math.exp(-dt * 7); for (const i in dich) M[i] += (dich[i] - M[i]) * k; may.doi(); } else if (may.k === 0) Object.assign(M, dich);
      may.bat(luat.man()); if (!may.k) may.tinhMay(); const ds = luat.hien, trong_ = ds.filter(p => { const [x, y] = may.chieu(p.x, .9, p.z); return x > -90 && x < W + 90 && y > -130 && y < H + 150; }); if (M.d < 18) doan.gan(); may.ve(gio, m => doan.ve(m, trong_), luat.bong(trong_)); if (t - xepLuc > 260) { xepLuc = t; xepNhan(ds); } nhan(ds); datRe(dt);
      /* Máy khỏe thì người đi lại vẽ đủ 60 hình mỗi giây; đo thấy không kịp thì về 30 cho đỡ nóng máy, không thử lại */
      if (nhanh && !dong && dem > 40) { hut += ((dt > .024 ? 1 : 0) - hut) * .02; if (hut > .35) nhanh = false; }
      /* Máy chậm thì hạ độ nét từng nấc, không để giật */
      if (dem++ > 40) { cham += ((dt > .055 ? 1 : 0) - cham) * .03; if (cham > .6 && may.ti > .6) { may.ti *= .82; cham = 0; dem = 0; may.coLai(W, H); } }
    }
    const bat = () => { clearTimeout(tre); tre = 0; if (!chay && goc.isConnected && W) { chay = true; truoc = 0; requestAnimationFrame(vong); } };
    let lan = 0; const theoCo = new ResizeObserver(() => { const w = goc.clientWidth, h = goc.clientHeight; if (!w || !h) { W = 0; return; } const d = !W || !lan; W = w; H = h; may.coLai(w, h); datLe(); if (d && !lan++) { const t = toan(); Object.assign(M, t, yen ? {} : { d: t.d * 1.3, nga: 1.25 }); Object.assign(dich, t); } else if (laToan) toi(toan()); may.tinhMay(); bat(); }); theoCo.observe(goc);
    function bo() { tre = 0; if (goc.isConnected) return; theoCo.disconnect(); may.bo(); San.hong = true; }
    cv.addEventListener('webglcontextlost', e => { e.preventDefault(); if (San.hong) return; San.hong = true; bao.hong(); });
    const San = {
      goc, luat, bat, toan: () => { theo = null; laToan = true; toi(toan()); }, thang: () => { theo = null; toi(toan(1.45)); }, gan: () => { theo = null; laToan = false; toi({ x: 14.5, z: 13.5, d: 13, nga: .62, xoay: .35 }); },
      phong(id) { theo = null; laToan = false; const p = VP.PHONG.find(q => q.id === id); if (!p) return San.toan(); const [a, b, c, d] = p.o; toi({ x: (a + c) / 2, z: (b + d) / 2 + .3, d: Math.max((d - b) * 2.3, (c - a) * 1.9 / Math.min(1.7, W / H) * 1.5), nga: .8, xoay: 0 }); gioiHan(); },
      chon(id, theo_) { chon = id; theo = theo_ ? id : null; const p = id && luat.ds.find(q => q.id === id); if (p && theo_) laToan = false, toi({ x: p.x, z: p.z, d: Math.min(M.d, 9), nga: .62 }); xepLuc = 0; },
      tenPhong(f) { for (const e of phongTen) { ve(e.e, f(e.p)); e.rong = null; } xepLuc = 0; }, moiRe() { if (reId && !bao.the(reId, theRe)) re(null); }, re, moiNhan() { for (const t of the.values()) t.luc = 0; },
      no(id, chu, ph, kieu = '') { if (bong.length > 14) return; const e = document.createElement('div'), p = VP.PHONG.find(q => q.id === ph) || VP.PHONG[6]; e.className = 'vp-no ' + kieu; e.textContent = chu; lop.append(e); bong.push({ e, id, luc: gio + bong.filter(b => b.id === id).length * .25, x: (p.o[0] + p.o[2]) / 2, z: (p.o[1] + p.o[3]) / 2 }); },
      tivi(so) { may.gl.deleteTexture(may.tx.uAnh); may.tx.uAnh = may.hoa(VP.anhMan(VP.ANH, so), { muot: 1, mip: 1, a: 1 }); may.doi(); }, nut(k) { dich.d *= k; gioiHan(); }, _may: may,
    }; return San;
  };
})();

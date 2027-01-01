'use strict';
/* Khung của mọi hình 5D (cảnh có lac thì tự đưa qua đưa lại, không xoay hết vòng): máy quay, kéo xoay, chụm phóng, bàn phím, bấm chọn, nhãn không đè nhau. Bộ vẽ ở cau-truc-5d-ve.js.
   o: {lam(chon): cảnh, nhan(cảnh, chon): [{p hoặc v, chu, cap, mau}], mau là chấm tình trạng trước tên, tin(chỗ ghi, chon)}. Trả null khi máy không vẽ được 3D */
const c5San = (noi, o) => {
  const im = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cv = $('canvas', noi), khung = $('.c5-khung', noi), lop = $('.c5-nhan', noi), tin = $('[data-c5-tin]', noi); let bo;
  try { bo = c5Ve(cv); } catch (e) { bo = null; }
  if (!bo) { ve(khung, trong('Máy này chưa mở được hình 5D', 'Trình duyệt chưa bật phần vẽ ba chiều. Các phần khác của màn vẫn dùng bình thường.')); return null; }
  let chon = null, canh, may, may0, dich, xoay = !im, cu = 0, t = 0, thay = true, nhan = [], w = 0, h = 0, hien = true, mayQuay, lac = 0;
  const dungCanh = dau => { canh = o.lam(chon); bo.nap(canh); if (dau) { may = { ...canh.may, t: [...canh.may.t] }; may.xa *= Math.max(1, 1.75 / (w / h)) ** .8; dich = { ...may, t: [...may.t] }; may0 = may.xa; lac = 0; if (!im && canh.lac) { may.xa *= 1.22; may.xoay -= .22; may.cao += .1; } } /* mở cảnh: máy quay lướt nhẹ vào chỗ nhìn đầu */
    const ds = o.nhan(canh, chon);
    ve(lop, html`${ds.map(n => html`<span class="c5-n${n.cap}">${n.mau ? html`<i style="--m:${n.mau}"></i>` : ''}${n.chu}</span>`)}`); nhan = $$('span', lop).map((e, i) => ({ ...ds[i], e, w: e.offsetWidth, h: e.offsetHeight })).sort((a, b) => a.cap - b.cap || (b.uu || 0) - (a.uu || 0)); thay = true; };
  const ghiTin = () => o.tin(tin, chon);
  /* Bấm vào đâu: bắn một tia, lấy vật gần mắt nhất. Hành tinh được nới tầm bấm cho dễ trúng */
  const tim = (x, y) => { const c = mayQuay, r = C5V.tia(c, x / w * 2 - 1, 1 - y / h * 2), aa = r.reduce((a, v) => a + v * v, 0); let gan = 1e9, ra = null;
    for (const v of canh.vat) { let s = 1e9; if (v.r) { const p = C5V.quy({ R: 0, pha: 0, nhanh: 0, ...v }, t), o = c.e.map((e, i) => e - p[i]), b = o.reduce((a, e, i) => a + e * r[i], 0) / aa, R = v.r + may.xa * .007, g = b * b - (o.reduce((a, e) => a + e * e, 0) - R * R) / aa; if (g > 0) s = -b - Math.sqrt(g); }
      else { let a = -1e9, z = 1e9; [[v.x - v.w / 2, v.x + v.w / 2], [v.y, v.y + v.h], [v.z - v.d / 2, v.z + v.d / 2]].forEach(([m, n], i) => { const p = (m - c.e[i]) / r[i], u = (n - c.e[i]) / r[i]; a = Math.max(a, Math.min(p, u)); z = Math.min(z, Math.max(p, u)); }); if (a <= z && z > 0) s = a; }
      if (s > 0 && s < gan) { gan = s; ra = v; } } return ra; };
  const datChon = v => { const moi = v && !(chon && chon.cn === v.cn && chon.nut === v.nut) ? { cn: v.cn, nut: v.nut } : null; chon = moi; dungCanh(); ghiTin(); };
  const dat = f => { f(dich); dich.cao = Math.max(.06, Math.min(1.45, dich.cao)); dich.xa = Math.max(may0 * .2, Math.min(may0 * 2, dich.xa)); thay = true; };
  const ngon = new Map(); let dau = null, chum = 0;
  cv.addEventListener('pointerdown', e => { ngon.set(e.pointerId, [e.offsetX, e.offsetY]); cv.setPointerCapture(e.pointerId); if (ngon.size === 1) dau = [e.offsetX, e.offsetY, 0]; chum = 0; });
  cv.addEventListener('pointermove', e => { const p = ngon.get(e.pointerId); if (!p) { if (e.pointerType === 'mouse' && mayQuay) cv.style.cursor = tim(e.offsetX, e.offsetY) ? 'pointer' : 'grab'; return; } const dx = e.offsetX - p[0], dy = e.offsetY - p[1]; ngon.set(e.pointerId, [e.offsetX, e.offsetY]);
    if (ngon.size === 2) { const [a, b] = [...ngon.values()], c = Math.hypot(a[0] - b[0], a[1] - b[1]); if (chum) dat(m => { m.xa *= chum / c; }); chum = c; if (dau) dau[2] = 99; return; }
    if (dau) dau[2] += Math.abs(dx) + Math.abs(dy); dat(m => { if (e.shiftKey) { const c = Math.cos(m.xoay), s = Math.sin(m.xoay), z = m.xa * .0012; m.t = [m.t[0] - (dx * c + dy * s) * z, m.t[1], m.t[2] + (dx * s - dy * c) * z]; } else { m.xoay -= dx * .006; m.cao += dy * .005; } }); });
  cv.addEventListener('pointerup', e => { ngon.delete(e.pointerId); if (dau && dau[2] < 7 && !ngon.size) { const v = tim(e.offsetX, e.offsetY); if (v || chon) datChon(v); } if (!ngon.size) dau = null; }); cv.addEventListener('pointercancel', e => { ngon.delete(e.pointerId); dau = null; });
  /* Lăn chuột chỉ phóng khi đã bấm vào hình, để không chặn việc cuộn trang */
  cv.addEventListener('wheel', e => { if (document.activeElement !== cv && !e.ctrlKey) return; e.preventDefault(); dat(m => { m.xa *= Math.exp(e.deltaY * .0011); }); }, { passive: false });
  cv.addEventListener('keydown', e => { const f = { ArrowLeft: m => { m.xoay += .16; }, ArrowRight: m => { m.xoay -= .16; }, ArrowUp: m => { m.cao += .1; }, ArrowDown: m => { m.cao -= .1; }, '+': m => { m.xa *= .85; }, '=': m => { m.xa *= .85; }, '-': m => { m.xa *= 1.18; } }[e.key]; if (f) { e.preventDefault(); dat(f); } else if (e.key === 'Escape' && chon) datChon(null); });
  on(noi, 'click', '[data-c5]', b => { const v = b.dataset.c5; if (v === 'xoay') { xoay = !xoay; b.setAttribute('aria-pressed', xoay); } else if (v === 'dau') { chon = null; dungCanh(true); ghiTin(); } else dat(m => { m.xa *= v === 'gan' ? .78 : 1.28; }); });
  /* Cảnh có lac: tên trạm, tên nơi gửi bị đè thì nhích ra chỗ trống gần nhất, giữ chỗ cũ trước để không nhảy qua lại. Tên việc và cảnh khác thì ẩn như cũ */
  const datNhan = () => { const da = []; for (const n of nhan) { const p = C5V.chieu(mayQuay, n.v ? C5V.quy(n.v, t).map((x, i) => i === 1 ? x + n.v.r + .5 : x) : n.p, w, h), H = n.h + 3, W = n.w / 2 + 14, thu = canh.lac && n.cap < 2 ? [[0, 0], [0, -H], [0, H], [W, 0], [-W, 0], [W, -H], [-W, -H], [W, H], [-W, H]] : [[0, 0]]; let duoc = false;
      if (p) for (const i of new Set([n.o || 0, ...thu.keys()])) { const x = p[0] - n.w / 2 + thu[i][0], y = p[1] - n.h - (n.cap === 2 ? 5 : 0) + thu[i][1], o = [x - 3, y - 1, x + n.w + 3, y + n.h + 1]; if (x > 2 && y > 2 && o[2] < w && o[3] < h && !da.some(b => o[0] < b[2] && o[2] > b[0] && o[1] < b[3] && o[3] > b[1])) { duoc = true; n.o = i; da.push(o); n.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; break; } }
      n.e.style.opacity = duoc ? 1 : 0; } };
  const khungHinh = luc => { if (!cv.isConnected) { mat.disconnect(); ro.disconnect(); return bo.bo(); } requestAnimationFrame(khungHinh); const dt = Math.min(.05, (luc - cu) / 1000); cu = luc; if (!hien || document.hidden || !canh) return;
    if (!im) { t += dt; thay = true; } if (xoay && !ngon.size && !chon) { dich.xoay += dt * (canh.lac ? .025 : .05) * (canh.lac ? Math.cos((lac += dt) * .1) : 1); thay = true; }
    const e = im ? 1 : 1 - Math.exp(-dt * 7); for (const n of ['xoay', 'cao', 'xa']) { if (Math.abs(dich[n] - may[n]) > 1e-4) thay = true; may[n] += (dich[n] - may[n]) * e; } may.t = may.t.map((v, i) => v + (dich.t[i] - v) * e); if (!thay) return; thay = false;
    mayQuay = C5V.may(may, w / h); bo.ve({ ...mayQuay, t, tl: cv.width / w }); datNhan(); };
  const doCo = () => { const r = khung.getBoundingClientRect(); if (!r.width) return; w = r.width; h = r.height; const tl = Math.min(2, Math.max(w > 700 ? 1.5 : 1, devicePixelRatio || 1)); cv.width = Math.round(w * tl); cv.height = Math.round(h * tl); if (!canh) dungCanh(true); thay = true; };  /* khung chưa hiện thì chưa có cỡ, đợi lượt báo cỡ đầu tiên */
  const mat = new IntersectionObserver(e => { hien = e.at(-1).isIntersecting; }), ro = new ResizeObserver(doCo); doCo(); ghiTin(); mat.observe(cv); ro.observe(khung); requestAnimationFrame(khungHinh);
  /* Số mới về: dựng lại vật, giữ nguyên chỗ đang nhìn. chon: chọn thay người bấm, null là bỏ chọn. canh: đã đổi bối cảnh, dựng lại và về góc nhìn đầu của cảnh mới */
  return { dung: () => { if (canh) dungCanh(); ghiTin(); }, chon: v => { chon = v; if (canh) dungCanh(); ghiTin(); }, dang: () => chon, canh: () => { if (canh) dungCanh(true); } };
};

'use strict';
/* Soi video ngay trên máy người dùng: mốc cắt, khung hình tiêu biểu, mức âm thanh. Video không gửi đi đâu, chỉ gửi số đo và tối đa 12 ảnh nhỏ.
   App.soiVideo(tt, file) là cửa vào: có file thì soi tệp, không thì soi tab.
   MdSoi.tep(file, tt)     tệp trên máy: nhảy từng nhịp, chia đôi để chốt mốc cắt
   MdSoi.tab(tt)           tab đang phát: người dùng tự chọn tab, bấm phát; tt.dung = true thì kết thúc
   MdSoi.luong(stream, tt) phần lõi của tab, nhận luồng hình bất kỳ (bài kiểm dùng luồng từ canvas)
   tt = {tien(phần 0..1, chữ), huy, dung}. Trả {do, khung: [{giay, anh}]} đúng khuôn media_mau.luu */
const MdSoi = (() => {
  const R = 48, C = 27, NHIP = .25, TOI_DA = 600, KHUNG = 12, NANG = 480_000, TAB_PHUT = 5; /* cỡ khung thu nhỏ; giây một nhịp; số lần lấy tối đa; số ảnh; tổng byte; phút soi tab */
  const cho = ms => new Promise(r => setTimeout(r, ms)), so2 = n => Math.round(n * 100) / 100;
  class Huy extends Error { constructor() { super('Đã dừng soi video'); this.huy = true; } }
  const canvas = (r, c) => { const k = document.createElement('canvas'); k.width = Math.max(1, Math.round(r)); k.height = Math.max(1, Math.round(c)); return k; };

  /* ---------- So khung hình (chỉ tính toán) ----------
     Mỗi khung là r × c điểm, ba màu. Cảnh cắt làm đổi cả vị trí lẫn tỷ lệ màu; máy quay lia hay người cử động chủ yếu đổi vị trí. Nên điểm = nửa khác nhau theo ô + nửa khác nhau theo màu */
  const khac = (a, b, o = null) => {
    const n = o ? o.length : a.length / 3, ha = new Uint32Array(64), hb = new Uint32Array(64); let t = 0;
    for (let i = 0; i < n; i++) { const p = (o ? o[i] : i) * 3; t += Math.abs(a[p] - b[p]) + Math.abs(a[p + 1] - b[p + 1]) + Math.abs(a[p + 2] - b[p + 2]); ha[a[p] >> 6 << 4 | a[p + 1] >> 6 << 2 | a[p + 2] >> 6]++; hb[b[p] >> 6 << 4 | b[p + 1] >> 6 << 2 | b[p + 2] >> 6]++; }
    let h = 0; for (let i = 0; i < 64; i++) h += Math.abs(ha[i] - hb[i]);
    return Math.min(1, t / n / 765 * 2.5) * .5 + h / (2 * n) * .5;
  };
  /* Vị trí có cắt: khác hẳn khung trước, và nổi hẳn so với nhịp đổi quanh đó (cảnh lia nhanh thì xung quanh cũng đổi nhiều) */
  const timCat = d => d.reduce((ra, x, i) => {
    if (x < .1) return ra;
    const quanh = [...d.slice(Math.max(0, i - 6), i), ...d.slice(i + 1, i + 7)].sort((a, b) => a - b), giua = quanh.length ? quanh[quanh.length >> 1] : 0;
    if (x > giua * 2.2 + .07 && x >= (d[i - 1] ?? 0) && x > (d[i + 1] ?? 0)) ra.push(i); return ra;
  }, []);

  /* ---------- Chọn và nén khung hình ---------- */
  const chonMoc = (giay, cat) => { /* 3 cảnh đầu luôn có (phần giữ người xem), còn lại chia đều cả video */
    const moc = [0, ...cat, giay], giua = moc.slice(1).map((b, i) => Math.min(moc[i] + (b - moc[i]) / 2, moc[i] + 2)); if (giua.length <= KHUNG) return giua;
    const dau = giua.slice(0, 3), sau = giua.slice(3), n = KHUNG - 3; return [...dau, ...Array.from({ length: n }, (_, i) => sau[Math.round(i * (sau.length - 1) / (n - 1))])];
  };
  const doc = b => new Promise((r, e) => { const f = new FileReader(); f.onload = () => r(f.result); f.onerror = e; f.readAsDataURL(b); });
  const nen = async (k, canh, chat) => { const t = Math.min(1, canh / Math.max(k.width, k.height)), n = canvas(k.width * t, k.height * t); n.getContext('2d').drawImage(k, 0, 0, n.width, n.height); return new Promise(r => n.toBlob(r, 'image/jpeg', chat)); };
  const gonAnh = async ds => { /* ds: [{giay, k: canvas}]. Giảm dần cỡ tới khi tổng vừa mức */
    let b; for (const [canh, chat] of [[640, .74], [560, .66], [480, .6], [360, .5]]) { b = []; for (const x of ds) b.push(await nen(x.k, canh, chat)); if (b.reduce((t, x) => t + x.size, 0) <= NANG) break; }
    return Promise.all(b.map(async (x, i) => ({ giay: so2(ds[i].giay), anh: await doc(x) })));
  };

  /* ---------- Âm thanh ---------- */
  const nghe = async file => { /* {am: mức 0..100 mỗi giây, lang: [[từ, đến]]}. Tệp quá nặng so với máy thì bỏ qua, không cố */
    const tran = (navigator.deviceMemory || 4) > 4 ? 220e6 : 80e6; if (file.size > tran) return { am: [], lang: [], bo: 'Tệp nặng nên không đo âm thanh' };
    let b; try { b = await new OfflineAudioContext(1, 8000, 8000).decodeAudioData(await file.arrayBuffer()); } catch { return { am: [], lang: [] }; }
    const x = b.getChannelData(0), o = 800, muc = []; for (let i = 0; i + o <= x.length; i += o) { let t = 0; for (let j = i; j < i + o; j++) t += x[j] * x[j]; muc.push(20 * Math.log10(Math.sqrt(t / o) + 1e-6)); if (i % 800000 === 0) await cho(0); }
    const dinh = muc.reduce((a, y) => Math.max(a, y), -120); if (dinh < -55) return { am: [], lang: [] };
    const nguong = Math.max(-50, dinh - 34), am = [], lang = []; let tu = -1;
    for (let i = 0; i < muc.length; i += 10) { const p = muc.slice(i, i + 10); am.push(Math.max(0, Math.min(100, Math.round((Math.max(...p) + 60) / 60 * 100)))); }
    muc.forEach((y, i) => { if (y < nguong) { if (tu < 0) tu = i; } else { if (tu >= 0 && i - tu >= 5) lang.push([tu / 10, i / 10]); tu = -1; } }); if (tu >= 0 && muc.length - tu >= 5) lang.push([tu / 10, muc.length / 10]);
    return { am: am.slice(0, 1200), lang: lang.slice(0, 400) };
  };

  /* ---------- Tệp trên máy ---------- */
  const suKien = (v, ten, ms = 8000) => new Promise((r, e) => { const h = setTimeout(() => xong(new Error('cham')), ms), xong = l => { clearTimeout(h); v.removeEventListener(ten, duoc); v.removeEventListener('error', hong); l ? e(l) : r(); }, duoc = () => xong(), hong = () => xong(new Error('hong')); v.addEventListener(ten, duoc); v.addEventListener('error', hong); });
  const tep = async (file, tt = {}) => {
    const v = document.createElement('video'), url = URL.createObjectURL(file), tien = tt.tien || (() => {}), nho = canvas(R, C), g = nho.getContext('2d', { willReadFrequently: true });
    v.muted = true; v.playsInline = true; v.preload = 'auto';
    try {
      v.src = url; try { await suKien(v, 'loadedmetadata', 15000); } catch { throw new Error('Trình duyệt không đọc được video này. Đổi sang MP4 rồi thử lại'); }
      if (!isFinite(v.duration)) { v.currentTime = 1e7; await suKien(v, 'durationchange', 8000).catch(() => {}); if (!isFinite(v.duration)) await suKien(v, 'seeked', 8000).catch(() => {}); } /* tệp quay từ trình duyệt không ghi sẵn thời lượng */
      const giay = v.duration, rong = v.videoWidth, cao = v.videoHeight; if (!isFinite(giay) || giay < .3) throw new Error('Không đọc được thời lượng video'); if (!rong || !cao) throw new Error('Tệp này không có hình');
      const den = async t => { t = Math.min(Math.max(0, t), giay - .02); if (Math.abs(v.currentTime - t) > .001) { const c = suKien(v, 'seeked'); v.currentTime = t; try { await c; } catch { throw new Error('Video bị kẹt khi đọc. Đổi sang MP4 rồi thử lại'); } } if (tt.huy) throw new Huy(); };
      const chup = async t => { await den(t); g.drawImage(v, 0, 0, R, C); const p = g.getImageData(0, 0, R, C).data, a = new Uint8Array(R * C * 3); for (let i = 0, j = 0; i < p.length; i += 4) { a[j++] = p[i]; a[j++] = p[i + 1]; a[j++] = p[i + 2]; } return a; };
      const buoc = Math.max(NHIP, giay / TOI_DA), n = Math.max(2, Math.ceil(giay / buoc)), moc = Array.from({ length: n }, (_, i) => Math.min(i * buoc, giay - .02)), khung = [], d = [];
      for (let i = 0; i < n; i++) { khung.push(await chup(moc[i])); if (i) d.push(khac(khung[i - 1], khung[i])); if (i % 8 === 0) { tien(i / n * .7, 'Đang tìm chỗ cắt cảnh'); await cho(0); } }
      const vt = timCat(d), chia = vt.length > 120 ? 1 : 3, cat = [];
      for (const [i, k] of vt.entries()) { let a = moc[k], b = moc[k + 1]; const A = khung[k], B = khung[k + 1]; for (let l = 0; l < chia; l++) { const m = (a + b) / 2, M = await chup(m); if (khac(A, M) < khac(M, B)) a = m; else b = m; } const t = so2((a + b) / 2); if (t - (cat.at(-1) ?? 0) >= .1 && giay - t >= .1) cat.push(t); if (i % 5 === 0) tien(.7 + i / vt.length * .15, 'Đang chốt mốc cắt'); }
      const anh = []; for (const t of chonMoc(giay, cat)) { await den(t); const s = Math.min(1, 640 / Math.max(rong, cao)), k = canvas(rong * s, cao * s); k.getContext('2d').drawImage(v, 0, 0, k.width, k.height); anh.push({ giay: t, k }); }
      tien(.92, 'Đang đo âm thanh'); const am = await nghe(file); if (tt.huy) throw new Huy();
      const ra = { do: { giay: so2(giay), rong, cao, cat, am: am.am, lang: am.lang, thua: buoc > .5, buoc: so2(buoc) }, khung: await gonAnh(anh), bo: am.bo || '' }; tien(1, 'Xong'); return ra;
    } finally { v.removeAttribute('src'); v.load(); URL.revokeObjectURL(url); }
  };

  /* ---------- Tab đang phát ----------
     Đọc từng khung bằng MediaStreamTrackProcessor vì tab CRM lúc này nằm sau, trình duyệt làm chậm đồng hồ và không vẽ thẻ video ở tab khuất */
  const luong = async (stream, tt = {}) => {
    const track = stream.getVideoTracks()[0], doc_ = new MediaStreamTrackProcessor({ track }).readable.getReader(), nho = canvas(64, 36), g = nho.getContext('2d', { willReadFrequently: true }), mau = [], giu = [], tien = tt.tien || (() => {});
    let t0 = null, cuoi = -1, truoc = null, hen = 0, lon = null, W = 0, H = 0; const het = new Promise(r => { const h = setInterval(() => { if (tt.dung || tt.huy || track.readyState === 'ended') { clearInterval(h); r({ done: true }); } }, 200); });
    try {
      while (true) {
        const r = await Promise.race([doc_.read(), het]); if (r.done) break; const f = r.value;
        try {
          t0 ??= f.timestamp; const t = (f.timestamp - t0) / 1e6; if (t > TAB_PHUT * 60) break; if (t - cuoi < .095) continue; cuoi = t;
          g.drawImage(f, 0, 0, 64, 36); const p = g.getImageData(0, 0, 64, 36).data, a = new Uint8Array(64 * 36 * 3); for (let i = 0, j = 0; i < p.length; i += 4) { a[j++] = p[i]; a[j++] = p[i + 1]; a[j++] = p[i + 2]; }
          mau.push({ t, a }); if (truoc && khac(truoc, a) > .03) hen = t + .35; truoc = a; W = f.displayWidth; H = f.displayHeight;
          if ((!giu.length || (hen && t >= hen)) && giu.length < 60) { hen = 0; const s = Math.min(1, 1280 / Math.max(W, H)); lon ||= canvas(W * s, H * s); lon.getContext('2d').drawImage(f, 0, 0, lon.width, lon.height); giu.push({ t, b: new Promise(k => lon.toBlob(k, 'image/jpeg', .8)) }); await giu.at(-1).b; }
          if (mau.length % 5 === 0) tien(Math.min(.99, t / (TAB_PHUT * 60)), `Đang xem, được ${Math.round(t)} giây`);
        } finally { f.close(); }
      }
    } finally { doc_.cancel().catch(() => {}); stream.getTracks().forEach(x => x.stop()); }
    if (tt.huy) throw new Huy(); if (mau.length < 4) throw new Error('Chưa thấy video chạy. Bấm phát video ở tab kia rồi mới dừng');
    return tongTab(mau, giu, W, H);
  };
  /* Trong tab chỉ một vùng là video, quanh nó là nút và bình luận đứng yên. Tìm vùng hay đổi nhất rồi chỉ so vùng đó, và cắt ảnh theo vùng đó */
  const vung = mau => { const n = 64 * 36, h = new Float64Array(n); for (let i = 1; i < mau.length; i++) { const a = mau[i - 1].a, b = mau[i].a; for (let o = 0; o < n; o++) h[o] += Math.min(60, Math.abs(a[o * 3] - b[o * 3]) + Math.abs(a[o * 3 + 1] - b[o * 3 + 1]) + Math.abs(a[o * 3 + 2] - b[o * 3 + 2])); }
    const cao = [...h].sort((a, b) => b - a)[Math.floor(n * .05)], dong = new Float64Array(36), cot = new Float64Array(64); if (!cao) return [0, 0, 64, 36]; for (let o = 0; o < n; o++) if (h[o] > cao * .22) { dong[o / 64 | 0]++; cot[o % 64]++; }
    const khoang = (a, it) => { let x = 0, y = a.length - 1; while (x < y && a[x] < it) x++; while (y > x && a[y] < it) y--; return [x, y + 1]; }, [x0, x1] = khoang(cot, 4), [y0, y1] = khoang(dong, 4); return x1 - x0 < 6 || y1 - y0 < 6 ? [0, 0, 64, 36] : [x0, y0, x1, y1]; };
  const tongTab = async (mau, giu, W, H) => {
    const [x0, y0, x1, y1] = vung(mau), o = []; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) o.push(y * 64 + x);
    const d = mau.slice(1).map((m, i) => khac(mau[i].a, m.a, o)), dong = d.map(x => x > .004), i0 = Math.max(0, dong.indexOf(true)), i1 = dong.lastIndexOf(true) + 1; /* bỏ đoạn đứng yên trước lúc bấm phát và sau khi hết */
    const goc = mau[i0].t, giay = Math.max(.5, (mau[i1]?.t ?? mau.at(-1).t) - goc), cat = []; for (const i of timCat(d)) { const t = so2((mau[i].t + mau[i + 1].t) / 2 - goc); if (t >= .2 && t - (cat.at(-1) ?? 0) >= .15 && giay - t >= .15) cat.push(t); }
    const anh = [], nua = giu.filter(x => x.t >= goc - .5 && x.t <= goc + giay + .5), ds = nua.length ? nua : giu.slice(0, 1); let chon = ds; if (ds.length > KHUNG) chon = [...ds.slice(0, 3), ...Array.from({ length: KHUNG - 3 }, (_, i) => ds[3 + Math.round(i * (ds.length - 4) / (KHUNG - 4))])];
    for (const x of chon) { const b = await createImageBitmap(await x.b), k = canvas((x1 - x0) / 64 * b.width, (y1 - y0) / 36 * b.height); k.getContext('2d').drawImage(b, x0 / 64 * b.width, y0 / 36 * b.height, k.width, k.height, 0, 0, k.width, k.height); b.close(); anh.push({ giay: Math.max(0, Math.min(giay, x.t - goc)), k }); }
    const cach = mau.slice(1).map((m, i) => m.t - mau[i].t).sort((a, b) => a - b), nhip = cach[cach.length >> 1] || .1;
    return { do: { giay: so2(giay), rong: Math.max(16, Math.round((x1 - x0) / 64 * W)), cao: Math.max(16, Math.round((y1 - y0) / 36 * H)), cat, am: [], lang: [], thua: nhip > .5, buoc: so2(nhip) }, khung: await gonAnh(anh), bo: 'Soi từ tab nên không đo âm thanh, mốc lệch khoảng 0,1 giây' };
  };
  const tab = async tt => {
    let s; try { s = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: { ideal: 15, max: 20 } }, audio: false, selfBrowserSurface: 'exclude', surfaceSwitching: 'exclude', monitorTypeSurfaces: 'exclude' }); } catch (e) { throw new Error(e.name === 'NotAllowedError' ? 'Bạn chưa chọn tab để soi' : 'Trình duyệt không cho xem tab này'); }
    return luong(s, tt);
  };
  return { tep, tab, luong, khac, timCat, chonMoc, vung };
})();
App.soiVideo = (tt, file) => file ? MdSoi.tep(file, tt) : MdSoi.tab(tt);

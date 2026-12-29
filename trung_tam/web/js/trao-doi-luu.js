'use strict';
/* Chat nội bộ: phần nhớ trên máy này. Nháp của từng cuộc trò chuyện, tin chưa gửi được (tắt trình duyệt mở lại vẫn gửi tiếp), và hàng gửi theo đúng thứ tự bấm.
   Khóa trong bộ nhớ có mã người dùng; đăng xuất thì NB.quen() ở trao-doi.js xóa hết */
(() => {
  const NB = App.NB, S = NB.S, HAN = 7 * 864e5, NGAY_CHO = 3 * 864e5, TOI_DA = 60;
  const lay = k => { try { return JSON.parse(localStorage.getItem(k)) || null; } catch { return null; } };
  const dat = (k, v) => { try { v ? localStorage.setItem(k, JSON.stringify(v)) : localStorage.removeItem(k); return true; } catch { return false; } };

  /* ---------- Nháp ---------- */
  const NHAP = new Map(); let daDoc = 0;
  const khoaNhap = () => 'cnb-nhap:' + S.toi;
  const doc = () => {
    if (daDoc === S.toi || !S.toi) return; daDoc = S.toi; NHAP.clear();
    for (const [ma, n] of Object.entries(lay(khoaNhap()) || {})) if (Array.isArray(n) && Date.now() - n[3] < HAN) NHAP.set(ma, { chu: String(n[0] || ''), chon: new Map(n[1] || []), trich: n[2] || null, luc: n[3], anh: [] });
  };
  /* Chỉ thay phần vừa đổi ở thẻ này, để hai thẻ cùng mở không xóa nháp của nhau */
  const doi = new Set();
  const ghi = () => {
    if (!S.toi || daDoc !== S.toi || !doi.size) return;
    const cu = lay(khoaNhap()) || {};
    for (const ma of doi) { const n = NHAP.get(ma); n && (n.chu.trim() || n.trich) ? cu[ma] = [n.chu, [...n.chon], n.trich, n.luc] : delete cu[ma]; }
    doi.clear(); const ds = Object.entries(cu).filter(e => Date.now() - e[1][3] < HAN).sort((x, y) => y[1][3] - x[1][3]).slice(0, TOI_DA);
    dat(khoaNhap(), ds.length ? Object.fromEntries(ds) : null);
  };
  const ghiTre = tre(ghi, 400), ghiNhap = ma => { doi.add(ma); NHAP.get(ma).luc = Date.now(); ghiTre(); };
  addEventListener('pagehide', ghi);
  const nhap = ma => { doc(); if (!NHAP.has(ma)) NHAP.set(ma, { chu: '', anh: [], chon: new Map(), trich: null, luc: 0 }); return NHAP.get(ma); };
  /* Chữ đang gõ dở ở một phòng, để hiện "Nháp" trong danh sách */
  const xemNhap = ma => { doc(); const n = NHAP.get(ma); return n?.chu.trim() || (n?.anh.length ? 'Ảnh chưa gửi' : ''); };

  /* ---------- Tin chưa gửi được ---------- */
  /* t.cho: 'dang' đang gửi; 'mang' mất mạng, tự gửi lại; 'loi' máy chủ từ chối, chờ người bấm. Mỗi tin một khóa cố định nên gửi lại bao nhiêu lần cũng chỉ thành một tin */
  const cho = new Map(), dang = new Set(); let hen = 0, lan = 0, daNap = 0, veLai = () => { };
  const khoaCho = () => 'cnb-cho:' + S.toi;
  const luuCho = () => {
    if (!S.toi) return;
    const ds = [...cho.values()].filter(t => Array.isArray(t.than.anh)).map(t => ({ than: t.than, luc: t.luc, tao: t.tao, hong: t.cho === 'loi' ? t.vi || 1 : 0, trich: t.trich }));
    dat(khoaCho(), ds.length ? ds : null);
  };
  const gui1 = async t => {
    t.cho = 'dang'; veLai();
    try {
      if (typeof t.than.anh === 'function') { t.than.anh = await t.than.anh(); luuCho(); }
      const r = await NB.goi('gui', { ...t.than, tu: t.tk_id }, 20000); lan = 0; xong(t.khoa); NB.nhanTin([r.tin]); t.roi?.(); return true;
    } catch (e) {
      if (!cho.has(t.khoa)) return true;
      const cho_ = e.mang || e.ngat; /* mất mạng, hoặc máy chủ đang mở lại: khóa cũ nên gửi lại không thành hai tin */
      if (cho_) { for (const k of cho.values()) if (k.cho === 'dang' && k.p === t.p) k.cho = 'mang'; clearTimeout(hen); hen = setTimeout(guiLai, Math.min(60000, 2500 * 2 ** lan++)); }
      else { t.cho = 'loi'; t.vi = e.message; }
      luuCho(); veLai(); return !cho_;
    }
  };
  /* Mỗi phòng gửi lần lượt: tin bấm trước tới máy chủ trước */
  const chay = async pid => {
    if (dang.has(pid)) return; dang.add(pid);
    try { for (;;) { const t = [...cho.values()].find(t => t.p === pid && t.cho === 'dang'); if (!t || !await gui1(t)) break; } } finally { dang.delete(pid); }
  };
  const guiLai = () => { clearTimeout(hen); hen = 0; const ph = new Set(); for (const t of cho.values()) if (t.cho === 'mang') { t.cho = 'dang'; ph.add(t.p); } ph.forEach(chay); };
  const them = t => { t.tao = Date.now(); cho.set(t.khoa, t); luuCho(); guiLai(); chay(t.p); }; /* tin trước còn chờ mạng thì gửi trước, tin mới không vượt lên */
  const xong = khoa => { if (cho.delete(khoa)) luuCho(); };
  addEventListener('online', () => { lan = 0; guiLai(); });
  /* Đường nhận tin vừa thông trở lại: mạng đã có, gửi ngay chứ không chờ hết giờ hẹn */
  NB.nghe.add(() => { if (hen) { lan = 0; guiLai(); } });
  /* Mở lại chat: tin còn dở từ lần trước thì gửi tiếp với đúng khóa cũ */
  const napCho = () => {
    if (daNap === S.toi) return; daNap = S.toi; const ds = lay(khoaCho()) || []; let mat = 0;
    for (const { than, luc, tao, hong, trich } of Array.isArray(ds) ? ds : []) {
      if (!than?.khoa || cho.has(than.khoa) || Date.now() - tao > NGAY_CHO) continue;
      if (!S.phong.has(than.p)) { mat++; continue; }
      cho.set(than.khoa, { id: 'c' + than.khoa, khoa: than.khoa, p: than.p, tk_id: S.toi, kieu: 'tin', nd: than.nd, luc, tao, cho: hong ? 'loi' : 'dang', vi: typeof hong === 'string' ? hong : '', than, trich: trich || undefined, ...(than.khan ? { khan: 1 } : {}), ...(than.anh.length ? { anh: than.anh } : {}), ...(than.goc ? { goc_id: than.goc, ca_nhom: than.ca_nhom ? 1 : 0 } : {}) });
    }
    luuCho(); if (mat) App.toast(`Có ${mat} tin chưa gửi được vì bạn không còn ở cuộc trò chuyện đó`, 'loi');
    new Set([...cho.values()].filter(t => t.cho === 'dang').map(t => t.p)).forEach(chay);
  };
  addEventListener('beforeunload', e => { if ([...cho.values()].some(t => !Array.isArray(t.than.anh))) e.preventDefault(); }); /* chỉ ảnh đang tải lên là chưa giữ lại được; chữ thì đã nằm trong máy */

  NB.L = { nhap, ghiNhap, xemNhap, cho, them, xong, napCho, guiLai1: t => { t.cho = 'dang'; veLai(); chay(t.p); }, datVe: f => { veLai = f; } };
})();

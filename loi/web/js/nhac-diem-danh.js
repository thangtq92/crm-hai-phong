'use strict';
/* Nhắc điểm danh nhẹ ở góc màn, dùng chung cho Trung tâm và mọi dự án. Máy chủ quyết ai, ngày nào, khung giờ nào (nhac_dd của ns/cong/nay, trung_tam/ns_nhac_cham.py); ở đây chỉ đếm phút dùng thật rồi hiện.
   App.nhacDiemDanh(d, noi): d là trả lời của ns/cong/nay, null khi vừa đổi người đăng nhập; noi = {goi, bayGio} của cham-nhanh.js. Gọi lại bao nhiêu lần cũng được.
   Phút dùng nằm ở localStorage nên cộng dồn qua các thẻ, qua Trung tâm với dự án. Mỗi thẻ chỉ cộng phần sau mốc thẻ khác vừa cộng, nên nhiều thẻ cùng mở không đếm nhân lên. */
(() => {
  const NGHI = 120000, NHIP = 5000, HO = 15000; /* ngừng tay 2 phút thì thôi đếm, như theo-doi.js; hai nhịp cách nhau hơn 15 giây là máy vừa ngủ */
  let N = null, noi = null, D = null, the = null, truoc = null, moc = Date.now(), dong = moc, hoiLuc = 0, dangHoi = false;
  const kho = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { return null; } };
  const kDem = () => 'nhac-dd.' + N.tk, kTat = () => 'nhac-dd-tat.' + N.tk;
  const lan = () => `${D.hom_nay} ${N.viec} ${D.dung}`; /* ngày mới, hoặc lần tạm dừng mới, thì đếm lại từ đầu */
  const docDem = () => { try { const o = JSON.parse(kho(kDem())); if (o?.lan === lan()) return o; } catch { } return { lan: lan(), ms: 0, moc: 0 }; };
  const tatMay = () => kho(kTat()) === D.hom_nay;
  const trongGio = () => { const s = noi.bayGio(), g = s.slice(11, 16); return s.slice(0, 10) === D.hom_nay && N.khung.some(([a, b]) => a <= g && g < b); };

  /* ---------- Lời nhắc ---------- */
  const dongThe = () => { if (!the) return; const cu = the.contains(document.activeElement) && truoc; the.remove(); the = null; if (cu?.isConnected) cu.focus({ preventScroll: true }); };
  const tat = () => { kho(kTat(), D.hom_nay); dongThe(); }; /* nút X: chỉ máy này, chỉ hôm nay */
  const mo = () => {
    const dung = N.viec === 'dung', tieu = dung ? 'Bạn đang tạm dừng' : 'Bạn chưa điểm danh';
    the = document.createElement('section'); the.className = 'ndd'; the.setAttribute('aria-labelledby', 'ndd-ten');
    ve(the, html`<header><i aria-hidden="true">${icon('dong_ho')}</i><h2 id="ndd-ten">${tieu}</h2><button type="button" class="nut-icon" data-ndd="x" aria-label="Đóng, máy này không nhắc nữa hôm nay" title="Đóng, máy này không nhắc nữa hôm nay">${icon('dong')}</button></header>
      <p>${dung ? `Tạm dừng từ ${D.dung.slice(11, 16)}. Lúc dừng không cộng vào giờ làm.` : 'Không điểm danh thì hôm nay chưa có giờ vào trong bảng công. Bổ sung sau được bằng đơn.'}</p>
      <div><button type="button" class="nut chinh" data-ndd="lam">${dung ? 'Tiếp tục làm việc' : 'Điểm danh'}</button><button type="button" class="nut" data-ndd="thoi">${dung ? 'Hôm nay không nhắc nữa' : 'Hôm nay không điểm danh'}</button></div><span class="an-chu" role="status"></span>`);
    /* Không lấy con trỏ: người đang gõ cứ gõ tiếp. Máy đọc màn hình nghe qua dòng role=status, phải có chữ sau khi đã nằm trên trang */
    document.body.append(the); const t = the; setTimeout(() => { $('[role=status]', t).textContent = `${tieu}. Có lời nhắc ở cuối trang.`; }, 200);
    the.addEventListener('focusin', e => { if (!the?.contains(e.relatedTarget)) truoc = e.relatedTarget; });
    the.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); tat(); } });
    on(the, 'click', '[data-ndd]', b => b.dataset.ndd === 'x' ? tat() : b.dataset.ndd === 'lam' ? App.cham(b, dung ? 'tiep' : 'vao')
      : App.lam(b, async () => { const k = kTat(), ngay = D.hom_nay; App.nhanCham(await noi.goi('ns/cong/khong-nhac', {})); kho(k, ngay); }, dung ? 'Hôm nay không nhắc nữa' : 'Hôm nay không nhắc điểm danh nữa'));
  };

  /* ---------- Đếm ---------- */
  /* Đủ phút thì hỏi máy chủ một lần cho chắc rồi mới hiện: có thể vừa điểm danh, vừa bấm không điểm danh ở máy khác, hoặc đơn vừa được duyệt. Mất mạng thì thôi, một phút sau thử lại */
  const hoi = async () => {
    if (dangHoi || Date.now() - hoiLuc < 60000) return;
    dangHoi = true; hoiLuc = Date.now();
    try { App.nhanCham(await noi.goi('ns/cong/nay?gon=1')); if (N?.trong && !the && !document.hidden && !tatMay() && !document.querySelector('dialog[open]') && docDem().ms >= N.phut * 60000) mo(); } catch { } finally { dangHoi = false; }
  };
  const nhip = () => {
    const nay = Date.now(), tu = moc; moc = nay;
    if (the && (!N || !App.me || tatMay() || !trongGio())) dongThe();
    if (!N || !App.me || document.hidden || tatMay() || !trongGio()) return;
    const o = docDem(), dau = o.moc > nay ? tu : Math.max(tu, o.moc); /* đồng hồ máy vừa vặn lùi thì mốc cũ nằm ở tương lai, bỏ */
    if (nay - dong < NGHI && nay - tu < HO && nay > dau) { o.ms += nay - dau; o.moc = nay; kho(kDem(), JSON.stringify(o)); }
    if (!the && o.ms >= N.phut * 60000 && !document.querySelector('dialog[open]')) hoi(); /* đang mở hộp thì đợi đóng hộp */
  };

  App.nhacDiemDanh = (d, n) => {
    const cu = N && { k: kDem(), viec: N.viec };
    D = d; noi = n; N = !App.diDong && d?.nhac_dd || null;
    if (the && N?.viec !== cu?.viec) dongThe();
    if (cu && d && !N) kho(cu.k, null); /* vừa điểm danh, hoặc hết phải nhắc: thẻ khác nghe thấy thì hỏi lại máy chủ */
  };
  for (const ev of ['pointerdown', 'keydown', 'wheel', 'touchmove', 'scroll']) addEventListener(ev, () => { dong = Date.now(); }, { passive: true, capture: true });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) moc = dong = Date.now(); else nhip(); });
  addEventListener('storage', e => {
    if (!N) return;
    if (e.key === kTat() && tatMay()) dongThe();
    if (e.key === kDem() && e.newValue === null && the) noi.goi('ns/cong/nay?gon=1').then(App.nhanCham).catch(() => { });
  });
  setInterval(nhip, NHIP);
})();

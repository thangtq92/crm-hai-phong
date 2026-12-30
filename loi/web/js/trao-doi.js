'use strict';
/* Chat nội bộ, phần nhỏ nằm sẵn ở mọi trang (Trung tâm và mọi dự án): giữ đường nhận tin, số chưa đọc trên menu, báo tin mới. Máy chủ ở trung_tam/trao_doi*.py.
   Màn chat (trung_tam/web/js/trao-doi-*.js) chỉ tải khi mở lần đầu. App.NB: phần dùng chung giữa hai nơi */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt', MAN = 'chat-nb';
  if (!TT && !GOC) return; /* dự án chạy riêng: không có Trung tâm để nhắn */
  const HONG = 'Chưa tải được màn chat. Kiểm tra mạng rồi thử lại';
  let stt = -1, so = {}, chay = false, ngat = null, tinh = null, giuCho = false, hong = 0, moiNhat = -1, san = null, moc = -1, mocMan = -1;
  const nghe = new Set(), nghi = ms => new Promise(x => { const t = setTimeout(x, ms); tinh = () => { clearTimeout(t); x(); }; });
  const goi = async (duong, than, cho = 15000) => {
    let r, d;
    try { r = await NoiLai.tai('/tt/api/tc/' + duong, () => ({ signal: AbortSignal.timeout(cho), ...(than ? { method: 'POST', headers: { 'Content-Type': than instanceof Blob ? 'application/octet-stream' : 'application/json', 'X-CRM': '1' }, body: than instanceof Blob ? than : JSON.stringify(than) } : {}) })); d = await r.json().catch(() => null); }
    catch (e) { throw Object.assign(new Error(e.name === 'TimeoutError' ? 'Mạng đang chậm, thử lại' : loiMang()), { mang: true }); }
    if (r.status === 401 && App.me) App.hetPhien();
    if (!r.ok || !d) throw Object.assign(new Error(d?.loi || (NoiLai.ngat(r.status, '') ? NoiLai.CAU(!!than) : 'Chưa làm được, thử lại')), { ma: r.status, ngat: NoiLai.ngat(r.status, d ? JSON.stringify(d) : '') });
    return d;
  };
  const chuThuong = (nd, ten) => String(nd || '').replace(/<@(\d+|all)>/g, (_, i) => '@' + (i === 'all' ? 'Tất cả' : ten(+i) || 'người đã xóa'));

  /* ---------- Số chưa đọc trên menu, trên tên thẻ ---------- */
  const veSo = () => {
    const n = (so.chua || 0) + (so.chu_de || 0), chu = n > 99 ? '99+' : n || '';
    for (const b of $$(`[data-dem="${MAN}"]`)) { b.textContent = chu; b.title = n ? `${n} tin chưa đọc` : ''; b.classList.toggle('do', !!so.nhac); }
    navigator.setAppBadge?.(n).catch(() => { }); /* số đỏ trên biểu tượng khi đã đưa CRM ra Màn hình chính */
    const t = document.title.replace(/^\(\d+\+?\) /, ''); document.title = chu ? `(${chu}) ${t}` : t;
  };
  const datSo = s => { if (s) { so = s; veSo(); } };

  /* Đang ở trong một dự án thì chỉ hiện nhóm của dự án đó, nhóm chung và nhắn riêng. nen: nhóm chung nhưng tên nhắc tới dự án khác */
  const MA = TT ? '' : document.documentElement.dataset.ma, trong_ = p => !MA || p.kieu !== 'nhom' || (p.da ? p.da === MA : !p.nen || p.nen.includes(MA)), oTT = (p, tin) => { location.href = '/admin#chat-nb' + (p ? `?p=${p}${tin ? '&tin=' + tin : ''}` : ''); };

  /* ---------- Báo tin mới khi đang ở màn khác ---------- */
  const mo = (p, tin) => App.diToi(MAN, { p, ...(tin ? { tin } : {}) });
  const bao = r => {
    const cu = moiNhat, tin = (r.tin || []).filter(t => t.id > cu); moiNhat = Math.max(cu, ...tin.map(t => t.id));
    if (cu < 0) return;
    const toi = r.toi, ph = new Map((r.phong || []).map(p => [p.id, p])), ten = i => r.ten?.[i];
    const can = tin.filter(t => t.tk_id !== toi && !t.xoa && !t.an && t.kieu !== 'dong' && ph.get(t.p) && (t.toi || ph.get(t.p).kieu === 'rieng' && !ph.get(t.p).tat) && (!r.im || t.khan) && !NB.dangXem?.(t)); /* im: đã hết ca, đầu ca sau chuông báo gộp */
    const t = can.at(-1); if (!t) return;
    const p = ph.get(t.p), kin = !trong_(p), moP = () => kin ? oTT(t.p, t.id) : mo(t.p, t.id), chu = kin ? 'Mở Chat ở Trung tâm để xem' : chuThuong(t.nd, ten).replace(/\s+/g, ' ').slice(0, 90) || (t.anh ? 'đã gửi ảnh' : ''), dau = (t.khan ? 'Khẩn: ' : '') + (kin ? 'Có tin mới ở nhóm ngoài dự án này' : (ten(t.tk_id) || 'CRM') + (p.kieu === 'nhom' ? ` trong ${p.ten}` : ''));
    App.BM?.ting('nb' + t.id);
    if (document.hidden) {
      if (NB.baoMay() && giuCho) { const n = new Notification(dau, { body: chu, tag: 'nb' + t.p, icon: '/tt/img/icon-192.png' }); n.onclick = () => { focus(); moP(); n.close(); }; }
    } else if (!$('dialog[open]')) App.BM.the({ khoa: 'nb' + t.p, icon: 'chat', noi: 'Chat nội bộ', tieu: dau, nd: chu, gap: !!t.khan, lau: 9, mo: moP, nut: [[kin ? 'Mở ở Trung tâm' : 'Trả lời', moP]] });
  };

  /* ---------- Đường nhận tin ---------- */
  /* Thẻ đang nhìn thì giữ đường chờ tin; các thẻ ẩn chỉ một thẻ được giữ (khóa của trình duyệt), còn lại hỏi 30 giây một lần cho nhẹ máy chủ */
  const xinGiu = () => { if (!navigator.locks || giuCho) return; navigator.locks.request('nb-cho', () => { giuCho = true; tinh?.(); return new Promise(() => { }); }).catch(() => { }); };
  const vong = async () => {
    if (chay) return; chay = true; xinGiu();
    for (;;) {
      if (!App.me || App.choDangNhap) { await nghi(3000); continue; }
      const lau = !document.hidden || giuCho;
      try {
        const tu = stt; ngat = new AbortController(); const het = setTimeout(() => ngat.abort(), 45000);
        let r; try { r = await fetch(`/tt/api/tc/cho?tu=${tu}&lau=${lau ? 1 : 0}&ddc=${NB.dd || ''}&p=${App.hien === MAN && NB.S?.p || 0}`, { signal: ngat.signal }); if (r.ok) r = await r.json(); else { if (NoiLai.ngat(r.status, await r.text().catch(() => ''))) NoiLai.bao('/tt/'); throw Object.assign(new Error(), { ma: r.status }); } } finally { clearTimeout(het); }
        hong = 0; if (stt !== tu) continue; /* màn chat vừa lùi mốc: hỏi lại từ mốc đó */ stt = tu < 0 && mocMan >= 0 ? Math.min(mocMan, r.stt) : r.stt; if (tu < 0) moc = stt; datSo(r.so); NB.on = new Set(r.on); if (NB.toi && NB.toi !== r.toi) return location.reload(); /* vừa đăng nhập người khác ở thẻ này */ NB.toi = r.toi; NB.dd = r.dd?.id || '';
        App.diemDanh?.(r.dd || null);
        if (moiNhat < 0) moiNhat = r.cuoi || 0;
        for (const f of nghe) try { f(r); } catch (e) { console.error(e); }
        if (r.tin) bao(r);
        if (r.nghi) await nghi(r.nghi * 1000); else if (!lau) await nghi(30000); else if (r.phong && !r.tin) await nghi(300); /* chỉ có dấu đã nhận, đã xem: gom một nhịp cho nhẹ máy chủ */
      } catch (e) {
        if (e.ma === 403) return; /* tài khoản không còn dùng Chat nội bộ: dừng hẳn vòng nhận tin tới lần tải trang sau */
        if (e.ma === 401) { if (App.me && !App.choDangNhap) App.hetPhien(); await nghi(5000); }
        else if (e.name !== 'AbortError' || hong) await nghi(Math.min(60000, 2000 * 2 ** hong++) * (.7 + Math.random() * .6));
        else hong++;
      }
    }
  };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { hong = 0; tinh?.(); } });
  for (const s of ['online', 'noi-lai']) addEventListener(s, () => { hong = 0; tinh?.(); });

  const NB = App.NB = {
    /* Màn chat tải danh sách ở mốc n. Lượt hỏi đầu mà nhận mốc muộn hơn n thì lùi về n, để tin tới đúng lúc đang mở màn không bị sót */
    tuMoc: n => { mocMan = n; if (moc > n) { stt = moc = n; ngat?.abort(); } },
    MAN, MA, trong: trong_, oTT, goi, nghe, on: new Set(), dd: '', chuThuong, datSo, so: () => so, mo,
    baoMay: v => { try { if (v !== undefined) localStorage.setItem('nb:bao-may', v ? '1' : ''); return localStorage.getItem('nb:bao-may') !== '' && !!App.BM?.dang(); } catch { return false; } },
  };
  /* Gói của khách thuê không có Chat nội bộ thì không giữ đường nhận tin */
  const co = () => TT ? App.me.quyen.includes(MAN) : App.duocVao(MAN);
  /* Trang mở xong một lúc thì tải sẵn màn chat, để bấm vào là có ngay. Mạng yếu thì thôi */
  App.chatNB = () => { if (!co()) return; veSo(); vong(); if (!mangYeu()) setTimeout(() => (window.requestIdleCallback || setTimeout)(() => { if (App.me) tai().then(() => NB.napDau()).catch(() => { }); }), 3500); };
  /* Đăng xuất: xóa nháp và tin chờ gửi còn nằm trên máy này */
  NB.quen = () => { try { for (const k of Object.keys(localStorage)) if (/^cnb-(nhap|cho):/.test(k)) localStorage.removeItem(k); } catch { /* trình duyệt chặn lưu */ } };

  /* ---------- Mở màn chat thì menu bên trái tự thu gọn, rời đi thì trả lại như cũ ---------- */
  const veCu = App.veMan;
  App.veMan = function (k, ...a) {
    const g = $('.khung');
    if (g && k === MAN && !dienThoai() && !g.classList.contains('gon')) { g.classList.add('gon'); g.dataset.tamGon = '1'; $$('.ben .muc', g).forEach(m => { m.title ||= $('span', m)?.textContent || ''; }); }
    else if (g?.dataset.tamGon && k !== MAN) { delete g.dataset.tamGon; g.classList.remove('gon'); }
    const kq = veCu.call(App, k, ...a); veSo(); return kq;
  };
  addEventListener('click', e => { if (e.target.closest?.('#gon')) delete $('.khung')?.dataset.tamGon; }, true);

  const the = (t, them) => new Promise((ok, loi) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); loi(new Error(HONG)); }; document.head.append(e); });
  /* Hỏi danh sách cuộc trò chuyện cùng lúc với tải tệp của màn, không đợi tệp về mới hỏi. Tin tới trong lúc đó được giữ ở cho[], màn ghép vào khi nhận (napDau ở trao-doi-man.js) */
  const hoiSom = () => { const cho = [], f = r => cho.push(r), hoi = goi('phong'); hoi.catch(() => { }); nghe.add(f); NB.som = { cho, hoi, thoi: () => { nghe.delete(f); NB.som = null; } }; };
  /* Trang mở đã lâu thì hỏi xem CRM vừa lên bản mới không: phần Chat bản mới không chạy được trên trang bản cũ. Báo lỗi thì App.veMan tự mở lại trang */
  const conMoi = async () => { if (performance.now() > 60000 && await App.lechBan()) throw new Error('Phần mềm vừa có bản mới. Bấm Tải lại bản mới nhất'); };
  const tai = () => san ||= (hoiSom(), conMoi()).then(() => Promise.all([the('link', { rel: 'stylesheet', href: '/tt/css/trao-doi.css' }), the('script', { src: '/tt/js/trao-doi-goi.js' })])).catch(e => { san = null; NB.som?.thoi(); throw e; });
  App.page(MAN, {
    ten: 'Chat nội bộ', icon: 'chat', chung: true,
    async render(el, q) { if (!NB.man) await tai(); return NB.man(el, q); },
  });
})();

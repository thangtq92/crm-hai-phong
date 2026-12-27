'use strict';
/* Chuông thông báo, dùng chung cho Trung tâm và mọi dự án. Dữ liệu ở Trung tâm (/tt/api/tb). Trung tâm hỏng hoặc chậm thì chỉ không có số trên chuông.
   App.TB: phần vẽ một tin và mở tin, màn Thông báo của tôi dùng lại */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt', NHIP = 60000;
  let D = null, luc = 0, dangTai = false, bang = null;
  const goi = (duong, than) => TT ? than ? api.post('/tt/api/' + duong, than) : api._goi('/tt/api/' + duong) : trungTam(duong, than);
  const co = () => !!App.me && (TT || !!App.trungTam);
  const laQT = () => TT ? App.laQT() : !!(App.duAn?.tong_quan || App.duAn?.nhan_su);

  /* '2026-12-26T09:05:00' -> "5 phút trước", "09:05", "Hôm qua 09:05", "24/12 09:05" */
  const khi = s => {
    const p = Math.floor((Date.now() - Date.parse(s)) / 60000), qua = new Date(); qua.setDate(qua.getDate() - 1);
    return p < 1 ? 'Vừa xong' : p < 60 ? `${p} phút trước` : s.slice(0, 10) === homNay() ? s.slice(11, 16) : s.slice(0, 10) === _iso(qua) ? `Hôm qua ${s.slice(11, 16)}` : `${fmt.ngayNgan(s)} ${s.slice(11, 16)}`;
  };
  /* Màn của riêng mình nằm ở trang làm việc, màn quản lý nằm ở /admin; người thường chỉ có trang làm việc */
  const RIENG = /^(cham-cong|phieu-luong|ho-so-toi|thong-bao)\b|tab=toi/;
  const di = duong => {
    if (!duong) return;
    if (/^https?:/.test(duong)) return void open(duong, '_blank', 'noopener');
    if (duong[0] === '/') {
      const [noi, man] = duong.split('#');
      if (man == null || noi !== location.pathname) return App.roi(duong);
      const [id, q] = man.split('?'); return App.diToi(id, Object.fromEntries(new URLSearchParams(q))); /* đang ở chính dự án này: chỉ đổi màn */
    }
    if (duong.startsWith('chat-nb') && App.NB) return App.diToi('chat-nb', Object.fromEntries(new URLSearchParams(duong.split('?')[1]))); /* chat mở được ngay ở nơi đang đứng */
    const admin = laQT() && !RIENG.test(duong), khu = duong.startsWith('thong-bao') && TT ? QT : admin;
    if (TT && khu === QT) { const [id, q] = duong.split('?'); return App.diToi(id, Object.fromEntries(new URLSearchParams(q))); }
    App.roi((khu ? '/admin#' : '/?o=1#') + duong);
  };
  const MUC = { gap: 'Gấp', lam: 'Cần làm', biet: 'Để biết' };
  const dong = t => html`<div class="tb-dong ${t.doc ? '' : 'moi'}" data-tin="${t.id}"><span class="tb-i ${t.mau}">${icon(t.icon)}</span>
    <div><b>${t.tieu}</b>${t.nd ? html`<p>${t.nd}</p>` : ''}</div><small><time>${khi(t.luc)}</time><span>${t.noi}</span></small>
    <div class="tb-lam">${t.xac_nhan && !t.doc ? html`<button type="button" class="nut be chinh" data-xn>${icon('xong')}Đã đọc</button>` : ''}${t.duong ? html`<button type="button" class="nut be" data-mo>${t.nut || 'Mở'}</button>` : ''}${!t.doc && !t.xac_nhan ? html`<button type="button" class="nut-icon tb-doc" data-doc title="Đánh dấu đã đọc" aria-label="Đánh dấu đã đọc: ${t.tieu}">${icon('xong')}</button>` : ''}</div></div>`;
  /* Chưa đọc chia theo mức gấp, đã đọc gom một nhóm */
  const nhom = ds => {
    let cu = null;
    return ds.map(t => { const k = t.doc ? 'da' : t.muc, dau = k !== cu; cu = k; return html`${dau ? html`<h3 class="tb-nhom ${k}">${t.doc ? 'Đã đọc' : MUC[k]}</h3>` : ''}${dong(t)}`; });
  };
  const dat = r => { D = { ...D, chua: r.chua, gap: r.gap, moi: r.moi, ddHoi: r.dd_hoi }; luc = Date.now(); hien(); if ('dd' in r) App.diemDanh?.(r.dd); };
  /* Gắn cho mọi nơi có danh sách tin: lay() trả mảng tin đang hiện, sau() gọi khi có tin vừa đọc */
  const gan = (el, lay, sau) => {
    const tin = b => lay().find(t => t.id === +b.closest('[data-tin]').dataset.tin);
    const doc = async (t, xn) => { if (t.doc) return; dat(await goi('tb/doc', { id: t.id, ...(xn ? { xac_nhan: true } : {}) })); if (!t.xac_nhan || xn) t.doc = homNay(); };
    on(el, 'click', '[data-mo]', b => App.lam(b, async () => { const t = tin(b); await doc(t).catch(() => { }); dongBang(); di(t.duong); sau?.(true); }));
    on(el, 'click', '[data-xn]', b => App.lam(b, async () => { await doc(tin(b), true); sau?.(); }));
    on(el, 'click', '[data-doc]', b => App.lam(b, async () => { await doc(tin(b)); sau?.(); }));
  };

  /* ---------- Nút chuông ---------- */
  const hien = () => {
    /* Dự án trên máy tính: nằm đầu menu bên trái vì nhiều màn không có thanh trên. Còn lại: cuối thanh trên */
    const oBen = !TT && !dienThoai() ? $('.ben') : null, noi = oBen || $('.tren'); let b = $('[data-chuong]');
    if (!noi || !co()) return b?.remove();
    if (b && b.parentElement !== noi) { b.remove(); b = null; }
    if (!b) {
      b = document.createElement('button'); b.type = 'button'; b.className = 'nut-icon chuong'; b.dataset.chuong = ''; b.setAttribute('aria-haspopup', 'dialog');
      if (oBen) $('#gon', oBen).before(b); else noi.append(b);
      b.addEventListener('click', () => moBang(b));
    }
    const n = D?.chua || 0;
    ve(b, html`${icon('chuong')}${n ? html`<em class="${D.gap ? 'gap' : ''}">${n > 99 ? '99+' : n}</em>` : ''}`);
    b.title = n ? `${n} thông báo chưa đọc` : 'Thông báo'; b.setAttribute('aria-label', b.title);
  };
  const dongBang = () => { if (bang?.matches(':popover-open')) bang.hidePopover(); };
  const moBang = async nut => {
    if (bang) return dongBang();
    const h = bang = document.createElement('section'); h.className = 'tb-bang'; h.popover = 'auto'; h.setAttribute('role', 'dialog'); h.setAttribute('aria-label', 'Thông báo');
    let loc = 'tat', ds = [], tong = 0;
    ve(h, html`<header><h2>Thông báo</h2><div class="tab" role="group" aria-label="Lọc">${[['tat', 'Tất cả'], ['chua', 'Chưa đọc']].map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t}</button>`)}</div></header>
      <div class="tb-cuon" data-ds><p class="mo tb-rong">Đang tải</p></div><footer><button type="button" data-het>Đánh dấu đã đọc</button><button type="button" data-tat-ca>Xem tất cả, cách nhận</button></footer>`);
    document.body.append(h); h.showPopover();
    const dat_ = () => { const r = nut.getBoundingClientRect(), w = h.offsetWidth; h.style.top = r.bottom + 8 + 'px'; if (!dienThoai()) h.style.left = Math.max(8, r.left > innerWidth / 2 ? r.right - w : Math.min(r.left, innerWidth - w - 8)) + 'px'; h.style.maxHeight = innerHeight - r.bottom - 20 - (dienThoai() ? 58 : 0) + 'px'; };
    dat_();
    h.addEventListener('toggle', e => { if (e.newState === 'closed') { h.remove(); if (bang === h) setTimeout(() => { bang = null; }, 0); } });
    const veDs = () => ve($('[data-ds]', h), ds.length ? html`${nhom(ds)}${tong > ds.length ? html`<p class="mo tb-rong">Còn ${tong - ds.length} thông báo ở Xem tất cả</p>` : ''}` : html`<div class="tb-rong"><b>${loc === 'chua' ? 'Bạn đã đọc hết' : 'Chưa có thông báo nào'}</b><p class="mo">Việc mới sẽ hiện ở đây.</p></div>`);
    const tai_ = async () => { try { const r = await goi(`tb?loc=${loc}&moi=20`); ds = r.ds; tong = r.tong; dat(r); ghiMoi(r.moi); veDs(); } catch (e) { ve($('[data-ds]', h), html`<p class="mo tb-rong">${e.message}</p>`); } };
    gan(h, () => ds, roi => roi || tai_());
    on(h, 'click', '[data-loc]', b => { loc = b.dataset.loc; $$('[data-loc]', h).forEach(i => i.setAttribute('aria-pressed', String(i === b))); tai_(); });
    on(h, 'click', '[data-het]', b => App.lam(b, async () => { dat(await goi('tb/doc', { het: true })); await tai_(); if (TT && App.hien === 'thong-bao') App.lamMoi(); }));
    on(h, 'click', '[data-tat-ca]', () => { dongBang(); di('thong-bao'); });
    await tai_();
  };

  /* ---------- Hỏi tin mới ---------- */
  /* Mỗi trình duyệt chỉ báo một tin một lần, dù mở nhiều thẻ */
  const dau = t => t ? `${t.luc}|${String(t.id).padStart(12, '0')}` : '';
  const ghiMoi = t => { try { if (t && dau(t) > (localStorage.getItem('tb-moi') || '')) localStorage.setItem('tb-moi', dau(t)); } catch { /* chế độ riêng tư */ } };
  const baoMoi = t => {
    let cu; try { cu = localStorage.getItem('tb-moi'); } catch { return; }
    if (!t || cu && dau(t) <= cu) return;
    ghiMoi(t);
    if (cu === null || t.muc === 'biet' || Date.now() - Date.parse(t.luc) > 600000 || bang || $('dialog[open]')) return;
    App.toast(t.tieu, 'ok', { lau: 9000, nut: [['Xem', async () => { if (t.xac_nhan || !t.duong) return moBang($('[data-chuong]')); await goi('tb/doc', { id: t.id }).then(dat).catch(() => { }); di(t.duong); }]] });
  };
  const tai = async () => {
    if (dangTai || !co() || App.choDangNhap) return;
    dangTai = true; luc = Date.now();
    try { const r = await goi('tb/dem'); if (co()) { dat(r); baoMoi(r.moi); } } catch { hien(); } finally { dangTai = false; }
  };
  App.TB = { goi, di, dong, nhom, gan, khi, MUC, dat, tai };
  App.chuong = () => { D = null; hien(); tai(); };
  matchMedia('(max-width: 860px)').addEventListener('change', () => { dongBang(); hien(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - luc > 15000) tai(); });
  /* Đang trong ca có điểm danh thì thẻ ẩn cũng hỏi, để tiêu đề thẻ kịp nhấp nháy */
  setInterval(() => { if ((!document.hidden || D?.ddHoi) && Date.now() - luc > NHIP - 5000) tai(); }, NHIP);
})();

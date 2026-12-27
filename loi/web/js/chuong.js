'use strict';
/* Chuông thông báo, dùng chung cho Trung tâm và mọi dự án. Dữ liệu ở Trung tâm (/tt/api/tb). Trung tâm hỏng hoặc chậm thì chỉ không có số trên chuông.
   App.TB: phần vẽ một tin và mở tin, màn Thông báo của tôi dùng lại */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt', nhip = () => mangYeu() ? 40000 : document.hidden ? D?.ddHoi ? 15000 : 30000 : 12000; /* đang mở thì hỏi dày để tin tới gần như ngay */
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
  /* ---------- Xử lý ngay trên tin ---------- */
  const VIEC = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const LAM = { nhan: 'Nhận việc', xong: 'Báo xong', duyet: 'Duyệt', tra: 'Trả lại', lui_duoc: 'Đồng ý lùi', lui_khong: 'Giữ hạn cũ', hoi: 'Hỏi lại', lui: 'Xin lùi hạn', tra_loi: 'Trả lời' };
  const nutDuong = t => t.viec && !t.viec.lam?.includes('duyet') ? 'Xem việc' : t.nut;
  const nutXuLy = t => [...(t.hoi ? ['tra_loi'] : []), ...(t.viec?.lam || []), ...(t.hoi_lai && !t.viec ? ['hoi'] : [])].map((k, i) => html`<button type="button" class="nut be ${i || t.xac_nhan && !t.doc || k === 'hoi' ? '' : 'chinh'}" data-xl="${k}">${LAM[k]}</button>`);
  const hop = (tieuDe, ten, nut, truong, luu, bao) => App.modal({ tieuDe, rong: 'nho', nut, than: html`<p class="tb-hop-ten">${ten}</p>${truong}`, luu: async f => { await luu(f); App.toast(bao); } });
  const oChu = (nhan, goi = '', bat = true) => o(nhan, html`<textarea name="nd" maxlength="300" rows="3" placeholder="${goi}"></textarea>`, { bat });
  /* v: {id, ten, han, duyet, xong_khi, lui}; t: tin (nếu bấm từ chuông); sau() gọi khi đã xong */
  const xuLy = (nut, k, { v, t }, sau) => {
    const buoc = (viec, ly_do = '') => goi('viec/buoc', { id: v.id, viec, ly_do }), xong = async () => { if (t && !t.doc) dat(await goi('tb/doc', { id: t.id, xac_nhan: true })); App.demViec?.(); sau?.(); }, ten = v?.ten || t?.tieu;
    if (k === 'nhan' || k === 'duyet') return App.lam(nut, async () => { await buoc(k); await xong(); }, k === 'nhan' ? 'Đã nhận việc' : 'Đã duyệt, việc xong');
    if (k === 'lui_duoc' || k === 'lui_khong') return App.lam(nut, async () => { await goi('viec/lui-duyet', { id: v.lui.id, dong_y: k === 'lui_duoc' }); await xong(); }, k === 'lui_duoc' ? 'Đã lùi hạn' : 'Đã giữ hạn cũ');
    if (k === 'xong') return App.viecChung().then(c => c.ketQua({ ten, xong_khi: v.xong_khi, duyet: v.duyet, tieuDe: v.duyet ? 'Gửi duyệt việc này?' : '', nut: v.duyet ? 'Gửi duyệt' : '', bao: v.duyet ? 'Đã gửi duyệt' : 'Đã xong việc', gui: async r => { await goi('viec/buoc', { id: v.id, viec: k, ly_do: r.nd, anh: r.anh, link: r.link }); await xong(); } }), e => App.toast(e.message, 'loi'));
    if (k === 'tra') return hop('Trả lại để làm thêm', html`<b>${ten}</b>`, 'Trả lại', oChu('Cần sửa gì'), async f => { await buoc(k, f.nd); await xong(); }, 'Đã trả lại');
    if (k === 'hoi') return hop('Hỏi lại người giao', html`<b>${ten}</b>`, 'Gửi câu hỏi', oChu('Bạn cần hỏi gì', 'Ví dụ: lấy danh sách khách ở đâu?'), async f => { await goi('tb/hoi', { ...(v ? { viec: v.id } : { tin: t.id }), nd: f.nd }); sau?.(); }, 'Đã gửi, người giao nhận được ngay');
    if (k === 'tra_loi') return hop('Trả lời', html`<b>${t.tieu}</b><small class="mo">${t.nd}</small>`, 'Gửi', oChu('Câu trả lời'), async f => { await goi('tb/tra-loi', { id: t.hoi, nd: f.nd }); await xong(); }, 'Đã trả lời');
    if (k === 'lui') { const toi = congNgay(v.han < homNay() ? homNay() : v.han, 1); return hop('Xin lùi hạn', html`<b>${ten}</b><small class="mo">Hạn đang là ${fmt.ngay(v.han)}</small>`, 'Gửi', html`${o('Lùi tới ngày', oNgay('han', toi, { min: toi }), { bat: true })}${oChu('Lý do')}`, async f => { await goi('viec/lui', { viec: v.id, han: f.han, ly_do: f.nd }); sau?.(); }, 'Đã gửi, chờ người giao đồng ý'); }
  };
  const dong = t => html`<div class="tb-dong ${t.doc ? 'da' : 'moi'}" data-tin="${t.id}"><span class="tb-i ${t.mau}">${icon(t.icon)}</span>
    <div><b>${t.tieu}</b>${t.nd ? html`<p>${t.nd}</p>` : ''}${t.viec ? html`<p class="tb-viec"><span class="tt ${VIEC[t.viec.tt][1]}">${VIEC[t.viec.tt][0]}</span>${t.viec.tt < 3 ? html`<span class="${t.viec.tre ? 'tre' : ''}">${t.viec.tre ? 'Trễ hạn' : 'Hạn'} ${fmt.ngayNgan(t.viec.han)}</span>` : ''}${t.viec.lui ? html`<span>Xin lùi tới ${fmt.ngayNgan(t.viec.lui.han)}</span>` : ''}</p>` : ''}</div><small><time>${khi(t.luc)}</time><span>${t.noi}</span></small>
    <div class="tb-lam">${t.xac_nhan && !t.doc ? html`<button type="button" class="nut be chinh" data-xn>${icon('xong')}Đã đọc</button>` : ''}${nutXuLy(t)}${t.duong ? html`<button type="button" class="nut be" data-mo>${nutDuong(t) || 'Mở'}</button>` : ''}${!t.doc && !t.xac_nhan ? html`<button type="button" class="nut-icon tb-doc" data-doc title="Đánh dấu đã đọc" aria-label="Đánh dấu đã đọc: ${t.tieu}">${icon('xong')}</button>` : ''}</div></div>`;
  /* Chưa đọc lên trước, chia theo mức gấp; đã đọc gom theo ngày */
  const nhom = ds => {
    let cu = null;
    const ngay = s => s === homNay() ? 'Hôm nay' : s === congNgay(homNay(), -1) ? 'Hôm qua' : thuNgay(s);
    return ds.map(t => { const k = t.doc ? t.luc.slice(0, 10) : t.muc, dau = k !== cu; cu = k; return html`${dau ? html`<h3 class="tb-nhom ${t.doc ? 'da' : k}">${t.doc ? html`${ngay(k)}<small>Đã đọc</small>` : MUC[k]}</h3>` : ''}${dong(t)}`; });
  };
  const dat = r => { D = { ...D, chua: r.chua, gap: r.gap, moi: r.moi, ddHoi: r.dd_hoi }; luc = Date.now(); hien(); if ('dd' in r) App.diemDanh?.(r.dd); };
  /* Gắn cho mọi nơi có danh sách tin: lay() trả mảng tin đang hiện, sau() gọi khi có tin vừa đọc */
  const gan = (el, lay, sau) => {
    const tin = b => lay().find(t => t.id === +b.closest('[data-tin]').dataset.tin);
    const doc = async (t, xn) => { if (t.doc) return; dat(await goi('tb/doc', { id: t.id, ...(xn ? { xac_nhan: true } : {}) })); if (!t.xac_nhan || xn) t.doc = homNay(); };
    on(el, 'click', '[data-mo]', b => App.lam(b, async () => { const t = tin(b); await doc(t).catch(() => { }); dongBang(); di(t.duong); sau?.(true); }));
    on(el, 'click', '[data-xn]', b => App.lam(b, async () => { await doc(tin(b), true); sau?.(); }));
    on(el, 'click', '[data-xl]', b => { const t = tin(b); xuLy(b, b.dataset.xl, { v: t.viec, t }, sau); });
    on(el, 'click', '[data-doc]', b => App.lam(b, async () => { await doc(tin(b)); sau?.(); }));
  };

  /* Số tin chưa đọc đứng đầu tên thẻ, đang ở thẻ khác vẫn thấy. Đổi màn thì tên thẻ đổi nên gắn lại */
  const tenThe = () => { const goc = document.title.replace(/^\(\d+\+?\) /, ''), n = co() && D?.chua || 0, moi = (n ? `(${n > 99 ? '99+' : n}) ` : '') + goc; if (moi !== document.title) document.title = moi; };
  new MutationObserver(tenThe).observe($('title'), { childList: true });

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
    tenThe();
  };
  const dongBang = () => { if (bang?.matches(':popover-open')) bang.hidePopover(); };
  const moBang = async nut => {
    if (bang) return dongBang();
    const h = bang = document.createElement('section'); h.className = 'tb-bang'; h.popover = 'auto'; h.setAttribute('role', 'dialog'); h.setAttribute('aria-label', 'Thông báo');
    let loc = 'tat', ds = [], tong = 0;
    ve(h, html`<header><h2>Thông báo</h2><div class="tab" role="group" aria-label="Lọc">${[['tat', 'Tất cả'], ['chua', 'Chưa đọc']].map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t}</button>`)}</div></header>
      <div data-bat-may></div><div class="tb-cuon" data-ds><p class="mo tb-rong">Đang tải</p></div><footer><button type="button" data-het>Đánh dấu đã đọc</button><button type="button" data-tat-ca>Xem tất cả, cách nhận</button></footer>`);
    document.body.append(h); h.showPopover();
    if (App.BM?.co() && !App.BM.dang()) ve($('[data-bat-may]', h), html`<button type="button" class="tb-bat" data-bat>${icon('chuong')}<span><b>Bật thông báo trên máy này</b><small>Kêu ting ting, hiện lên màn hình cả khi đã đóng CRM</small></span></button>`);
    on(h, 'click', '[data-bat]', b => App.lam(b, async () => { await App.BM.bat(); b.remove(); App.BM.ting('', true); }, 'Đã bật thông báo trên máy này'));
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
  /* Báo ra màn hình khi đang ở thẻ hoặc cửa sổ khác. Máy đã nối tin đẩy thì sw.js lo, đây là đường dự phòng khi CRM còn mở ở một thẻ */
  const raMay = t => {
    if (!App.BM?.dang() || App.BM.day() || dienThoai() || t.muc === 'biet' || !document.hidden && document.hasFocus()) return;
    try { const n = new Notification(t.tieu, { body: t.nd, icon: '/favicon.ico', tag: 'tin-' + t.id, requireInteraction: t.muc === 'gap' }); n.onclick = () => { focus(); n.close(); if (t.duong && !t.xac_nhan) di(t.duong); else moBang($('[data-chuong]')); }; } catch { /* trình duyệt không cho */ }
  };
  const xemTin = async t => { if (t.xac_nhan || !t.duong) return moBang($('[data-chuong]')); await goi('tb/doc', { id: t.id }).then(dat).catch(() => { }); di(t.duong); };
  const baoMoi = t => {
    let cu; try { cu = localStorage.getItem('tb-moi'); } catch { return; }
    if (!t || cu && dau(t) <= cu) return;
    ghiMoi(t);
    if (cu === null || Date.now() - Date.parse(t.luc) > 600000) return;
    raMay(t); App.BM?.ting('tin-' + t.id);
    if (bang) return void (t.muc === 'gap' && App.toast(t.tieu, 'ok', { lau: 9000 })); /* bảng chuông đang mở thì tin đã nằm ngay đó */
    App.BM?.the({ khoa: 'tin-' + t.id, tieu: t.tieu, nd: t.nd, noi: `${t.noi}, vừa xong`, mau: t.muc === 'gap' ? 'do' : t.muc === 'lam' ? 'vang' : '', gap: t.muc === 'gap', lau: t.muc === 'gap' ? 0 : t.muc === 'lam' ? 14 : 8, nut: [[t.xac_nhan ? 'Đọc tin' : t.nut || 'Xem', () => xemTin(t)], ...(t.muc === 'biet' ? [] : [['Để sau']])] });
  };
  const tai = async () => {
    if (dangTai || !co() || App.choDangNhap) return;
    dangTai = true; luc = Date.now();
    try { const r = await goi('tb/dem' + (document.hidden ? '?an=1' : '')); if (co()) { dat(r); baoMoi(r.moi); } } catch { hien(); } finally { dangTai = false; }
  };
  /* Phần chung của giao việc (trung_tam/web/js/viec-chung.js): tải khi cần lần đầu */
  let _vc = null; const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error(loiMang())); }; document.head.append(e); });
  App.viecChung = () => _vc ||= Promise.all([the('link', { rel: 'stylesheet', href: '/tt/css/viec-chung.css' }), the('script', { src: '/tt/js/viec-chung.js' })]).then(() => App.VC).catch(e => { _vc = null; throw e; });
  App.TB = { goi, di, dong, nhom, gan, khi, MUC, dat, tai, xuLy, LAM };
  App.chuong = () => { D = null; hien(); tai(); App.BM?.vao(); };
  matchMedia('(max-width: 860px)').addEventListener('change', () => { dongBang(); hien(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - luc > 3000) tai(); });
  setInterval(() => { if (Date.now() - luc > nhip() - 500) tai(); }, 4000);
})();

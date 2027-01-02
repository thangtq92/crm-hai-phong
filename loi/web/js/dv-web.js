'use strict';
/* Màn Website của dự án Dịch vụ: website có ổn không, bài nào chờ lên, việc kế tiếp là gì, ai làm. Dữ liệu /api/dv/web.
   Đường dẫn: #website?tab=bai|do|ke, ?tab=bai&tt=loi lọc sẵn, ?bai=12 mở thẳng ngăn một bài.
   Wb.T() bản tổng đang giữ, Wb.nap() đọc lại, Wb.lai() đọc lại rồi vẽ lại màn đang mở, Wb.sang(tab, q) đổi tab.
   Wb.TAB[mã] = { ten, dung(khung, q) chạy một lần, hien?(q) chạy mỗi lần quay lại }. Phần Ảnh của một bài ở dv-web-anh.js. Các tab khác ở dv-web-bai.js, dv-web-do.js, dv-web-kh.js; hộp Nối website ở dv-web-noi.js. */
const Wb = (() => {
  const G = '/api/dv/web', DIEM = [['toc_do', 'Tốc độ', 'dong_ho'], ['seo', 'Tìm trên Google', 'tim'], ['ai', 'Được AI nhắc tới', 'nao'], ['truy_cap', 'Ai cũng xem được', 'khach']];
  /* Trạng thái bài trên website: tên, màu nhãn, biểu tượng */
  const TT = { '': ['Chờ đưa lên', 'cam'], nhap: ['Bản nháp trên web', 'tim'], hen: ['Đã hẹn giờ', 'troi'], dang: ['Đang hiện trên web', 'la'], go: ['Đã gỡ', 'xam'], loi: ['Bị lỗi', 'do'] };
  const MUC = { do: ['Làm ngay', 'do'], cam: ['Nên làm sớm', 'cam'], xanh: ['Khi rảnh', 'xam'] }, THU = ['do', 'cam', 'xanh'];
  const VAI = { administrator: 'Quản trị viên', editor: 'Biên tập viên', author: 'Tác giả', contributor: 'Cộng tác viên' };
  let tong = null;
  const mien = url => { try { return new URL(url).hostname; } catch { return String(url || '').replace(/^https?:\/\//, '').replace(/\/.*/, ''); } };
  const mauDiem = n => n == null ? 'xam' : n >= 80 ? 'la' : n >= 50 ? 'cam' : 'do';
  const vong = n => html`<span class="tc-diem to wb-vong ${mauDiem(n)}" aria-hidden="true"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.5" pathLength="100"/>${n ? html`<circle class="v" cx="18" cy="18" r="15.5" pathLength="100" style="stroke-dasharray:${n} 100"/>` : ''}</svg><b>${n ?? '?'}</b></span>`;
  /* Khung chờ chỉ hiện khi mạng chậm hơn 0,2 giây */
  const cho = async (el, n, fn) => { const h = el.firstElementChild ? 0 : setTimeout(() => ve(el, html`<div class="tc-khung" role="status" aria-label="Đang tải">${Array.from({ length: n }, () => html`<i></i>`)}</div>`), 200); try { return await fn(); } finally { clearTimeout(h); } };
  const loi = e => e.ma === 403 ? trong('Bạn chưa được xem phần này', 'Nhờ quản lý dự án mở màn Lịch nội dung cho bạn ở Phân quyền.') : trong('Chưa tải được', e.message, html`<button type="button" class="nut" data-thu-lai>Thử lại</button>`);
  return {
    G, DIEM, TT, MUC, VAI, TAB: {}, mien, mauDiem, vong, cho, loi, T: () => tong, sang: async () => { }, lai: async () => { },
    async nap() { tong = await api.get(G); return tong; },
    nhan: w => { const [t, m] = TT[w?.tt || ''] || [w.tt, 'xam']; return html`<span class="tc-chip cham ${m}">${t}</span>`; },
    nguoi: t => html`<span class="wb-nguoi">${icon('nguoi')}${t}</span>`,
    /* Kế hoạch website: số trễ luôn nói ra; đường tới đúng các việc nhóm Website chưa giao; người chỉ thấy phần mình ở Kế hoạch thì biết số này là của cả dự án */
    GIAO: '#ke-hoach?tt=chua&nhom=Website',
    treKe: s => s.tre || s.khach_tre ? html`<p class="qua-han">${[s.tre && `${s.tre} việc đang trễ hạn.`, s.khach_tre && `${s.khach_tre} việc khách đang trễ hạn.`].filter(Boolean).join(' ')}</p>` : '',
    caDuAn: () => tong?.quyen.ke_hoach && App.co('xem_het') ? '' : html`<p class="mo">Số của cả dự án, không riêng việc của bạn.</p>`,
    xepViec: ds => [...ds].sort((a, b) => THU.indexOf(a.muc) - THU.indexOf(b.muc)),
  };
})();
(() => {
  const TAB = ['tong', 'bai', 'do', 'ke'];
  let E, dang = 'tong';
  /* Một câu trả lời: website có ổn không */
  const ketLuan = T => {
    const v = viecKe(T), gap = v.filter(x => x.muc === 'do').length, vua = v.filter(x => x.muc === 'cam' && !['cho', 'giao'].includes(x.khoa)).length; /* bài chờ, việc chưa giao không phải lỗi của website */
    if (!T.noi.co) return ['xam', 'hai_chieu', 'Chưa nối website', T.quyen.noi ? 'Nối xong thì đo được sức khỏe web và đưa bài từ CRM lên thẳng website.' : 'Chủ hệ thống nối xong thì đo được sức khỏe web và đưa bài từ CRM lên thẳng website.'];
    if (!T.do) return ['xam', 'dong_ho', 'Đã nối, chưa đo lần nào', 'Đo một lượt để biết website nhanh hay chậm, thiếu gì.'];
    if (gap) return ['do', 'canh', `Website có ${gap} việc cần làm ngay`, ''];
    if (vua) return ['cam', 'dong_ho', `Website chạy được, còn ${vua} chỗ nên sửa`, ''];
    return ['la', 'xong', 'Website đang ổn', 'Lần đo gần nhất không thấy gì phải sửa gấp.'];
  };
  /* Việc kế tiếp, gộp từ kết nối, bài lỗi, bài chờ, kết quả đo và kế hoạch */
  const viecKe = T => {
    const ds = [], q = T.quyen, den = (tab, them = {}) => ({ href: '#website?' + new URLSearchParams({ tab, ...them }) });
    if (!T.noi.co) ds.push({ khoa: 'noi', muc: 'do', ten: 'Nối CRM với website', cach: 'Cần một tài khoản WordPress riêng cho CRM. Làm chừng năm phút, có chỉ từng bước.', nguoi: 'Chủ hệ thống', nut: q.noi ? { ten: 'Nối website', noi: true } : null });
    if (T.so.loi) ds.push({ khoa: 'loi', muc: 'do', ten: `${T.so.loi} bài đưa lên bị lỗi`, cach: 'Mở từng bài để đọc lý do rồi bấm đưa lên lại. Bấm lại không sinh thêm bài.', nguoi: 'Phòng Marketing', nut: { ten: 'Xem bài lỗi', ...den('bai', { tt: 'loi' }) } });
    for (const v of T.do?.viec || []) ds.push({ ...v, khoa: 'do-' + v.ma, ten: v.ten + (v.so > 1 ? ` (${fmt.so(v.so)} chỗ)` : ''), nut: { ten: 'Xem chi tiết', ...den('do') } });
    if (T.noi.co && T.so.cho) ds.push({ khoa: 'cho', muc: 'cam', ten: `${T.so.cho} bài đã duyệt, chờ đưa lên web`, cach: 'Mở bài, xem lại phần Google rồi hẹn giờ hoặc đăng.', nguoi: 'Phòng Marketing', nut: { ten: 'Xem bài chờ', ...den('bai', { tt: 'cho' }) } });
    if (T.noi.co && !T.do) ds.push({ khoa: 'chua-do', muc: 'cam', ten: 'Đo sức khỏe website lần đầu', cach: 'CRM mở tối đa 20 trang như người xem thường, không sửa gì trên web.', nguoi: q.do ? 'Bạn' : 'Quản lý dự án', nut: { ten: 'Sang phần đo', ...den('do') } });
    if (T.ke_hoach.tong && !T.ke_hoach.da_co) ds.push({ khoa: 'ke', muc: 'xanh', ten: 'Chọn việc website đưa vào Kế hoạch', cach: `Có sẵn ${T.ke_hoach.tong} việc chia sáu đợt, ghi rõ ai làm, thế nào là xong.`, nguoi: 'Quản lý dự án', nut: { ten: 'Xem kế hoạch', ...den('ke') } });
    if (T.ke_hoach.chua_giao) ds.push({ khoa: 'giao', muc: 'cam', ten: `${T.ke_hoach.chua_giao} việc website chưa giao ai${q.ke_hoach ? '' : ', tính cả dự án'}`, cach: 'Việc đã nằm trong Kế hoạch nhưng chưa có người làm nên chưa chạy. Giao người và đặt hạn cho đợt Vá gấp trước.', nguoi: 'Quản lý dự án', nut: q.ke_hoach ? { ten: 'Giao người làm', href: Wb.GIAO } : null });
    return Wb.xepViec(ds);
  };
  const nutViec = (n, lop = '') => !n ? '' : n.noi ? html`<button type="button" class="nut ${lop}" data-noi>${n.ten}</button>` : html`<a class="nut ${lop}" href="${n.href}">${n.ten}</a>`;
  const motViec = v => { const [t, m] = Wb.MUC[v.muc] || Wb.MUC.xanh; return html`<li data-khoa="${v.khoa}"><div><p class="wb-dau-viec"><span class="tc-chip ${m}">${t}</span>${Wb.nguoi(v.nguoi)}</p><b>${v.ten}</b><p class="mo">${v.cach}</p></div>${nutViec(v.nut)}</li>`; };
  const theNoi = T => T.noi.co ? html`<section class="khoi wb-noi"><div class="khoi-dau"><h2>Kết nối</h2><span class="tc-chip cham la">Đã nối</span></div>
      <dl class="dv-tin"><div><dt>Website</dt><dd><a href="${T.noi.dia_chi}" target="_blank" rel="noopener noreferrer">${Wb.mien(T.noi.dia_chi)}</a></dd></div>${T.noi.tai_khoan || T.noi.vai ? html`<div><dt>Tài khoản WordPress</dt><dd>${T.noi.tai_khoan || Wb.VAI[T.noi.vai] || T.noi.vai}${T.noi.tai_khoan && T.noi.vai ? html`<small class="mo">${Wb.VAI[T.noi.vai] || T.noi.vai}</small>` : ''}</dd></div>` : ''}<div><dt>Nối lúc</dt><dd>${fmt.gio(T.noi.luc)}</dd></div></dl>${T.noi.vai === 'administrator' ? html`<p class="nhac vang">${icon('canh')}<span>Đang dùng tài khoản quản trị. Nên tạo tài khoản riêng quyền Biên tập viên rồi nối lại.</span></p>` : ''}
      ${T.quyen.noi ? html`<div class="nhom-nut"><button type="button" class="nut" data-thu-noi>${icon('lap')}Thử kết nối</button><button type="button" class="nut" data-noi>Nối lại</button><button type="button" class="nut phu" data-bo-noi>Bỏ kết nối</button></div>` : html`<p class="mo">Chỉ Chủ hệ thống đổi được kết nối.</p>`}
      ${(T.cu || []).map(c => html`<div class="nhac vang wb-web-cu">${icon('hai_chieu')}<div><b>${c.so} bài còn gắn với website cũ ${Wb.mien(c.dia_chi)}</b><p>Bỏ theo dõi thì các bài này về Chờ đưa lên, để đưa lên website đang nối.</p><button type="button" class="nut be" data-bo-cu="${c.dia_chi}">Bỏ theo dõi ở website cũ</button></div></div>`)}</section>` : '';
  const than = T => {
    const [mau, ic, cau, phu] = ketLuan(T), viec = viecKe(T), k = viec[0], con = viec.slice(1), s = T.so, o1 = (khoa, ten, so, i, m) => ({ khoa, ten, so, icon: i, mau: so ? m : 'xam', href: `#website?tab=bai&tt=${khoa}` });
    return html`<section class="wb-tinh ${mau}" data-khoa="tinh"><i>${icon(ic)}</i><div class="wb-cau"><h2>${cau}</h2>${phu ? html`<p>${phu}</p>` : ''}<p class="mo">${T.noi.co ? Wb.mien(T.noi.dia_chi) : ''}${T.do ? `${T.noi.co ? ', ' : ''}đo lúc ${fmt.gio(T.do.luc)}` : ''}</p></div>
        ${T.do ? html`<div class="wb-diem">${Wb.DIEM.map(([ma, ten]) => html`<a href="#website?tab=do" aria-label="${ten}: ${T.do.diem[ma] ?? 'chưa đo được'} trên 100">${Wb.vong(T.do.diem[ma])}<span>${ten}${T.do.diem[ma] == null ? html`<small class="mo">Chưa đo được</small>` : ''}</span></a>`)}</div>` : ''}</section>
      <div class="wb-hai"><div>
        ${k ? html`<section class="khoi wb-ke" data-khoa="ke"><h2>Việc kế tiếp</h2><p class="wb-dau-viec"><span class="tc-chip ${Wb.MUC[k.muc]?.[1] || ''}">${Wb.MUC[k.muc]?.[0] || ''}</span>${Wb.nguoi(k.nguoi)}</p><h3>${k.ten}</h3><p>${k.cach}</p>${nutViec(k.nut, 'chinh')}${k.khoa === 'noi' && !k.nut ? html`<p class="mo">Bạn nhắn Chủ hệ thống mở màn này để nối.</p>` : ''}</section>`
          : html`<section class="khoi wb-ke" data-khoa="ke"><h2>Việc kế tiếp</h2><h3>Không có việc nào đang chờ</h3><p class="mo">Viết bài mới trong Lịch nội dung, hoặc đo lại sau một tuần.</p><a class="nut" href="#lich-noi-dung?xem=ds">Mở Lịch nội dung</a></section>`}
        ${con.length ? html`<section class="khoi wb-con" data-khoa="con"><h2>Sau đó</h2><ul class="wb-viec">${con.slice(0, 5).map(motViec)}</ul>${con.length > 5 ? html`<p class="wb-het"><a href="#website?tab=do">Xem cả ${con.length} việc</a></p>` : ''}</section>` : ''}
      </div><div>
        <section class="khoi" data-khoa="bai"><div class="khoi-dau"><h2>Bài lên web</h2><a href="#website?tab=bai">Xem tất cả</a></div>${s.cho + s.nhap + s.hen + s.dang + s.loi ? Tam.nhom({ nhan: 'Bài theo trạng thái', ds: [o1('cho', 'Chờ đưa lên', s.cho, 'dong_ho', 'cam'), o1('nhap', 'Bản nháp', s.nhap, 'sua', 'tim'), o1('hen', 'Đã hẹn giờ', s.hen, 'lich', 'troi'), o1('dang', 'Đang hiện', s.dang, 'xong', 'la'), ...(s.loi ? [o1('loi', 'Bị lỗi', s.loi, 'canh', 'do')] : [])] }) : html`<p class="mo">Chưa có bài kênh Website nào được duyệt. Bài duyệt xong ở Lịch nội dung sẽ hiện ở đây.</p>`}</section>
        ${T.ke_hoach.tong ? html`<section class="khoi" data-khoa="kh"><div class="khoi-dau"><h2>Kế hoạch website</h2><a href="#website?tab=ke">Mở</a></div>${T.ke_hoach.da_co ? html`<p><b class="so">${T.ke_hoach.xong}/${T.ke_hoach.da_co}</b> việc đã xong</p>${Wb.treKe(T.ke_hoach)}${Mk.thanh(T.ke_hoach.xong / T.ke_hoach.da_co * 100)}${T.ke_hoach.chua_giao ? html`<p class="mo">${T.ke_hoach.chua_giao} việc chưa giao ai</p>` : ''}${Wb.caDuAn()}` : html`<p class="mo">${T.ke_hoach.tong} việc có sẵn, chưa đưa việc nào vào Kế hoạch</p>`}</section>` : ''}
        ${theNoi(T)}</div></div>`;
  };
  Wb.TAB.tong = { ten: 'Tổng quan', dung(k) { k._ve = () => veEm(k, than(Wb.T())); k._ve(); } };

  const khung = ma => $(`[data-wb-tam="${ma}"]`, E);
  const hien = async (ma, q = {}) => {
    dang = ma; for (const x of TAB) khung(x).hidden = x !== ma;
    $$('[data-tab]', E).forEach(b => { const nay = b.dataset.tab === ma; b.setAttribute('aria-selected', String(nay)); b.tabIndex = nay ? 0 : -1; });
    const b = $(`[data-tab="${ma}"]`, E), h = b.parentElement; if (h.scrollWidth > h.clientWidth) h.scrollLeft = b.offsetLeft - h.offsetLeft - (h.clientWidth - b.offsetWidth) / 2;
    const k = khung(ma), t = Wb.TAB[ma];
    try { if (!k._dung) { k._dung = true; await t.dung(k, q); } else await t.hien?.(k, q); }
    catch (e) { window.baoLoi?.(e); const m = k.cloneNode(false); k.replaceWith(m); ve(m, html`<div class="khoi">${Wb.loi(e)}</div>`); $('[data-thu-lai]', m)?.addEventListener('click', () => hien(ma, q)); } /* khung mới chưa có _dung nên bấm Thử lại là dựng lại từ đầu */
  };
  Wb.sang = async (ma, q = {}) => { if (!E?.isConnected) return; const p = new URLSearchParams({ ...(ma === 'tong' ? {} : { tab: ma }), ...q }).toString(), cu = dang; history.replaceState(history.state, '', '#website' + (p ? '?' + p : '')); await hien(ma, q); if (cu !== ma) { scrollTo(0, 0); const k = khung(ma); k.classList.remove('tc-hien'); void k.offsetWidth; k.classList.add('tc-hien'); } };
  Wb.lai = async () => { if (!E?.isConnected) return; await Wb.nap(); khung('tong')._ve?.(); if (dang !== 'tong') await Wb.TAB[dang].lai?.(khung(dang)); };

  App.page('website', {
    ten: 'Website', icon: 'may', quyen: ['lich-noi-dung'],
    async render(el, q) {
      await Wb.nap(); E = el; const ma = TAB.includes(q.tab) ? q.tab : q.tt ? 'bai' : 'tong';
      ve(el, html`<div class="dau"><h1>Website</h1>${Wb.T().noi.co ? html`<div class="nhom-nut wb-mo-web"><a class="nut" href="${Wb.T().noi.dia_chi}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở website</a></div>` : ''}</div>
        <div class="tab gach tc-tabs wb-tabs" role="tablist" aria-label="Phần">${TAB.map(m => html`<button type="button" role="tab" id="wb-tab-${m}" data-tab="${m}" aria-controls="wb-tam-${m}">${Wb.TAB[m].ten}</button>`)}</div>
        ${TAB.map(m => html`<section role="tabpanel" id="wb-tam-${m}" data-wb-tam="${m}" aria-labelledby="wb-tab-${m}" hidden></section>`)}`);
      on(el, 'click', '[data-tab]', b => Wb.sang(b.dataset.tab));
      on(el, 'keydown', '[data-tab]', (b, e) => { const n = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!n) return; e.preventDefault(); const t = TAB[(TAB.indexOf(b.dataset.tab) + n + TAB.length) % TAB.length]; $(`[data-tab="${t}"]`, el).focus(); Wb.sang(t); });
      /* Link sang tab khác của chính màn này: đổi tab tại chỗ, không tải lại màn */
      on(el, 'click', 'a[href^="#website?"]', (a, e) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); const { tab, ...con } = Object.fromEntries(new URLSearchParams(a.hash.split('?')[1])); Wb.sang(tab || 'tong', con); });
      on(el, 'click', '[data-noi]', () => Wb.moNoi());
      on(el, 'click', '[data-thu-noi]', b => App.lam(b, async () => { const r = await api.post(Wb.G + '/thu'); App.toast(r.chu || 'Kết nối vẫn tốt'); }));
      on(el, 'click', '[data-bo-noi]', () => Wb.boNoi());
      on(el, 'click', '[data-bo-cu]', b => Wb.boCu({ trang: b.dataset.boCu }, Wb.T().cu.find(c => c.dia_chi === b.dataset.boCu), () => App.lamMoi()));
      await hien(ma, q);
      if (q.bai) setTimeout(() => { if (!/^#website\?.*\bbai=/.test(location.hash)) return; history.replaceState(history.state, '', '#website' + (ma === 'tong' ? '' : '?tab=' + ma)); App.moBaiWeb(+q.bai); });
    },
  });
})();

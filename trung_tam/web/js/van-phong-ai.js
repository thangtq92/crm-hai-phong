'use strict';
/* Văn phòng Agent: cả bốn phòng AI ngồi chung một văn phòng 3D, bối cảnh chọn như màn Văn phòng. Số lấy từ GET /tt/api/phong-lap-trinh/ban-do (phần phong), hỏi dấu như Bản đồ 5D.
   Tệp này nằm trong gói Phòng Công nghệ; phần 3D (vp-*.js, va-san.js) chỉ tải khi mở màn. Máy không vẽ được 3D thì danh sách bên dưới vẫn đủ. */
(() => {
  const NGUON = '/tt/api/phong-lap-trinh/ban-do', TEP = ['ten-nhanh', 'canh-nho', 'vp-hinh', 'vp-do', 'vp-thiet-bi', 'vp-mat-bang', 'vp-to', 'vp-canh', 'vp-nguoi', 'vp-dang', 'vp-nhan-dien', 'vp-anh', 'vp-luat', 'vp-boi-canh', 'vp-san', 'va-san'];
  const TT = { hong: 'loi', dang: 'on', doan: 'doan', cho: 'doi', ranh: 'san' }, XEP = ['hong', 'dang', 'doan', 'cho', 'ranh', 'tat', 'chua', 'khong_ro'];
  let san3d = null, GIU = null; // GIU: sân khấu đã dựng, mở lại màn thì gắn lại, không tạo thêm khung vẽ 3D
  const tai = () => san3d ||= Promise.all([Promise.all(['vp-san.jpg', 'vp-dinh.png', 'logo-trang.png', 'vp-logo.png'].map(PLT.anh)), ...TEP.map(PLT.js)]).then(([[san, dinh, logo, nd]]) => { VP.ANH = VP.logoRieng({ san, dinh, logo, nd }); }).catch(e => { san3d = null; throw e; });
  const dem = d => { const k = Object.fromEntries(XEP.map(t => [t, 0])); for (const p of d.phong) for (const v of p.vai) k[v.tt]++; return k; };

  /* Cả bốn phòng cùng đi một luồng. Ba bước giữa là số agent đang ở bước đó, bấm thì lọc danh sách; bước còn lại mở đúng nơi làm */
  const BUOC = [['Giao việc', 'Ai làm, thứ tự nào', '#phong-lap-trinh?the=dieu-phoi'], ['Đang làm', 'dang', ['dang', 'doan']], ['Chờ duyệt', 'cho', ['cho']], ['Gỡ vướng', 'hong', ['hong']], ['Báo cáo', 'Đội làm được gì', '#phong-lap-trinh?the=doi-bc'], ['Bài học', 'Không lặp lại lỗi', '#phong-lap-trinh?the=kinh-nghiem']];
  const luong = (d, loc) => { const k = dem(d); return html`<nav class="pl-sau" aria-label="Luồng việc của đội agent">${BUOC.map(([ten, mo, den], i) => { const so = Array.isArray(den) ? den.reduce((t, x) => t + k[x], 0) : null; return html`<a href="${so == null ? den : '#van-phong-ai'}" ${so == null ? '' : html`data-va-buoc="${i}"`} ${loc && loc === i ? html`aria-current="step"` : ''}><i class="so">${i + 1}</i><span><b>${ten}</b><small>${so == null ? mo : `${so} agent`}</small></span></a>`; })}</nav>`; };
  const danhSach = (d, loc) => html`${loc ? html`<p class="va-loc-chu">Đang xem bước ${BUOC[loc][0]}. <button type="button" class="nut be" data-va-buoc="">Xem tất cả</button></p>` : ''}${d.phong.map(q => loc ? { ...q, vai: q.vai.filter(v => BUOC[loc][2].includes(v.tt)) } : q).filter(q => q.vai.length).map(p => { const lam = p.vai.filter(v => v.tt === 'dang').length; return html`<section class="khoi va-phong"><div class="khoi-dau"><h2>${p.ten}</h2><small class="mo">${p.vai.length} agent${lam ? `, ${lam} đang làm` : ''}</small><a class="nut be" href="${p.dich}">Mở phòng</a></div>
    <ul>${[...p.vai].sort((a, b) => XEP.indexOf(a.tt) - XEP.indexOf(b.tt)).map(v => html`<li><button type="button" data-va="${v.ma}">${plMat(v)}<span><b>${v.nguoi}</b><small>${v.ten}</small><small class="va-tt ${TT[v.tt] || 'tat'}">${v.ten_tt}</small></span></button></li>`)}</ul></section>`; })}${loc && !d.phong.some(p => p.vai.some(v => BUOC[loc][2].includes(v.tt))) ? html`<p class="mo">Không có agent nào ở bước này.</p>` : ''}`;

  /* Người xem không có quyền ở nguồn số: nói rõ ở đúng phần đó, đường sang các phòng họ vào được vẫn hiện */
  const PHONG = ['phong-lap-trinh', 'phong-marketing', 'phong-media', 'phong-quang-cao'];
  /* Chủ hệ thống cũng có thể không xem được: chỉ người giao việc cho Claude mới xem. Khi đó nói đúng tên máy chủ trả về, không bảo họ đi hỏi chính họ */
  const khongQuyen = e => html`<p class="nhac vang" data-va-cam>${icon('canh')}<span>Bạn không có quyền xem tình trạng của đội agent nên phần này để trống. ${App.me?.vai === 'chu' ? `${e.message}.` : 'Cần xem thì hỏi Chủ hệ thống.'}</span></p>
    <nav class="pl-sau" aria-label="Các phòng AI">${PHONG.filter(i => App.duocVao(i)).map(i => html`<a href="#${i}"><span><b>${App.pages[i].ten}</b><small>Mở phòng</small></span></a>`)}</nav>`;

  App.page('van-phong-ai', {
    ten: 'Văn phòng Agent', icon: 'van_phong',
    async render(el) {
      let cam = null, [d] = await Promise.all([api._goi(NGUON).catch(e => { if (e.ma !== 403) throw e; cam = e; return null; }), PLT.css('ban-do').then(() => PLT.css('van-phong')).then(() => PLT.css('phong-lap-trinh')).then(() => PLT.css('van-phong-ai'))]), S = null, loc = 0;
      if (!d) return ve(el, html`<div class="dau"><div><h1>Văn phòng Agent</h1></div></div>${khongQuyen(cam)}`);
      ve(el, html`<div class="dau"><div><h1>Văn phòng Agent</h1><p data-va-luc></p></div></div><div data-va-luong></div><div data-va-san><div class="khung-cho va-cho"></div></div><div class="va-ds" data-va-ds></div>`);
      const veDs = () => { plVa($('[data-va-luong]', el), luong(d, loc)); plVa($('[data-va-ds]', el), danhSach(d, loc)); }, cho = $('[data-va-san]', el); veDs();
      plHoi(el, NGUON + '/nhip', { dau: d.dau, lay: async () => { d = (await plDoc(NGUON)).d; veDs(); S?.dat(d); return d.dau; }, bao: (tot, luc) => { const o = $('[data-va-luc]', el); if (o) plLuc(o, tot, luc); } });
      on(el, 'click', '[data-va]', b => { if (!S) return; S.mo(b.dataset.va); cho.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
      on(el, 'click', '[data-va-buoc]', (b, e) => { e.preventDefault(); const i = +b.dataset.vaBuoc; loc = loc === i ? 0 : i; veDs(); if (loc) $('[data-va-ds]', el).scrollIntoView({ block: 'start', behavior: 'smooth' }); });
      /* Không chờ phần 3D: danh sách hiện trước */
      tai().then(() => { if (GIU && !GIU.hong()) { S = GIU; S.ganLai(cho, d); } else S = GIU = VP.vanPhongAi(cho, d, { TT, XEP, dem }); return S.xong; }).catch(e => { S = GIU = null; ve(cho, html`<p class="nhac vang">${icon('canh')}<span>${/WebGL|3D/.test(e.message) ? e.message : 'Máy này chưa mở được hình 3D. Danh sách bên dưới vẫn đủ.'}</span></p>`); });
    },
  });
})();

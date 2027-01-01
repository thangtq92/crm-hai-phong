'use strict';
/* Văn phòng Agent: cả bốn phòng AI ngồi chung một văn phòng 3D, bối cảnh chọn như màn Văn phòng. Số lấy từ GET /tt/api/phong-lap-trinh/ban-do (phần phong), hỏi dấu như Bản đồ 5D.
   Tệp này nằm trong gói Phòng Công nghệ; phần 3D (vp-*.js, va-san.js) chỉ tải khi mở màn. Máy không vẽ được 3D thì danh sách bên dưới vẫn đủ. */
(() => {
  const NGUON = '/tt/api/phong-lap-trinh/ban-do', TEP = ['ten-nhanh', 'canh-nho', 'vp-hinh', 'vp-do', 'vp-thiet-bi', 'vp-mat-bang', 'vp-to', 'vp-canh', 'vp-nguoi', 'vp-dang', 'vp-nhan-dien', 'vp-anh', 'vp-luat', 'vp-boi-canh', 'vp-san', 'va-san'];
  const TT = { hong: 'loi', dang: 'on', doan: 'doan', cho: 'doi', ranh: 'san' }, XEP = ['hong', 'dang', 'doan', 'cho', 'ranh', 'tat', 'chua', 'khong_ro'];
  let san3d = null;
  const tai = () => san3d ||= Promise.all([Promise.all(['vp-san.jpg', 'vp-dinh.png', 'logo-trang.png', 'vp-logo.png'].map(PLT.anh)), ...TEP.map(PLT.js)]).then(([[san, dinh, logo, nd]]) => { VP.ANH = VP.logoRieng({ san, dinh, logo, nd }); }).catch(e => { san3d = null; throw e; });
  const dem = d => { const k = Object.fromEntries(XEP.map(t => [t, 0])); for (const p of d.phong) for (const v of p.vai) k[v.tt]++; return k; };

  const danhSach = d => html`${d.phong.map(p => { const lam = p.vai.filter(v => v.tt === 'dang').length; return html`<section class="khoi va-phong"><div class="khoi-dau"><h2>${p.ten}</h2><small class="mo">${p.vai.length} agent${lam ? `, ${lam} đang làm` : ''}</small><a class="nut be" href="${p.dich}">Mở phòng</a></div>
    <ul>${[...p.vai].sort((a, b) => XEP.indexOf(a.tt) - XEP.indexOf(b.tt)).map(v => html`<li><button type="button" data-va="${v.ma}">${plMat(v)}<span><b>${v.nguoi}</b><small>${v.ten}</small><small class="va-tt ${TT[v.tt] || 'tat'}">${v.ten_tt}</small></span></button></li>`)}</ul></section>`; })}`;

  App.page('van-phong-ai', {
    ten: 'Văn phòng Agent', icon: 'van_phong',
    async render(el) {
      let [d] = await Promise.all([api._goi(NGUON), PLT.css('ban-do').then(() => PLT.css('van-phong')).then(() => PLT.css('phong-lap-trinh')).then(() => PLT.css('van-phong-ai'))]), S = null;
      ve(el, html`<div class="dau"><div><h1>Văn phòng Agent</h1><p data-va-luc></p></div></div><div data-va-san><div class="khung-cho va-cho"></div></div><div class="va-ds" data-va-ds></div>`);
      const veDs = () => plVa($('[data-va-ds]', el), danhSach(d)), cho = $('[data-va-san]', el); veDs();
      plHoi(el, NGUON + '/nhip', { dau: d.dau, lay: async () => { d = (await plDoc(NGUON)).d; veDs(); S?.dat(d); return d.dau; }, bao: (tot, luc) => { const o = $('[data-va-luc]', el); if (o) plLuc(o, tot, luc); } });
      on(el, 'click', '[data-va]', b => { if (!S) return; S.mo(b.dataset.va); cho.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
      /* Không chờ phần 3D: danh sách hiện trước */
      tai().then(() => { S = VP.vanPhongAi(cho, d, { TT, XEP, dem }); return S.xong; }).catch(e => { S = null; ve(cho, html`<p class="nhac vang">${icon('canh')}<span>${/WebGL|3D/.test(e.message) ? e.message : 'Máy này chưa mở được hình 3D. Danh sách bên dưới vẫn đủ.'}</span></p>`); });
    },
  });
})();

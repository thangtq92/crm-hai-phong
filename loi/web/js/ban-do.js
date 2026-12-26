'use strict';
/* Bản đồ giao hàng. Tệp nhỏ này nằm trong gói chung của dự án và của Trung tâm; phần 3D (ban-do-3d, ban-do-canh, ban-do-dia) chỉ tải khi mở màn lần đầu.
   Trong dự án: số của dự án đó. Ở Trung tâm: mọi dự án người đang xem được phép xem, lọc và so cạnh nhau. */
(() => {
  _i.ban_do ??= 'M9 4L3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500zM9 4v13.500M15 6.500v13.500';
  const giuTruoc = {}; // số kỳ trước, chỉ lấy một lần cho mỗi kỳ
  let san = null, giu = null; // giu: số vừa lấy, để mở lại màn trong nửa phút là hiện ngay

  const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error('Chưa tải được bản đồ. Kiểm tra mạng rồi thử lại')); }; document.head.append(e); });
  const anh = u => new Promise((ok, hong) => { const e = new Image(); e.onload = () => ok(e); e.onerror = () => hong(new Error('Chưa tải được bản đồ. Kiểm tra mạng rồi thử lại')); e.src = u; });
  /* giao_dien.py tự thêm đường dẫn dự án vào chữ '/img/<tệp>' trong gói, nên ở đây phải tách '/img' với tên tệp kẻo thành /an-cung/an-cung/img */
  const tai = goc => san ||= Promise.all([Promise.all([anh(goc + '/img' + '/ban-do-dat.jpg'), anh(goc + '/img' + '/ban-do-cao.png')]).then(([dat, cao]) => { window.BanDoAnh = { dat, cao }; }), the('link', { rel: 'stylesheet', href: goc + '/css/ban-do.css' }), ...['ban-do-dia', 'ban-do-canh', 'ban-do-3d'].map(t => the('script', { src: `${goc}/js/${t}.js`, async: false }))]).catch(e => { san = null; throw e; });

  App.page('ban-do', {
    ten: 'Bản đồ giao hàng', icon: 'ban_do',
    async render(el, q) {
      const tt = !!App.la; let [k, tu, den] = ky.doc(q), url, d;
      const lay = () => { url = `${tt ? '/tt/api/ban-do' : '/api/ban_do'}?tu=${tu}&den=${den}`; return giu?.url === url && Date.now() - giu.luc < 30000 ? giu.d : api._goi(url); };
      [d] = await Promise.all([lay(), tai(tt ? '/tt' : GOC)]);
      /* Mở từ menu mà hôm nay chưa có đơn nào thì hiện 7 ngày gần nhất, khỏi gặp bản đồ trống */
      if (!q.ky && !d.ds.some(y => y.cot?.e?.length)) { [k, tu, den] = ['7', ...ky.khoang('7')]; d = await lay(); }
      if (d !== giu?.d) giu = { url, d, luc: Date.now() };
      window.BanDo3D(el, d, {
        tt, k, tu, den,
        kyTruoc: () => { const c = den < homNay() ? den : homNay(), n = soNgay(tu, c) + 1, a = congNgay(tu, -n), b = congNgay(tu, -1); return giuTruoc[url] ||= api._goi(`${tt ? '/tt/api/ban-do' : '/api/ban_do'}?tu=${a}&den=${b}`).catch(() => { delete giuTruoc[url]; return null; }); },
        doiKy: r => App.diToi('ban-do', ky.q(r.ky, r.tu, r.den)),
        anhDong: () => window.AnhDong || the('script', { src: `${tt ? '/tt' : GOC}/js/anh-dong.js` }),
        khaiKho: kho => App.modal({
          tieuDe: 'Vị trí kho', rong: 'nho', nut: 'Lưu',
          than: html`<div class="luoi">${o('Tên kho', html`<input name="ten" maxlength="60" value="${kho.khai ? kho.ten : ''}">`)}${o('Vĩ độ, kinh độ', html`<input name="toa_do" inputmode="text" placeholder="21.0285, 105.8542" value="${kho.khai ? `${kho.vd}, ${kho.kd}` : ''}">`)}</div>
            <p class="mo nho-chu">Trên bản đồ điện thoại, nhấn giữ vào vị trí kho rồi chép hai số hiện ra. Để trống cả hai ô để bỏ vị trí đã khai.</p>`,
          luu: async f => { await api.post('/api/ban_do/kho', f); giu = null; App.toast('Đã lưu vị trí kho'); App.lamMoi(); },
        }),
      });
    },
  });
})();

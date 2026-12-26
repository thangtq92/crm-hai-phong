'use strict';
/* Bản đồ giao hàng. Tệp nhỏ này nằm trong gói chung của dự án và của Trung tâm; phần 3D (ban-do-3d, ban-do-canh, ban-do-dia) chỉ tải khi mở màn lần đầu.
   Trong dự án: số của dự án đó. Ở Trung tâm: mọi dự án người đang xem được phép xem, lọc và so cạnh nhau. */
(() => {
  _i.ban_do ??= 'M9 4L3 6.500v13.500l6-2.500 6 2.500 6-2.500V4l-6 2.500zM9 4v13.500M15 6.500v13.500';
  const DS = [['90', '90 ngày gần nhất'], ['7', '7 ngày'], ['thang', 'Tháng này'], ['truoc', 'Tháng trước'], ['quy', 'Quý này'], ['nam', 'Năm nay'], ['chon', 'Chọn ngày…']];
  const giuTruoc = {}; // số kỳ trước, chỉ lấy một lần cho mỗi kỳ
  let san = null, giu = null; // giu: số vừa lấy, để mở lại màn trong nửa phút là hiện ngay

  const doc = q => {
    let k = DS.some(x => x[0] === q.ky) ? q.ky : '90'; if (k === 'chon' && !ky.hopLe(q.tu, q.den)) k = '90';
    return k === 'chon' ? [k, q.tu, q.den] : k === '90' ? [k, congNgay(homNay(), -89), homNay()] : [k, ...ky.khoang(k)];
  };
  const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error('Chưa tải được bản đồ. Kiểm tra mạng rồi thử lại')); }; document.head.append(e); });
  const anh = u => new Promise((ok, hong) => { const e = new Image(); e.onload = () => ok(e); e.onerror = () => hong(new Error('Chưa tải được bản đồ. Kiểm tra mạng rồi thử lại')); e.src = u; });
  /* giao_dien.py tự thêm đường dẫn dự án vào chữ '/img/<tệp>' trong gói, nên ở đây phải tách '/img' với tên tệp kẻo thành /an-cung/an-cung/img */
  const tai = goc => san ||= Promise.all([Promise.all([anh(goc + '/img' + '/ban-do-dat.jpg'), anh(goc + '/img' + '/ban-do-cao.png')]).then(([dat, cao]) => { window.BanDoAnh = { dat, cao }; }), the('link', { rel: 'stylesheet', href: goc + '/css/ban-do.css' }), ...['ban-do-dia', 'ban-do-canh', 'ban-do-3d'].map(t => the('script', { src: `${goc}/js/${t}.js`, async: false }))]).catch(e => { san = null; throw e; });

  App.page('ban-do', {
    ten: 'Bản đồ giao hàng', icon: 'ban_do',
    async render(el, q) {
      const tt = !!App.la, [k, tu, den] = doc(q), url = `${tt ? '/tt/api/ban-do' : '/api/ban_do'}?tu=${tu}&den=${den}`;
      const lay = giu?.url === url && Date.now() - giu.luc < 30000 ? giu.d : api._goi(url);
      const [d] = await Promise.all([lay, tai(tt ? '/tt' : GOC)]);
      if (d !== giu?.d) giu = { url, d, luc: Date.now() };
      const di = (k1, tu1, den1) => App.diToi('ban-do', k1 === 'chon' ? { ky: k1, tu: tu1, den: den1 } : k1 === '90' ? {} : { ky: k1 });
      window.BanDo3D(el, d, {
        tt, k, DS, tu, den,
        kyTruoc: () => { const c = den < homNay() ? den : homNay(), n = soNgay(tu, c) + 1, a = congNgay(tu, -n), b = congNgay(tu, -1); return giuTruoc[url] ||= api._goi(`${tt ? '/tt/api/ban-do' : '/api/ban_do'}?tu=${a}&den=${b}`).catch(() => { delete giuTruoc[url]; return null; }); },
        doiKy: k1 => k1 !== 'chon' ? di(k1) : hopKy(tu, den, (a, b) => di('chon', a, b)),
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

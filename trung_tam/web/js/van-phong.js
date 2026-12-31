'use strict';
/* Văn phòng 5D: các phòng, từng người, đang làm gì, mang về bao nhiêu. Tệp nhỏ này nằm trong trang; phần 3D (vp-*.js) chỉ tải khi mở màn lần đầu. */
(() => {
  _i.van_phong ??= 'M4 21V5l8-2v18M12 8l8 2v11M2 21h20M7 8h2M7 12h2M7 16h2M15 13h2M15 17h2';
  const HONG = 'Chưa tải được văn phòng. Kiểm tra mạng rồi thử lại', TEP = [['ten-nhanh', 'canh-nho'], ['vp-hinh', 'vp-do', 'vp-thiet-bi', 'vp-mat-bang'], ['vp-to', 'vp-canh', 'vp-nguoi', 'vp-dang', 'vp-nhan-dien', 'vp-anh', 'vp-luat'], ['vp-boi-canh', 'vp-san', 'vp-phong', 'vp-khung']];
  const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error(HONG)); }; document.head.append(e); });
  const anh = u => new Promise((ok, hong) => { const e = new Image(); e.onload = () => ok(e); e.onerror = () => hong(new Error(HONG)); e.src = u; });
  let san = null; const DA = window._vpTep ||= {}; // tệp đã tải, dùng chung với Phòng phát triển hệ thống (phong-lap-trinh.js) để không chạy hai lần
  /* Tải cùng lúc, chạy đúng thứ tự (async = false) */
  const tai = () => san ||= Promise.all([Promise.all(['vp-san.jpg', 'vp-dinh.png', 'logo-trang.png', 'vp-logo.png'].map(t => anh('/tt/img/' + t))), the('link', { rel: 'stylesheet', href: '/tt/css/ban-do.css' }).then(() => the('link', { rel: 'stylesheet', href: '/tt/css/van-phong.css' })), ...TEP.flat().map(t => DA[t] ||= the('script', { src: `/tt/js/${t}.js`, async: false }).catch(e => { delete DA[t]; throw e; }))]).then(([[s, dinh, logo, nd]]) => { window.VP.ANH = window.VP.logoRieng({ san: s, dinh, logo, nd }); }).catch(e => { san = null; throw e; });

  /* Phần Trợ lý tải riêng, hỏng thì chỉ thiếu ô Trợ lý, Văn phòng vẫn mở */
  let tl = null;
  const troLy = () => App.me.tro_ly ? tl ||= Promise.all([the('link', { rel: 'stylesheet', href: '/tt/css/tro-ly.css' }), ...['tro-ly-hoi', 'tro-ly-vp'].map(t => the('script', { src: `/tt/js/${t}.js` }))]).catch(() => { tl = null; }) : null;

  App.page('van-phong', {
    ten: 'Văn phòng', icon: 'van_phong',
    async render(el, q) {
      const ngay = /^\d{4}-\d\d-\d\d$/.test(q.ngay || '') && q.ngay <= homNay() ? q.ngay : homNay(), url = '/tt/api/van-phong?ngay=' + ngay, lay = () => api._goi(url);
      const [d] = await Promise.all([lay(), tai().then(troLy)]); window.VP.khung(el, d, { ngay, lay, doiNgay: n => App.diToi('van-phong', n === homNay() ? {} : { ngay: n }) });
    },
  });
})();

'use strict';
/* Màn Mục tiêu, giao việc: khung màn, các tab. Cây mục tiêu ở mt-cay.js, chi tiết ở mt-chi-tiet.js, rà tuần ở mt-ra.js, hộp đặt mục tiêu ở mt-dat.js, việc ở giao-viec.js, viec-phieu.js, viec-bang.js, bộ mẫu ở viec-mau.js */
const MT = {
  MUC: { kip: ['Kịp nhịp', 'tot'], cham: ['Hơi chậm', 'chu-y'], nguy: ['Chậm nhiều', 'xau'], chua: ['Chưa có số', 'dung'], sau: ['Chưa bắt đầu', 'dung'] },
  quanLy: () => App.la('chu', 'lanh_dao') || !!App.me.ns.ql,
  datDuoc: () => App.la('chu', 'lanh_dao'),
  so: (v, dv) => v == null ? 'chưa có' : dv === 'triệu' && Math.abs(v) < 1e6 ? MT.tienChu(v) : Number(v).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + (dv ? (dv === '%' ? '' : ' ') + dv : ''),
  laNam: q => q[5] === '0', quaKy: D => D.den < homNay(),
  chuQuy: q => q[5] === '0' ? `Năm ${q.slice(0, 4)}` : `Quý ${q[5]}/${q.slice(0, 4)}`,
  congQuy: (q, n) => { if (q[5] === '0') return `${+q.slice(0, 4) + n}-0`; const k = +q.slice(0, 4) * 4 + +q[5] - 1 + n; return `${Math.floor(k / 4)}-${k % 4 + 1}`; },
  nhan: m => html`<span class="tt ${MT.MUC[m][1]}">${MT.MUC[m][0]}</span>`,
  thanh: (p, muc, nhip) => html`<span class="mt-thanh ${muc}" role="img" aria-label="Đi được ${p ?? 0}% đường tới đích, thời gian đã qua ${nhip}%"><i style="width:${p ?? 0}%"></i>${nhip > 0 && nhip < 100 ? html`<s style="left:${nhip}%"></s>` : ''}</span>`,
  nguon: k => k.nguon ? `CRM tự lấy${k.du_an ? ', ' + k.du_an : ', mọi dự án'}` : 'Nhập tay',
  mat: n => n ? chuDau(n.ten, 'be', n) : '',
};
App.MT = MT; /* Chat nội bộ mở hộp giao việc, phiếu việc qua đây */
(() => {
  const TEN = { toi: 'Việc của tôi', ngay: 'Hôm nay', 'muc-tieu': 'Mục tiêu', giao: 'Bảng việc', tong: 'Tổng hợp', 'phan-hoi': 'Phản hồi việc', mau: 'Mẫu làm theo' };
  const TAB = {
    'muc-tieu': (el, q) => MT.veCay(el, q),
    toi: (el, q) => MT.veToi(el, q), giao: (el, q) => MT.veBang(el, q), tong: (el, q) => MT.veTong(el, q), 'phan-hoi': (el, q) => MT.vePhanHoi(el, q), ngay: (el, q) => MT.veNgay(el, q), mau: el => MT.veMau(el),
  };

  App.page('muc-tieu', {
    ten: 'Mục tiêu và việc', icon: 'dich',
    async render(el, q) {
      const tabs = (QT ? ['muc-tieu', 'giao', 'tong', 'phan-hoi', 'toi', 'ngay', 'mau'] : ['toi', 'ngay', 'giao', 'muc-tieu', 'tong', 'phan-hoi', 'mau']).filter(k => k !== 'tong' || MT.quanLy()), tab = tabs.includes(q.tab) ? q.tab : tabs[0];
      ve(el, html`<div class="dau"><h1>Mục tiêu và việc</h1><button type="button" class="nut chinh" data-giao>${icon('them')}${MT.quanLy() ? 'Giao việc' : 'Thêm việc của tôi'}</button></div>
        <div class="tab gach">${tabs.map(k => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${TEN[k]}</button>`)}</div><div data-than></div>`);
      on(el, 'click', '[data-tab]', b => App.diToi('muc-tieu', { tab: b.dataset.tab }));
      on(el, 'click', '[data-giao]', () => MT.giao({ ai: MT.quanLy() ? +q.ai || 0 : App.me.id, phong_id: +q.phong || 0 }));
      await TAB[tab]($('[data-than]', el), q);
      /* Mở từ chuông, từ Văn phòng: bật đúng việc hoặc hộp giao việc, một lần */
      const mo = q.viec || q.tao || q.tuchat; if (mo && (mo !== MT._mo?.[0] || Date.now() - MT._mo[1] > 4000)) { MT._mo = [mo, Date.now()]; history.replaceState(history.state, '', '#muc-tieu?tab=' + tab); setTimeout(() => q.viec ? MT.moViec(+q.viec) : q.tuchat ? MT.tuChat(+q.tuchat, +q.nguoi || 0) : MT.giao({ ai: +q.tao || 0 })); }
    },
  });
})();

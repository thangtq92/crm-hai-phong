'use strict';
/* Kiểm tra dữ liệu ở Quản trị: gom số từ mọi dự án người xem được vào, cộng phép riêng của Trung tâm (trung_tam/kiem_so.py) */
App.page('kiem-so', {
  ten: 'Kiểm tra dữ liệu', icon: 'dich',
  async render(el, q) {
    const A = '/tt/api/kiem-so';
    await KS.man(el, q, {
      id: 'kiem-so', lay: () => api.get(A), chay: () => api.post(A + '/chay'),
      dong: (p, trang, bo) => api.get(A + '/dong', { ma: p.ma, trang, bo: bo ? 1 : '' }),
      bo: (p, khoa, ly_do) => api.post(A + '/bo', { ma: p.ma, khoa, ly_do }), boLai: (p, khoa) => api.post(A + '/bo-lai', { ma: p.ma, khoa }),
      ngoai: p => p.da ? (p.vao ? `/${p.da}/#kiem-so?ma=${p.ma}` : '') : null,
      loc: d => html`${d.du_an.filter(x => x.loi).map(x => html`<p class="nhac vang ks-loi">${icon('canh')}<span><b>${x.ten}:</b> chưa lấy được kết quả kiểm. ${x.loi}</span></p>`)}`,
      /* Dự án nào còn nhiều dòng cần xem nhất. Bấm cột để lọc, bấm lại để bỏ */
      tam: (d, da) => {
        if (!d.du_an.length) return '';
        const cot = [...d.du_an.map(x => [x.ma, x.ten]), ['tt', 'Chung']].map(([khoa, ten]) => ({ khoa, ten, so: KS.cong(d.ds.filter(p => p.tt === 'co' && (p.da || 'tt') === khoa), 'so'), giai: khoa === 'tt' ? 'Phần chung công ty' : ten }));
        return Tam.cot({ icon: 'gon', ten: 'Dòng cần xem theo dự án', nut: da ? html`<button type="button" class="ks-bo-da" data-da="">Tất cả dự án</button>` : '', thuoc: 'data-da', dang: da || '-', ds: cot });
      },
    });
  },
});

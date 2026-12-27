'use strict';
/* Kiểm tra dữ liệu của dự án: phép kiểm ở crm/kiem_so, API ở api_kiem_so.py, phần vẽ ở kiem-so-chung.js */
App.page('kiem-so', {
  ten: 'Kiểm tra dữ liệu', icon: 'dich', nhom: 'Số liệu', quyen: ['xem_het'],
  async render(el, q) {
    const A = '/api/kiem_so';
    await KS.man(el, q, {
      id: 'kiem-so', lay: () => api.get(A), chay: () => api.post(A + '/chay'),
      dong: (p, trang, bo) => api.get(A + '/dong', { ma: p.ma, trang, bo: bo ? 1 : '' }),
      bo: (p, khoa, ly_do) => api.post(A + '/bo', { ma: p.ma, khoa, ly_do }), boLai: (p, khoa) => api.post(A + '/bo_lai', { ma: p.ma, khoa }),
    });
  },
});

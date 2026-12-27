'use strict';
/* Cài đặt hệ thống, mục Trợ lý: bật tắt cả công ty, từng dự án, người dùng thử. Bấm là lưu ngay */
App.caiDatTroLy = async (el, dong) => {
  const { congTac } = App.tbPhan; let D = await api.get('/tt/api/tro-ly/cai');
  const dat = async (than, chu) => { if (!await App.lam(null, async () => { D = await api.post('/tt/api/tro-ly/cai', than); return true; }, chu)) return hien(); if (than.thu) App.me.tro_ly = than.thu.includes(App.me.id) || App.me.tro_ly; hien(); };
  const hien = () => { const thu = D.nguoi.filter(n => D.thu.includes(n.id)), con = D.nguoi.filter(n => !D.thu.includes(n.id));
    ve(el, html`<section class="khoi"><p class="mo ch-mo">Trợ lý chạy bằng luật có sẵn, không dùng AI. Trợ lý chỉ nhắc và tổng hợp, không giao việc, không đổi dữ liệu.</p>
      ${dong('Cả công ty', 'Bật hoặc tắt cho mọi người, mọi dự án', congTac('Bật Trợ lý cho cả công ty', D.cty, false, 'data-cty'))}
      ${D.du_an.map(d => dong(d.ten, 'Người ở nhiều dự án: một dự án bật là được nhận', congTac('Bật Trợ lý cho dự án ' + d.ten, d.bat, false, `data-da="${d.ma}"`)))}</section>
      <section class="khoi"><h2>Người dùng thử</h2><p class="mo ch-mo">Luôn được bật, kể cả khi công ty và dự án đang tắt. Muốn tắt hẳn Trợ lý thì bỏ hết người dùng thử.</p>
      ${thu.map(n => html`<div class="ch-dong">${chuDau(n.ten, '', n)}<div><b>${n.ten}</b></div><button type="button" class="nut be" data-bo="${n.id}">Bỏ</button></div>`)}
      ${dong('Thêm người', '', chon('them', [['', 'Chọn người'], ...con.map(n => [n.id, n.ten])], '', { nhan: 'Thêm người dùng thử' }))}</section>
      <section class="khoi"><h2>Trợ lý làm gì</h2>${dong('Nhắc giữa chiều', 'Từ 15:00 ngày làm việc, mỗi người nhiều nhất một tin riêng: việc trễ, chưa nhận, tới hạn hôm nay, thiếu kết quả')}
      ${dong('Báo cáo cuối ngày', 'Khoảng 17:30, vào chuông của Ban lãnh đạo; quản lý chỉ nhận dự án mình phụ trách')}${dong('Hỏi cách dùng', 'Tìm trong Hướng dẫn, không thấy thì gửi câu hỏi cho quản lý')}</section>`); };
  hien();
  on(el, 'change', '[data-cty]', c => dat({ cty: c.checked }, c.checked ? 'Đã bật cho cả công ty' : 'Đã tắt cho cả công ty'));
  on(el, 'change', '[data-da]', c => dat({ ma: c.dataset.da, bat: c.checked }, c.checked ? 'Đã bật' : 'Đã tắt'));
  on(el, 'change', '[name=them]', s => s.value && dat({ thu: [...D.thu, +s.value] }, 'Đã thêm người dùng thử'));
  on(el, 'click', '[data-bo]', b => dat({ thu: D.thu.filter(i => i !== +b.dataset.bo) }, 'Đã bỏ'));
};

'use strict';
/* Khách đang nằm ngoài quy trình chăm lại: dùng ở Cài đặt > Quy trình chăm lại và Hiệu quả chăm lại. d lấy từ /api/quy_trinh/ngoai */
App.khachRoi = d => {
  if (!d) return '';
  if (!d.cho_chia && !d.trong_lich && !d.qua_han) return html`<p class="nhac qt-roi-het">${icon('xong')}<span>Mọi khách gọi được đều đã có người phụ trách và có lịch chăm.</span></p>`;
  const giao = App.co('khach_giao'), suc = d.nguoi * d.moi_ngay, ngay = suc && d.da_mua ? Math.ceil(d.da_mua / suc) : 0;
  const cau = !d.cho_chia ? '' : !d.nguoi ? 'Chưa có tài khoản sale hoặc CSKH nào để nhận khách. Thêm người trước rồi chia.'
    : ngay ? `Có ${fmt.so(d.nguoi)} người nhận khách. Mỗi người gọi ${d.moi_ngay} khách một ngày thì cần khoảng ${fmt.so(ngay)} ngày để gọi hết khách đã mua.` : '';
  const mau = n => n ? 'do' : 'nhat'; /* không còn khách nào thì ô về màu nhạt, đỏ chỉ dành cho chỗ phải xử lý */
  return html`<section class="khoi qt-roi"><div class="khoi-dau"><h2>Khách đang rơi khỏi quy trình</h2><small>Tính tới lúc này</small></div>
    <div class="dai-so">
      ${oSo({ ten: 'Khách chờ chia', icon: 'canh', mau: mau(d.cho_chia), so: fmt.so(d.cho_chia) + ' khách', phu: d.da_mua ? `${fmt.so(d.da_mua)} người đã từng mua` : '', href: giao && d.cho_chia ? '#chia-khach' : '', giai: 'Gọi được ngay, chưa có người phụ trách và chưa có lịch, kể cả khách cũ trong kho. Cùng số với màn Chia khách cũ' })}
      ${oSo({ ten: 'Đã giao nhưng trống lịch', mau: mau(d.trong_lich), so: fmt.so(d.trong_lich) + ' khách', phu: d.trong_lich ? 'Không ai được nhắc gọi' : '', href: d.trong_lich && App.co('khach') ? '#khach?loc=trong_lich' : '', giai: 'Có người phụ trách nhưng không có việc nào đang chờ' })}
      ${oSo({ ten: 'Quá hạn chưa gọi', mau: mau(d.qua_han), so: fmt.so(d.qua_han) + ' khách', phu: d.tre_lau ? `${fmt.so(d.tre_lau)} khách trễ hơn 7 ngày` : '', href: d.qua_han && App.co('khach') ? '#khach?loc=tre_lien_he' : '', giai: 'Có việc gọi, nhắn khách tới hạn từ hôm qua trở về trước mà chưa làm. Không tính việc theo dõi giao hàng, sự cố' })}
    </div>
    ${cau || (giao && d.cho_chia) ? html`<div class="qt-roi-lam"><p>${cau}</p>${giao && d.cho_chia && d.nguoi ? html`<a class="nut chinh" href="#chia-khach">${icon('nguoi')}Chia khách cho sale</a>` : ''}</div>` : ''}</section>`;
};
/* Nhãn hạng khách. Dự án có hình, màu riêng thì thay hàm này */
App.nhanHang = h => h ? html`<span class="tt">${h}</span>` : '';

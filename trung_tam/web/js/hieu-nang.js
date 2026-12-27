'use strict';
/* Khối "Hiệu năng, chịu tải" ở màn Sức khỏe hệ thống. Số thật 7 ngày qua, cạnh kết quả thử tải trên bản sao */
App.hieuNang = async el => {
  let d; try { d = await api.get('/tt/api/hieu-nang'); } catch (e) { return ve(el, html`<section class="khoi"><h2>Hiệu năng, chịu tải</h2><p class="mo">Chưa lấy được số. ${e.message}</p></section>`); }
  const giay = s => s == null ? '–' : s.toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + ' giây', ms = n => n == null ? '–' : giay(n / 1000);
  const muc = !d.lan ? ['', 'Chưa có số'] : d.p95 <= 1000 && d.hong * 200 <= d.lan ? ['tot', 'Chạy nhanh'] : d.p95 <= 3000 ? ['chu-y', 'Hơi chậm lúc đông'] : ['xau', 'Đang chậm'];
  const gio = s => s ? `${s.slice(11, 13)} giờ ngày ${fmt.ngayNgan(s.slice(0, 10))}` : '';
  ve(el, html`<section class="khoi hn"><div class="khoi-dau"><h2>Hiệu năng, chịu tải</h2><span class="tt ${muc[0]}">${muc[1]}</span><small class="mo">Số thật ${d.ngay} ngày qua</small></div>
    ${Tam.nhom({ nhan: 'Hiệu năng', ds: [
    { ten: 'Thường phải chờ', icon: 'dong_ho', mau: 'la', so: ms(d.p50), phu: 'tính ở mức giữa' },
    { ten: 'Lúc chậm', icon: 'lap', mau: d.p95 > 1000 ? 'cam' : 'troi', so: ms(d.p95), phu: `lâu nhất ${ms(d.lau)}` },
    { ten: 'Người cùng lúc', icon: 'nguoi', mau: 'tim', so: `${fmt.so(d.cung)} người`, phu: gio(d.cung_luc) },
    { ten: 'Giờ đông nhất', icon: 'bieudo', mau: 'xanh', so: `${fmt.so(d.dinh.lan)} lượt`, phu: gio(d.dinh.gio) },
    { ten: 'Lượt hỏng', icon: 'canh', mau: d.hong ? 'do' : 'xam', so: d.hong, phu: `trên ${fmt.so(d.lan)} lượt` }] })}
    ${d.thu ? html`<h3>Thử tải ngày ${fmt.ngay(d.thu.luc)}</h3><p class="mo">Thử trên ${d.thu.noi}.</p><div class="bang hn-bang"><table><thead><tr><th>Mức thử</th><th class="so">Số đơn</th><th class="so">Người cùng lúc</th><th class="so">Thường chờ</th><th class="so">Lúc chậm</th><th class="so">Lâu nhất</th><th>Kết quả</th></tr></thead>
      <tbody>${d.thu.ds.map(r => html`<tr><td><b>${r.ten}</b></td><td class="so">${fmt.so(r.don)}</td><td class="so">${fmt.so(r.nguoi)}</td><td class="so">${giay(r.giua)}</td><td class="so">${giay(r.p95)}</td><td class="so">${giay(r.lau)}</td><td><span class="tt ${r.ket === 'tot' ? 'tot' : 'chu-y'}">${r.ket === 'tot' ? 'Đạt' : 'Cần tối ưu'}</span> ${r.ghi}</td></tr>`)}</tbody></table></div>` : ''}</section>`);
};

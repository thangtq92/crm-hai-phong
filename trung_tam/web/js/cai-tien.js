'use strict';
/* Khối "Cải tiến mỗi ngày" ở màn Sức khỏe hệ thống: hôm qua so với bảy ngày trước đó. skTen nằm ở suc-khoe.js */
App.caiTien = async el => {
  let d; try { d = await api.get('/tt/api/suc-khoe/cai-tien'); } catch (e) { return ve(el, html`<section class="khoi"><h2>Cải tiến mỗi ngày</h2><p class="mo">Chưa lấy được số. ${e.message}</p></section>`); }
  const ms = n => n == null ? '–' : n >= 1000 ? fmt.so(Math.round(n / 100) / 10) + ' giây' : fmt.so(n) + ' ms', co = d.so_ngay > 0, lech = co && d.truoc.tb ? Math.round((d.qua.tb / d.truoc.tb - 1) * 100) : null;
  const LOAI = {
    hong: ['nguy', 'canh', r => `Hỏng ${fmt.so(r.hong)} trên ${fmt.so(r.lan)} lượt`, 'Mở Sổ lỗi xem nguyên nhân rồi sửa trước tiên.'],
    cham_len: ['canh', 'dong_ho', r => `Mỗi lượt ${ms(r.tb)}, trước đó chỉ ${ms(r.truoc)}`, 'Xem bản mới đưa lên có đổi gì ở chỗ này, hoặc dữ liệu vừa tăng nhiều.'],
    ton: ['tot', 'bieudo', r => `${fmt.so(r.lan)} lượt, mỗi lượt ${ms(r.tb)}`, 'Đang ổn định. Làm nhanh chỗ này thì cả công ty đỡ chờ nhiều nhất.'],
  };
  ve(el, html`<section class="khoi sk-viec ct"><div class="khoi-dau"><h2>Cải tiến mỗi ngày</h2><small class="mo">Ngày ${fmt.ngayNgan(d.ngay)}${co ? `, so với ${d.so_ngay} ngày trước đó` : ''}</small></div>
    ${d.qua.lan ? html`<p class="ct-so"><b class="so">${ms(d.qua.tb)}</b> chờ trung bình mỗi lượt${lech == null ? '' : Math.abs(lech) < 5 ? ', gần như không đổi' : html`, <b class="${lech > 0 ? 'qua-han' : 'ct-tot'}">${lech > 0 ? 'chậm hơn' : 'nhanh hơn'} ${Math.abs(lech)}%</b>`}. ${d.qua.hong ? `${fmt.so(d.qua.hong)} lượt hỏng` : 'Không lượt nào hỏng'} trên ${fmt.so(d.qua.lan)} lượt.</p>
    ${d.viec.length ? html`<ol>${d.viec.map(r => { const [muc, ic, chu, lam] = LOAI[r.loai]; return html`<li class="${muc}"><i>${icon(ic)}</i><div><b>${skTen(r.duong)}</b><small class="mo"> ${r.ten}</small><p>${chu(r)}</p></div><p class="sk-lam">${lam}</p>${r.loai === 'hong' ? html`<a class="nut be" href="#so-loi">Mở</a>` : ''}</li>`; })}</ol>` : html`<p class="mo">Không có chỗ nào chậm hay hỏng đáng sửa.</p>`}
    ${d.tot.length ? html`<p class="ct-xong">${icon('xong')}<span>Đã nhanh hơn: ${d.tot.map((r, i) => html`${i ? '; ' : ''}<b>${skTen(r.duong)}</b> ${r.ten} ${ms(r.truoc)} còn ${ms(r.tb)}`)}</span></p>` : ''}` : html`<p class="mo">Hôm qua chưa có số đo. Ngày mai khối này tự có số.</p>`}</section>`);
};

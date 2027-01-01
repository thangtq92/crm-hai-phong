'use strict';
/* Hai phần số đo AI trong Cài đặt tin nhắn khách (App.doChat), mở ra mới tải: câu AI soạn được dùng tới đâu (crm/nguon/ai_soan.py), AI đọc đúng tới đâu so với đơn thật (crm/nguon/ai_cham.py). Kiểu ở chat-cham.css */
(() => {
  const usd = n => `${n.toLocaleString('vi-VN', { maximumFractionDigits: n < 1 ? 3 : 2 })} USD`;
  const dong = (ten, so, phu, thieu = 'Chưa đủ số') => html`<div><dt>${ten}</dt><dd>${so == null ? html`<span class="mo">${thieu}</span>` : html`<b class="so">${so}</b>`}<small class="mo">${phu}</small></dd></div>`;
  const pt = n => n == null ? null : `${n.toLocaleString('vi-VN')}%`;
  const tab = r => html`<div class="tab" role="group" aria-label="Khoảng ngày">${[7, 14, 30].map(n => html`<button type="button" data-cs-ngay="${n}" aria-pressed="${String(n === r.ngay)}">${n} ngày</button>`)}</div>`;
  const veDo = r => {
    const t = r.ty_le, d = r.dem, cau = k => t ? `${fmt.so(d[k])}/${fmt.so(r.mau)} câu` : k === 'nguyen' ? `mới có ${r.mau}/${r.du_cau} câu` : `${fmt.so(d[k])} câu`;
    const ngoai = [d.thay && `${fmt.so(d.thay)} câu khách nhắn thêm trước khi có người trả lời`, d.ngoai && `${fmt.so(d.ngoai)} câu trả lời bên Pancake`, d.nguoi && `${fmt.so(d.nguoi)} lần CRM nhắc tự trả lời`].filter(Boolean);
    return html`${tab(r)}
      <dl class="cs-do">${dong('Gửi nguyên câu', pt(t?.nguyen), cau('nguyen'))}${dong('Sửa rồi gửi', pt(t?.sua), cau('sua'))}${dong('Bỏ, không dùng', pt(t?.bo), cau('bo'))}
        ${dong('Khách hỏi lại điều đã hỏi', pt(r.hoi_lai.ty_le), r.hoi_lai.ty_le == null ? `mới có ${r.hoi_lai.mau}/${r.du_cau} câu đủ 24 giờ` : `${fmt.so(r.hoi_lai.lan)} lần, sau ${fmt.so(r.hoi_lai.mau)} câu`)}
        ${dong('Tiền AI mỗi đơn chốt', r.tien.moi_don == null ? null : usd(r.tien.moi_don), r.tien.moi_don == null ? `mới có ${r.tien.don}/${r.du_don} đơn` : `${usd(r.tien.usd)}, ${fmt.so(r.tien.don)} đơn`)}</dl>
      <p class="mo tnk-ghi">Bỏ là trả lời bằng câu khác, hoặc sau 24 giờ không ai trả lời.${ngoai.length ? ` Không tính ${ngoai.join(', ')}.` : ''}</p>`;
  };
  /* Chấm AI bằng đơn thật lên sau lần đọc. Mẫu nhỏ thì nói mới có bao nhiêu, không ra phần trăm. Dòng chưa có mẫu nào thì gộp vào một câu, khỏi lặp cả màn */
  const veCham = r => {
    const m = r.mon, b = m.bo, k = r.muc, n = fmt.so, co = x => x.mau > 0;
    const mot = (ten, x, dv) => dong(ten, pt(x.ty_le), x.ty_le == null ? `mới có ${n(x.mau)}/${x.du} ${dv}` : `${n(x.dung)}/${n(x.mau)} ${dv}`);
    const khoi = (dau, ds, nguon) => { const du = ds.filter(d => co(d[1])), thieu = ds.filter(d => !co(d[1])).map(d => d[0]); return du.length ? html`<h4>${dau}</h4><dl class="cs-do">${du.map(d => mot(...d))}</dl><p class="mo tnk-ghi">${nguon}${thieu.length ? ` Chưa có số: ${thieu.join('; ')}.` : ''}</p>` : ''; };
    const bo = [b.sau_don && `${n(b.sau_don)} đơn AI chỉ đọc sau khi đã lên`, b.noi_them && `${n(b.noi_them)} đơn khách còn nhắn thêm sau lần đọc`, b.chua_khop && `${n(b.chua_khop)} đơn có hàng chưa khớp mã`, b.khong_mon && `${n(b.khong_mon)} đơn AI chưa nêu được mã nào`].filter(Boolean);
    const khongTinh = bo.length ? ` Không tính ${bo.join(', ')}.` : '';
    const ba = [
      khoi('Món AI ghi so với đơn thật', [['Đúng mã hàng', m.ma, 'đơn'], ['Đúng màu', m.mau_sac, 'món'], ['Đúng size', m.size, 'món'], ['Đúng số lượng', m.so_luong, 'món'], ...(m.model.length > 1 ? m.model.map(x => [`Đúng mã, ${x.ten}`, x, 'đơn']) : [])],
        `Lấy từ đơn bán lên trong ${r.han} ngày sau lần AI đọc gần nhất, từ ${fmt.ngay(r.tu)}. Màu, size chỉ so khi cả hai bên có ghi.${khongTinh}${m.tu_hoi ? ` ${n(m.tu_hoi)} đơn lên ngay từ hội thoại, nơi AI đã điền sẵn món, nên số đúng có thể cao hơn thực tế.` : ''}`),
      khoi(`Khách có mua trong ${r.han} ngày sau đó`, [['AI xếp nóng', k.nong, 'lần hỏi'], ['AI xếp ấm', k.am, 'lần hỏi'], ['AI xếp nguội', k.nguoi, 'lần hỏi'], ['AI ghi là khách đã chốt', k.chot, 'lần hỏi']],
        `Lấy từ lần AI đọc trong khoảng ${fmt.ngay(k.tu)} tới ${fmt.ngay(k.den)}. Khách chưa để lại số thì CRM không thấy đơn, tính là chưa mua.`),
      khoi('Câu soạn và lượt hỏng', [['Nhân viên gửi câu soạn, có sửa hoặc không', r.soan, 'câu'], ['Giá khớp danh mục hoặc giá cửa hàng đã báo', r.gia, 'câu có giá'], ['Lượt AI không trả lời được', r.hong, 'lượt']],
        `Câu soạn so với tin thật đã gửi. Giá so ngay lúc AI soạn; không khớp có thể là AI nói sai, hoặc máy chưa đọc được cách viết.${r.gia.khach_noi ? ` Không tính ${n(r.gia.khach_noi)} câu chỉ nhắc số khách nói.` : ''} Lượt không trả lời được lấy từ sổ lượt gọi AI, gồm lúc AI trả lời thiếu ý hoặc từ chối trả lời, không gồm lúc mất mạng.`)].filter(Boolean);
    return html`${tab(r)}${ba.length ? ba : html`<p class="mo">Chưa có số trong ${r.ngay} ngày qua. Số hiện ra khi khách lên đơn sau lần AI đọc tin.${khongTinh}</p>`}`;
  };
  App.doChat = async (o, ngay) => {
    const cham = o.dataset.csThan === 'cham';
    try { const r = await api.get(cham ? '/api/chat/so_cham' : '/api/chat/so_soan', { ngay }); ve(o, cham ? veCham(r) : veDo(r)); }
    catch (e) { ve(o, html`${tab({ ngay })}<p class="mo" role="status">${e.message}</p><button type="button" class="nut be" data-cs-ngay="${ngay}">Thử lại</button>`); }
  };
})();

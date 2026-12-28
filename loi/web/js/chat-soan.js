'use strict';
/* Phần đi kèm câu AI soạn ở màn Tin nhắn khách (chat.js): nhắc người tự trả lời, tồn kho của món khách hỏi, và số đo câu soạn trong Cài đặt.
   Lời nhắc và số tồn do máy chủ tính (crm/nguon/chat_nhac.py), số đo ở crm/nguon/ai_soan.py */
(() => {
  const gio = s => s.slice(0, 10) === homNay() ? s.slice(11, 16) : `${s.slice(11, 16)} ${fmt.ngayNgan(s)}`;
  const loai = ([ten, co, n]) => html`<span class="${co ? '' : 'het'}">${ten || 'Còn lại'} <b class="so">${n == null ? co ? 'còn' : 'hết' : fmt.so(n)}</b></span>`;
  const tinh = m => m.tt === 'khong_ro' ? html`<i>chưa có số tồn</i>` : m.tt === 'het' ? html`<b class="het">hết hàng</b>` : html`<b class="con">còn${m.con == null ? ' hàng' : ` ${fmt.so(m.con)}`}</b>`;
  const mon = m => html`<div class="cs-mon"><span><b>${m.ma}</b>${[m.mau_sac, m.size].filter(Boolean).map(t => ` ${t}`).join('')} ${tinh(m)}</span>${m.o.length && m.tt === 'con' ? html`<span class="cs-o">${m.o.map(loai)}${m.them ? html`<span>và ${m.them} loại khác</span>` : ''}</span>` : ''}</div>`;

  /* ---------- Số đo ---------- */
  const usd = n => `${n.toLocaleString('vi-VN', { maximumFractionDigits: n < 1 ? 3 : 2 })} USD`;
  const dong = (ten, so, phu) => html`<div><dt>${ten}</dt><dd>${so == null ? html`<span class="mo">Chưa đủ số</span>` : html`<b class="so">${so}</b>`}<small class="mo">${phu}</small></dd></div>`;
  const pt = n => n == null ? null : `${n.toLocaleString('vi-VN')}%`;
  const veDo = r => {
    const t = r.ty_le, d = r.dem, cau = k => t ? `${fmt.so(d[k])}/${fmt.so(r.mau)} câu` : k === 'nguyen' ? `mới có ${r.mau}/${r.du_cau} câu` : `${fmt.so(d[k])} câu`;
    const ngoai = [d.thay && `${fmt.so(d.thay)} câu khách nhắn thêm trước khi có người trả lời`, d.ngoai && `${fmt.so(d.ngoai)} câu trả lời bên Pancake`, d.nguoi && `${fmt.so(d.nguoi)} lần CRM nhắc tự trả lời`].filter(Boolean);
    return html`<div class="tab" role="group" aria-label="Khoảng ngày">${[7, 14, 30].map(n => html`<button type="button" data-cs-ngay="${n}" aria-pressed="${String(n === r.ngay)}">${n} ngày</button>`)}</div>
      <dl class="cs-do">${dong('Gửi nguyên câu', pt(t?.nguyen), cau('nguyen'))}${dong('Sửa rồi gửi', pt(t?.sua), cau('sua'))}${dong('Bỏ, không dùng', pt(t?.bo), cau('bo'))}
        ${dong('Khách hỏi lại điều đã hỏi', pt(r.hoi_lai.ty_le), r.hoi_lai.ty_le == null ? `mới có ${r.hoi_lai.mau}/${r.du_cau} câu đủ 24 giờ` : `${fmt.so(r.hoi_lai.lan)} lần, sau ${fmt.so(r.hoi_lai.mau)} câu`)}
        ${dong('Tiền AI mỗi đơn chốt', r.tien.moi_don == null ? null : usd(r.tien.moi_don), r.tien.moi_don == null ? `mới có ${r.tien.don}/${r.du_don} đơn` : `${usd(r.tien.usd)}, ${fmt.so(r.tien.don)} đơn`)}</dl>
      <p class="mo tnk-ghi">Bỏ là trả lời bằng câu khác, hoặc sau 24 giờ không ai trả lời.${ngoai.length ? ` Không tính ${ngoai.join(', ')}.` : ''}</p>`;
  };
  const taiDo = async (o, ngay) => { try { ve(o, veDo(await api.get('/api/chat/so_soan', { ngay }))); } catch (e) { ve(o, html`<p class="mo">${e.message}</p>`); } };

  window.ChatSoan = {
    /* Có lời nhắc thì giấu câu soạn sẵn */
    giau: d => !!d.soan?.nhac.length,
    canh: d => { const s = d.soan, t = s?.ton; return html`${s?.nhac.length ? html`<p class="cs-nhac" role="status">${icon('canh')}<span><b>${s.nhac.join('. ')}.</b> Bạn đọc kỹ rồi tự trả lời.</span></p>` : ''}${t ? html`<div class="cs-ton">${t.mon.map(mon)}<small class="mo">${t.luc ? `Tồn kho lúc ${gio(t.luc)}` : 'Chưa lấy được tồn kho'}</small></div>` : ''}`; },
    khungDo: () => html`<details class="tnk-them" data-cs-do><summary>Câu AI soạn được dùng tới đâu</summary><div data-cs-than><p class="mo">Đang tải...</p></div></details>`,
    ganDo: than => {
      than.addEventListener('toggle', e => { if (e.target.matches?.('[data-cs-do]') && e.target.open) taiDo($('[data-cs-than]', e.target), 30); }, true);
      on(than, 'click', '[data-cs-ngay]', b => taiDo(b.closest('[data-cs-than]'), +b.dataset.csNgay));
    },
  };
})();

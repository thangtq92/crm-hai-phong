'use strict';
/* Nhân sự AI nhận hạng mục Kế hoạch: ô chọn người AI khi giao, nhãn tình trạng, khối các bước ở ngăn chi tiết. Máy chủ: /api/dv/ai (dv_ai.py). Nạp trước dv-cung-lam.js. */
const DvAi = (() => {
  let D = null;
  const bat = () => !!App.meta.du_an.ai_ke_hoach; /* máy chủ tắt thì mọi ô chọn nhân sự AI không hiện */
  /* Danh sách nhân sự AI không đổi trong lúc mở trang, tình trạng chạy thì đọc lại mỗi lần mở hộp giao việc */
  const nap = async () => { if (bat()) D = await api.get('/api/dv/ai'); return D; };
  const PHONG = ['Công nghệ', 'Marketing', 'Media', 'Quảng cáo'];
  const oChon = (ten, gt = '', rong = null) => html`<select name="${ten}" aria-label="Nhân sự AI">${rong == null ? '' : html`<option value="">${rong}</option>`}<option value="tu" ${gt === 'tu' ? 'selected' : ''}>Tự chọn đúng người cho từng việc</option>${PHONG.map(p => html`<optgroup label="Phòng ${p}">${D.doi.filter(v => v.phong === p).map(v => html`<option value="${v.ma}" ${gt === v.ma ? 'selected' : ''}>${v.ten}: ${v.nguoi}</option>`)}</optgroup>`)}</select>`;
  const goi = ma => ma === 'tu' ? 'Hệ thống đọc tên việc rồi chọn người hợp. Việc lớn thì giao Leader, Leader tự chia cho đội' : D.doi.find(v => v.ma === ma)?.viec || '';
  const nhacCho = () => D.tinh_trang.ly_do ? html`<p class="nhac vang ca">${icon('canh')}<span><b>Giao được, nhưng AI chưa chạy ngay.</b> ${D.tinh_trang.ly_do}.${App.duocVao('tro-ly-cm') ? html` <a href="#tro-ly-cm?tab=cong">Mở Trợ lý chuyên môn</a>` : ''}</span></p>` : '';

  const TT = { hang: 'Xếp hàng', dang: 'AI đang làm', cho_lai: 'Chờ thử lại', hong: 'Bị dừng' };
  /* Ở cột Người làm */
  const lam = h => html`<span class="ai-lam"><i class="o-icon tim">${icon('nao')}</i><span>${h.lam_ngoai.split(', ')[0]}<small class="mo">${h.lam_ngoai.split(', ').slice(1).join(', ')}</small>${h.tt === 0 && TT[h.ai_tt] ? html`<em class="dv-uu ai-${h.ai_tt}">${TT[h.ai_tt]}</em>` : ''}</span></span>`;
  const bao = r => {
    const t = r.tinh_trang, n = r.bo_qua.length;
    if (!r.so) return App.toast(n ? `Chưa giao được: "${r.bo_qua[0].ten}" ${r.bo_qua[0].ly}` : 'Không có việc nào để giao', 'loi');
    App.toast([`Đã giao ${r.so} việc cho ${Object.keys(r.nguoi).length} nhân sự AI`, t.ly_do ? `Đang xếp hàng. ${t.ly_do}` : `${t.dang} việc đang chạy, ${t.hang} việc xếp hàng`, n ? `${n} việc bỏ qua vì ${r.bo_qua[0].ly}` : ''].filter(Boolean).join('. '));
  };

  /* ---------- Ngăn chi tiết: từng bước ai làm, ai giao cho ai, bài ra sao ---------- */
  const B = { hang: ['Chờ tới lượt', ''], dang: ['Đang làm', 'nay'], cho_lai: ['Chờ thử lại', 'nay'], xong: ['Xong', 'qua'], hong: ['Bị dừng', 'loi'], huy: ['Đã dừng', 'huy'] };
  const buoc = v => html`<li class="${B[v.tt][1]}"><i>${icon(v.tt === 'xong' ? 'xong' : v.tt === 'hong' ? 'canh' : v.tt === 'huy' ? 'dong' : 'dong_ho')}</i><div><p><b>${v.ten}</b><small>${B[v.tt][0]}${v.xong ? `, ${fmt.gio(v.xong)}` : ''}</small></p>${v.nd ? html`<p class="mo">${v.tu ? html`${v.tu} giao: ` : ''}${v.nd}</p>` : ''}${v.gop && !v.tu ? html`<p class="dv-tra xuong">${v.khach ? 'Khách góp ý' : 'Người duyệt góp ý'}: ${v.gop}</p>` : ''}${['hong', 'cho_lai', 'hang'].includes(v.tt) && v.loi ? html`<p class="dv-tra">${v.loi}</p>` : ''}
    ${v.md ? html`<details><summary>Xem bài${v.can.length ? `, ${v.can.length} việc cần người làm` : ''}</summary>${TcChu.md(v.md)}${v.can.length ? html`<p class="nhac vang">${icon('nguoi')}<span><b>Cần người làm:</b>${v.can.map(c => html`<br>${c}`)}</span></p>` : ''}</details>` : ''}</div></li>`;
  /* Bản chờ duyệt được AI sửa theo lời khách: nhắc ở ngăn chi tiết và ở hộp hỏi lại trước khi duyệt */
  const THEO_KHACH = 'Bản này AI sửa theo lời khách, lời đó chưa ai trong dự án xác nhận. Số khách nêu không được tính là có nguồn, xem lại từng số trước khi duyệt.';
  const nhacKhach = h => h.theo_khach ? THEO_KHACH : '';
  const oKhach = h => h.theo_khach ? html`<p class="nhac vang">${icon('canh')}<span>${THEO_KHACH}</span></p>` : '';
  const khoi = h => {
    if (!h.ai_viec?.length) return '';
    const cuoi = h.ai_viec.at(-1).dot, nay = h.ai_viec.filter(v => v.dot === cuoi), cu = h.ai_viec.filter(v => v.dot !== cuoi), sua = h.ai && h.tt === 0 && h.nut.includes('sua'), dung = nay.some(v => v.tt === 'hong' || v.tt === 'cho_lai');
    return html`<h3>Đội AI làm <small class="mo so">${nay.filter(v => v.tt === 'xong').length}/${nay.filter(v => v.tt !== 'huy').length} bước xong</small></h3>${oKhach(h)}<ol class="ai-buoc">${nay.map(buoc)}</ol>
      ${cu.length ? html`<details class="ai-cu"><summary>${cu.length} bước của các lần trước</summary><ol class="ai-buoc">${cu.map(buoc)}</ol></details>` : ''}
      ${sua ? html`<div class="dv-viec">${dung ? html`<button type="button" class="nut chinh" data-ai-viec="lai">${icon('lap')}Cho chạy lại</button>` : ''}<button type="button" class="nut" data-ai-viec="dung">${icon('dong')}Dừng AI</button></div>` : ''}`;
  };
  /* Đội AI đang làm thì 15 giây đọc lại một lần, đang mở bài hay đang gõ thì để yên */
  const gan = (d, h, lai) => {
    const nhip = setInterval(() => { if (!d.isConnected) return clearInterval(nhip); if (!document.hidden && h().tt === 0 && h().ai && !$('details[open]', d) && !d.contains(document.activeElement?.closest('input, textarea, select'))) lai(true).catch(() => {}); }, 15000);
    return on(d, 'click', '[data-ai-viec]', async b => {
    const viec = b.dataset.aiViec;
    if (viec === 'dung' && !await App.hoi('Dừng AI ở hạng mục này?', { nut: 'Dừng AI', giaiThich: 'Hạng mục về Chưa giao. Bài đã xong vẫn xem lại được.' })) return;
    await App.lam(b, async () => { await api.post('/api/dv/ai/viec', { id: h().id, viec }); await lai(); }, viec === 'lai' ? 'Đã cho chạy lại' : 'Đã dừng AI');
    });
  };
  return { bat, nap, oChon, goi, nhacCho, lam, bao, khoi, nhacKhach, oKhach, gan, d: () => D };
})();

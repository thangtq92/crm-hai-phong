'use strict';
/* AI trò chuyện của nhân sự AI (nv_ai_khoa.py), nằm ở Báo cáo đội AI: tình trạng, đã dùng bao nhiêu, mức tiền, thử một câu, tắt. Khóa đã lưu không bao giờ hiện lại */
const AIN = '/tt/api/doi-ai/noi', ainTien = n => `${n.toLocaleString('vi-VN', { maximumFractionDigits: n && n < 1 ? 3 : 2 })} USD`;
const ainMk = () => html`<input type="text" class="an-chu" autocomplete="username" value="${App.me?.ten_dang_nhap || ''}" readonly tabindex="-1" aria-hidden="true">${o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' })}`;
const ainDan = (t, lai) => App.modal({ tieuDe: t.co ? 'Đổi khóa AI' : 'Dán khóa AI', huongDan: 'trao-doi-noi-bo', nut: 'Lưu khóa',
  than: html`<ol><li>Mở <a href="https://platform.claude.com/settings/keys" target="_blank" rel="noopener noreferrer">Claude Console, mục API keys</a>, tạo một khóa riêng cho việc này.</li><li>Chép khóa, dán vào ô dưới. Bên đó chỉ hiện khóa một lần.</li></ol>
    <div class="luoi mot">${o('Khóa AI', html`<input type="password" name="khoa" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" maxlength="400" placeholder="sk-ant-..." required>`, { bat: true, goi: 'Lưu xong không hiện lại ở đâu nữa. Lưu xong bấm Thử một câu' })}${ainMk()}</div>`,
  luu: async f => { await api.post(AIN, { viec: 'luu', khoa: f.khoa, mat_khau: f.mat_khau }); App.toast('Đã lưu khóa'); await lai(); } });
const ainDat = (t, lai) => App.modal({ tieuDe: t.bat ? 'Đổi mức tiền, loại AI' : 'Bật trò chuyện', rong: 'nho', huongDan: 'trao-doi-noi-bo', nut: t.bat ? 'Lưu' : 'Bật',
  than: html`<p>Câu hỏi và các tin trước đó của chính người hỏi trong chủ đề được gửi tới Claude. Tin của người khác thì không.</p><p>Máy chỉ chặn được câu có dấu hiệu dễ nhận. Tên viết thường, số tiền viết bằng chữ, mật khẩu không ghi rõ vẫn có thể gửi đi. Đừng viết thông tin khách khi hỏi AI.</p>
    <div class="luoi mot">${o('Mức tiền mỗi tháng, USD', html`<input type="number" name="tran" min="0.01" max="${t.cao_nhat}" step="0.01" inputmode="decimal" value="${t.tran || t.goi_y}" required>`, { bat: true, goi: `Hết mức thì nhân sự AI chỉ trả lời theo sổ việc. Cao nhất ${t.cao_nhat} USD` })}
    ${o('Loại AI', html`<select name="model">${t.cac_model.map(m => html`<option value="${m.ma}" ${m.ma === t.model ? 'selected' : ''}>${m.ten}</option>`)}</select>`)}
    <div><p class="mo">Giá của Claude, USD mỗi triệu token gửi đi và trả về:</p><ul>${t.cac_model.map(m => html`<li>${m.ten.split(',')[0]}: <span class="so">${m.vao.toLocaleString('vi-VN')}</span> và <span class="so">${m.ra.toLocaleString('vi-VN')}</span></li>`)}</ul></div>${ainMk()}</div>`,
  luu: async f => { await api.post(AIN, { viec: 'dat', bat: true, tran: +f.tran, model: f.model, mat_khau: f.mat_khau }); App.toast(t.bat ? 'Đã lưu' : 'Đã bật trò chuyện'); await lai(); } });
const ainBo = lai => App.modal({ tieuDe: 'Bỏ khóa AI', rong: 'nho', nut: 'Bỏ khóa', than: html`<p>Nhân sự AI thôi trò chuyện ngay. Muốn khóa hết hiệu lực hẳn thì xóa cả ở Claude Console.</p>${ainMk()}`,
  luu: async f => { await api.post(AIN, { viec: 'bo', mat_khau: f.mat_khau }); App.toast('Đã bỏ khóa'); await lai(); } });
const veAiNoi = async el => {
  const lai = () => veAiNoi(el); let t;
  try { t = await api.get(AIN); } catch (e) { return ve(el, html`<div><h2>${icon('chat')}Trò chuyện bằng AI</h2><p class="mo">${e.message}</p></div>`); }
  const thang = +t.thang.split('-')[1];
  const tt = !t.co ? ['', 'Chưa có khóa AI'] : !t.bat ? ['', 'Đang tắt'] : t.het ? ['chu-y', 'Đã hết mức tháng này'] : ['tot', 'Đang bật'];
  const nut = (viec, ten, lop = '') => html`<button type="button" class="nut ${lop}" data-ain="${viec}">${ten}</button>`;
  ve(el, html`<div><h2>${icon('chat')}Trò chuyện bằng AI <span class="tt ${tt[0]}">${tt[1]}</span></h2>
      <p class="mo">${t.chay && t.het ? 'Mức còn lại không đủ cho một câu, nên nhân sự AI chỉ trả lời theo sổ việc tới tháng sau hoặc tới khi bạn nâng mức.' : t.chay ? `Hỏi nhân sự AI bằng lời thường trong nhóm chat. Mỗi người ${t.moi_nguoi} câu một giờ, mỗi nhóm ${t.moi_nhom} câu một ngày.` : 'Nhân sự AI đang chỉ trả lời theo sổ việc. Cần khóa AI và mức tiền mỗi tháng thì mới trò chuyện được.'}</p>
      ${t.tran || t.dung ? html`<p>Tháng ${thang} đã dùng <b class="so">${ainTien(t.dung)}</b> trên mức <b class="so">${ainTien(t.tran)}</b>, ${fmt.so(t.cau)} câu.</p><progress max="100" value="${t.tran ? Math.min(100, t.dung * 100 / t.tran) : 0}" aria-label="Phần mức tiền đã dùng"></progress>` : ''}
      ${t.chua_ro ? html`<p class="mo">${fmt.so(t.chua_ro)} câu chưa rõ tốn bao nhiêu nên đang tính theo mức cao nhất.</p>` : ''}</div>
    <div class="nhom-nut">${!t.co ? nut('khoa', 'Dán khóa AI', 'chinh') : html`${t.bat ? nut('tat', 'Tắt') : nut('dat', 'Bật trò chuyện', 'chinh')}${t.tran ? nut('thu', 'Thử một câu') : ''}${t.bat ? nut('dat', 'Đổi mức tiền') : ''}${nut('khoa', 'Đổi khóa')}${nut('bo', 'Bỏ khóa', 'phu')}`}</div>`);
  const LAM = { khoa: () => ainDan(t, lai), dat: () => ainDat(t, lai), bo: () => ainBo(lai),
    tat: b => App.lam(b, async () => { await api.post(AIN, { viec: 'tat' }); App.toast('Đã tắt trò chuyện'); await lai(); }),
    thu: b => App.lam(b, async () => { const r = await api.post(AIN, { viec: 'thu' }, { signal: AbortSignal.timeout(90000) }); App.toast(`AI trả lời: ${r.chu} Tốn ${ainTien(r.usd)}.`); await lai(); }) };
  for (const b of $$('[data-ain]', el)) b.onclick = () => LAM[b.dataset.ain](b);
};

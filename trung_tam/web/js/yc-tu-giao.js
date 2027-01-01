'use strict';
/* Hai khối của thẻ Duyệt việc: Duyệt xong tự giao đội (yc_tu_giao.py) và câu đội cần chủ dự án quyết (yc_quyet.py) */
const TG = '/tt/api/so-yeu-cau/tu-giao', YCQ = '/tt/api/so-yeu-cau/quyet';
const _tgMa = ds => ds.map((m, i) => html`${i ? ', ' : ''}<a href="#so-yeu-cau?tab=duyet&ma=${m}">${m}</a>`);
const _tgCau = t => t.bat && !t.chay ? 'Đang bật, nhưng đây là máy chạy thử nên CRM không tự mở phiên.' : t.bat ? `Đang bật. Hôm nay đã tự mở ${t.hom_nay} trên ${t.ngay} phiên, đang chạy ${t.dang} trên ${t.cung} phiên cùng lúc. ${t.hom_nay >= t.ngay ? `Đã đủ số phiên hôm nay, mai giao tiếp${t.cho ? `, ${t.cho} việc đang chờ` : ''}.` : t.nghi ? `Lần gọi vừa rồi chưa được, ${fmt.gio(t.nghi)} thử lại.` : !t.doc_git ? 'Chưa đọc được nhánh trên GitHub nên tạm chờ, đọc được là giao tiếp.' : !t.doc_ma ? 'Máy đang đọc mã để gộp việc.' : t.cho ? `${t.cho} việc đang chờ tới lượt.` : 'Chưa có việc nào chờ tự giao.'}`
  : 'Đang tắt. Bật thì vài phút sau khi bạn duyệt, CRM tự mở phiên cho đội, việc cùng chỗ sửa đi chung một phiên.';
const _tgVe = t => html`<section class="khoi xtx tg-khoi">${icon('len')}<div><b>Duyệt xong tự giao đội</b><small>${_tgCau(t)}</small></div>
  <span>${t.bat ? html`<button type="button" class="nut" data-tg-tat>Tắt</button>` : ''}<button type="button" class="nut" data-tg-bat>${t.bat ? 'Đổi số phiên' : t.dung ? 'Bật lại' : 'Bật'}</button></span></section>
  ${t.dung ? html`<div class="nhac do gd-tt" role="alert">${icon('canh')}<div><b>Đã dừng tự giao lúc ${fmt.gio(t.dung.luc)}</b><p>${t.dung.ly}.</p></div></div>` : ''}
  ${t.treo.length ? html`<div class="nhac vang gd-tt">${icon('canh')}<div><b>Chưa rõ đội đã nhận ${_tgMa(t.treo)} chưa</b><p>Mở Claude xem có phiên cho việc này không. Có thì bấm Đã thấy phiên. Không có thì chọn việc rồi bấm Giao. Máy không tự giao lại các việc này.</p><a class="nut" href="${GD_CODE}" target="_blank" rel="noopener noreferrer">Xem các phiên</a> <button type="button" class="nut" data-tg-thay>Đã thấy phiên</button></div></div>` : ''}
  ${t.doi.length ? html`<p class="mo tg-ro">Đang chờ phiên cũ làm xong: ${t.doi.map((p, i) => html`${i ? '; ' : ''}${_tgMa(p.ma)} giao ${fmt.gio(p.luc)}, ${gdLink(p.phien)}`)}.</p>` : ''}
  ${t.chua_ro.length ? html`<p class="mo tg-ro">${t.chua_ro.length} việc chưa rõ chỗ sửa: ${_tgMa(t.chua_ro)}. Mỗi việc đi riêng một phiên khi không có phiên nào chạy. Ghi thêm tên màn vào yêu cầu thì gộp được, đỡ tốn phiên.</p>` : ''}
  ${t.tay.length ? html`<p class="mo tg-ro">${t.tay.length} việc máy không tự giao: ${_tgMa(t.tay)}. Việc đang có người làm, đang chờ bạn trả lời, hoặc từng giao rồi. Muốn làm thì tự bấm Giao.</p>` : ''}`;
const _tgBat = (t, lai) => { const so = n => Array.from({ length: n }, (_, i) => [i + 1, `${i + 1} phiên`]); return App.modal({ tieuDe: t.bat ? 'Đổi số phiên tự giao' : 'Bật tự giao đội', rong: 'nho', huongDan: 'so-yeu-cau', nut: t.bat ? 'Lưu' : 'Bật',
  than: html`<p>CRM tự mở phiên Claude cho việc bạn đã duyệt. Mỗi phiên tính vào gói Claude của bạn.</p><p class="mo">Hết lượt, khóa hỏng hoặc chưa rõ phiên đã mở chưa thì CRM tự dừng và báo chuông một lần.</p>
    <div class="luoi mot">${o('Tối đa mỗi ngày', chon('ngay', so(t.tran.ngay), String(t.ngay)))}${o('Chạy cùng lúc', chon('cung', so(t.tran.cung), String(t.cung)))}${gdMk()}</div>${gdOLoi}`,
  luu: (f, h) => gdLoi(h, async () => { await api.post(TG, { viec: 'bat', ngay: +f.ngay, cung: +f.cung, mat_khau: f.mat_khau }); App.toast(t.bat ? 'Đã lưu số phiên' : 'Đã bật tự giao đội'); lai(); }) }); };
/* Trả hàm vẽ lại, gọi mỗi lần màn lấy số mới. Hỏng thì giữ nguyên phần đang thấy */
const tgKhoi = (kh, lai) => {
  let t; const veLai = async () => { const r = await api.get(TG).catch(() => null); if (r && kh.isConnected) { t = r; plVa(kh, _tgVe(t)); } };
  const xong = async () => { await veLai(); return lai(); };
  on(kh, 'click', '[data-tg-bat]', () => _tgBat(t, xong));
  on(kh, 'click', '[data-tg-tat]', b => App.lam(b, async () => { await api.post(TG, { viec: 'tat' }); await xong(); }, 'Đã tắt tự giao đội'));
  on(kh, 'click', '[data-tg-thay]', b => App.lam(b, async () => { const r = await api.post(GD, { viec: 'da_giao', ids: t.treo.map(m => +m.slice(3)) }); await xong(); App.toast(`Đã ghi ${r.so} việc là đã giao đội`); }));
  return veLai;
};

/* Câu đội hỏi kèm đề xuất. Trả lời xong thì việc thành đã duyệt, đội đọc được câu trả lời, không phải chép qua chat */
const ycCoDeXuat = r => !/^không có\W*$/i.test(r.quyet.de_xuat.trim());
const ycQuyetDoc = r => r.quyet ? html`<div class="yc-quyet"><p><b>Đội hỏi</b><span>${r.quyet.hoi}</span></p>${ycCoDeXuat(r) ? html`<p><b>Đề xuất</b><span>${r.quyet.de_xuat}</span></p>` : ''}${r.tra ? html`<p class="tra"><b>Bạn trả lời</b><span>${r.tra}</span></p>` : ''}</div>` : r.tra ? html`<div class="yc-quyet"><p class="tra"><b>Bạn trả lời</b><span>${r.tra}</span></p></div>` : '';
const ycChoTra = (r, tt) => !!r.quyet && !r.tra && ['moi', 'hang', 'tam'].includes(tt);
const ycQuyet = (r, tt) => html`${ycQuyetDoc(r)}${ycChoTra(r, tt) ? html`<p class="yc-quyet-nut">${ycCoDeXuat(r) ? html`<button type="button" class="nut chinh" data-dong-y="${r.id}">Đồng ý đề xuất</button>` : ''}<button type="button" class="nut" data-y-khac="${r.id}">${ycCoDeXuat(r) ? 'Ý khác' : 'Trả lời'}</button></p>` : ''}`;
const ycGanQuyet = (el, muc, xong) => {
  const gui = async (r, o_) => { const k = await api.post(YCQ, { id: r.id, dau: r.quyet.dau, ...o_ }); await xong([r.id]); App.toast(`Đã trả lời ${k.ma}, đội sẽ đọc được`); };
  on(el, 'click', '[data-dong-y]', b => App.lam(b, () => gui(muc[b.dataset.dongY], { dong_y: true })));
  on(el, 'click', '[data-y-khac]', b => { const r = muc[b.dataset.yKhac]; App.modal({ tieuDe: `Trả lời ${r.ma}`, rong: 'nho', huongDan: 'so-yeu-cau', nut: 'Gửi cho đội', than: html`${ycQuyetDoc(r)}${o('Bạn muốn thế nào', html`<textarea name="chu" rows="4" maxlength="1000" required></textarea>`, { bat: true, goi: 'Đừng ghi mật khẩu, tên khách hay số điện thoại' })}`,
    mo: h => camUng() || $('[name=chu]', h).focus(), luu: async f => { const chu = (f.chu || '').trim(); if (chu.length < 2) throw new Error('Gõ câu trả lời'); await gui(r, { chu }); } }); });
};

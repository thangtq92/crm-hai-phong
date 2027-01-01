'use strict';
/* Các hộp của Hồ sơ sản phẩm: sửa, nhờ đội sửa, giao đội, lịch sử (dac-ta.js gọi) */
const _dtDuyet = html`<label class="yc-duyet-luon"><input type="checkbox" name="duyet" checked> Lưu và duyệt luôn phần này</label>`;
const _dtCau = v => (v || '').split('\n').map(t => t.replace(/^\s*[-*•]\s*/, '').trim()).filter(Boolean);
const dtSua = (r, d, gui) => {
  const sp = r.ma.startsWith('SP-'), vung = (ten, nhan, ds, goi) => o(nhan, html`<textarea name="${ten}" rows="4" required>${ds.join('\n')}</textarea>`, { ca: true, bat: true, goi });
  const h = App.modal({ tieuDe: `Sửa ${r.ma}`, rong: 'dt-hop', nut: 'Lưu', keo: true, than: html`<div class="luoi">
    ${o('Tên phần', html`<input name="ten" maxlength="160" required value="${r.ten}">`, { ca: true, bat: true })}
    ${sp ? html`<div class="tab o ca dt-xem" role="group" aria-label="Kiểu xem"><button type="button" data-kieu="viet" aria-pressed="true">Viết</button><button type="button" data-kieu="xem" aria-pressed="false">Xem trước</button></div>` : ''}
    ${o('Nội dung', html`<textarea name="chu" rows="${sp ? 16 : 4}" maxlength="8000" required>${r.chu}</textarea>`, { ca: true, bat: true, goi: sp ? 'Đầu dòng gõ - để gạch ý, ### để làm tiêu đề nhỏ, hai dấu ** hai bên để in đậm, | để kẻ bảng.' : '' })}${sp ? html`<div class="dt-chu o ca" data-o-xem hidden></div>` : html`
    ${o('Người làm', html`<input name="ai" maxlength="80" required value="${r.ai}">`, { bat: true, goi: 'lc, th là hai tài khoản viết mã' })}${o('Người kiểm', html`<input name="kiem" maxlength="120" required value="${r.kiem}">`, { bat: true, goi: 'Khác người làm' })}
    ${o('Chặng', chon('chang', d.chang.map(c => [c.k, c.ten]), r.chang))}${o('Cỡ việc', chon('co', d.co, r.co))}${o('Hẹn xong', html`<input type="date" name="den" value="${r.den}">`)}
    ${vung('phai', 'Phải làm', r.phai, 'Mỗi dòng một ý')}${vung('khong', 'Không được làm', r.khong)}${vung('xong', 'Xong khi', r.xong_khi, 'Viết sao cho thử là biết đạt hay chưa')}`}</div>${_dtDuyet}`,
  luu: f => gui({ viec: 'sua', ma: r.ma, dau: r.dau, duyet: !!f.duyet, du: sp ? { ten: f.ten, chu: f.chu } : { ten: f.ten, chu: f.chu, ai: f.ai, kiem: f.kiem, chang: f.chang, co: f.co, den: f.den || '', phai: _dtCau(f.phai), khong: _dtCau(f.khong), xong: _dtCau(f.xong) } }, f.duyet ? `Đã lưu và duyệt ${r.ma}` : `Đã lưu ${r.ma}, chờ duyệt`) });
  on(h, 'click', '[data-kieu]', b => { const x = b.dataset.kieu === 'xem', c = $('[name=chu]', h); ve($('[data-o-xem]', h), dtChu(c.value)); $('[data-o-xem]', h).hidden = !x; c.closest('.o').hidden = x; $$('[data-kieu]', h).forEach(n => n.setAttribute('aria-pressed', String(n === b))); });
  return h;
};
const dtGop = (r, gui, san = '') => App.modal({ tieuDe: `Nhờ đội sửa ${r.ma}`, rong: 'nho', nut: 'Gửi đội', than: html`<p class="mo">${r.ten}</p>${o('Muốn sửa gì', html`<textarea name="chu" rows="${san ? 10 : 5}" minlength="5" maxlength="1000" required>${san}</textarea>`, { bat: true, goi: 'Thành một việc ở Duyệt việc. Đội sửa xong, phần này quay lại Chờ duyệt.' })}`,
  luu: f => { if ((f.chu || '').trim().length < 5) throw new Error('Ghi muốn sửa gì'); return gui({ viec: 'gop', ma: r.ma, dau: r.dau, chu: f.chu.trim() }, k => `Đã gửi đội, mã ${k.ma}`); } });
const dtGiao = (r, d, sau, gui) => App.modal({ tieuDe: `Giao đội làm ${r.ma}`, rong: 'nho', nut: 'Giao đội', than: html`<p><b>${r.ten}</b></p><p class="mo">Thành một việc đã duyệt ở Duyệt việc, kèm sẵn phiếu lệnh chuẩn: phải làm, không được làm, xong khi nào.</p>${sau.length ? html`<p class="nhac vang">${icon('canh')}<span>Việc này nên làm sau: ${sau.join(', ')}. Các việc đó chưa xong.</span></p>` : ''}${o('Mức ưu tiên', chon('uu', Object.entries(d.uu), 3))}`,
  luu: f => gui({ viec: 'giao', ma: r.ma, dau: r.dau, uu: +f.uu }, k => `Đã giao ${r.ma}, mã việc ${k.ma}`) });
const DT_LS = { sua: 'Sửa', duyet: 'Duyệt', bo: 'Bỏ duyệt', goc: 'Lấy bản của đội, bỏ bản này', gop: 'Nhờ đội sửa', giao: 'Giao đội', xong: 'Đánh dấu xong', mo_lai: 'Mở lại' };
const dtLichSu = async r => {
  const { ls } = await api.get(DT, { ma: r.ma });
  const noi = v => { if (!v.du) return ''; if (!['sua', 'goc'].includes(v.viec)) return html`<p class="mo">${v.du}</p>`; const p = JSON.parse(v.du); return html`<details><summary>Xem bản này</summary><b>${p.ten}</b><div class="dt-chu">${dtChu(p.chu)}</div></details>`; };
  App.modal({ tieuDe: `Lịch sử ${r.ma}`, rong: 'dt-hop', than: ls.length ? html`<ol class="dt-ls">${ls.map(v => html`<li><b>${DT_LS[v.viec] || v.viec}</b><small class="mo">${fmt.gio(v.luc)}, ${v.ten || 'Đã nghỉ'}</small>${noi(v)}</li>`)}</ol>` : trong('Chưa sửa, chưa duyệt lần nào') });
};

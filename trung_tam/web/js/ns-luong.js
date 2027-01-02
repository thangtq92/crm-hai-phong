'use strict';
/* Bảng lương: HR đặt mức lương, Kế toán tính và trình, Giám đốc duyệt, nhân viên xem phiếu của mình. Mọi số tiền lấy từ máy chủ, không tự tính */
(() => {
  const U = '/tt/api/ns/luong/', tien = fmt.tien, cong = NS.cong;
  const THUE = { luy_tien: 'Theo bậc (hợp đồng từ 3 tháng)', muoi_pt: 'Trừ thẳng 10% (thử việc, cộng tác viên, dưới 3 tháng)', khong: 'Không khấu trừ (có bản cam kết)' };
  const PC = [['chiu_thue', 'Có tính thuế'], ['an_ca', 'Tiền ăn trưa'], ['mien_thue', 'Không tính thuế']];
  const KHOAN = [['hoa_hong', 'Hoa hồng'], ['thuong', 'Thưởng'], ['cong', 'Cộng khác'], ['cong_mien', 'Cộng, không tính thuế'], ['tam_ung', 'Đã tạm ứng'], ['tru', 'Trừ khác']];
  const pt = v => String(v).replace('.', ',') + '%', loi = e => App.toast(e.message, 'loi');
  const oTien = (name, v, them = '') => html`<span class="nl-tien"><input class="o-tien so" ${name ? html`name="${name}"` : ''} inputmode="numeric" autocomplete="off" value="${v ? fmt.so(v) : ''}" placeholder="0" ${them}><i>đ</i></span>`;
  const so = i => Number(i.value.replace(/\D/g, '') || 0);
  const ganTien = d => on(d, 'input', '.o-tien', i => { const v = i.value.replace(/\D/g, '').slice(0, 10); i.value = v ? fmt.so(v) : ''; });
  const lyDo = (tieuDe, nut, than, ten, t, xong) => App.modal({ tieuDe, rong: 'nho', nut, than: html`<p class="mo">${than}</p><div class="tt-tren">${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off">`, { bat: true })}</div>`, luu: async f => { await api.post(U + ten, { thang: t, ...f }); App.toast(xong); App.lamMoi(); NS.dem(); } });

  /* ---------- Phiếu lương: mỗi dòng có cách tính đi kèm ---------- */
  const phieu = (k, qd, bo) => {
    const d = (ten, v, giai = '', lop = '', nut = '') => html`<li class="${lop}"><div>${ten}${giai ? html`<small>${giai}</small>` : ''}</div><b class="so">${v}</b>${nut}</li>`;
    const nhieu = k.luong.length > 1, khoan = dau => k.khoan.filter(x => x.dau === dau).map(x => d(x.ten, (dau < 0 ? '−' : '') + tien(x.tien), x.ten === KHOAN.find(i => i[0] === x.loai)[1] ? '' : KHOAN.find(i => i[0] === x.loai)[1], '', bo ? html`<button type="button" class="nut-icon" data-bo-khoan="${x.id}" aria-label="Bỏ khoản ${x.ten}">${icon('xoa')}</button>` : ''));
    const giam = k.giam.ban_than + k.giam.npt;
    return html`<ul class="nl-phieu">
      <li class="nl-muc">Thu nhập</li>
      ${k.luong.map(x => d(nhieu ? `Lương theo công, mức ${tien(x.luong)}` : 'Lương theo công', tien(x.tien), `${tien(x.luong)} ÷ ${cong(k.chuan)} công chuẩn cả tháng × ${cong(x.cong)} công`))}
      ${k.pc.map(x => d(x.ten, tien(x.tien), x.theo_cong ? `${tien(x.muc)} ÷ ${cong(k.chuan)} × ${cong(x.cong)} công` : 'Cố định mỗi tháng'))}
      ${k.them.map(x => d('Làm thêm giờ', tien(x.tien), x.luong ? `${NS.phut(x.phut)} × (${tien(x.luong)} ÷ ${NS.phut(Math.round(k.gio * 60))} của tháng) × ${x.he_so}%` : `${NS.phut(x.phut)} × khoảng ${tien(x.gia_gio)} mỗi giờ × ${x.he_so}%`))}
      ${khoan(1)}${d('Tổng thu nhập', tien(k.tong), '', 'nl-tong')}
      <li class="nl-muc">Các khoản trừ</li>
      ${k.bh.tong ? d('Bảo hiểm', '−' + tien(k.bh.tong), `Đóng trên ${tien(k.bh.nen)}: xã hội ${pt(qd.xh)}, y tế ${pt(qd.yt)}, thất nghiệp ${pt(qd.tn)}`) : d('Bảo hiểm', '0đ', k.bh.nghi14 ? 'Không hưởng lương từ 14 ngày nên tháng này không đóng' : 'Không tham gia')}
      ${d('Thuế thu nhập cá nhân', (k.thue ? '−' : '') + tien(k.thue), k.kieu_thue === 'luy_tien' ? k.tinh_thue ? `Thu nhập chịu thuế ${tien(k.chiu)}, trừ bảo hiểm và ${tien(giam)} giảm trừ${k.giam.so_npt ? ` (${k.giam.so_npt} người phụ thuộc)` : ''}, còn ${tien(k.tinh_thue)} tính theo bậc` : `Thu nhập chịu thuế ${tien(k.chiu)}, chưa quá mức giảm trừ ${tien(giam)}` : k.kieu_thue === 'muoi_pt' ? k.thue ? `10% của ${tien(k.chiu)}` : `Dưới ${tien(qd.vang_lai)} nên không khấu trừ` : 'Có bản cam kết, không khấu trừ')}
      ${khoan(-1)}${d('Thực lĩnh', tien(k.thuc_linh), '', 'nl-linh')}</ul>`;
  };

  /* ---------- Mức lương ---------- */
  const hopMuc = (nv, cu, thang, xong) => {
    const ct = ['chinh_thuc', 'ban_tg'].includes(nv.loai), m = cu || { luong: 0, pc: [], bh: +ct, luong_bh: 0, npt: 0, thue: ct ? 'luy_tien' : 'muoi_pt', ghi_chu: '' };
    const dongPC = (p = { ten: '', tien: 0, loai: 'chiu_thue', theo_cong: 1 }) => html`<li data-pc><input data-ten maxlength="60" placeholder="Ví dụ: Ăn trưa" value="${p.ten}" aria-label="Tên phụ cấp">${oTien('', p.tien, html`aria-label="Tiền phụ cấp"`)}${chon('', PC, p.loai, { nhan: 'Cách tính thuế' })}<label class="kiem"><input type="checkbox" data-theo ${p.theo_cong ? 'checked' : ''}>Tính theo công</label><button type="button" class="nut-icon" data-bo-pc aria-label="Bỏ phụ cấp">${icon('xoa')}</button></li>`;
    const d = App.modal({
      tieuDe: cu ? `Đổi mức lương, ${nv.ten}` : `Nhập mức lương, ${nv.ten}`, keo: true, rong: 'nl-keo', nut: 'Lưu mức lương',
      than: html`<label class="kiem tt-duoi"><input type="checkbox" name="khong_nhan" ${cu && !cu.luong ? 'checked' : ''}>Không nhận lương ở công ty (chủ, cổ đông)</label><div class="luoi"><div data-co>${o('Lương tháng', oTien('luong', m.luong), { goi: 'Khi đi làm đủ công, chưa trừ gì' })}</div>${o('Áp dụng từ', html`<input type="date" name="tu" value="${!cu || thang + '-01' < nv.ngay_vao ? nv.ngay_vao : thang + '-01'}" min="${nv.ngay_vao}">`, { bat: true, goi: 'Đổi giữa tháng thì mỗi đoạn tính theo mức của đoạn đó' })}</div>
        <div data-co><h3 class="nb-h3">Phụ cấp</h3><ul class="nl-pc">${m.pc.map(dongPC)}</ul><button type="button" class="nut be" data-them-pc>${icon('them')}Thêm phụ cấp</button>
        <h3 class="nb-h3">Bảo hiểm và thuế</h3><label class="kiem"><input type="checkbox" name="bh" ${m.bh ? 'checked' : ''}>Đóng bảo hiểm xã hội</label>
        <div class="luoi tt-tren"><div data-o-bh ${m.bh ? '' : 'hidden'}>${o('Lương đóng bảo hiểm', oTien('luong_bh', m.luong_bh), { goi: 'Để trống là bằng lương tháng' })}</div>${o('Số người phụ thuộc', html`<input name="npt" type="number" min="0" max="20" inputmode="numeric" value="${m.npt}">`, { goi: 'Người đã đăng ký giảm trừ thuế' })}
        <div class="ca">${o('Tính thuế', chon('thue', Object.entries(THUE), m.thue))}</div><div class="ca">${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" autocomplete="off" placeholder="Ví dụ: tăng lương sau thử việc">`)}</div></div></div>`,
      luu: async f => {
        const pc = $$('[data-pc]', d).map(l => ({ ten: $('[data-ten]', l).value.trim(), tien: so($('.o-tien', l)), loai: $('select', l).value, theo_cong: $('[data-theo]', l).checked }));
        await api.post(U + 'muc', { nv: nv.id, tu: f.tu, khong_nhan: f.khong_nhan, luong: f.luong || 0, pc, bh: f.bh, luong_bh: f.luong_bh || 0, npt: +f.npt || 0, thue: f.thue, ghi_chu: f.ghi_chu });
        App.toast('Đã lưu mức lương'); setTimeout(xong);
      },
    });
    ganTien(d);
    const an = () => $$('[data-co]', d).forEach(x => { x.hidden = $('[name=khong_nhan]', d).checked; }); an(); on(d, 'change', '[name=khong_nhan]', an);
    on(d, 'click', '[data-them-pc]', () => { $('.nl-pc', d).insertAdjacentHTML('beforeend', String(dongPC())); $('.nl-pc li:last-child [data-ten]', d).focus(); });
    on(d, 'click', '[data-bo-pc]', b => b.closest('li').remove());
    on(d, 'change', '[name=bh]', i => { $('[data-o-bh]', d).hidden = !i.checked; });
  };

  /* ---------- Một khoản cộng trừ của tháng ---------- */
  const hopKhoan = (nv, thang, xong) => {
    const d = App.modal({
      tieuDe: `Thêm khoản, ${nv.ten}`, rong: 'nho', nut: 'Thêm khoản',
      than: html`<div class="luoi mot">${o('Loại', chon('loai', KHOAN, 'hoa_hong'))}${o('Số tiền', oTien('tien', 0), { bat: true })}${o('Nội dung', html`<input name="ten" maxlength="120" autocomplete="off" placeholder="Người nhận sẽ thấy dòng này">`)}</div><p class="mo nho-chu tt-tren">Luật không cho phạt tiền thay kỷ luật. Đi trễ, vắng đã trừ sẵn qua số công.</p>`,
      luu: async f => { await api.post(U + 'khoan', { nv: nv.id, thang, ...f }); App.toast('Đã thêm khoản'); setTimeout(xong); },
    });
    ganTien(d);
  };

  /* ---------- Ngăn kéo một người ---------- */
  const hopNguoi = async (nv, thang) => {
    let R = await api.get(U + 'nguoi', { nv, thang }), doi = false;
    const than = () => {
      const r = R.dong, m = R.muc;
      const muc = html`<div class="nl-dau"><h3 class="nb-h3">Mức lương</h3>${R.sua_muc ? html`<button type="button" class="nut be" data-muc>${m.length ? 'Đổi mức lương' : 'Nhập mức lương'}</button>` : ''}</div>
        ${m.length ? html`<ul class="nb-ds">${m.map(x => html`<li><div><b class="so">${x.luong ? tien(x.luong) : 'Không nhận lương'}</b><small>Từ ${fmt.ngay(x.tu)}${x.pc.length ? `. Phụ cấp: ${x.pc.map(p => `${p.ten} ${tien(p.tien)}`).join(', ')}` : ''}. ${x.bh ? `Bảo hiểm trên ${tien(x.luong_bh || x.luong)}` : 'Không đóng bảo hiểm'}${x.npt ? `, ${x.npt} người phụ thuộc` : ''}${x.ghi_chu ? `. ${x.ghi_chu}` : ''}${x.boi ? ` (${x.boi} nhập)` : ''}</small></div>${R.sua_muc ? html`<button type="button" class="nut-icon" data-bo-muc="${x.id}" aria-label="Bỏ mức từ ${fmt.ngay(x.tu)}">${icon('xoa')}</button>` : ''}</li>`)}</ul>` : html`<p class="mo">Chưa nhập mức lương${R.sua_muc ? '' : '. Quản trị nhân sự nhập theo hợp đồng'}.</p>`}`;
      if (R.chi_muc) return muc;
      return html`${NS.thanhThang(R.thang, R.chot ? html`<span class="tt tot">Đã duyệt</span>` : html`<span class="tt chu-y">Tạm tính</span>`)}
        ${r ? html`${[...r.chan, ...r.canh_bao].map(c => html`<p class="nhac ${r.chan.includes(c) ? 'vang' : ''} tt-duoi">${icon('canh')}<span>${c}</span></p>`)}${r.k ? phieu(r.k, R.qd, R.sua_khoan) : ''}
          ${R.sua_khoan && r.k ? html`<button type="button" class="nut" data-khoan>${icon('them')}Thêm hoa hồng, thưởng, tạm ứng</button>` : ''}
          ${r.k ? html`<p class="mo nho-chu tt-tren">Công ty đóng thêm ${tien(r.k.bh.dn + r.k.bh.kpcd)} bảo hiểm và công đoàn. Tổng chi phí cho người này: ${tien(r.k.chi_phi)}.</p>` : ''}` : R.khong_tinh ? html`<p class="nhac tt-duoi">${icon('viec')}<span>Không tính lương tháng này: ${R.khong_tinh.ly_do} (${R.khong_tinh.boi} ghi)</span></p>` : trong('Người này không có trong bảng lương tháng này')}
        ${R.khoan_cho?.length ? html`<h3 class="nb-h3">Khoản đang chờ trong tháng</h3><p class="mo nho-chu">${r?.thieu_cong ? 'Chưa vào lương vì người này thiếu công. Muốn ghi không tính lương thì bỏ các khoản này trước.' : 'Chưa vào lương vì tháng này không thuộc thời gian làm việc của người này.'}</p><ul class="nb-ds">${R.khoan_cho.map(x => { const loai = KHOAN.find(i => i[0] === x.loai)[1]; return html`<li><div><b class="so">${tien(x.tien)}</b><small>${loai}${x.ten && x.ten !== loai ? `: ${x.ten}` : ''}</small></div>${R.sua_khoan ? html`<button type="button" class="nut-icon" data-bo-khoan="${x.id}" aria-label="Bỏ khoản ${x.ten || loai}">${icon('xoa')}</button>` : ''}</li>`; })}</ul>` : ''}
        ${R.ghi_khong_tinh ? html`<button type="button" class="nut tt-duoi" data-khong-tinh>${R.khong_tinh ? 'Bỏ ghi không tính lương' : 'Ghi không tính lương tháng này'}</button>` : ''}
        ${R.tu_minh ? html`<p class="nhac tt-tren">${icon('khoa')}<span>Đây là lương của bạn, nhờ Chủ hệ thống nhập và sửa.</span></p>` : ''}${muc}`;
    };
    const d = App.modal({ tieuDe: R.nv.ten, keo: true, rong: 'nl-keo', than: html`<div data-noi>${than()}</div>` }), noi = $('[data-noi]', d);
    const lai = async (t = R.thang) => { try { R = await App.nap(noi, () => api.get(U + 'nguoi', { nv, thang: t })); ve(noi, than()); } catch (e) { loi(e); } }, sua = () => { doi = true; lai(); };
    NS.ganThang(d, lai);
    on(d, 'click', '[data-muc]', () => hopMuc(R.nv, R.muc[0], R.thang, sua));
    on(d, 'click', '[data-khong-tinh]', async () => {
      if (R.khong_tinh) { if (await App.hoi('Bỏ ghi không tính lương?', { nut: 'Bỏ ghi', giaiThich: 'Người này hiện lại ở phần cần xử lý trước khi trình.' })) api.post(U + 'khong-tinh', { nv, thang: R.thang, bo: true }).then(sua, loi); return; }
      App.modal({ tieuDe: `Không tính lương ${NS.chuThang(R.thang).toLowerCase()}`, rong: 'nho', nut: 'Lưu', than: html`<p class="mo">${R.nv.ten} không có trong bảng công đã chốt. Chỉ ghi khi người này thật sự không nhận lương tháng đó. Giám đốc sẽ thấy lý do khi duyệt.</p><div class="tt-tren">${o('Lý do', html`<input name="ly_do" autocomplete="off" placeholder="Ví dụ: tháng đó chưa đi làm">`, { bat: true, goi: 'Tối đa 300 ký tự' })}</div>`,
        luu: async f => { await api.post(U + 'khong-tinh', { nv, thang: R.thang, ly_do: f.ly_do }); App.toast('Đã ghi'); setTimeout(sua); } });
    });
    on(d, 'click', '[data-khoan]', () => hopKhoan(R.nv, R.thang, sua));
    on(d, 'click', '[data-bo-khoan]', async b => { if (await App.hoi('Bỏ khoản này?', { nut: 'Bỏ khoản', nguy: true, giaiThich: 'Lương tháng này được tính lại ngay.' })) api.post(U + 'khoan-bo', { nv, id: +b.dataset.boKhoan }).then(sua, loi); });
    on(d, 'click', '[data-bo-muc]', async b => { if (await App.hoi('Bỏ mức lương này?', { nut: 'Bỏ mức lương', nguy: true, giaiThich: 'Chỉ bỏ khi nhập sai. Tăng lương thì bấm Đổi mức lương, mức cũ vẫn được giữ.' })) api.post(U + 'muc-bo', { nv, id: +b.dataset.boMuc }).then(sua, loi); });
    d.addEventListener('close', () => { if (doi) App.lamMoi(); });
  };

  /* ---------- Hướng dẫn cách tính ---------- */
  const hopCach = async () => {
    const D = await api.get(U + 'quy-dinh'), q = D.qd, b = D.bac, l = D.le_nghi;
    App.modal({
      tieuDe: 'Cách tính lương', keo: true, rong: 'nl-keo', than: html`<ol class="nl-cach">
        <li><b>Lương theo công</b><p>Lương tháng ÷ công chuẩn cả tháng × công hưởng lương. Công chuẩn cả tháng là số công theo lịch ca của trọn tháng, người vào hay nghỉ giữa tháng cũng chia cho số này. Công hưởng lương gồm ngày đi làm, nghỉ phép năm và ngày lễ.</p></li>
        <li><b>Phụ cấp</b><p>Tính theo công hoặc cố định mỗi tháng, chọn ở từng khoản. Tiền ăn trưa được miễn thuế tới ${tien(q.an_ca)} mỗi tháng.</p></li>
        <li><b>Làm thêm giờ</b><p>Chỉ tính đơn đã duyệt. Tiền một giờ là lương tháng ÷ số giờ làm của tháng, nhiều nhất 208 giờ, rồi × ${q.tl_thuong}% ngày thường, ${q.tl_nghi}% ngày nghỉ, ${q.tl_le}% ngày lễ. Khoản này không tính thuế.</p><p>Ngày lễ trùng ngày nghỉ tuần: ${l.xac_nhan ? `tính ${q.tl_le}% từ ${NS.chuThang(l.tu).toLowerCase()}, ${l.boi || 'Kế toán'} đã xác nhận.` : `đang tính ${q.tl_nghi}% như ngày nghỉ. Chờ kế toán xác nhận mức ${q.tl_le}%.`}</p></li>
        <li><b>Hoa hồng, thưởng</b><p>Kế toán nhập từng khoản theo tháng. Có tính thuế, không đóng bảo hiểm.</p></li>
        <li><b>Trừ bảo hiểm ${pt(q.xh + q.yt + q.tn)}</b><p>Xã hội ${pt(q.xh)}, y tế ${pt(q.yt)}, thất nghiệp ${pt(q.tn)} trên lương đóng bảo hiểm. Công ty đóng thêm ${pt(q.dn_xh + q.dn_yt + q.dn_tn)} và ${pt(q.kpcd)} công đoàn. Không hưởng lương từ 14 ngày làm việc trong tháng thì tháng đó không đóng.</p></li>
        <li><b>Trừ thuế</b><p>Lấy thu nhập chịu thuế, trừ bảo hiểm, trừ ${tien(q.ban_than)} cho bản thân và ${tien(q.phu_thuoc)} mỗi người phụ thuộc. Phần còn lại tính theo bậc:</p>
          <ul>${b.map(([t, p], i) => html`<li>${t ? `${i ? `Trên ${b[i - 1][0] / 1e6} tới ` : 'Tới '}${t / 1e6} triệu` : `Trên ${b[i - 1][0] / 1e6} triệu`}: ${p}%</li>`)}</ul><p>Thử việc hoặc hợp đồng dưới 3 tháng: trừ thẳng 10% khi mỗi lần trả từ ${tien(q.vang_lai)}.</p></li>
        <li><b>Thực lĩnh</b><p>Tổng thu nhập trừ bảo hiểm, thuế, tiền đã tạm ứng và khoản trừ khác.</p></li></ol>
        <h3 class="nb-h3">Mỗi tháng làm theo thứ tự</h3><ol class="nl-cach"><li>Nhân sự xử lý đơn từ, ngày thiếu giờ rồi chốt công.</li><li>Kế toán nhập hoa hồng, thưởng, tạm ứng, xem lại rồi trình.</li><li>Giám đốc duyệt, hoặc trả lại kèm lý do.</li><li>Kế toán trả lương và ghi ngày trả. Nhân viên thấy phiếu lương ngay khi được duyệt.</li></ol>`,
    });
  };

  const O_QD = [['Người lao động đóng', [['xh', 'Bảo hiểm xã hội'], ['yt', 'Bảo hiểm y tế'], ['tn', 'Bảo hiểm thất nghiệp']]], ['Công ty đóng', [['dn_xh', 'Xã hội, tai nạn lao động'], ['dn_yt', 'Y tế'], ['dn_tn', 'Thất nghiệp'], ['kpcd', 'Kinh phí công đoàn']]],
    ['Mức trần', [['tran_xh', 'Lương đóng bảo hiểm tối đa'], ['toi_thieu_vung', 'Lương tối thiểu vùng']]], ['Thuế', [['ban_than', 'Giảm trừ bản thân'], ['phu_thuoc', 'Giảm trừ mỗi người phụ thuộc'], ['an_ca', 'Tiền ăn miễn thuế tối đa'], ['vang_lai', 'Trừ 10% khi trả từ']]],
    ['Làm thêm giờ', [['tl_thuong', 'Ngày thường'], ['tl_nghi', 'Ngày nghỉ'], ['tl_le', 'Ngày lễ']]]];
  /* Luật chưa áp dụng cho tới khi người sửa được mức đóng bấm xác nhận. Mức lấy từ ô Ngày lễ đang khai */
  const khoiLe = (l, q, sua) => html`<p class="nhac ${l.xac_nhan ? '' : 'vang'} tt-tren">${icon(l.xac_nhan ? 'xong' : 'canh')}<span><b>Làm thêm ngày lễ trùng ngày nghỉ tuần: ${l.xac_nhan ? 'đã xác nhận' : 'Chờ kế toán xác nhận'}.</b> ${l.xac_nhan ? `Tính ${q.tl_le}% như ngày lễ từ ${NS.chuThang(l.tu).toLowerCase()}. ${l.boi ? `${l.boi} xác nhận` : 'Xác nhận'} lúc ${fmt.gio(l.luc)}.` : `Đang tính ${q.tl_nghi}% như ngày nghỉ. Xác nhận rồi thì tính ${q.tl_le}% từ tháng bạn chọn, tháng đã duyệt lương giữ nguyên.`}</span></p>
    ${sua ? html`<button type="button" class="nut tt-tren" data-le-nghi>${l.xac_nhan ? 'Bỏ xác nhận' : `Xác nhận tính ${q.tl_le}%`}</button>` : ''}`;
  const hopQD = async t => {
    const D = await api.get(U + 'quy-dinh', { thang: t }), l = D.le_nghi, laPT = k => D.qd[k] <= 1000;
    const d = App.modal({
      tieuDe: 'Mức đóng, mức thuế', keo: true, rong: 'nl-keo', nut: 'Lưu mức mới', luu: D.sua ? async f => {
        const qd = Object.fromEntries(Object.keys(D.qd).map(k => [k, laPT(k) ? Number(String(f[k]).replace(',', '.')) : f[k]]));
        const r = await api.post(U + 'quy-dinh', { thang: f.thang, qd }); App.toast(r.doi ? 'Đã lưu mức mới' : 'Không có gì thay đổi'); App.lamMoi();
      } : undefined,
      than: html`<p class="mo">Đã điền sẵn theo luật đang áp dụng. Nhờ kế toán kiểm lại trước lần dùng đầu, nhất là lương tối thiểu vùng nơi công ty đặt trụ sở.</p>
        <div class="tt-tren">${o('Áp dụng từ tháng', html`<input type="month" name="thang" value="${t}">`, { goi: 'Các tháng trước giữ nguyên mức cũ' })}</div>
        ${O_QD.map(([ten, ds]) => html`<h3 class="nb-h3">${ten}</h3><div class="luoi">${ds.map(([k, n]) => o(n, laPT(k) ? html`<span class="nl-tien"><input name="${k}" inputmode="decimal" value="${String(D.qd[k]).replace('.', ',')}"><i>%</i></span>` : oTien(k, D.qd[k])))}</div>`)}${khoiLe(l, D.qd, D.sua)}`,
    });
    const xongLe = () => { d.dong(); App.lamMoi(); hopQD(t).catch(loi); };
    on(d, 'click', '[data-le-nghi]', async b => {
      if (!l.xac_nhan) return App.modal({
        tieuDe: `Tính ${D.qd.tl_le}% cho ngày lễ trùng ngày nghỉ`, rong: 'nho', nut: 'Xác nhận',
        than: html`${o('Áp dụng từ tháng', html`<input type="month" name="tu" value="${l.ap_tu}" min="${l.som_nhat}" max="${l.muon_nhat}" required>`, { bat: true, goi: `Chọn được từ ${NS.chuThang(l.som_nhat).toLowerCase()}. Tháng đã duyệt lương giữ nguyên` })}
          <p class="mo tt-tren">Bảng lương đã trình mà có người đổi số thì phải trình lại. Nhật ký ghi tên bạn và lúc bấm.</p>`,
        luu: async f => { if (!f.tu) throw new Error('Chọn tháng bắt đầu áp dụng'); const r = await api.post(U + 'le-nghi', { xac_nhan: true, tu: f.tu }); App.toast(r.doi ? `Đã xác nhận, tính từ ${NS.chuThang(r.tu).toLowerCase()}` : 'Mức này đã được xác nhận từ trước'); xongLe(); },
      });
      if (!await App.hoi('Bỏ xác nhận mức này?', { nut: 'Bỏ xác nhận', giaiThich: `Từ ${NS.chuThang(l.tu).toLowerCase()} trở lại tính ${D.qd.tl_nghi}% như ngày nghỉ.` })) return;
      App.lam(b, async () => { await api.post(U + 'le-nghi', { xac_nhan: false }); xongLe(); }, 'Đã bỏ xác nhận');
    });
    ganTien(d); if (!D.sua) $$('.than input', d).forEach(i => { i.disabled = true; });
  };

  /* ---------- Màn Bảng lương ---------- */
  const veMuc = (el, D, q) => ve(el, html`${D.thieu ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>${D.thieu} người chưa có mức lương. Bấm vào tên để nhập theo hợp đồng.</span></p>` : ''}
    <div class="bang the nl-bang">${phanTrang({ tong: D.tong, trang: +q.trang || 1, moi: soDong() })}<table><thead><tr><th>Nhân viên</th><th class="phai-chu">Lương tháng</th><th>Áp dụng từ</th><th>Bảo hiểm</th><th>Người phụ thuộc</th></tr></thead><tbody>${D.ds.map(({ nv, muc: m }) => html`<tr data-id="${nv.id}"><td class="dau-the"><button type="button" class="nb-ten">${NS.nguoi(nv)}</button></td>
      ${m ? html`<td class="phai-chu so" data-nhan="Lương"><b>${m.luong ? tien(m.luong) : 'Không nhận'}</b></td><td class="so" data-nhan="Từ">${fmt.ngay(m.tu)}</td><td data-nhan="Bảo hiểm">${m.bh ? 'Có đóng' : 'Không'}</td><td class="so" data-nhan="Phụ thuộc">${m.npt}</td>` : html`<td colspan="4" class="ca-dong"><span class="tt chu-y">Chưa nhập</span></td>`}</tr>`)}</tbody></table></div>`);

  /* Cột tháng chỉ vẽ khi có từ hai tháng đã duyệt liền kề, thiếu tháng thì không vẽ để khỏi so nhầm. */
  /* Đầu bảng lương: một số chính, tiền đi đâu, phòng nào bao nhiêu. Các phần của dải cộng lại đúng bằng tổng chi phí công ty */
  const hinhLuong = (D, q, tenPhong) => { const m = D.cong_tien, het = D.truoc || [], lien = het.filter((x, i) => x.thang === NS.congThang(D.thang, i - het.length)), tr = lien.length > 1 ? lien : [], n = D.co_luong, cu = lien.at(-1), cung = cu && cu.thuc_linh > 0 && D.cong_chot, doi = cung ? (m.thuc_linh / cu.thuc_linh - 1) * 100 : 0, th = t => `${t.slice(5)}/${t.slice(0, 4)}`;
    return Tam.luoi([Tam.tien({ ten: `Thực lĩnh ${tenPhong ? 'phòng ' + tenPhong : 'cả công ty'}`, so: tien(m.thuc_linh), phu: cung ? `${doi >= 0 ? 'tăng' : 'giảm'} ${Math.abs(doi).toLocaleString('vi-VN', { maximumFractionDigits: 1 })}% so với tháng trước` : '', cot: tr.length ? [...tr, { thang: D.thang, thuc_linh: m.thuc_linh }].map(x => ({ nhan: th(x.thang), so: Math.max(0, x.thuc_linh), chu: tien(x.thuc_linh) })) : [],
      duoi: [[BD.tienGon(m.tong), 'tổng thu nhập', tien(m.tong)], [BD.tienGon(m.chi_phi), 'tổng chi phí', `${tien(m.chi_phi)}. Tổng thu nhập cộng bảo hiểm và công đoàn phần công ty đóng`], n ? [BD.tienGon(m.thuc_linh / n), 'bình quân một người', `${n} người có lương`] : null].filter(Boolean) }),
    Tam.dai({ icon: 'tien', ten: 'Tiền công ty chi đi đâu', phu: tien(m.chi_phi), ds: [['Nhân viên nhận', m.thuc_linh, '#1f8f7a'], ['Bảo hiểm trừ vào lương', m.bh, '#7d68c4'], ['Thuế', m.thue, '#e2852a'], ['Tạm ứng, trừ khác', m.tam_ung + m.tru, '#b08a2e'], ['Công ty đóng thêm', m.bh_dn, '#2f62b5']].map(([ten, so_, mau]) => ({ ten, so: so_, chu: tien(so_), mau })) }),
    D.theo_phong?.length > 1 ? Tam.the({ icon: 'van_phong', ten: 'Chi phí theo phòng', phu: 'Bấm để lọc' }, NS.thanh(D.theo_phong.map(p => ({ khoa: p.id, ten: p.ten || 'Chưa xếp phòng', so: p.chi_phi, chu: BD.tienGon(p.chi_phi) })), { thuoc: 'data-loc-phong', dang: q.phong })) : '']); };

  App.page('bang-luong', {
    ten: 'Bảng lương', icon: 'tien',
    async render(el, q) {
      const c = await NS.chung(), trang = +q.trang || 1, D = await api.get(U + 'thang', { thang: q.thang, phong: q.phong, trang, moi: soDong() }), t = D.thang, du = D.duoc || {}, chot = D.chot, tr = D.trinh;
      const di = them => App.diToi('bang-luong', NS.sach({ ...q, trang: '', ...them })), thang = NS.chuThang(t).toLowerCase();
      const ph = NS.coPhong(c, false), coKiem = c.nv.some(n => n.kiem?.length), loc = ph.length > 1 ? chon('phong', ph, q.phong, { rong: 'Tất cả phòng', nhan: 'Phòng' }) : '';
      const buoc = [['Chốt công', D.cong_chot], ['Kế toán trình', !!chot || !!tr && !tr.tra_lai && !tr.lech], ['Giám đốc duyệt', !!chot], ['Trả lương', !!chot?.tra]], dang = buoc.findIndex(b => !b[1]);
      ve(el, html`<div class="dau"><h1>${D.chi_muc ? 'Mức lương' : 'Bảng lương'}</h1>${D.chi_muc ? loc : html`<div class="nhom-nut"><button type="button" class="nut nl-them" data-them-viec aria-label="Cách tính, mức đóng, tải Excel">${icon('menu')}</button><button type="button" class="nut nl-phu" data-cach>Cách tính</button>${du.qd ? html`<button type="button" class="nut nl-phu" data-qd>Mức đóng</button>` : ''}<a class="nut nl-phu" data-excel href="${U}excel?${new URLSearchParams(NS.sach({ thang: t, phong: q.phong })).toString()}" download title="${q.phong ? 'Tải đúng phòng đang lọc' : 'Tải bảng lương cả công ty'}">${icon('tai')}Tải Excel</a>
          ${du.mo ? html`<button type="button" class="nut" data-mo>Mở lại</button>` : ''}${du.tra_lai ? html`<button type="button" class="nut" data-tra-lai>Trả lại</button>` : ''}${du.trinh ? html`<button type="button" class="nut ${du.chot ? '' : 'chinh'}" data-trinh>Trình duyệt</button>` : ''}${du.chot ? html`<button type="button" class="nut chinh" data-chot>${icon('xong')}Duyệt lương</button>` : ''}${du.tra ? html`<button type="button" class="nut ${chot.tra ? '' : 'chinh'}" data-tra>${chot.tra ? 'Sửa ngày trả' : 'Ghi ngày trả'}</button>` : ''}</div>`}</div><div data-than></div>`);
      const than = $('[data-than]', el);
      if (D.chi_muc) veMuc(than, D, q);
      else ve(than, html`<div class="nl-tren">${NS.thanhThang(t, html`${loc}${NS.nutHinh('bang-luong')}`)}
        <ol class="nl-buoc">${buoc.map(([n, xong], i) => html`<li class="${xong ? 'xong' : i === dang ? 'dang' : ''}"><i>${xong ? icon('xong') : i + 1}</i>${n}${i === 3 && chot?.tra ? ` ${fmt.ngayNgan(chot.tra)}` : ''}</li>`)}</ol>${coKiem && q.phong ? html`<p class="mo nho-chu nl-kn">Người kiêm nhiệm được tính lương ở phòng chính, nên không có trong phòng đang lọc.</p>` : ''}</div>
        ${NS.khoiHinh('bang-luong', 'Tiền lương trong tháng', hinhLuong(D, q, q.phong && c.phong.find(p => p.id === +q.phong)?.ten))}
        ${tr?.tra_lai && !chot ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Giám đốc trả lại: ${tr.tra_lai}</span></p>` : tr?.lech && !chot ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>${tr.chua_dau ? 'Bảng này trình từ bản CRM cũ, chưa lưu dấu từng người nên không biết sau đó có đổi không. Kế toán xem lại rồi trình lại.' : `Bảng lương đã đổi sau khi trình${tr.so_doi ? `: ${tr.doi.join(', ')}${tr.so_doi > tr.doi.length ? ` và ${tr.so_doi - tr.doi.length} người nữa` : ''}` : ''}. Kế toán cần trình lại.`}</span></p>` : ''}
        ${!D.cong_chot ? html`<p class="nhac tt-duoi">${icon('lich')}<span>Đang tạm tính${t === D.nay.slice(0, 7) ? ' tới hôm nay, gồm cả ngày lễ và phép đã duyệt sắp tới,' : ''} vì công ${thang} chưa chốt. <a href="#bang-cong?tab=thang&amp;thang=${t}">Mở bảng công</a></span></p>` : ''}
        ${D.viec.length ? html`<div class="nhac vang tt-duoi nl-viec">${icon('canh')}<div><b>Cần xử lý trước khi trình</b>${D.viec.map(v => html`<button type="button" data-id="${v.nv}">${v.ten}: ${v.viec}</button>`)}</div></div>` : ''}
        ${D.chua_tinh?.length ? html`<div class="nhac vang tt-duoi nl-viec">${icon('canh')}<div><b>Có ngày làm chưa tính lương</b>${D.chua_tinh.map(v => html`<button type="button" data-id="${v.nv}">${v.ten}: ${v.cau}</button>`)}</div></div>` : ''}
        ${D.khong_tinh?.length ? html`<div class="nhac tt-duoi nl-viec">${icon('viec')}<div><b>Không tính lương tháng này</b>${D.khong_tinh.map(v => html`<button type="button" data-id="${v.nv}">${v.ten}: ${v.ly_do} (${v.boi} ghi)</button>`)}</div></div>` : ''}
        ${D.ds.length ? html`<div class="bang the nl-bang">${phanTrang({ tong: D.tong, trang, moi: soDong() })}<table><thead><tr><th>Nhân viên</th><th class="phai-chu">Công</th><th class="phai-chu">Lương theo công</th><th class="phai-chu">Phụ cấp</th><th class="phai-chu">Làm thêm</th><th class="phai-chu">Hoa hồng, thưởng</th><th class="phai-chu">Bảo hiểm</th><th class="phai-chu">Thuế</th><th class="phai-chu">Tạm ứng, trừ</th><th class="phai-chu">Thực lĩnh</th></tr></thead>
          <tbody>${D.ds.map(r => { const k = r.k, s = (n, v, am) => html`<td class="phai-chu so" ${v ? html`data-nhan="${n}"` : ''}>${v ? (am ? '−' : '') + fmt.so(v) : html`<span class="mo nl-khong">0</span>`}</td>`; return html`<tr data-id="${r.nv.id}"><td class="dau-the"><button type="button" class="nb-ten">${NS.nguoi(r.nv)}</button></td>
            ${k ? html`<td class="phai-chu so" data-nhan="Công">${cong(k.cong)}<span class="mo">/${cong(k.chuan)}</span></td>${s('Lương công', k.t_luong)}${s('Phụ cấp', k.t_pc)}${s('Làm thêm', k.t_them)}${s('Hoa hồng, thưởng', k.t_khoan)}${s('Bảo hiểm', k.bh, 1)}${s('Thuế', k.thue, 1)}${s('Tạm ứng, trừ', k.tam_ung + k.tru, 1)}<td class="phai-chu so goc-the"><b class="${k.thuc_linh < 0 ? 'qua-han' : ''}">${tien(k.thuc_linh)}</b>${r.canh_bao.length ? html`<small title="${r.canh_bao.join('. ')}">${r.canh_bao.length} lưu ý</small>` : ''}</td>` : html`<td colspan="9" class="ca-dong"><span class="tt chu-y">${r.thieu_cong ? 'Thiếu công' : r.roi_khoan ? 'Còn khoản chưa vào lương' : r.chan[0]}</span></td>`}</tr>`; })}</tbody></table></div>` : html`<div class="khoi">${trong('Tháng này chưa có ai trong bảng lương')}</div>`}`);
      NS.ganThang(el, x => di({ thang: x === D.nay.slice(0, 7) ? '' : x }));
      on(el, 'change', '[name=phong]', s => di({ phong: s.value })); NS.ganHinh(el); on(el, 'click', '[data-loc-phong]', b => di({ phong: b.dataset.locPhong === q.phong ? '' : b.dataset.locPhong }));
      on(el, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => (q.trang ? di({}) : App.lamMoi()));
      on(el, 'click', '[data-id]', b => hopNguoi(+b.dataset.id, t).catch(loi));
      on(el, 'click', '[data-them-viec]', b => App.menu(b, [['data-cach', 'Cách tính lương', 'viec'], ['data-qd', 'Mức đóng, mức thuế', 'khoa'], ['data-excel', 'Tải Excel', 'tai']].map(([k, ten, i]) => { const n = $(`[${k}]`, el); return n && { ten, icon: i, lam: () => n.click() }; })));
      on(el, 'click', '[data-cach]', () => hopCach().catch(loi));
      on(el, 'click', '[data-qd]', () => hopQD(t).catch(loi));
      const sot = D.chua_tinh || [], nhacSot = sot.length ? html`<p class="nhac vang tt-tren">${icon('canh')}<span>${sot.length} người có ngày làm chưa tính lương: ${sot.slice(0, 5).map(v => `${v.ten} ${v.ngay} ngày`).join(', ')}${sot.length > 5 ? ` và ${sot.length - 5} người nữa` : ''}. Cần tính thì mở chốt công rồi chốt lại.</span></p>` : '';
      const hoi = (ten, tieuDe, giai, nut, xong) => App.modal({ tieuDe, rong: 'nho', nut, than: html`<p class="nl-lon so">${tien(D.tong_ct)}</p><p class="mo">${giai}</p>${nhacSot}`, luu: async () => { await api.post(U + ten, { thang: t, tong: D.tong_ct, dau: D.dau }); App.toast(xong); App.lamMoi(); NS.dem(); } });
      on(el, 'click', '[data-trinh]', () => hoi('trinh', `Trình lương ${thang}?`, 'Tổng thực lĩnh cả công ty. Giám đốc sẽ thấy và duyệt. Nếu sửa số của bất kỳ ai sau khi trình thì phải trình lại.', 'Trình duyệt', 'Đã trình Giám đốc'));
      on(el, 'click', '[data-chot]', () => hoi('chot', `Duyệt lương ${thang}?`, `Tổng thực lĩnh cả công ty.${tr && !tr.tra_lai && !tr.lech ? ` ${tr.boi} trình lúc ${fmt.gio(tr.luc)}.` : ' Kế toán chưa trình bảng này.'} Duyệt xong số liệu được khóa và nhân viên xem được phiếu lương của mình.`, 'Duyệt lương', 'Đã duyệt lương'));
      on(el, 'click', '[data-tra-lai]', () => lyDo('Trả lại cho Kế toán?', 'Trả lại', 'Kế toán sẽ thấy lý do và trình lại sau khi sửa.', 'tra-lai', t, 'Đã trả lại'));
      on(el, 'click', '[data-mo]', () => lyDo(`Mở lại lương ${thang}?`, 'Mở lại', 'Phiếu lương tạm ẩn với nhân viên cho tới khi duyệt lại. Bản đã duyệt vẫn được cất để đối chiếu.', 'mo-chot', t, 'Đã mở lại bảng lương'));
      on(el, 'click', '[data-tra]', () => App.modal({ tieuDe: 'Ngày trả lương', rong: 'nho', nut: 'Lưu', than: html`<p class="mo">Phần mềm chỉ ghi nhận, không chuyển tiền.</p><div class="tt-tren">${o('Đã trả ngày', html`<input type="date" name="ngay" value="${chot.tra || D.nay}" max="${D.nay}">`, { goi: 'Để trống là bỏ đánh dấu' })}</div>`, luu: async f => { await api.post(U + 'tra', { thang: t, ...f }); App.toast('Đã lưu'); App.lamMoi(); } }));
    },
  });

  /* ---------- Phiếu lương của tôi ---------- */
  App.page('phieu-luong', {
    ten: 'Phiếu lương', icon: 'tien',
    async render(el, q) {
      const D = await api.get(U + 'toi', { thang: q.thang }), p = D.phieu, k = p?.dong.k;
      ve(el, html`<div class="dau"><h1>Phiếu lương</h1>${p && D.thang.length > 1 ? chon('thang', D.thang.map(x => [x.thang, NS.chuThang(x.thang)]), p.thang, { nhan: 'Tháng' }) : ''}</div>${p ? html`<div class="nl-cua-toi"><div>
        ${oSo({ ten: `Thực lĩnh ${NS.chuThang(p.thang).toLowerCase()}`, so: tien(k.thuc_linh), chinh: true, phu: p.tra ? html`<span class="tt tot">Đã trả ${fmt.ngay(p.tra)}</span>` : html`<span class="tt moi">Đã duyệt, chờ trả</span>` })}
        <section class="khoi nl-chia"><h2>Từ tổng thu nhập ${tien(k.tong)}</h2>${BD.ty([{ ten: 'Thực lĩnh', so: k.thuc_linh, mau: 'var(--m3)' }, { ten: 'Bảo hiểm', so: k.bh.tong, mau: 'var(--m4)' }, { ten: 'Thuế', so: k.thue, mau: 'var(--m5)' }, { ten: 'Tạm ứng, trừ khác', so: k.khoan.reduce((a, x) => a + (x.dau < 0 ? x.tien : 0), 0), mau: 'var(--m2)' }], { dang: 'tien' })}</section></div>
        <section class="khoi">${phieu(k, p.qd)}<p class="mo nho-chu tt-tren">Thấy chưa đúng thì báo Kế toán, kèm tên dòng cần xem lại.</p></section></div>`
        : html`<div class="khoi">${trong('Chưa có phiếu lương', 'Phiếu hiện ở đây khi Giám đốc duyệt bảng lương của tháng.')}</div>`}`);
      on(el, 'change', '[name=thang]', s => App.diToi('phieu-luong', { thang: s.value }));
    },
  });

  /* ---------- Vai nào làm gì: mở từ màn Tài khoản ---------- */
  const VAI = ['Chủ hệ thống', 'Giám đốc', 'Kế toán', 'Nhân sự', 'Trưởng phòng', 'Nhân viên'];
  const QUYEN = [
    ['Tổng quan các dự án', 'Mọi dự án', 'Dự án được giao', 'Dự án được giao', '', '', ''],
    ['Bảng công, đơn từ', 'Toàn quyền', 'Xem hết', 'Xem hết', 'Sửa, chốt công', 'Duyệt đội mình', 'Của mình'],
    ['Hồ sơ nhân viên', 'Toàn quyền', '', '', 'Thêm, sửa', '', 'Của mình'],
    ['Mức lương từng người', 'Toàn quyền', 'Xem', 'Xem', 'Nhập, đổi', '', ''],
    ['Bảng lương tháng', 'Toàn quyền', 'Duyệt, trả lại', 'Tính, trình', '', '', 'Phiếu của mình'],
    ['Mức bảo hiểm, thuế', 'Toàn quyền', 'Xem', 'Sửa', '', '', ''],
    ['Tài khoản, vai trò', 'Toàn quyền', '', '', 'Nhân viên thường', '', ''],
    ['Dự án', 'Toàn quyền', '', '', '', '', ''],
    ['Nhật ký', 'Xem', '', '', 'Xem', '', '']];
  NS.bangVai = () => App.modal({ tieuDe: 'Vai nào làm gì', rong: 'nl-vai', than: html`<div class="nl-cuon"><table><thead><tr><th>Việc</th>${VAI.map(v => html`<th>${v}</th>`)}</tr></thead><tbody>${QUYEN.map(([v, ...ds]) => html`<tr><th scope="row">${v}</th>${ds.map(x => html`<td class="${x ? '' : 'mo'}">${x || 'Không'}</td>`)}</tr>`)}</tbody></table></div>
    <p class="mo nho-chu tt-tren">Không ai tự sửa công, duyệt đơn hay nhập lương của chính mình, trừ Chủ hệ thống. Trưởng phòng là người được đặt làm quản lý trong hồ sơ, không phải một vai tài khoản. Vai trong từng dự án (Sale, Marketing...) đặt riêng ở từng người.</p>` });
})();

'use strict';
/* Quảng cáo: hiệu quả, kế hoạch camp, chi theo ngày. Khách, đơn, doanh thu lấy từ CRM nên không có ô nhập tay */
(() => {
  const { nen, oLink, soi, sach, napSheet, nutChan, chia } = Mkt, MAN = 'mkt-quang-cao';
  const MAU = { 'Đang chạy': 'tot', 'Đang chuẩn bị': 'chu-y', 'Tạm dừng': 'moi' }, nhan = t => html`<span class="tt ${MAU[t] || ''}">${t}</span>`;
  const MAU_Y = { 'Tăng': 'tot', 'Giữ': 'dang', 'Giảm': 'chu-y', 'Tắt': 'xau' };
  /* ROAS so với mức hòa vốn: vạch đứng là hòa vốn, qua vạch là có lãi */
  const thuoc = g => { if (g.roas == null || !g.hoa_von) return ''; const max = Math.max(g.roas, g.hoa_von * 1.6), p = n => (n / max * 100).toFixed(1); return html`<span class="mk-thuoc" title="Vạch đứng là mức hòa vốn ${he(g.hoa_von)}"><i class="${g.roas >= g.hoa_von ? 'xong' : 'lo'}" style="width:${p(g.roas)}%"></i><em style="left:${p(g.hoa_von)}%"></em></span>`; };
  const he = n => n == null ? '–' : n.toLocaleString('vi-VN', { maximumFractionDigits: 2 }), tien = n => n == null ? '–' : fmt.tien(n);
  const oTien = (name, v = '', nhan_ = '') => html`<input class="o-tien so" name="${name}" inputmode="numeric" autocomplete="off" value="${v === '' || v == null ? '' : fmt.so(v)}" placeholder="0" ${nhan_ ? html`aria-label="${nhan_}"` : ''}>`;
  const ganTien = d => d.addEventListener('input', e => { const i = e.target; if (!i.classList.contains('o-tien')) return; const s = i.value.replace(/\D/g, '').slice(0, 11); i.value = s ? fmt.so(+s) : ''; });

  /* ---------- Kế hoạch một camp ---------- */
  const NHOM = [['Quản lý', 'Sản phẩm, ngân sách'], ['Content', 'Hook, nội dung'], ['Media', 'Video'], ['Landing', 'Trang đích, pixel'], ['Quảng cáo', 'Tài khoản, đối tượng']];
  const suaCamp = async (c = null) => {
    let kh; try { kh = await api.get('/api/mkt/camp/khung'); } catch (e) { return App.toast(e.message, 'loi'); }
    const v = c?.o || {}, goiY = k => html`<datalist id="mk-g-${k}">${(kh.goi[k] || []).map(x => html`<option value="${x}"></option>`)}</datalist>`;
    const chu = (k, them = {}) => html`<input name="${k}" value="${v[k] || ''}" ${kh.goi[k] ? html`list="mk-g-${k}"` : ''} placeholder="${them.mau || ''}">${kh.goi[k] ? goiY(k) : ''}`;
    const url = k => html`<input type="url" name="${k}" inputmode="url" autocomplete="off" value="${v[k] || ''}" placeholder="https://...">`;
    const NOI = {
      'Quản lý': html`${o('Sản phẩm', chon('san_pham', App.meta.san_pham.map(s => [s.ma, s.ten || s.ma]), v.san_pham, { rong: 'Chọn sản phẩm' }), { bat: true })}${o('Mục tiêu', chon('muc_tieu', kh.muc_tieu, v.muc_tieu, { rong: 'Chọn mục tiêu' }), { bat: true })}
        ${o('Ngân sách mỗi ngày', oTien('ngan_sach', v.ngan_sach || ''), { bat: true })}${o('Ngày bắt đầu', oNgay('bat_dau', v.bat_dau || ''), { bat: true })}`,
      Content: html`${o('Hook, câu mở đầu', html`<input name="hook" value="${v.hook || ''}">`, { bat: true, ca: true })}${o('Nội dung quảng cáo', html`<textarea name="content" rows="5">${v.content || ''}</textarea>`, { bat: true, ca: true })}<p class="mk-soi ca" data-soi role="status" hidden></p>
        ${o('Nút bấm', chon('cta', ['Gửi tin nhắn', 'Mua ngay', 'Tìm hiểu thêm', 'Đăng ký', 'Gọi ngay'], v.cta, { rong: 'Chọn nút' }), { bat: true })}`,
      Media: html`${o('Link video trên Drive', url('video'), { bat: true, ca: true })}<label class="kiem ca"><input type="checkbox" name="khop_video" ${v.khop_video ? 'checked' : ''}><span>Đã xem video, chữ trong bài khớp với lời và hình trong video</span></label>`,
      Landing: html`${o('Trang đích', url('landing'), { bat: true, ca: true })}${o('Mã pixel', chu('pixel'), { bat: true })}`,
      'Quảng cáo': html`${o('Tài khoản quảng cáo', chu('tai_khoan'), { bat: true })}${o('Trang chạy', chu('page'), { bat: true })}
        <details class="ca mk-them" ${['khu_vuc', 'tuoi', 'gioi_tinh', 'so_thich', 'vi_tri', 'thiet_bi', 'nhom', 'quang_cao', 'loai_ngan_sach'].some(k => v[k]) ? 'open' : ''}><summary>Đối tượng, tên nhóm (không bắt buộc)</summary><div class="luoi">
          ${o('Loại ngân sách', chon('loai_ngan_sach', [['CBO', 'Chung cho cả camp (CBO)'], ['ABO', 'Riêng từng nhóm (ABO)']], v.loai_ngan_sach, { rong: 'Chưa chọn' }))}${o('Khu vực', chu('khu_vuc', { mau: 'Toàn quốc' }))}${o('Tuổi', chu('tuoi', { mau: '30 đến 55' }))}${o('Giới tính', chon('gioi_tinh', ['Tất cả', 'Nữ', 'Nam'], v.gioi_tinh, { rong: 'Chưa chọn' }))}
          ${o('Sở thích', chu('so_thich'), { ca: true })}${o('Vị trí hiện', chu('vi_tri', { mau: 'Tự động' }))}${o('Thiết bị', chu('thiet_bi', { mau: 'Tất cả' }))}${o('Tên nhóm quảng cáo', chu('nhom'))}${o('Tên quảng cáo', chu('quang_cao'))}</div></details>`,
    };
    const m = App.modal({
      tieuDe: c ? `${c.ma} ${c.ten}` : 'Lên camp mới', rong: 'rong', nut: 'Lưu', huongDan: 'mkt-quang-cao.camp',
      than: html`<div class="luoi">${o('Tên camp', html`<input name="ten" value="${c?.ten || ''}" maxlength="200">`, { bat: true })}${o('Chạy ở đâu', chon('nen', Object.entries(kh.nen).filter(([k]) => k !== 'khac'), c?.nen || 'facebook'))}</div>
        <div class="mk-thieu" data-thieu></div>
        ${NHOM.map(([p, t]) => html`<details class="mk-nhom" data-p="${p}"><summary><b>${p}</b><span class="mo">${t}</span><i data-tt></i></summary><div class="luoi">${NOI[p]}</div></details>`)}
        <details class="mk-nhom"><summary><b>Gắn khách về camp</b><span class="mo">UTM, tên khác, ghi chú</span></summary><div class="luoi"><p class="ca mo">Sale ghi mã <b>${c?.ma || 'camp'}</b> vào ô Chiến dịch của khách là CRM tự tính khách, đơn cho camp này.</p>
          ${o('UTM campaign', html`<input name="utm" value="${c?.utm || ''}">`, { goi: 'Có thì điền, để trống cũng được' })}${o('Tên khác Sale hay ghi', html`<textarea name="khop" rows="2" placeholder="Mỗi dòng một tên">${(c?.khop || []).join('\n')}</textarea>`)}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2">${v.ghi_chu || ''}</textarea>`, { ca: true })}</div></details>`,
      luu: async f => {
        const { ten, nen: n, utm, khop, ...o_ } = f, kq = await api.post('/api/mkt/camp/luu', { id: c?.id, ban: c?.ban, ten, nen: n, utm, khop: khop.split('\n'), o: o_, da_xem_lai: daXem });
        App.toast(kq.xem_lai ? 'Đã lưu. Video hoặc chữ vừa đổi, cần xem lại cho khớp' : kq.thieu.length ? `Đã lưu ${kq.ma}, còn thiếu ${kq.thieu.length} mục` : `Đã lưu ${kq.ma}, đủ thông tin để chạy`); App.lamMoi();
      },
    });
    let daXem = false; ganTien(m);
    /* Đổi video hoặc chữ thì bỏ dấu "đã khớp", phải tích lại */
    m.addEventListener('input', e => { if (['video', 'hook', 'content'].includes(e.target.name)) { const k = $('[name=khop_video]', m); if (k.checked) k.checked = false; daXem = false; } });
    on(m, 'change', '[name=khop_video]', i => { daXem = i.checked; });
    const kiem = () => {
      const f = App.form($('form', m)), web = kh.can_pixel.includes(f.muc_tieu), co = kh.o.filter(x => (x.bat === true || x.bat === 'web' && web) && !f[x.khoa]).map(x => [x.phong, x.ten]);
      const vp = soi(kh.soi, f.hook + '\n' + f.content, '', false), p = $('[data-soi]', m); p.hidden = !vp.length; p.textContent = vp.length ? 'Cần sửa: ' + vp.join('. ') : ''; if (vp.length) co.push(['Content', 'sửa câu cấm']);
      const theo = {}; for (const [a, b] of co) (theo[a] ||= []).push(b);
      ve($('[data-thieu]', m), co.length ? html`<div class="nhac vang">${icon('canh')}<span><b>Còn thiếu ${co.length} mục.</b> ${Object.entries(theo).map(([a, b]) => html`<span class="mk-ai"><b>${a}:</b> ${b.join(', ')}</span> `)}</span></div>` : html`<div class="nhac mk-du">${icon('xong')}<span>Đủ thông tin để chạy</span></div>`);
      for (const n of $$('[data-p]', m)) { const t = theo[n.dataset.p]?.length || 0; n.hidden = n.dataset.p === 'Landing' && !web; const i = $('[data-tt]', n); i.textContent = t ? `Còn ${t}` : 'Đủ'; i.className = 'tt ' + (t ? 'chu-y' : 'tot'); }
    };
    kiem(); ($$('[data-p]:not([hidden])', m).find(n => $('[data-tt]', n).classList.contains('chu-y')) || $('[data-p]', m)).open = true;
    m.addEventListener('input', tre(kiem, 200)); m.addEventListener('change', kiem);
    if (c) nutChan(m, 'Xóa', async n => { if (await App.hoi('Xóa camp này?', { nut: 'Xóa', nguy: true, giaiThich: 'Chỉ xóa được camp chưa có chi phí.' })) App.lam(n, async () => { await api.post('/api/mkt/camp/xoa', { id: c.id }); m.dong(); App.lamMoi(); }, 'Đã xóa'); }, 'phu');
  };
  const doiTT = (nut, c) => App.menu(nut, ['Đang chuẩn bị', 'Đang chạy', 'Tạm dừng', 'Đã kết thúc'].map(t => ({ ten: t, dang: t === c.trang_thai, icon: t === c.trang_thai ? 'xong' : 'phai', lam: () => App.lam(null, async () => { await api.post('/api/mkt/camp/tt', { id: c.id, tt: t }); App.lamMoi(); }, 'Đã đổi trạng thái') })));

  /* ---------- Chi theo ngày, gắn chiến dịch ---------- */
  const nhapChi = async (ngay = homNay()) => {
    let d; try { d = await api.get('/api/mkt/chi/ngay', { ngay }); } catch (e) { return App.toast(e.message, 'loi'); }
    const bang = () => d.ds.length ? html`<div class="mk-chi">${d.ds.map(c => html`<label>${nen(c.nen)}<span><b>${c.ma}</b> ${c.ten}${c.nguon === 'sheet' ? html`<small class="mo">Lấy từ Sheet</small>` : ''}${c.da_co ? html`<small class="mo">Đã có người khác nhập</small>` : ''}</span>${c.da_co ? '' : oTien('chi_' + c.id, c.chi, 'Chi của ' + c.ten)}</label>`)}</div>` : trong('Chưa có camp nào đang chạy', 'Lên camp và chuyển sang Đang chạy trước, rồi nhập chi phí từng ngày.', html`<button type="button" class="nut chinh" data-len-camp>Lên camp mới</button>`);
    const m = App.modal({
      tieuDe: 'Nhập chi phí', nut: 'Lưu', huongDan: 'mkt-quang-cao.chi', than: html`${o('Ngày', oNgay('ngay', ngay, { max: homNay() }))}<div data-bang>${bang()}</div>`,
      luu: async f => {
        if (f.ngay !== d.ngay) throw new Error(f.ngay ? 'Đang tải số của ngày vừa chọn, chờ một chút rồi lưu' : 'Chọn ngày');
        const ds = d.ds.filter(c => !c.da_co).map(c => { const i = $(`[name=chi_${c.id}]`, m).value.replace(/\D/g, ''); return { camp_id: c.id, chi: i === '' ? null : +i, cu: c.chi }; }).filter(x => x.chi !== x.cu);
        if (!ds.length) throw new Error('Chưa có số nào thay đổi');
        await api.post('/api/mkt/chi/luu', { ngay: d.ngay, ds: ds.map(({ camp_id, chi }) => ({ camp_id, chi })) }); App.toast('Đã lưu chi phí ngày ' + fmt.ngay(d.ngay)); App.lamMoi();
      },
    });
    /* Không có camp thì không có gì để lưu: thay bằng lối lên camp */
    const veLuu = () => { $('footer .chinh', m).hidden = !d.ds.some(c => !c.da_co); }; veLuu();
    on(m, 'click', '[data-len-camp]', () => { m.dong(); suaCamp(); });
    ganTien(m);
    /* Tải hỏng thì ô ngày về ngày đang có số, để tiền không bao giờ ghi sang ngày khác ngày trên ô */
    let luot = 0;
    on(m, 'change', '[name=ngay]', async i => {
      if (!i.value) return; const l = ++luot;
      try { const x = await App.nap($('[data-bang]', m), () => api.get('/api/mkt/chi/ngay', { ngay: i.value })); if (l !== luot) return; d = x; ve($('[data-bang]', m), bang()); veLuu(); }
      catch (e) { if (l !== luot) return; i.value = d.ngay; i.dispatchEvent(new Event('input', { bubbles: true })); App.toast(e.message, 'loi'); }
    });
  };
  const ganCamp = async cd => {
    const { ds } = await api.get('/api/mkt/camp', { moi: 100 }).catch(e => { App.toast(e.message, 'loi'); return { ds: [] }; });
    if (!ds.length) return App.toast('Chưa có camp nào để gắn', 'loi');
    App.modal({ tieuDe: 'Gắn vào camp', rong: 'nho', nut: 'Gắn', huongDan: 'mkt-quang-cao', than: html`<p class="mk-duoi">Khách, đơn ghi chiến dịch <b>${cd}</b> sẽ được tính cho camp:</p>${chon('id', ds.map(c => [c.id, `${c.ma} ${c.ten}`]), '', { rong: 'Chọn camp', nhan: 'Camp' })}`,
      luu: async f => { if (!f.id) throw new Error('Chọn camp'); await api.post('/api/mkt/camp/gan', { id: +f.id, chien_dich: cd }); App.toast('Đã gắn'); App.lamMoi(); } });
  };

  /* ---------- Các phần của màn ---------- */
  const TT_CAMP = { 'Đang chuẩn bị': ['sua', 'vang'], 'Đang chạy': ['loa', 'la'], 'Tạm dừng': ['dong_ho', 'xam'], 'Đã kết thúc': ['xong', 'xanh'] };
  const NEN_LAM = { 'Tăng': ['len', 'la'], 'Giữ': ['xong', 'xanh'], 'Giảm': ['xuong', 'vang'], 'Tắt': ['dong', 'do'], 'Chưa đủ số liệu': ['dong_ho', 'xam'] };
  const cotNgay = (ds, k) => (ds || []).slice(-31).map(x => ({ nhan: fmt.ngayNgan(x.ngay), so: x[k], chu: fmt.tien(x[k]) })), gon = n => n == null ? '–' : BD.tienGon(n);
  /* Ba tấm đầu tab Hiệu quả: doanh thu so chi, ROAS so hòa vốn, khách tới từ camp nào. Không có quyền xem tiền thì chỉ còn tấm khách */
  const tamHQ = d => {
    const t = d.tong, tk = d.co_tien, lo = t.loi_nhuan, khach = d.camp.filter(c => c.khach).sort((x, y) => y.khach - x.khach);
    const cao = t.roas != null && t.hoa_von ? t.roas >= t.hoa_von : null, max = Math.max(t.roas || 0, (t.hoa_von || 0) * 1.6) || 1, p = n => (n / max * 100).toFixed(1);
    return Tam.luoi([
      tk && Tam.tien({ icon: 'tien', ten: 'Doanh thu từ quảng cáo', so: tien(t.doanh_thu), phu: t.mua_lai ? `Mua lại ${gon(t.mua_lai)}` : '', cot: cotNgay(d.theo_ngay, 'doanh_thu'), duoi: [[gon(t.chi), 'chi quảng cáo', tien(t.chi)], [gon(t.gia_khach), 'chi mỗi khách mới', tien(t.gia_khach)], [lo == null ? 'Chưa tính được' : gon(lo), lo == null ? `lợi nhuận, thiếu ${fmt.so(t.don_thieu)} đơn` : lo < 0 ? 'lợi nhuận, đang lỗ' : 'lợi nhuận', 'Sau giá vốn và quảng cáo']] }),
      tk && t.roas != null && Tam.the({ icon: 'dich', ten: 'ROAS so với hòa vốn', nut: cao == null ? '' : html`<span class="tt ${cao ? 'tot' : 'xau'}">${cao ? 'Đang lãi' : 'Đang lỗ'}</span>` }, html`<div class="mk-roas"><p><b class="so ${cao == null ? '' : cao ? 'mk-lai' : 'qua-han'}">${he(t.roas)}</b><span>1 đồng quảng cáo ra ${he(t.roas)} đồng</span></p>
        ${t.hoa_von ? html`<div class="mk-roas-thuoc" aria-hidden="true"><i class="${cao ? 'xong' : 'lo'}" style="width:${p(t.roas)}%"></i><em style="left:${p(t.hoa_von)}%"></em></div><p class="mk-roas-moc" style="--v:${p(t.hoa_von)}%"><span>Hòa vốn ${he(t.hoa_von)}</span></p>` : html`<p class="mo">Chưa có mức hòa vốn, cần đủ giá vốn.</p>`}
        ${t.chua_giao ? html`<p class="mo">${fmt.so(t.chua_giao)} đơn chưa giao xong, còn có thể bị hoàn.</p>` : ''}</div>`),
      khach.length || t.don ? Tam.dai({ icon: 'khach', ten: 'Khách tới từ camp nào', phu: `${fmt.so(t.khach)} khách, ${fmt.so(t.don)} đơn`, nhieu: 5, ds: khach.map((c, i) => ({ khoa: c.id, ten: c.ten, so: c.khach, chu: fmt.so(c.khach), giai: c.ten, mau: Tam.MAU[Math.min(i, 7)] })) }) : '',
    ]);
  };
  /* Năm phần của một camp: xanh là đủ, vàng là còn thiếu */
  const phan = theo => html`<div class="mk-tien-do">${chia(NHOM.map(([p]) => [1, theo[p] ? 'duyet' : 'xong']))}<small class="so">${NHOM.length - NHOM.filter(([p]) => theo[p]).length}/${NHOM.length} phần đã đủ</small></div>`;
  const veHieuQua = (host, d, k, kieu, y0) => {
    const t = d.tong, tk = d.co_tien, c = d.tong_chua, co = d.camp.some(x => x.chi || x.khach || x.don) || t.don || c.khach || c.don;
    if (!co) return ve(host, html`<div class="khoi">${trong('Kỳ này chưa có chi phí, khách hay đơn từ quảng cáo', d.co_camp ? '' : 'Bắt đầu bằng việc lên camp đầu tiên ở tab Kế hoạch.', k === 'thang' ? '' : html`<button type="button" class="nut" data-sang-thang>Xem tháng này</button>`)}</div>`);
    const thieu = tk ? t.thieu_gia_von : [];
    const theoUtm = kieu === 'camp' && App.meta.du_an.ket_noi?.pancake, PHU_COT = theoUtm ? { 'Khách': 'theo hồ sơ', 'Đơn': 'theo UTM' } : {};
    const cot = tk ? ['Chi', 'Khách', 'Đơn', 'Doanh thu', 'Giá 1 khách', 'ROAS', 'Lợi nhuận'] : ['Khách', 'Đơn'];
    const o_ = (g, ten) => html`<tr><td class="dau-the mk-ten">${ten}</td>${tk ? html`<td class="phai-chu so" data-nhan="Chi">${tien(g.chi)}</td>` : ''}<td class="phai-chu so" data-nhan="Khách">${fmt.so(g.khach)}</td><td class="phai-chu so" data-nhan="Đơn">${fmt.so(g.don)}</td>
      ${tk ? html`<td class="phai-chu so" data-nhan="Doanh thu">${tien(g.doanh_thu)}</td><td class="phai-chu so" data-nhan="Giá 1 khách">${g.khach_lech ? html`<span class="mo" title="Phần lớn đơn gắn camp theo UTM, hồ sơ khách không ghi camp này, nên chia chi cho số khách sẽ sai">–</span>` : tien(g.gia_khach)}</td><td class="phai-chu so" data-nhan="ROAS"><b class="${g.roas != null && g.hoa_von ? g.roas >= g.hoa_von ? 'mk-lai' : 'qua-han' : ''}">${he(g.roas)}</b>${thuoc(g)}</td><td class="phai-chu so" data-nhan="Lợi nhuận">${g.loi_nhuan == null ? html`<span class="mo" title="${fmt.so(g.don_thieu)} đơn, ${tien(g.tien_thieu)} thiếu món, có món chưa nối mã hoặc chưa có giá vốn nên chưa tính được lãi">Thiếu ${fmt.so(g.don_thieu)} đơn</span>` : html`<b class="${g.loi_nhuan < 0 ? 'qua-han' : 'mk-lai'}">${tien(g.loi_nhuan)}</b>`}</td>` : ''}
      ${tk && kieu === 'camp' ? html`<td class="ca-dong mk-goi"><span class="tt ${MAU_Y[g.goi_y] || ''}">${g.goi_y}</span><small>${g.ly_do}</small></td>` : ''}</tr>`;
    const viec = tk && kieu === 'camp' ? Object.keys(NEN_LAM).map(v => [v, d.camp.filter(x => x.goi_y === v)]).filter(x => x[1].length) : [], y = viec.some(x => x[0] === y0) ? y0 : '';
    ve(host, html`<div class="mk-tam">${tamHQ(d)}</div>
      ${thieu.length ? html`<div class="nhac vang mk-nhac">${icon('canh')}<span><b>Chưa tính được lợi nhuận: ${fmt.so(t.don_thieu)} đơn, ${tien(t.tien_thieu)} thiếu món hoặc thiếu giá vốn.</b> Còn thiếu: ${thieu.join(', ')}. Nối món với sản phẩm hoặc khai giá vốn ở phần Sản phẩm.${t.tien_thieu < t.doanh_thu ? ` Riêng các đơn đủ giá vốn lãi gộp ${tien(t.lai_gop_du)}, chưa trừ tiền quảng cáo.` : ''}</span></div>` : ''}
      ${tk && t.chi === 0 && t.don ? html`<div class="nhac vang mk-nhac">${icon('canh')}<span>Kỳ này chưa nhập chi phí nên chưa có ROAS, và lợi nhuận chưa trừ tiền quảng cáo.</span></div>` : ''}
      ${tk && t.chi && d.ngay_co_chi < d.so_ngay ? html`<div class="nhac vang mk-nhac">${icon('canh')}<span>Kỳ này mới có chi phí của ${d.ngay_co_chi} trên ${d.so_ngay} ngày. Ngày có chạy mà chưa nhập thì ROAS và lợi nhuận đang cao hơn thật. <a href="#mkt-quang-cao?tab=chi">Xem chi theo ngày</a></span></div>` : ''}
      ${c.khach || c.don ? html`<div class="nhac vang mk-nhac">${icon('canh')}<span><b>Chưa gắn được camp:</b> ${fmt.so(c.khach)} khách, ${fmt.so(c.don)} đơn${tk ? ', ' + tien(c.doanh_thu) : ''}. Phần này chưa cộng vào các số ở trên. <a href="#mk-chua" data-toi-chua>Xem và gắn</a></span></div>` : ''}
      <section class="khoi"><div class="khoi-dau"><h2>${kieu === 'camp' ? 'Từng camp' : 'Từng kênh'}</h2><div class="tab" role="group" aria-label="Xem theo">${[['camp', 'Theo camp'], ['kenh', 'Theo kênh']].map(([i, x]) => html`<button type="button" data-kieu="${i}" aria-pressed="${String(i === kieu)}">${x}</button>`)}</div></div>
        <p class="mo mk-duoi">${kieu === 'kenh' ? 'Tính theo ô Nguồn của khách, gồm cả khách chưa gắn camp và khách tự tìm tới.' : App.meta.du_an.ket_noi?.pancake ? 'Đơn được gán cho camp theo UTM trên đơn POS Cake, đơn không có UTM thì theo nguồn và chiến dịch ghi ở hồ sơ khách, như mục Phân tích. Khách gán theo hồ sơ khách.' : 'Khách, đơn được gán cho camp theo nguồn và chiến dịch ghi ở hồ sơ khách.'}</p>${viec.length > 1 ? html`<div class="mk-viec-camp">${Tam.nhom({ thuoc: 'data-y', dang: y, nhan: 'Lọc camp theo việc nên làm', ds: [{ khoa: '', ten: 'Tất cả camp', so: d.camp.length, phu: `Chi ${gon(t.chi)}`, icon: 'loa', mau: 'troi' }, ...viec.map(([v, l]) => ({ khoa: v, ten: v === 'Chưa đủ số liệu' ? 'Chưa đủ số' : 'Nên ' + v.toLowerCase(), so: l.length, phu: `Chi ${gon(l.reduce((s, x) => s + x.chi, 0))}`, icon: NEN_LAM[v][0], mau: NEN_LAM[v][1] }))] })}</div>` : ''}<div data-bang></div></section>
      ${d.chua_gan.length ? html`<section class="khoi" id="mk-chua"><div class="khoi-dau"><h2>Chưa gắn được camp ${dem(d.so_chua_gan)}</h2></div><p class="mo mk-duoi">Gắn một lần, từ đó khách, đơn ghi cùng tên chiến dịch được tính cho camp đã chọn.</p><div data-chua></div></section>` : ''}
      ${tk ? html`<p class="mo mk-chan-trang">Khách không từ quảng cáo: ${fmt.so(d.khac.khach)} khách, ${fmt.so(d.khac.don)} đơn, ${tien(d.khac.doanh_thu)}. Lợi nhuận và mức hòa vốn ở màn này chưa trừ phí trả hãng vận chuyển${App.meta.du_an.ket_noi?.pancake ? '. Phân tích và Lãi thật có trừ phí đó nên lãi thấp hơn' : ''}${t.phi_giao ? `; doanh thu đang gồm ${tien(t.phi_giao)} phí giao thu của khách` : ''}.</p>` : ''}`);
    const ds = kieu === 'camp' ? y ? d.camp.filter(x => x.goi_y === y) : d.camp : d.kenh;
    if (!ds.length) ve($('[data-bang]', host), html`<p class="mo">${d.co_camp ? 'Kỳ này các camp chưa có số liệu.' : 'Chưa có camp nào. Sang tab Kế hoạch để lên camp.'}</p>`);
    else App.chiaTrang($('[data-bang]', host), ds, m => html`<div class="bang the mk-hq"><table><thead><tr><th>${kieu === 'camp' ? 'Camp' : 'Kênh'}</th>${cot.map(x => html`<th class="phai-chu">${x}${PHU_COT[x] ? html`<small> ${PHU_COT[x]}</small>` : ''}</th>`)}${tk && kieu === 'camp' ? html`<th>Nên làm</th>` : ''}</tr></thead><tbody>${m.map(g => o_(g, kieu === 'camp' ? html`<div class="co-dd">${nen(g.nen)}<div><b>${g.ten}</b><small>${g.ma}, ${g.trang_thai.toLowerCase()}</small></div></div>` : html`<div class="co-dd">${nen(g.nen)}<b>${Mkt.NEN[g.nen]?.[1] || g.nen}</b></div>`))}</tbody></table></div>`);
    if (d.chua_gan.length) App.chiaTrang($('[data-chua]', host), d.chua_gan, m => html`<div class="bang the"><table><thead><tr><th>${App.meta.du_an.ket_noi?.pancake ? 'UTM trên đơn, hoặc chiến dịch ở hồ sơ khách' : 'Chiến dịch ghi ở hồ sơ khách'}</th><th>Nguồn</th><th class="phai-chu">Khách</th><th class="phai-chu">Đơn</th>${tk ? html`<th class="phai-chu">Doanh thu</th>` : ''}<th></th></tr></thead><tbody>${m.map(g => html`<tr><td class="dau-the mk-ten"><b>${g.chien_dich || 'Không ghi chiến dịch'}</b></td><td data-nhan="Nguồn">${g.nguon || 'Chưa rõ'}</td><td class="phai-chu so" data-nhan="Khách">${fmt.so(g.khach)}</td><td class="phai-chu so" data-nhan="Đơn">${fmt.so(g.don)}</td>${tk ? html`<td class="phai-chu so" data-nhan="Doanh thu">${tien(g.doanh_thu)}</td>` : ''}
      <td class="ca-dong">${g.chien_dich ? App.co('ghi') ? html`<button type="button" class="nut be" data-gan="${g.chien_dich}">Gắn vào camp</button>` : '' : html`<small class="mo">Nhắc Sale ghi mã camp vào ô Chiến dịch</small>`}</td></tr>`)}</tbody></table></div>`);
  };
  const veKeHoach = (host, d, q, sua) => ve(host, html`${Tam.nhom({ thuoc: 'data-loc-tt', dang: q.tt, nhan: 'Trạng thái camp', ds: [{ khoa: '', ten: 'Tất cả', so: Object.values(d.dem).reduce((a, b) => a + b, 0), icon: 'menu', mau: 'troi' }, ...Object.entries(TT_CAMP).map(([t, [i, mau]]) => ({ khoa: t, ten: t, so: d.dem[t] || 0, icon: i, mau }))] })}<div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Tìm tên, mã camp" aria-label="Tìm camp">${chon('nen', Object.entries(Mkt.NEN).filter(([k]) => k !== 'khac').map(([k, x]) => [k, x[1]]), q.nen, { rong: 'Tất cả kênh', nhan: 'Kênh' })}</div>
    ${d.ds.length ? html`<div class="bang the">${phanTrang(d)}<table><thead><tr><th>Camp</th><th>Trạng thái</th><th class="phai-chu">Ngân sách ngày</th><th>Chuẩn bị</th><th>Video</th></tr></thead><tbody>${d.ds.map(c => {
      const theo = {}; for (const t of c.thieu) (theo[t.phong] ||= []).push(t.ten);
      return html`<tr data-id="${c.id}" ${sua ? html`tabindex="0" data-enter` : ''}><td class="dau-the mk-ten"><div class="co-dd">${nen(c.nen)}<div><b>${c.ten}</b><small>${[c.ma, c.o.bat_dau && 'từ ' + fmt.ngay(c.o.bat_dau), c.mau && 'dữ liệu mẫu'].filter(Boolean).join(', ')}</small></div></div></td>
        <td data-nhan="Trạng thái">${sua ? html`<button type="button" class="mk-doi-tt" data-doi-tt="${c.id}" aria-haspopup="menu">${nhan(c.trang_thai)}${icon('xuong')}</button>` : nhan(c.trang_thai)}</td><td class="phai-chu so" data-nhan="Ngân sách ngày">${c.o.ngan_sach ? fmt.tien(c.o.ngan_sach) : '–'}</td>
        <td class="ca-dong mk-thieu-o" data-nhan="Chuẩn bị">${phan(theo)}${c.thieu.length ? Object.entries(theo).map(([p, t]) => html`<div><b>${p} thiếu:</b> ${t.join(', ')}</div>`) : html`<span class="mk-lai">Đủ để chạy</span>`}</td><td class="ca-dong">${oLink(c.o.video, 'Video')}</td></tr>`;
    })}</tbody></table></div>` : html`<div class="khoi">${q.q || q.nen || q.tt ? trong('Không có camp nào khớp bộ lọc') : trong('Chưa có camp nào', 'Điền dần từng phần, phần nào thiếu và ai phụ trách sẽ hiện ngay.', sua ? html`<button type="button" class="nut chinh" data-camp>Lên camp mới</button>` : '')}</div>`}`);
  const tamChi = d => {
    const n = d.theo_ngay, cao = n.reduce((a, x) => x.chi > a.chi ? x : a);
    return Tam.luoi([Tam.tien({ icon: 'loa', ten: d.cua_minh ? 'Tổng chi bạn đã nhập' : 'Tổng chi', so: html`<span title="${fmt.tien(d.tien)}" data-du>${BD.tienThe(d.tien)}</span>`, cot: cotNgay(n, 'chi'), duoi: [[fmt.so(n.length), 'ngày có chi phí'], [gon(Math.round(d.tien / n.length)), 'trung bình mỗi ngày'], [gon(cao.chi), `cao nhất, ${fmt.ngayNgan(cao.ngay)}`]] }),
      d.theo_camp?.length > 1 && Tam.dai({ icon: 'bieudo', ten: 'Tiền chi vào camp nào', nhieu: 6, ds: d.theo_camp.map((c, i) => ({ khoa: c.id, ten: c.ten, so: c.chi, chu: gon(c.chi), giai: `${c.ten}: ${fmt.tien(c.chi)}`, mau: Tam.MAU[Math.min(i, 7)] })) })]);
  };
  const veChi = (host, d, k) => ve(host, html`${d.cua_minh ? html`<div class="nhac mk-nhac">${icon('khoa')}<span>Bạn đang thấy các số chính bạn nhập. Quản lý mở quyền Xem chi phí thì thấy hết.</span></div>` : ''}
    ${d.ds.length ? html`${d.theo_ngay?.length ? html`<div class="mk-tam">${tamChi(d)}</div>` : html`<div class="khoi-dau"><h2>Tổng chi <span class="so">${fmt.tien(d.tien)}</span></h2></div>`}<div class="bang the">${phanTrang(d)}<table><thead><tr><th>Camp</th><th>Ngày</th><th class="phai-chu">Chi</th><th>Từ đâu</th></tr></thead><tbody>${d.ds.map(c => html`<tr data-chi-ngay="${c.ngay}" ${App.co('ghi') ? html`tabindex="0" data-enter` : ''}><td class="dau-the mk-ten"><div class="co-dd">${nen(c.nen)}<div><b>${c.ten}</b><small>${c.ma}</small></div></div></td><td class="so" data-nhan="Ngày">${fmt.ngay(c.ngay)}</td><td class="phai-chu so" data-nhan="Chi"><b>${fmt.tien(c.chi)}</b>${chia([[c.chi, 'hen'], [Math.max(...d.ds.map(x => x.chi)) - c.chi, 'cho']])}</td><td data-nhan="Từ đâu">${c.nguon === 'sheet' ? 'Google Sheet' : c.nguoi ? App.tenNV(c.nguoi) : 'Nhập tay'}</td></tr>`)}</tbody></table></div>`
      : html`<div class="khoi">${trong('Kỳ này chưa nhập chi phí', '', html`<div class="nhom-nut mk-giua">${App.co('ghi') ? html`<button type="button" class="nut chinh" data-nhap-chi>Nhập chi phí</button>` : ''}${k === 'thang' ? '' : html`<button type="button" class="nut" data-sang-thang>Xem tháng này</button>`}</div>`)}</div>`}`);

  App.page(MAN, {
    ten: 'Quảng cáo', icon: 'loa',
    async render(el, q) {
      const tab = ['camp', 'chi'].includes(q.tab) ? q.tab : 'so', [k, tu, den] = ky.doc(q), moi = soDong(), sua = App.co('ghi'), kieu = q.kieu === 'kenh' ? 'kenh' : 'camp';
      const d = await (tab === 'so' ? api.get('/api/mkt/hieu_qua', { tu, den }) : tab === 'chi' ? api.get('/api/mkt/chi', { tu, den, trang: q.trang, moi }) : api.get('/api/mkt/camp', { q: q.q, nen: q.nen, tt: q.tt, trang: q.trang, moi }));
      const di = them => App.diToi(MAN, sach({ ...q, tab, ...them }));
      ve(el, html`<div class="dau mk-dau"><div><h1>Quảng cáo</h1><p>Khách, đơn, doanh thu lấy thẳng từ CRM</p></div>${sua ? html`${tab === 'camp' ? html`<button type="button" class="nut chinh" data-camp>${icon('them')}Lên camp mới</button>` : html`<button type="button" class="nut mk-gon" data-nap title="Nạp chi từ Google Sheet" aria-label="Nạp chi từ Sheet">${icon('len')}<span>Nạp chi từ Sheet</span></button><button type="button" class="nut chinh" data-nhap-chi>${icon('them')}Nhập chi phí</button>`}` : ''}</div>
        ${tab === 'camp' ? '' : thanhKy(k, tu, den)}<div class="tab gach" role="group" aria-label="Phần của màn">${[['so', 'Hiệu quả'], ['camp', 'Kế hoạch camp'], ['chi', 'Chi theo ngày']].map(([i, t]) => html`<button type="button" data-tab="${i}" aria-pressed="${String(i === tab)}">${t}</button>`)}</div><div data-phan></div><div data-qc-pos></div>`);
      if (tab === 'so' && App.qcPos && App.co('mkt_tien')) App.qcPos($('[data-qc-pos]', el));
      const p = $('[data-phan]', el);
      if (tab === 'so') veHieuQua(p, d, k, kieu, q.y); else if (tab === 'camp') veKeHoach(p, d, q, sua); else veChi(p, d, k);
      const kyQ = () => sach({ ky: q.ky, tu: q.tu, den: q.den });
      ganKy(el, r => di({ ...ky.q(r.ky, r.tu, r.den), trang: '' }));
      on(el, 'click', '[data-tab]', b => App.diToi(MAN, { ...kyQ(), tab: b.dataset.tab }));
      on(el, 'click', '[data-sang-thang]', () => di({ ky: 'thang', tu: '', den: '', trang: '' }));
      on(el, 'click', '[data-camp]', b => App.lam(b, () => suaCamp()));
      on(el, 'click', '[data-nhap-chi]', b => App.lam(b, () => nhapChi(tab === 'chi' ? den : homNay())));
      on(el, 'click', '[data-nap]', () => napSheet([['mkt_chi', 'Chi quảng cáo', 'Cần 3 cột: Ngày, Mã camp hoặc Tên chiến dịch, Chi phí. Báo cáo tải từ Trình quản lý quảng cáo cũng đọc được. Số đã nhập tay thì giữ nguyên.']], () => App.lamMoi()));
      on(el, 'click', '[data-kieu]', b => di({ kieu: b.dataset.kieu, y: '' }));
      on(el, 'click', '[data-y]', b => di({ y: b.dataset.y })); on(el, 'click', '[data-loc-tt]', b => di({ tt: b.dataset.locTt, trang: '' }));
      on(el, 'click', '[data-gan]', b => App.lam(b, () => ganCamp(b.dataset.gan)));
      on(el, 'click', '[data-toi-chua]', (a, e) => { e.preventDefault(); $('#mk-chua', el).scrollIntoView({ behavior: 'smooth' }); });
      on(el, 'click', '[data-doi-tt]', (b, e) => { e.stopPropagation(); doiTT(b, d.ds.find(c => c.id === +b.dataset.doiTt)); });
      if (sua) { on(p, 'click', 'tr[data-id]', (r, e) => { if (!e.target.closest('a,button')) App.lam(r, () => suaCamp(d.ds.find(c => c.id === +r.dataset.id))); }); on(p, 'click', 'tr[data-chi-ngay]', r => App.lam(r, () => nhapChi(r.dataset.chiNgay))); }
      if (tab === 'so') return;
      on(p, 'change', '.loc select', s => di({ [s.name]: s.value, trang: '' })); on(p, 'change', '[name=q]', i => di({ q: i.value.trim(), trang: '' }));
      on(p, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang })); on(p, 'change', '.phan-trang [name=moi]', () => { if (q.trang) di({ trang: '' }); else App.lamMoi(); });
    },
  });
})();

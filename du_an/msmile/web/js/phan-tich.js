'use strict';
/* Phân tích Ads: một bộ lọc cho mọi số trên màn, theo tab "Phân tích Ads MSmile" của Google Sheet. Dùng App.ads của chung-ms.js.
   Lọc thì chỉ thay phần số tại chỗ: không vẽ lại cả màn, không nhảy lên đầu trang.
   Các ô quyết định luôn ở trên, bên dưới là bốn mục con (MUC), mở mục nào mới vẽ mục đó */
(() => {
  const layAds = async (u, h) => MS.nhoAnh(await api.get(u, h));
  const { co, roas, tien: gon, chuaCo } = App.ads, { truc, tienGon } = App.bieuDo;
  const MUC = [['', 'Tổng quan'], ['phi', 'Lãng phí'], ['canh', 'Cần xem'], ['bang', 'Chi tiết']];
  const CAP = [['camp', 'Chiến dịch'], ['nhom', 'Nhóm quảng cáo'], ['ma', 'Mã hàng'], ['page', 'Page'], ['tk', 'Tài khoản'], ['ngay', 'Theo ngày']];
  const CAP_QC = [...CAP.slice(0, 2), ['qc', 'Quảng cáo'], ...CAP.slice(2)], CON = { tk: 'camp', page: 'camp', ma: 'camp', camp: 'nhom', nhom: 'qc' }; // bấm một dòng thì mở nấc nằm trong nó
  const TT = [['bat', 'Đang bật'], ['tat', 'Đã tắt']], TUOI = [['1', 'Chạy 1 ngày'], ['2-3', 'Chạy 2 đến 3 ngày'], ['1-3', 'Chạy 1 đến 3 ngày'], ['4-7', 'Chạy 4 đến 7 ngày'], ['8', 'Chạy từ 8 ngày']];
  const LOAI_C = [['CBO', 'CBO'], ['ABO', 'ABO'], ['Postwin', 'Postwin']], KQ = [['phi', 'Chi mà không ra đơn'], ['tin', 'Có từ 5 tin nhắn, chưa có đơn'], ['yeu', 'Có đơn nhưng ROAS yếu'], ['dat', 'ROAS đạt'], ['tot', 'ROAS tốt']];
  const CHI = [['d150', 'Chi dưới 150.000đ'], ['150', 'Chi từ 150.000đ'], ['500', 'Chi từ 500.000đ'], ['1000', 'Chi từ 1 triệu']], NHAN1 = Object.fromEntries([['tt', TT], ['tuoi', TUOI], ['loai', LOAI_C], ['kq', KQ], ['chi', CHI]].map(([k, v]) => [k, Object.fromEntries(v)]));
  /* Lọc nhanh: một chạm ra đúng nhóm camp cần xử lý */
  const NHANH = [['Nên tắt', 'Đang bật, đã chi từ 150.000đ mà chưa ra đơn', { tt: 'bat', kq: 'phi', chi: '150' }], ['Nên tăng tiền', 'Đang bật và ROAS tốt', { tt: 'bat', kq: 'tot' }], ['Xem lại tư vấn', 'Có từ 5 tin nhắn mà chưa có đơn', { kq: 'tin' }],
    ['Camp mới', 'Đang bật, chạy 1 đến 3 ngày', { tt: 'bat', tuoi: '1-3' }], ['Tắt nhầm?', 'Đã tắt nhưng ROAS vẫn tốt', { tt: 'tat', kq: 'tot' }]];
  const XEP = [['chi', 'Chi nhiều trước'], ['roas', 'ROAS cao trước'], ['roas_thap', 'ROAS thấp trước'], ['roas3', 'ROAS 3 ngày cao trước'], ['roas7', 'ROAS 7 ngày cao trước'], ['don', 'Nhiều đơn trước'], ['hoa_hong', 'Hoa hồng cao trước']];
  const DG = { tot: ['Tốt', 'tot', 'Có thể tăng ngân sách'], dat: ['Đạt', 'dang', 'Giữ nguyên'], yeu: ['Yếu', 'xau', 'Xem lại, giảm hoặc tắt'], it: ['Chi còn ít', '', 'Chưa đủ chi để kết luận'] };
  /* Cảnh báo tránh tắt nhầm, máy chủ tính ở api_phan_tich.canh_tat. giu: đang chạy, số thật tốt; nham: như vậy nhưng đã tắt; kt: Facebook và đơn thật lệch nhau, xem lại đã */
  const nhomCanh = r => !r.canh ? '' : !r.canh.giu ? 'kt' : r.bat === false ? 'nham' : 'giu';
  /* Tên bấm được để xem bên trong. [nấc, tên, camp, tài khoản] */
  const nutVao = (c, r, chu = r.ten, lop = '') => html`<button type="button" class="pt-ten pt-vao ${lop}" data-vao="${JSON.stringify([c, r.ten, r.camp || '', r.tk || ''])}" title="${r.ten}. Bấm để xem ${{ camp: 'các chiến dịch', nhom: 'nhóm và quảng cáo', qc: 'các quảng cáo' }[CON[c]]}">${chu}</button>`;
  const LOAI = [['', 'Tất cả', () => true], ['phi', 'Không ra đơn', r => r.chi > 0 && !r.don], ['yeu', 'Yếu', r => r.danh_gia === 'yeu' && r.don], ['dat', 'Đạt', r => r.danh_gia === 'dat'], ['tot', 'Tốt', r => r.danh_gia === 'tot'],
    ['giu', 'Đừng tắt vội', r => nhomCanh(r) === 'giu'], ['nham', 'Có thể tắt nhầm', r => nhomCanh(r) === 'nham'], ['kt', 'Kiểm tra số', r => nhomCanh(r) === 'kt']];
  const THEM = ['tuoi', 'loai', 'kq', 'chi', 'nguoi', 'uu'], LOC = ['ma', 'tk', 'page', 'tt', ...THEM, 'tim'], CHON = { ma: ['Mã hàng', 'Mã hàng', 'mã', 'the'], tk: ['Tài khoản', 'Tài khoản', 'tài khoản', 'vi'], page: ['Page', 'Page', 'Page', 'co'], nguoi: ['Người chạy', 'Người chạy', 'người', 'nguoi'], uu: ['Tối ưu cho', 'Tối ưu cho', 'mục tiêu', 'dich'] };
  let GOI = { page: {}, tk: {} }; // tên Page và 4 số cuối ID tài khoản, đi kèm mỗi lần lấy số
  const goi1 = (c, v) => GOI[c]?.[v] || '', hien = (c, v) => { const t = goi1(c, v); return !t ? v : c === 'tk' ? `${v} (${t})` : `${v} ${t}`; };
  const HINH = {
    khien: 'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 11.500l2.200 2.200 4-4', soi: 'M10 17a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20 20l-5-5M10 7v3.500M10 13v.1', lui_lai: 'M4 12a8 8 0 1 0 3-6.200M4 4v4.500h4.500',
    toi: 'M9 6l6 6-6 6',
    lua: 'M12 3c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3.500 2-4.500 0 2 1 3 2 3 1.500-2 0-6 1-9.500', the: 'M4 12V4h8l8 8-8 8zM8.500 8.500v.1', vi: 'M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4zM4 7a2 2 0 0 1 2-3h10v3M16 13.500v.1', co: 'M6 21V4h11l-2 4 2 4H6',
    pt: 'M6 18L18 6M8 9.500a2 2 0 1 0 0-4 2 2 0 0 0 0 4M16 18.500a2 2 0 1 0 0-4 2 2 0 0 0 0 4', cup: 'M8 4h8v6a4 4 0 0 1-8 0zM8 6H4c0 3 1.500 5 4 5M16 6h4c0 3-1.500 5-4 5M12 14v4M8 20h8', tang: 'M4 17l6-6 4 4 6-8M15 7h5v5', giam: 'M4 7l6 6 4-4 6 8M15 17h5v-5',
    mat: 'M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12M12 14.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5', bam: 'M9 9l11 4-5 2-2 5zM5 5l2 2M9 3v2.500M3 9h2.500', chong: 'M12 4l8 4-8 4-8-4zM4 12l8 4 8-4M4 16l8 4 8-4', qua: 'M4 10h16v10H4zM3 6h18v4H3zM12 6v14M12 6c-4 0-5-4-2-4 2 0 2 4 2 4s0-4 2-4c3 0 2 4-2 4',
    sao: 'M12 4l2.400 5 5.600.7-4.100 3.800 1.100 5.500-5-2.800L7 19l1.100-5.500L4 9.700 9.600 9z',
  };
  const hinh = t => HINH[t] ? new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${HINH[t]}"/></svg>`) : icon(t);
  const o1 = (t, mau) => html`<i class="pt-i ${mau}">${hinh(t)}</i>`;
  const tieu = (t, mau, ten, phu = '', them = '') => html`<div class="pt-tieu">${o1(t, mau)}<div><h2>${ten}</h2>${phu ? html`<p>${phu}</p>` : ''}</div>${them}</div>`;
  const t0 = n => co(n) ? fmt.tien(n) : '–', s0 = n => co(n) ? fmt.so(n) : '–';
  const ptr = n => co(n) ? (n * 100).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%' : '–';
  const khongDon = r => r.chi > 0 && !r.don;
  const danhGia = r => khongDon(r) ? html`<span class="tt xau" title="Có chi mà chưa ra đơn">Không ra đơn</span>` : DG[r.danh_gia] ? html`<span class="tt ${DG[r.danh_gia][1]}" title="${DG[r.danh_gia][2]}">${DG[r.danh_gia][0]}</span>` : '–';
  const noiCanh = r => { const c = r.canh, n = Math.abs(c.lech_don), hon = n && Math.sign(c.lech_don) === Math.sign(c.lech) ? `${s0(n)} đơn` : gon(Math.abs(c.lech));
    return { khong: `Facebook báo 0, thật có ${s0(r.don)} đơn`, thieu: `Facebook báo thiếu ${hon}`, pos: `Facebook báo ${s0(r.don_fb)} đơn, chưa thấy đơn thật`, nghi: `Chưa ra đơn, nhưng 3 ngày ROAS ${roas(r.roas3 ?? r.ngan?.[3]?.roas)}`, du: `Facebook báo dư ${hon}` }[c.loai]; };
  const theCanh = r => { const n = nhomCanh(r); return n ? html`<span class="pt-canh ${n}" title="${noiCanh(r)}">${hinh(CANH[n][0])}${{ giu: 'Đừng tắt vội', nham: 'Tắt nhầm?', kt: 'Kiểm tra số' }[n]}</span>` : ''; };
  const mauHH = n => !co(n) ? '' : n < 0 ? 'kd-xau' : 'kd-tot', mauR = k => k === 'tot' ? 'kd-tot' : k === 'yeu' ? 'kd-xau' : '';
  const thanhPt = (n, mau) => html`<span class="pt-thanh ${mau}" aria-hidden="true"><i style="width:${Math.max(0, Math.min(100, (n || 0) * 100)).toFixed(1)}%"></i></span>`;

  /* ---------- Cảnh báo trước khi tắt camp ---------- */
  const CANH = { giu: ['khien', 'Đang chạy, đừng tắt vội', 'Nhìn Facebook hay một ngày thì xấu, số thật vẫn tốt'], nham: ['lui_lai', 'Đã tắt, có thể nhầm', 'Đơn thật vẫn tốt, cân nhắc bật lại'], kt: ['soi', 'Kiểm tra số trước khi quyết', 'Facebook và đơn thật lệch nhau nhiều'] };
  const veCanh = d => {
    if (!d.so_fb) return html`<p class="pt-canh-trong">${icon('canh')}Khoảng này chưa đủ số Facebook hoặc ID quảng cáo trên đơn nên chưa so được với đơn thật.</p>`;
    const cot = Object.keys(CANH).map(k => [k, d.canh.filter(r => nhomCanh(r) === k)]).filter(x => x[1].length);
    if (!cot.length) return html`<p class="pt-canh-trong on">${hinh('khien')}Facebook và đơn thật khớp nhau, không có camp nào dễ bị tắt nhầm.</p>`;
    const so = (ten, don, dt, ro, lop) => html`<span class="${lop}"><i>${ten}</i><b class="so">${s0(don)} đơn</b><b class="so" title="${t0(dt)}">${gon(dt)}</b><b class="so">${ro == null ? 'Không chi' : `ROAS ${roas(ro)}`}</b></span>`;
    return html`<div class="pt-canh-ds">${cot.map(([k, ds]) => html`<section class="khoi pt-canh-cot ${k}"><header>${hinh(CANH[k][0])}<div><h3>${CANH[k][1]} ${dem(ds.length)}</h3><p>${CANH[k][2]}</p></div></header>
      <ul>${ds.slice(0, 3).map(r => html`<li>${MS.anh(r.ma || '', 'be')}<div>${nutVao('camp', r, r.ten, 'pt-canh-ten')}<p>${noiCanh(r)}</p><div class="pt-canh-so">${so('Thật', r.don, r.dt, r.roas, 'that')}${so('Facebook', r.don_fb, r.dt_fb, r.roas_fb, '')}</div></div></li>`)}</ul>
      <button type="button" class="nut be" data-xem-canh="${k}">Xem ${s0(ds.length)} camp trong bảng${icon('xuong')}</button></section>`)}</div>`;
  };

  /* ---------- Lãng phí và lũy kế ---------- */
  const veHero = (d, m, dsPhi) => {
    const p = d.lang_phi, luy = m?.ds_chac.length && (dsPhi === 'luy' || !p.ds.length), ds = luy ? m.ds_chac : p.ds, dinh = ds[0]?.chi || 1, chuaSo = !d.tong.chi; // chưa có tiền chi thì chưa biết lãng phí, đừng khen là ổn
    return html`<div class="pt-hero"><section class="khoi pt-phi">${tieu('lua', 'do', 'Tiền lãng phí', 'Chi quảng cáo mà không ra đơn')}
      <div class="pt-phi-so"><div><span>Khoảng đang xem</span><b class="so">${chuaSo ? '–' : t0(p.chi)}</b><small>${chuaSo ? 'Chưa có số chi' : p.camp ? `${s0(p.camp)} camp, bằng ${ptr(p.pt)} chi phí ads` : 'Camp nào cũng ra đơn'}</small></div>
        ${m ? html`<div class="chac" title="Tổng tiền chi của những camp chưa ra đơn nào từ ${fmt.ngay(m.tu)}"><span>Không ra đơn nào</span><b class="so">${t0(m.phi_chac)}</b><small>${m.ten}: ${s0(m.camp_chac)} trên ${s0(m.camp)} camp, ${ptr(m.chi ? m.phi_chac / m.chi : null)} chi phí</small></div>
        <div class="phu" title="Cộng tiền chi của từng camp ở những ngày camp đó không ra đơn, kể cả camp ngày khác vẫn ra đơn"><span>Cộng theo từng ngày</span><b class="so">${t0(m.phi)}</b><small>${m.ten}: ${ptr(m.phi_pt)} chi phí, gồm cả camp ngày khác có đơn</small></div>` : ''}</div>
      ${m && m.phi ? html`<span class="pt-thanh pt-chia" aria-hidden="true"><i style="width:${(m.phi_chac / m.chi * 100).toFixed(1)}%"></i><i class="nhat" style="width:${((m.phi - m.phi_chac) / m.chi * 100).toFixed(1)}%"></i></span>
        <p class="pt-chac"><span><i class="mau"></i>Phí thật <b class="so">${gon(m.phi_chac)}</b></span><span><i class="mau nhat"></i>Ngày chưa ra đơn của camp vẫn bán được <b class="so">${gon(m.phi - m.phi_chac)}</b></span></p>` : ''}
      ${p.ds.length || m?.ds_chac.length ? html`<div class="pt-phi-dau"><h3>Camp tốn nhất mà không ra đơn</h3>${m?.ds_chac.length && p.ds.length ? html`<div class="tab" role="group" aria-label="Tính từ">${[['xem', 'Đang xem'], ['luy', m.ten]].map(([k, t]) => html`<button type="button" data-phi="${k}" aria-pressed="${String(k === dsPhi)}">${t}</button>`)}</div>` : ''}</div>
        <ul class="pt-ds-phi">${ds.slice(0, 4).map(x => html`<li><div>${nutVao('camp', x)}<small>${[hien('tk', x.tk), x.bat == null ? '' : x.bat ? 'Đang bật' : 'Đã tắt', luy ? co(x.tuoi) && `chạy ${s0(x.tuoi)} ngày` : x.tin_nhan ? `${s0(x.tin_nhan)} tin nhắn` : 'Không có tin nhắn'].filter(Boolean).join(', ')}${x.canh?.giu ? html`<em>3 ngày ROAS ${roas(x.roas3)}, ${x.bat === false ? 'có thể tắt nhầm' : 'đừng tắt vội'}</em>` : ''}</small></div><b class="so">${t0(x.chi)}</b>${thanhPt(x.chi / dinh, 'do')}</li>`)}</ul>
        ${p.camp ? html`<button type="button" class="nut pt-xem-phi" data-xem-phi>${hinh('tim')}Xem ${s0(p.camp)} camp không ra đơn</button>` : ''}` : chuaSo ? html`<p class="mo">Khoảng đang xem chưa có số chi nên chưa biết camp nào lãng phí. Chọn khoảng dài hơn để xem.</p>` : html`<p class="kd-on">${icon('xong')}Khoảng này không có camp nào chi mà không ra đơn.</p>`}
      ${p.thieu_id ? html`<p class="mo nho-chu">Trước ${fmt.ngay(p.tu_id)} đơn chưa ghi đủ ID quảng cáo nên lãng phí của những ngày đó cao hơn thật.</p>` : ''}</section>
      ${m ? html`<section class="khoi pt-luy"><div class="pt-luy-tren">${tieu('chong', 'nen-dam', 'Lũy kế', `${ky.chu(m.tu, m.den)}, theo bộ lọc đang chọn`, d.luy.length > 1 ? html`<div class="tab" role="group" aria-label="Cộng dồn từ">${d.luy.map(x => html`<button type="button" data-luy="${x.ma}" aria-pressed="${String(x === m)}">${x.ten}</button>`)}</div>` : '')}
        <dl>${[['tien', 'Doanh thu thực', t0(m.dt), `${s0(m.don)} đơn từ ads. Cả đơn tự nhiên ${gon(m.dt_tong)}`, 'Đơn đã chốt có ID quảng cáo', ''], ['loa', 'Chi phí ads', t0(m.chi), `ROAS thật ${roas(m.roas)}`, 'Quảng cáo tin nhắn, chưa gồm Shopee', ''],
          ['pt', 'Tỷ lệ ads', ptr(m.ty_le), co(m.ty_le) && m.ty_le > .42 ? 'Đang vượt mức 42%' : 'Dưới 42% là có hoa hồng', 'Chi phí ads ÷ (doanh thu ÷ 1,08 × 82%)', m.ty_le > .42 ? 'am' : ''], ['qua', 'Hoa hồng', t0(m.hoa_hong), m.hoa_hong < 0 ? 'Đang âm' : 'Theo cách tính của Sheet', 'Doanh thu ÷ 1,01 × 82% × (42% − tỷ lệ ads)', m.hoa_hong < 0 ? 'am' : 'duong']]
          .map(([i, ten, so, phu, giai, mau]) => html`<div title="${giai}"><dt>${hinh(i === 'loa' ? 'vi' : i)}${ten}</dt><dd class="so ${mau}">${so}</dd><small>${phu}</small></div>`)}</dl></div>
        <div class="pt-bd-dau"><h3>Chi phí ads mỗi ngày</h3><p class="chu-giai"><span><i class="mau" style="background:var(--m1)"></i>Ngày camp có đơn</span><span><i class="mau pt-mau-phi"></i>Ngày camp không ra đơn</span></p></div><div class="pt-bd"></div>
        ${m.thieu_id ? html`<p class="mo nho-chu">Những ngày này đơn chưa ghi đủ ID quảng cáo, doanh thu thấp hơn và lãng phí cao hơn thật.</p>` : ''}
        <details class="bc-so"><summary>Xem bảng số</summary><div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Ngày</th>${['Chi phí', 'Lãng phí', 'Doanh thu', 'Lũy kế chi', 'Lũy kế lãng phí', 'Lũy kế doanh thu', 'Tỷ lệ ads', 'Hoa hồng'].map(x => html`<th class="phai-chu">${x}</th>`)}</tr></thead><tbody>${[...m.ngay].reverse().map(x => html`<tr><td class="so">${fmt.ngay(x.ngay)}</td>${[x.chi, x.phi, x.dt, x.luy.chi, x.luy.phi, x.luy.dt].map(v => html`<td class="phai-chu so">${t0(v)}</td>`)}<td class="phai-chu so">${ptr(x.luy.ty_le)}</td><td class="phai-chu so ${mauHH(x.luy.hoa_hong)}">${t0(x.luy.hoa_hong)}</td></tr>`)}</tbody></table></div></details></section>` : ''}</div>`;
  };
  /* Cột chồng: dưới là chi có đơn, trên là chi không ra đơn. Rê chuột, chạm hoặc phím mũi tên để xem từng ngày kèm số lũy kế */
  function bieuDo(host, m, ngayDu) {
    const ds = m.ngay, n = ds.length, trai = 50, phai = 16, tren = 8, vs = truc(Math.max(1, ...ds.map(x => x.chi))), dinh = vs.at(-1); let cao = 170, day = 148; const y = v => day - v / dinh * (day - tren);
    let bang = 1, cu = 0, dang = n - 1;
    ve(host, html`<div class="pt-svg" tabindex="0" role="group" aria-label="Chi phí ads mỗi ngày. Dùng phím mũi tên trái, phải để xem từng ngày"></div><div class="bd-tip" role="status" hidden></div>`);
    const [khung, tip] = host.children;
    const hop = (l, w, duoi, cao1, r) => { if (cao1 <= 0) return ''; r = Math.min(r, w / 2, cao1); return `M${l} ${duoi}V${duoi - cao1 + r}q0 ${-r} ${r} ${-r}h${w - 2 * r}q${r} 0 ${r} ${r}V${duoi}z`; };
    const dung = rong => {
      bang = (rong - trai - phai) / n; const w = Math.max(2, Math.min(26, bang * .64)), cach = Math.max(1, Math.ceil(44 / bang));
      ve(khung, html`<svg width="${rong}" height="${cao}" aria-hidden="true"><rect class="pt-dang" y="${tren}" width="${bang}" height="${day - tren}" hidden/>${vs.filter((_, i) => i % 2 === 0 || vs.length < 5).map(v => html`<line class="ke" x1="${trai}" x2="${rong - phai}" y1="${y(v)}" y2="${y(v)}"/><text x="${trai - 8}" y="${y(v) + 4}" text-anchor="end">${tienGon(v, dinh)}</text>`)}
        ${ds.map((x, i) => { const l = trai + bang * i + (bang - w) / 2, tot = day - y(x.chi - x.phi), xau = day - y(x.phi), ho = tot > 0 && xau > 3 ? 2 : 0; return html`<g class="${x.ngay > ngayDu ? 'pt-chua' : ''}"><path class="pt-co" d="${hop(l, w, day, tot, xau > 0 ? 0 : 4)}"/><path class="pt-phi1" d="${hop(l, w, day - tot - ho, xau - ho, 4)}"/></g>`; })}
        ${ds.map((x, i) => (n - 1 - i) % cach === 0 ? html`<text x="${trai + bang * (i + .5)}" y="${cao - 4}" text-anchor="middle">${fmt.ngayNgan(x.ngay)}</text>` : '')}</svg>`);
    };
    const an = () => { tip.hidden = true; $('.pt-dang', khung)?.setAttribute('hidden', ''); };
    const hien = i => {
      dang = Math.max(0, Math.min(n - 1, i)); const x = ds[dang], nen = $('.pt-dang', khung); if (!nen) return;
      nen.removeAttribute('hidden'); nen.setAttribute('x', trai + bang * dang);
      ve(tip, html`<b>${fmt.ngay(x.ngay)}${x.ngay > ngayDu ? ', chưa đủ số' : ''}</b>${[['Chi phí', t0(x.chi)], ['Không ra đơn', t0(x.phi)], ['Doanh thu', t0(x.dt)]].map(([a, b]) => html`<div>${a}<b class="so">${b}</b></div>`)}<b class="pt-tip-luy">Lũy kế tới ngày này</b>${[['Lãng phí', t0(x.luy.phi)], ['Doanh thu', t0(x.luy.dt)], ['Tỷ lệ ads', ptr(x.luy.ty_le)], ['Hoa hồng', t0(x.luy.hoa_hong)]].map(([a, b]) => html`<div>${a}<b class="so">${b}</b></div>`)}`);
      tip.hidden = false; const g = trai + bang * (dang + .5), w = tip.offsetWidth, l = g + bang / 2 + 8; tip.style.left = Math.max(0, l + w <= host.clientWidth ? l : g - bang / 2 - 8 - w) + 'px';
    };
    khung.addEventListener('pointermove', e => hien(Math.floor((e.clientX - khung.getBoundingClientRect().left - trai) / bang)));
    khung.addEventListener('pointerdown', e => hien(Math.floor((e.clientX - khung.getBoundingClientRect().left - trai) / bang)));
    khung.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') an(); }); khung.addEventListener('blur', an);
    khung.addEventListener('focus', () => { if (khung.matches(':focus-visible')) hien(dang); });
    khung.addEventListener('keydown', e => { const i = { ArrowLeft: dang - 1, ArrowRight: dang + 1, Home: 0, End: n - 1 }[e.key]; if (i != null) { e.preventDefault(); hien(i); } });
    const theo = new ResizeObserver(() => { const r = Math.floor(host.clientWidth), c = Math.max(170, Math.floor(host.clientHeight)); if (r > 120 && (r !== cu || c !== cao)) { cu = r; cao = c; day = c - 22; an(); dung(r); } });
    theo.observe(host); return () => theo.disconnect();
  }

  /* ---------- Số của khoảng đang xem ---------- */
  /* Số quyết định đứng trên, chữ to, màu nền theo kết quả. Điện thoại còn ba số viết gọn, tổng doanh thu sang đứng ở tấm Doanh thu đến từ đâu.
     toi: bấm vào đi đâu. don:x mở đúng những đơn cộng ra số đó, camp:x nhảy xuống bảng chiến dịch đã xếp theo số đó */
  const toi = (ten, di) => di ? html`<button type="button" class="pt-toi" data-toi-so="${di}">${ten}${hinh('toi')}</button>` : html`<span>${ten}</span>`;
  const veLon = d => {
    const t = d.tong, dt = dienThoai(), tien = n => dt && co(n) ? gon(n) : t0(n), dg = DG[t.danh_gia];
    const lon = [['tien', 'xanh', 'Tổng doanh thu', t0(d.dt_tong), `${s0(d.don_tong)} đơn${d.doi ? `, gồm ${t0(d.doi)} thu thêm khi đổi hàng` : ''}`, 'Đơn đã chốt và tiền thu thêm khi đổi hàng', 'don:tat'], ['vi', 'cam', 'Chi phí ads', tien(t.chi), `CPM ${t0(t.cpm)}`, 'Quảng cáo tin nhắn, chưa gồm Shopee', 'camp:chi'],
      ['tang', { tot: 'la', dat: 'xanh', yeu: 'do' }[t.danh_gia] || 'xam', 'ROAS thật', roas(t.roas), `${dt && dg ? dg[0] + '. ' : ''}Facebook báo ${roas(t.roas_fb)}`, 'Doanh thu đơn có ID quảng cáo chia chi phí ads', 'camp:roas', dg && !dt ? danhGia(t) : ''],
      ['qua', !co(t.hoa_hong) ? 'xam' : t.hoa_hong < 0 ? 'do' : 'la', 'Hoa hồng thực', tien(t.hoa_hong), dt ? `Tỷ lệ ads ${ptr(t.ty_le)}` : 'Theo cách tính của Sheet', 'Doanh thu ads ÷ 1,01 × 82% × (42% − tỷ lệ ads)', 'camp:hoa_hong']];
    return html`<div class="pt-so" role="group" aria-label="Số quyết định của khoảng đang xem">${(dt ? [lon[2], lon[1], lon[3]] : lon).map(([i, mau, ten, so, phu, giai, di, nhan = '']) => html`<div class="khoi pt-lon ${mau}" title="${giai}">${o1(i, mau)}<div>${toi(ten, di)}${nhan}</div><b class="so" data-chay="${ten}">${so}</b><small>${phu}</small></div>`)}</div>`;
  };
  /* Các ngày để vẽ: lấy từ số cộng dồn đã có sẵn, cắt theo khoảng đang xem. Khoảng dưới 3 ngày thì vẽ 7 ngày gần nhất và nói rõ */
  const ngayVe = (d, tu, den) => {
    const het = d.luy.reduce((a, m) => m.ngay.length > a.length ? m.ngay : a, []).filter(x => x.ngay <= den), ds = het.filter(x => x.ngay >= tu), cuoi = den < homNay() ? den : homNay();
    return ds.length < 3 ? [het.slice(-7), `${Math.min(7, het.length)} ngày gần nhất`] : [ds, ds.length <= soNgay(tu, cuoi) ? `${ds.length} ngày gần nhất` : `${ds.length} ngày`];
  };
  /* Chi so với thu theo ngày, hiệu quả mỗi đơn, doanh thu đến từ đâu, phễu */
  const veSo = (d, tu, den) => {
    const t = d.tong, k = d.khac, [ngay, chuNgay] = ngayVe(d, tu, den), nut = (di, chu, giai) => html`<button type="button" class="pt-nho" data-toi-so="${di}" title="${giai}">${chu}</button>`, pt1 = n => `${tienGon(n)}, ${ptr(n / d.dt_tong)}`;
    const nguon = [['camp:dt', 'Từ Ads', t.dt, '#2f62b5', `${s0(t.don)} đơn có ID quảng cáo khớp được chiến dịch`], ['don:khac', 'Zalo, gọi điện', k?.dt, '#1f8f7a', k ? `${s0(k.don)} đơn không gắn ID quảng cáo: khách nhắn Zalo, gọi điện, nguồn khác, gồm cả khách cũ đặt lại` : ''], ['don:sai', 'ID không khớp', d.sai_id.dt, '#c08a1c', `${s0(d.sai_id.don)} đơn có ID quảng cáo nhưng không ra chiến dịch nào`], ['don:doi', 'Thu khi đổi hàng', d.doi, '#7d68c4', 'Tiền thu thêm khi đổi hàng']];
    const ghiChu = d.sai_id.don ? `${s0(d.sai_id.don)} đơn (${t0(d.sai_id.dt)}) có ID quảng cáo nhưng không ra chiến dịch nào, nên chưa tính cho ads` : '';
    return html`<div class="pt-hai-tam">
      ${ngay.some(x => x.chi || x.dt) ? Tam.the({ icon: 'bieudo', ten: 'Chi và thu từ ads theo ngày', phu: chuNgay }, html`<div class="pt-chi-thu" data-chi-thu></div>${BD.chuGiai(CHI_THU(ngay))}`) : ''}
      ${Tam.tien({ icon: 'don', ten: 'Đơn từ ads', so: s0(t.don), phu: nut('don:chot', `Tất cả ${s0(d.don_tong)} đơn chốt`, 'Xem mọi đơn đã chốt'), cot: ngay.length > 1 ? ngay.slice(-31).map(x => ({ nhan: fmt.ngayNgan(x.ngay), so: x.don, chu: `${s0(x.don)} đơn` })) : [],
        duoi: [[nut('camp:chi_don', co(t.chi_don) ? tienGon(t.chi_don) : '–', 'Chi phí ads chia số đơn từ ads'), 'chi mỗi đơn', t0(t.chi_don)], [nut('don:ads', co(t.tb_don) ? tienGon(t.tb_don) : '–', 'Doanh thu ads chia số đơn từ ads'), 'thu mỗi đơn', t0(t.tb_don)], [nut('camp:ty_le', html`<span class="${t.ty_le > .42 ? 'pt-vuot' : ''}">${ptr(t.ty_le)}</span>`, 'Chi phí ads ÷ (doanh thu ads ÷ 1,08 × 82%). Dưới 42% là có hoa hồng'), t.ty_le > .42 ? 'tỷ lệ ads, vượt 42%' : 'tỷ lệ ads', '']] })}</div>
    ${Tam.luoi([!dienThoai() && !d.khach_cu && nguon.filter(x => x[2] > 0).length < 2 ? '' : html`<div class="pt-gop">${Tam.dai({ icon: 'tien', ten: 'Doanh thu đến từ đâu', nut: dienThoai() ? nut('don:tat', t0(d.dt_tong), `${s0(d.don_tong)} đơn đã chốt`) : k ? '' : html`<small>Bỏ lọc để xem nguồn khác</small>`, thuoc: 'data-toi-so', dang: '-', ds: nguon.filter(x => x[2] > 0).map(([khoa, ten, so, mau, giai]) => ({ khoa, ten, so, mau, giai, chu: pt1(so) })) })}
        ${d.khach_cu ? html`<button type="button" class="pt-cu" data-toi-so="don:cu" title="Tính cả người quay lại qua quảng cáo nên đã nằm trong các phần trên">${icon('khach')}<span><b>Khách cũ mua lại</b><small>${s0(d.khach_cu)} đơn của ${s0(d.nguoi_cu)} khách, đã nằm trong các phần trên</small></span><b class="so">${tienGon(d.dt_cu)}</b></button>` : ''}</div>`, phieu(t)])}
    ${d.sai_id.don || d.camp_la ? html`<div class="nhac vang kd-nhac">${icon('canh')}<div>${[ghiChu, d.camp_la && `${s0(d.camp_la)} đơn thuộc chiến dịch không có trong bảng quảng cáo`].filter(Boolean).join('. ')}. ${d.that ? 'Có thể là quảng cáo của tài khoản chưa chọn.' : 'Kiểm tra lại ID trên Sheet.'}${d.sai_id.don ? html`<button type="button" class="nut be" data-toi-so="don:sai">Xem ${s0(d.sai_id.don)} đơn</button>` : ''}</div></div>` : ''}`;
  };
  /* Những đơn đứng sau một con số. Lấy một lần cho cả khoảng, đổi nhóm thì lọc tại chỗ */
  const LOAI_DON = [['tat', 'Tất cả', () => true], ['ads', 'Từ Ads', r => r.loai === 'ads'], ['cu', 'Khách cũ', r => r.cu], ['khac', 'Zalo, Gọi điện, Khác', r => r.loai === 'khac'], ['sai', 'ID không khớp', r => r.loai === 'sai'], ['doi', 'Thu thêm đổi hàng', r => r.loai === 'doi']];
  const TEN_LD = { ads: 'Quảng cáo', khac: 'Zalo, Gọi điện, Khác', sai: 'ID không khớp', doi: 'Đổi hàng' };
  const xemDon = (kq, loai, tu, den, that) => {
    let trang = 1; loai = loai === 'chot' ? 'tat' : loai;
    const m = App.modal({ tieuDe: `Đơn ${tu === den ? 'ngày ' + fmt.ngay(tu) : `từ ${fmt.ngay(tu)} đến ${fmt.ngay(den)}`}`, huongDan: that ? 'ads-pos' : 'phan-tich', rong: 'rong', than: html`<div data-ds-don></div>` }), khung = $('[data-ds-don]', m);
    const veDs = () => {
      const ds = kq.ds.filter(LOAI_DON.find(x => x[0] === loai)[2]), moi = soDong(), don = ds.filter(r => r.loai !== 'doi').length, nguoi = new Set(ds.map(r => r.sdt)).size;
      trang = Math.max(1, Math.min(trang, Math.ceil(ds.length / moi)));
      ve(khung, html`<div class="pt-chips" role="group" aria-label="Nhóm đơn">${LOAI_DON.map(([k, t, f]) => [k, t, kq.ds.filter(f).length]).filter(([k, , n]) => n || k === loai).map(([k, t, n]) => html`<button type="button" class="pt-chip" data-loai-don="${k}" aria-pressed="${String(k === loai)}">${t} ${dem(n)}</button>`)}</div>
        <p class="pt-tong-don"><b class="so">${t0(ds.reduce((a, r) => a + r.doanh_thu, 0))}</b> <span class="mo">${s0(don)} đơn${loai === 'cu' && kq.ten_khach ? ` của ${s0(nguoi)} khách` : ''}</span></p>
        ${ds.length ? html`<div class="bang the pt-bang-don">${phanTrang({ tong: ds.length, trang, moi })}<table><thead><tr>${kq.ten_khach ? html`<th>Khách</th>` : ''}<th>Ngày</th><th>Hàng</th><th>Nguồn</th><th>Page</th><th>Trạng thái</th><th class="phai-chu">Doanh thu</th></tr></thead>
          <tbody>${ds.slice((trang - 1) * moi, trang * moi).map(r => html`<tr>${kq.ten_khach ? html`<td class="dau-the">${that && r.ma_don ? html`<a href="#don?ky=het&q=${encodeURIComponent(r.ma_don)}"><b>${r.ten || 'Chưa có tên'}</b></a>` : html`<b>${r.ten || 'Chưa có tên'}</b>`}<small class="mo">${fmt.sdt(r.sdt)}${r.cu ? ', mua lại' : ''}</small></td>` : ''}
            <td data-nhan="Ngày" class="so">${fmt.ngay(r.ngay)}</td><td data-nhan="Hàng">${r.ma || 'Chưa rõ'}${r.so_luong > 1 ? ` x${s0(r.so_luong)}` : ''}</td><td data-nhan="Nguồn">${TEN_LD[r.loai]}${r.camp ? html`<small class="mo pt-camp-don" title="${r.camp}">${r.camp}</small>` : ''}</td><td data-nhan="Page">${hien('page', r.page)}</td><td data-nhan="Trạng thái">${r.tt || '–'}</td><td data-nhan="Doanh thu" class="phai-chu so"><b>${t0(r.doanh_thu)}</b></td></tr>`)}</tbody></table></div>` : trong('Không có đơn nào thuộc nhóm này')}`);
    };
    veDs();
    on(m, 'click', '[data-loai-don]', b => { loai = b.dataset.loaiDon; trang = 1; veDs(); $(`[data-loai-don="${loai}"]`, m)?.focus({ preventScroll: true }); });
    on(m, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; veDs(); }); on(m, 'change', '.phan-trang [name=moi]', () => { trang = 1; veDs(); });
  };
  const doiSoat = t => {
    /* Cột cuối: Facebook cao hay thấp hơn số thật bao nhiêu phần trăm, lệch từ 30% thì tô màu */
    const pt = (a, b) => { if (!co(a) || !b) return '–'; const v = a / b - 1; return html`<span class="${Math.abs(v) >= .3 ? 'pt-lech' : ''}">${v > 0 ? '+' : ''}${ptr(v)}</span>`; };
    const hang = [['Đơn', t.don_fb, t.don, s0], ['Doanh thu', t.dt_fb, t.dt, t0], ['ROAS', t.roas_fb, t.roas, n => co(n) ? roas(n) : '–'], ['Chi mỗi đơn', t.chi_don_fb, t.chi_don, t0], ['TB một đơn', t.tb_don_fb, t.tb_don, t0]];
    return html`<section class="khoi">${tieu('bieudo', 'xanh', 'Facebook báo so với thực tế')}<div class="bc-cuon"><table class="bc-bang"><thead><tr><th>Chỉ số</th><th class="phai-chu">Facebook</th><th class="phai-chu">Thực tế</th><th class="phai-chu" title="Facebook trừ thực tế">Facebook lệch</th><th class="phai-chu">Phần trăm</th></tr></thead>
      <tbody>${hang.map(([ten, a, b, f]) => html`<tr><td>${ten}</td><td class="phai-chu so">${f(a)}</td><td class="phai-chu so"><b>${f(b)}</b></td><td class="phai-chu so">${co(a) && co(b) ? f(a - b) : '–'}</td><td class="phai-chu so">${pt(a, b)}</td></tr>`)}</tbody></table></div></section>`;
  };
  const CHI_THU = ds => [{ ten: 'Chi quảng cáo', so: ds.map(x => x.chi), mau: '#e2852a' }, { ten: 'Doanh thu từ ads', so: ds.map(x => x.dt), mau: '#2f62b5' }];
  /* Phễu: thanh thu dần theo thang log (hiển thị hơn đơn cả nghìn lần), giữa hai bước là tỷ lệ đi tiếp */
  const phieu = t => {
    const max = Math.log10((t.hien_thi || 0) + 10), le = (a, b) => b && co(a) ? ptr(a / b) : '–';
    const buoc = [['mat', 'Hiển thị', t.hien_thi, ''], ['bam', 'Click link', t.click, `${le(t.click, t.hien_thi)} lượt hiển thị`], ['chat', 'Tin nhắn mới', t.tin_nhan, `${t0(t.chi_tin)} mỗi tin`], ['don', 'Đơn từ ads', t.don, `Chốt ${ptr(t.chot)}${t.don && t.mon ? `, ${roas(t.mon / t.don)} món một đơn` : ''}`]];
    return Tam.the({ icon: 'loc', ten: 'Từ hiển thị tới đơn' }, html`<ol class="pt-pheu">${buoc.map(([i, ten, so, phu]) => html`<li title="Bề ngang thanh là tương đối"><span class="pt-ph-ten">${hinh(i)}${ten}</span><span class="pt-ph-thanh"><i style="width:${(28 + 72 * Math.min(1, Math.log10((so || 0) + 10) / max)).toFixed(1)}%"><b class="so">${s0(so)}</b></i></span><small>${phu}</small></li>`)}</ol>`);
  };
  const nganSach = d => {
    const n = d.ngan_sach, g = d.nguong;
    return html`<section class="khoi">${tieu('vi', 'ngoc', 'Ngân sách camp đang bật', `Hiện tại, đã tiêu của ngày ${fmt.ngay(n.ngay)}`)}
      ${co(n.tong) ? html`<p class="pt-ns"><b class="so">${t0(n.tieu)}</b><span class="so">trên ${t0(n.tong)}</span></p>${thanhPt(n.tieu / n.tong, 'ngoc')}<p class="pt-ns-duoi"><span>Đã tiêu ${ptr(n.tieu / n.tong)}</span><span>Còn <b class="so kd-tot">${t0(n.con)}</b></span></p><p class="mo nho-chu">${n.co < n.camp ? `${s0(n.camp - n.co)} trong ${s0(n.camp)} camp chưa có ngân sách nên chưa cộng.` : `${s0(n.camp)} camp đang bật.`} Không đổi theo khoảng ngày.</p>`
        : html`<p class="mo">${n.camp ? `${s0(n.camp)} camp đang bật, chưa có số ngân sách. ${d.that ? 'Nối Facebook thì CRM lấy được ngân sách.' : 'CRM lấy số này ở tab "Ngân sách Ads" trên Sheet.'}` : 'Không có camp nào đang bật.'}</p>`}
      <div class="pt-nguong"><div><h3>Ngưỡng đánh giá</h3>${App.co('ms_camp') ? html`<button type="button" class="nut be phu" data-nguong>${icon('sua')}Sửa</button>` : ''}</div><span class="tt tot">Tốt: ROAS từ ${roas(g.tot)}</span><span class="tt dang">Đạt: từ ${roas(g.toi_thieu)}</span><span class="tt xau">Yếu: dưới ${roas(g.toi_thieu)}</span><small class="mo">Chỉ kết luận khi đã chi từ ${t0(g.chi)}</small></div></section>`;
  };

  /* Tên bấm được: lọc cả màn theo mã, Page, tài khoản đó */
  const tenLoc = (c, ten, r) => ['ma', 'page', 'tk'].includes(c) && ten !== 'Chưa rõ' ? html`<button type="button" class="pt-ten" data-loc-theo="${c}" data-gt="${ten}" title="Lọc cả màn theo ${hien(c, ten)}">${ten}${goi1(c, ten) ? html` <small class="pt-goi">${goi1(c, ten)}</small>` : ''}</button>` : c === 'camp' ? nutVao(c, r || { ten }) : html`<span class="pt-ten" title="${ten}">${ten}</span>`;
  const nutSao = (c, r) => {
    if (c === 'ngay' || r.ten === 'Chưa rõ') return '';
    const [loai, ten] = ['nhom', 'qc'].includes(c) ? ['camp', r.camp] : [c, r.ten];
    return html`<button type="button" class="pt-sao" data-sao="${loai}" data-gt="${ten}" aria-pressed="${String(!!r.sao)}" aria-label="Theo dõi ${ten}" title="${r.sao ? 'Bỏ theo dõi' : 'Theo dõi, luôn nằm trên cùng'}">${hinh('sao')}</button>`;
  };
  const HCAP = { tk: 'vi', page: 'co', ma: 'the', camp: 'chong' };
  const xepHang = (d, ds, tot) => html`<section class="khoi pt-hang ${tot ? 'tot' : 'yeu'}">${tot ? tieu('cup', 'la', 'ROAS cao nhất', `Chỉ xét dòng đã chi từ ${t0(d.nguong.chi)}`) : tieu('giam', 'do', 'ROAS thấp nhất', 'Nên xem lại trước khi chi tiếp')}
    <table><thead><tr><th></th><th></th><th>Chi phí</th><th>Đơn</th><th>Hoa hồng</th><th>ROAS</th></tr></thead><tbody>${ds.map(x => { const r = x.dong; return html`<tr><td class="pt-cap">${hinh(HCAP[x.cap])}<span>${x.nhan}</span></td>${r ? html`<td class="pt-ai">${tenLoc(x.cap, r.ten, r)}</td><td class="so">${t0(r.chi)}</td><td class="so">${s0(r.don)}</td><td class="so"><b class="${mauHH(r.hoa_hong)}">${t0(r.hoa_hong)}</b></td><td><b class="pt-r so ${r.danh_gia}" title="ROAS thật">${roas(r.roas)}</b></td>` : html`<td class="mo" colspan="5">${tot ? 'Chưa có dòng nào chi đủ' : 'Chưa đủ dòng để so'}</td>`}</tr>`; })}</tbody></table></section>`;

  /* ---------- Bảng chi tiết ---------- */
  /* Mũi tên kèm % tăng giảm. xau: tăng là tốt hay không rõ (chi phí thì không tô màu) */
  const doi = (v, giai, mau = true) => { if (!co(v)) return ''; const p = Math.round(v * 100) || 0; return html`<i class="pt-doi ${!p || !mau ? '' : p > 0 ? 'len' : 'xuong'}" title="${giai}">${p > 0 ? '▲ +' : p < 0 ? '▼ ' : ''}${p.toLocaleString('vi-VN')}%</i>`; };
  const tg = n => !co(n) ? '–' : !n ? '0đ' : Math.abs(n) < 1e6 ? fmt.so(Math.round(n / 1e3)) + 'k' : (n / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + ' tr';
  /* Mỗi cột một số để nhìn, xếp và lọc được. Số Facebook báo và số đầy đủ nằm ở chú thích khi rê chuột */
  const o2 = (n, giai = '', lop = '') => html`<b class="${lop}" title="${t0(n)}${giai}">${tg(n)}</b>`;
  const TREN_CAMP = d => ['camp', 'nhom', 'qc'].includes(d.cap), TEN_DG = r => khongDon(r) ? 'Không ra đơn' : DG[r.danh_gia]?.[0];
  const cotCua = d => {
    const camp = TREN_CAMP(d), du = (r, n) => !co(r.tuoi) || r.tuoi >= 2 * n;
    return [
      { k: 'ten', ten: CAP_QC.find(c => c[0] === d.cap)[1], loai: 'chu', v: r => [d.cap === 'ngay' ? fmt.ngay(r.ten) : hien(d.cap, r.ten), ...(camp ? [r.camp, r.nhom, r.id, r.ma, hien('tk', r.tk), hien('page', r.page)] : [])].filter(Boolean).join(' ') },
      ...(camp ? [{ k: 'tt', ten: 'Trạng thái', loai: 'chon', nhom: '', v: r => r.bat == null ? null : r.bat ? 'Đang bật' : 'Đã tắt', o: r => r.bat == null ? '–' : html`<span class="pt-bat ${r.bat ? 'bat' : ''}">${r.bat ? 'Bật' : 'Tắt'}</span>` },
        ...(d.cap === 'qc' ? [] : [{ k: 'tuoi', ten: 'Đã chạy', nhom: '', vd: 'ngày', v: r => r.tuoi, o: r => co(r.tuoi) ? `${s0(r.tuoi)} ngày` : '–' }])] : []),
      { k: 'danh_gia', ten: 'Đánh giá', loai: 'chon', nhom: '', v: TEN_DG, o: r => html`<div class="pt-dg">${danhGia(r)}${theCanh(r)}</div>` },
      { k: 'chi', ten: 'Chi phí', nhom: 'xem', vd: '150k', v: r => r.chi, o: r => o2(r.chi, '', khongDon(r) ? 'kd-xau' : '') },
      ...(camp && d.cap !== 'qc' ? [{ k: 'ngan_sach', ten: 'Ngân sách', nhom: 'xem', vd: '150k', v: r => r.ngan_sach, o: r => html`<span title="${t0(r.ngan_sach)}">${tg(r.ngan_sach)}</span>` }] : []),
      { k: 'don', ten: 'Đơn', nhom: 'xem', giai: 'Đơn đã chốt có ID quảng cáo', v: r => r.don, o: r => html`<b title="Facebook báo ${s0(r.don_fb)} đơn">${s0(r.don)}</b>` },
      { k: 'dt', ten: 'Doanh thu', nhom: 'xem', vd: '1tr', v: r => r.dt, o: r => o2(r.dt, `. Facebook báo ${t0(r.dt_fb)}`) },
      { k: 'roas', ten: 'ROAS', nhom: 'xem', vd: '4', v: r => r.roas, o: r => html`<b class="pt-r ${r.danh_gia}" title="Facebook báo ${roas(r.roas_fb)}">${roas(r.roas)}</b>` },
      { k: 'don_fb', ten: 'Đơn', day: 'Đơn Facebook báo', nhom: 'fb', v: r => r.don_fb, o: r => html`<span class="${r.canh && r.don_fb !== r.don ? 'pt-lech' : ''}">${s0(r.don_fb)}</span>` },
      { k: 'dt_fb', ten: 'Doanh thu', day: 'Doanh thu Facebook báo', nhom: 'fb', vd: '1tr', v: r => r.dt_fb, o: r => html`<span class="${r.canh?.lech ? 'pt-lech' : ''}" title="${t0(r.dt_fb)}">${tg(r.dt_fb)}</span>` },
      { k: 'roas_fb', ten: 'ROAS', day: 'ROAS Facebook báo', nhom: 'fb', vd: '4', v: r => r.roas_fb, o: r => roas(r.roas_fb) },
      ...(d.cap === 'ngay' ? [] : [3, 5, 7].flatMap(n => [
        { k: 'roas' + n, ten: 'ROAS', day: `ROAS ${n} ngày`, nhom: n, vd: '4', v: r => r.ngan?.[n]?.roas, o: r => { const x = r.ngan?.[n]; return x ? html`<b>${roas(x.roas)}</b>${doi(x.ss, 'So với ROAS 3 ngày')}` : '–'; } },
        { k: 'dt' + n, ten: 'Doanh thu', day: `Doanh thu ${n} ngày`, nhom: n, vd: '1tr', v: r => r.ngan?.[n]?.dt, o: r => { const x = r.ngan?.[n]; return x ? html`${o2(x.dt)}${doi(du(r, n) ? x.ss_dt : null, `So với ${n} ngày liền trước`)}` : '–'; } },
        { k: 'chi' + n, ten: 'Chi phí', day: `Chi phí ${n} ngày`, nhom: n, vd: '150k', v: r => r.ngan?.[n]?.chi, o: r => { const x = r.ngan?.[n]; return x ? html`${o2(x.chi)}${doi(du(r, n) ? x.ss_chi : null, `So với ${n} ngày liền trước`, false)}` : '–'; } }])),
      { k: 'hoa_hong', ten: 'Hoa hồng', nhom: 'hq', vd: '100k', v: r => r.hoa_hong, o: r => o2(r.hoa_hong, '', mauHH(r.hoa_hong)) },
      { k: 'ty_le', ten: 'Tỷ lệ ads', nhom: 'hq', loai: 'pt', v: r => r.ty_le, o: r => ptr(r.ty_le) },
      { k: 'chi_don', ten: 'Chi mỗi đơn', nhom: 'hq', vd: '100k', v: r => r.chi_don, o: r => html`<span title="${t0(r.chi_don)}">${tg(r.chi_don)}</span>` },
      { k: 'tin_nhan', ten: 'Số tin', day: 'Số tin nhắn', nhom: 'tin', v: r => r.tin_nhan, o: r => s0(r.tin_nhan) },
      { k: 'chi_tin', ten: 'Giá mỗi tin', nhom: 'tin', vd: '30k', v: r => r.chi_tin, o: r => html`<span title="${t0(r.chi_tin)}">${tg(r.chi_tin)}</span>` },
      { k: 'chot', ten: 'Tỷ lệ chốt', nhom: 'tin', loai: 'pt', v: r => r.chot, o: r => ptr(r.chot) },
    ];
  };
  const anhMau = (r, co) => anhSP(r.anh ? { ma: r.ten, anh: [r.anh] } : '', co);
  const oTen = (d, r) => {
    const camp = TREN_CAMP(d), ma = d.cap === 'ma' ? r.ten : r.ma, phu = !camp ? '' : [d.cap === 'nhom' && !d.vao?.camp && r.camp, d.cap === 'qc' && !d.vao?.nhom && r.nhom, ma, !d.vao?.tk && hien('tk', r.tk), !d.vao?.page && hien('page', r.page)].filter(x => x && x !== 'Chưa rõ').join(' · ');
    const anh = d.cap === 'qc' ? html`<button type="button" class="pt-anh pt-anh-qc" data-xem-qc="${r.id}" aria-label="Xem mẫu ${r.ten}">${anhMau(r, 'be')}</button>` : camp || d.cap === 'ma' ? html`<span class="pt-anh" title="${ma || 'Chưa rõ mã hàng'}">${MS.anh(ma || '', 'be')}</span>` : '';
    const ten = d.cap === 'qc' ? html`<button type="button" class="pt-ten pt-vao" data-xem-qc="${r.id}" title="${r.ten}. Bấm để xem mẫu">${r.ten}</button>` : CON[d.cap] && r.ten !== 'Chưa rõ' && (d.cap !== 'nhom' || d.that) ? nutVao(d.cap, r, html`${r.ten}${goi1(d.cap, r.ten) ? html` <small class="pt-goi">${goi1(d.cap, r.ten)}</small>` : ''}`) : html`<span class="pt-ten" title="${r.ten}">${r.ten}</span>`;
    return html`<div class="pt-o">${nutSao(d.cap, r)}${anh}<div>${d.cap === 'ngay' ? html`<b class="so">${fmt.ngay(r.ten)}</b>` : ten}${phu ? html`<small class="pt-phu" title="${phu}">${phu}</small>` : ''}</div></div>`;
  };
  const NHOM_COT = d => ({ xem: 'Khoảng đang xem', fb: 'Facebook báo', hq: 'Hiệu quả', tin: 'Tin nhắn', ...Object.fromEntries([3, 5, 7].map(n => [n, html`${n} ngày <small>${fmt.ngayNgan(congNgay(d.den, 1 - n))} – ${fmt.ngayNgan(d.den)}</small>`])) });
  const dongLop = r => `${r.sao ? 'pt-theo' : ''} ${nhomCanh(r) ? 'pt-c-' + nhomCanh(r) : khongDon(r) ? 'pt-xau' : ''}`;
  /* Điện thoại: thẻ gọn, số phụ của một dòng chỉ vẽ khi bấm Thêm số */
  const themDong = (d, r) => {
    const o3 = [['Hoa hồng', o2(r.hoa_hong, '', mauHH(r.hoa_hong))], ['Tỷ lệ ads', ptr(r.ty_le)], ['Chi mỗi đơn', tg(r.chi_don)], ['Tin nhắn', s0(r.tin_nhan)], ['Giá mỗi tin', tg(r.chi_tin)], ['Tỷ lệ chốt', ptr(r.chot)], ...(TREN_CAMP(d) && d.cap !== 'qc' ? [['Ngân sách', tg(r.ngan_sach)], ['Đã chạy', co(r.tuoi) ? `${s0(r.tuoi)} ngày` : '–']] : [])].filter(x => x[1] !== '–');
    const ngan = d.cap === 'ngay' ? [] : [3, 5, 7].filter(n => r.ngan?.[n]).map(n => { const x = r.ngan[n], du = !co(r.tuoi) || r.tuoi >= 2 * n; return [`${n} ngày`, html`${tg(x.chi)}${doi(du ? x.ss_chi : null, '', false)}`, html`${tg(x.dt)}${doi(du ? x.ss_dt : null, '')}`, html`${roas(x.roas)}${doi(x.ss, '')}`]; });
    return html`<div class="pt-ds-them"><div>${o3.map(([t, v]) => html`<span><small>${t}</small>${v}</span>`)}</div><table><thead><tr><th></th><th>Chi phí</th><th>Doanh thu</th><th>ROAS</th></tr></thead><tbody>${[[`Facebook báo ${s0(r.don_fb)} đơn`, tg(r.chi), tg(r.dt_fb), roas(r.roas_fb)], ...ngan].map(([t, ...v]) => html`<tr><th>${t}</th>${v.map(x => html`<td class="so">${x}</td>`)}</tr>`)}</tbody></table></div>`;
  };
  const bang = (d, ds, st, cot) => {
    const moi = soDong(); st.trang = Math.max(1, Math.min(st.trang, Math.ceil(ds.length / moi)));
    const trang = ds.slice((st.trang - 1) * moi, st.trang * moi), dau = phanTrang({ tong: ds.length, trang: st.trang, moi });
    st.dang = trang;
    if (dienThoai()) return html`${dau}<ul class="pt-ds">${trang.map((r, i) => { const mo = st.mo.has(r); return html`<li class="${dongLop(r)}">${oTen(d, r)}
      <div class="pt-ds-so">${[['Chi phí', o2(r.chi, '', khongDon(r) ? 'kd-xau' : '')], ['Đơn', html`<b>${s0(r.don)}</b>`], ['Doanh thu', o2(r.dt)], ['ROAS', html`<b class="pt-r ${r.danh_gia}">${roas(r.roas)}</b>`]].map(([t, v]) => html`<span><small>${t}</small>${v}</span>`)}</div>
      <div class="pt-ds-duoi">${r.bat == null ? '' : html`<span class="pt-bat ${r.bat ? 'bat' : ''}">${r.bat ? 'Bật' : 'Tắt'}</span>`}${khongDon(r) || DG[r.danh_gia] ? danhGia(r) : ''}${theCanh(r)}<button type="button" data-mo-dong="${i}" aria-expanded="${String(mo)}">Thêm số${icon('xuong')}</button></div><div data-them>${mo ? themDong(d, r) : ''}</div></li>`; })}</ul>`;
    const sau = cot.slice(1), nhom = [], N = NHOM_COT(d); for (const c of sau) { if (nhom.at(-1)?.k !== c.nhom) nhom.push({ k: c.nhom, n: 0 }); nhom.at(-1).n++; c.vach = nhom.at(-1).n === 1 && c.nhom ? 'vach' : ''; }
    return html`${dau}<table><thead><tr class="pt-nhom"><th></th>${nhom.map(n => html`<th colspan="${n.n}" class="${n.k ? 'vach' : ''}">${N[n.k] || ''}</th>`)}</tr><tr>${cot.map(c => App.cot.th(c, st.cot, c.vach))}</tr></thead>
      <tbody>${trang.map(r => html`<tr class="${dongLop(r)}"><td class="dau-the">${oTen(d, r)}</td>${sau.map(c => html`<td class="${c.loai === 'chon' ? '' : 'phai-chu so'} ${c.vach}">${c.o(r)}</td>`)}</tr>`)}</tbody></table>`;
  };

  const cachTinh = d => html`<details class="khoi pt-cach"><summary>Cách tính trên màn này</summary><ul>
    <li><b>ROAS thật, doanh thu thực</b>: ${d.that ? 'chỉ tính đơn POS Cake đã lên món và có ID quảng cáo. Đơn hủy, đơn hoàn đã trừ ra, người mới để lại số không tính là đơn. Vì vậy số có thể thấp hơn báo cáo theo Sheet.' : 'chỉ tính đơn đã chốt có ID quảng cáo, chưa trừ hàng hoàn.'}</li>
    ${d.that ? html`<li><b>Ghép đơn với camp</b>: ID quảng cáo trên đơn POS Cake phải trùng ID mẩu quảng cáo ở Facebook. Ngày tính theo ngày tạo đơn.</li>` : ''}
    <li><b>Tỷ lệ ads thực</b>: chi phí ads ÷ (doanh thu ads ÷ 1,08 × 82%).</li><li><b>Hoa hồng thực</b>: doanh thu ads ÷ 1,01 × 82% × (42% − tỷ lệ ads). Số âm là đang lỗ.</li>
    <li><b>3, 5, 7 ngày</b>: tính tới ngày cuối của khoảng đang xem. Phần trăm cạnh ROAS 5, 7 ngày là so với ROAS 3 ngày, như trên Sheet: mũi tên xuống nghĩa là 3 ngày gần đây đang tốt hơn. Phần trăm cạnh doanh thu, chi phí là so với đúng từng ấy ngày liền trước; camp chạy chưa đủ lâu để so thì để trống.</li>
    <li><b>Doanh thu khách cũ</b>: tiền của khách đã có đơn ở ngày trước đó, gồm cả người quay lại qua quảng cáo nên có thể trùng với doanh thu từ Ads. <b>Doanh thu Zalo, Gọi điện, Khác</b>: đơn không gắn ID quảng cáo.</li>
    <li><b>Lãng phí trong khoảng</b>: toàn bộ tiền chi của camp không ra đơn nào trong khoảng đang xem.</li>
    <li><b>Camp không ra đơn nào</b>: tổng tiền chi của những camp chưa ra đơn nào từ đầu kỳ, đầu tháng hoặc từ đầu. Đây là phần phí chắc chắn.</li>
    <li><b>Cảnh báo trước khi tắt</b>: so doanh thu Facebook báo với đơn thật của từng camp trong khoảng đang xem, lệch từ 30% thì nhắc. Đừng tắt vội: ROAS thật từ ${roas(d.hoa_von)} (hòa vốn), hoặc hôm nay chưa ra đơn nhưng 3 ngày gần nhất vẫn đạt.</li>
    <li><b>Cộng theo từng ngày</b>: cộng từng ngày một. Ngày nào camp không ra đơn thì tiền chi của camp ngày đó tính là lãng phí, dù ngày khác camp có đơn.</li>
    <li><b>Lũy kế</b> tính tới ngày cuối của khoảng đang xem và bắt đầu sớm nhất từ ${fmt.ngay(d.lang_phi.tu_id)}, vì trước đó đơn chưa ghi đủ ID quảng cáo.</li>
    <li>Mức 82% là cố định như trên Sheet. Màn Mã win và Camp đang chạy dùng tỷ lệ hoàn thật của từng mã, nên hai nơi có thể đánh giá khác nhau.</li>
    <li><b>Đang bật, đã tắt, số ngày chạy</b> lấy theo trạng thái mới nhất. <b>Ngân sách</b> lấy ở ${d.that ? 'Facebook' : 'tab Ngân sách Ads'}, chiến dịch ABO là tổng của các nhóm.</li><li><b>Theo dõi (ngôi sao)</b>: dòng được gắn luôn nằm trên cùng, cả đội cùng thấy.</li></ul></details>`;

  /* Ô chọn nhiều giá trị, có ô gõ để tìm. doi(ds) gọi mỗi khi chọn hoặc bỏ */
  const moChon = (nut, ten, ds, dang, doi, dt = {}) => {
    $('.pt-pop')?.remove();
    const m = document.createElement('div'), chon1 = new Set(dang), goi = tre(() => doi([...chon1]), 250); m.className = 'pt-pop'; m.popover = 'auto'; m.setAttribute('role', 'dialog'); m.setAttribute('aria-label', `Chọn ${CHON[ten][0]}`);
    ve(m, html`<div class="pt-tim">${icon('tim')}<input type="search" placeholder="Tìm ${CHON[ten][2]}" aria-label="Tìm ${CHON[ten][2]}" autocomplete="off"></div><p class="mo pt-pop-dau"><span>${CHON[ten][0]}</span><span>Doanh thu khoảng đang xem</span></p><div class="pt-pop-ds">${ds.map(t => html`<label><input type="checkbox" value="${t}" ${chon1.has(t) ? 'checked' : ''}><span>${t}${goi1(ten, t) ? html`<small>${ten === 'tk' ? 'ID …' : ''}${goi1(ten, t)}</small>` : ''}</span><b class="so ${dt[t] ? '' : 'khong'}" title="${fmt.tien(dt[t] || 0)}">${dt[t] ? App.bieuDo.tienGon(dt[t], dt[t]) : '0'}</b></label>`)}</div><p class="mo" hidden>Không có ${CHON[ten][2]} nào khớp.</p><div class="pt-pop-duoi"><button type="button" class="nut be phu" data-het>Bỏ chọn hết</button>${ten === 'page' && App.co('ms_camp') ? html`<button type="button" class="nut be phu" data-ten-page>${icon('sua')}Tên Page</button>` : ''}<button type="button" class="nut be chinh" data-xong>Xong</button></div>`);
    (nut.closest('[popover]') || nut.closest('.pt-dieu').parentElement).append(m); m.showPopover(); // nằm trong tấm lọc của điện thoại thì tấm đó vẫn mở
    if (!dienThoai()) { const r = nut.getBoundingClientRect(); m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + 'px'; m.style.top = Math.max(8, Math.min(r.bottom + 6, innerHeight - m.offsetHeight - 8)) + 'px'; }
    const o2 = $('[type=search]', m), chuan = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
    o2.addEventListener('input', () => { let n = 0; for (const l of $$('label', m)) { l.hidden = !chuan($('span', l).textContent).includes(chuan(o2.value.trim())); n += !l.hidden; } $('.mo:not(.pt-pop-dau)', m).hidden = n > 0; });
    on(m, 'change', '[type=checkbox]', i => { chon1[i.checked ? 'add' : 'delete'](i.value); goi(); });
    on(m, 'click', '[data-het]', () => { chon1.clear(); $$('[type=checkbox]', m).forEach(i => { i.checked = false; }); goi(); });
    on(m, 'click', '[data-xong]', () => m.hidePopover());
    const cuon = e => { if (!dienThoai() && !m.contains(e.target)) m.hidePopover(); }; addEventListener('wheel', cuon, { passive: true }); addEventListener('hashchange', cuon, { once: true });
    m.addEventListener('toggle', e => { if (e.newState === 'closed') { removeEventListener('wheel', cuon); removeEventListener('hashchange', cuon); nut.setAttribute('aria-expanded', 'false'); m.remove(); } });
    nut.setAttribute('aria-expanded', 'true'); if (!camUng()) o2.focus({ preventScroll: true });
  };

  /* Nối Sheet ngay tại màn: dán link, xem trước, nạp, đặt lịch bằng khung chung App.oSheet. xong(tt, coSoMoi) gọi khi đóng hộp */
  const hopSheet = (tt, xong) => {
    let moi = false;
    const d = App.modal({ tieuDe: tt.da_noi ? 'Google Sheet đang nối' : 'Nối Google Sheet', huongDan: 'nap-so-lieu', rong: 'rong', than: html`${tt.da_noi ? '' : html`<p class="mo pt-noi-dau">Nối một lần, từ đó CRM tự lấy số quảng cáo, doanh thu, ngân sách theo lịch bạn chọn.</p>`}<div data-khung></div>${tt.da_noi ? '' : html`<p class="mo pt-noi-khac">Chưa tiện nối Sheet? <a href="#nap-so-lieu">Nạp bằng tệp Excel</a></p>`}` });
    App.oSheet($('[data-khung]', d), { loai: 'du_an', tt, goi: 'CRM tự nhận các tab Quảng cáo, Doanh số, Ngân sách Ads, Vận đơn.', xong: s => { tt = s; if (s.vua_nap) { moi = true; if (!s.loi) d.dong(); } } });
    if (!camUng()) $('[data-sh-o]', d)?.focus({ preventScroll: true });
    d.addEventListener('close', () => xong(tt, moi));
  };

  /* ---------- Báo cáo từ POS Cake và Facebook: hai nguồn, mỗi nguồn một nút lấy số, một nút lấy cả hai ---------- */
  const G = '/api/ads/pos_fb';
  const nguonThat = (el, khoang, xong) => {
    let n = null, hen = 0, truocDang = false, daGan = false;
    /* Phần đang chờ -> nút đã bấm (pos, fb, tat, khoang). Chỉ nút đó quay; phần CRM tự lấy chỉ hiện chữ ở ô nguồn */
    const cho = new Map(), cuaNut = nut => [...cho.values()].some(v => v.nut === nut);
    const dang = () => n && (n.chay.dang || n.pos.dang), nay = v => fmt.gio(v).replace(' ' + fmt.ngay(homNay()), ''), luc = v => v ? `Lấy lúc ${nay(v)}` : 'Chưa lấy lần nào';
    /* Hai nguồn là hai ô nhỏ ở đầu màn: bấm tên xem đủ, bấm mũi tên lấy riêng nguồn đó */
    const nutLay = (phan, chu) => { const quay = cuaNut(phan), khoa = cho.has(phan); return html`<button type="button" class="nut-icon pt-ng-lay ${quay ? 'quay' : ''}" data-lay="${phan}" ${khoa ? 'disabled' : ''} aria-label="${chu}" title="${khoa ? 'Đang lấy' : chu}">${icon('lap')}</button>`; };
    const oNguon = (hinh1, mau, ten, phu, loi, nut) => html`<div class="pt-ng-o ${loi ? 'loi' : ''}"><button type="button" class="pt-ng-ten" data-ct-nguon title="Xem chi tiết">${o1(hinh1, mau)}<span><b>${ten}</b><small>${loi && loi !== true ? 'Lấy bị lỗi, xem lý do' : phu}</small></span></button>${nut}</div>`;
    const chuPos = () => n.pos.bat ? `${luc(n.pos.luc)}. ${s0(n.pos.don)} đơn${n.pos.tu ? ` từ ${fmt.ngay(n.pos.tu)}` : ''}, ${s0(n.pos.co_id)} đơn có ID quảng cáo, ${s0(n.pos.khop)} đơn khớp camp.` : 'Chưa bật kết nối POS Cake.';
    const chuFb = () => n.nguon === 'fb' ? `${luc(n.fb.luc)}. ${n.fb.tk.length} tài khoản${n.fb.dau ? `, có số từ ${fmt.ngay(n.fb.dau)}` : ''}.` : n.nguon === 'pos' ? `${luc(n.fb.luc)}. Đang tạm dùng tiền chi theo chiến dịch của POS Cake, chưa có tin nhắn, hiển thị, nhóm quảng cáo.` : 'Chưa nối.';
    /* Tài khoản chưa lấy được số: nói vì sao, số đang xem có thiếu không, có phải làm gì không */
    const VI_SAO = {
      su_co: ['Facebook đang quá tải hoặc gặp sự cố', 'Lỗi từ phía Facebook, thường tự hết sau vài phút. Bạn chưa cần làm gì.', 'Đã hỏng nhiều lượt liền. Mở Trình quản lý quảng cáo xem tài khoản này có vào được không, có đang bị hạn chế không.'],
      gioi_han: ['Facebook đang giới hạn số lần đọc', 'CRM hoặc công cụ khác vừa hỏi Facebook nhiều quá. Chờ CRM tự lấy lại, đừng bấm lấy số liên tục.', 'Vẫn bị giới hạn. Kiểm tra xem có công cụ khác đang dùng chung ứng dụng Facebook này không.'],
      quyen: ['Khóa chưa được xem tài khoản này', 'Vào Cài đặt doanh nghiệp, gán tài khoản này cho người dùng hệ thống với quyền Xem hiệu quả, rồi bấm Lấy số mới.', ''],
      cham: ['Facebook trả lời quá chậm', 'Thường tự hết. Bạn chưa cần làm gì.', 'Đã chậm nhiều lượt liền. Thử lấy lại vào lúc vắng hơn.'],
      mang: ['Máy chủ CRM không nối được tới Facebook', 'Có thể mạng chập chờn. Bạn chưa cần làm gì.', 'Đã mất nối nhiều lượt liền. Cần người quản trị kiểm tra mạng của máy chủ.'],
      khac: ['Facebook không trả số', '', ''],
    };
    /* Facebook chỉ cho hỏi một số lượt nhất định. Bị khóa tạm thì nói rõ, sắp chạm thì nhắc trước */
    const canhHan = ({ han: h, luc: l }) => h.tt === 'chan'
      ? html`<div class="nhac do kd-nhac">${icon('canh')}<div class="pt-canh-fb"><p><b>Facebook đang giới hạn số lần lấy số.</b> ${h.het ? `Lấy lại được từ khoảng ${nay(h.het)}.` : 'Facebook không nói khi nào hết, thường trong vòng một giờ.'} CRM tự lấy lại khi được.</p><p>${l ? `Số đang xem lấy lúc ${nay(l)}, chưa` : 'Chưa'} có chi phí mới nhất nên ROAS có thể đẹp hơn thật. Đừng bấm đồng bộ liên tục, càng hỏi càng bị khóa lâu.</p></div></div>`
      : h.tt === 'gan' ? html`<div class="nhac vang kd-nhac">${icon('canh')}<div class="pt-canh-fb"><p><b>Sắp chạm giới hạn của Facebook: đã dùng ${h.pct}%${h.tk.length ? ` ở ${h.tk.join(', ')}` : ''}.</b> Vẫn lấy được số. Bạn nên giãn các lần bấm đồng bộ, đủ 100% thì Facebook tạm khóa.</p></div></div>` : '';
    const canhFb = fb => {
      const nhom = {}; for (const h of fb.hong) (nhom[VI_SAO[h.loai] ? h.loai : 'khac'] ||= []).push(h);
      const nang = fb.hong.some(h => h.lan >= 3 || h.loai === 'quyen'), cu = fb.hong.map(h => h.luc).filter(Boolean).sort()[0];
      return html`<div class="nhac ${nang ? 'do' : 'vang'} kd-nhac">${icon('canh')}<div class="pt-canh-fb">${Object.entries(nhom).map(([l, ds]) => { const [vi, lam1, lam2] = VI_SAO[l], lau = Math.max(...ds.map(h => h.lan)); return html`<p><b>${ds.map(h => h.tk).join(', ')} chưa lấy được số mới.</b> ${vi}${l === 'khac' ? `: ${ds[0].loi.replace('Facebook không trả số: ', '')}` : ''}${ds[0].ma ? ` (mã ${ds[0].ma})` : ''}. ${l === 'gioi_han' && fb.han.het ? `Lấy lại được từ khoảng ${nay(fb.han.het)}. ` : ''}${lau >= 3 && lam2 || lam1}</p>`; })}
        <p>${cu ? `Số cũ lúc ${nay(cu)} vẫn giữ nguyên, nhưng` : 'Vì vậy'} chi phí mới nhất đang thiếu phần của ${fb.hong.length > 1 ? 'các tài khoản này' : 'tài khoản này'}, ROAS có thể đẹp hơn thật.${fb.thu_lai ? ` CRM tự thử lại khoảng ${fb.thu_lai.slice(11, 16)}.` : ''}<button type="button" class="nut be" data-lay="fb" ${cho.has('fb') ? 'disabled' : ''}>Thử lại ngay</button></p></div></div>`;
    };
    const veLai = () => {
      if (!n) return;
      const { fb, pos, chay: c } = n, [tu] = khoang(), chinh = $('.dau > [data-lay=tat]', el), loiFb = c.dang ? '' : fb.loi, chan = !c.dang && fb.han.tt === 'chan', loi = [pos.loi && `POS Cake: ${pos.loi}`, loiFb && !chan && !fb.hong.length && `Facebook: ${loiFb}`].filter(Boolean).join('. ');
      if (chinh) { ve(chinh, html`${icon('lap')}<span>${cuaNut('tat') ? 'Đang đồng bộ' : 'Đồng bộ ngay'}</span>`); chinh.setAttribute('aria-label', 'Đồng bộ ngay'); chinh.classList.toggle('pt-quay', cuaNut('tat')); chinh.disabled = cuaNut('tat') || !(n.nguon || pos.bat); }
      ve($('[data-nguon]', el), html`${oNguon('don', 'ngoc', 'POS Cake', pos.dang || cho.has('pos') ? 'Đang lấy đơn mới' : pos.bat ? `${pos.luc ? nay(pos.luc) + ', ' : ''}${s0(pos.don)} đơn` : 'Chưa nối', pos.loi, pos.bat ? nutLay('pos', 'Lấy đơn mới từ POS Cake') : n.noi ? html`<a class="nut be chinh" href="#ket-noi">Nối</a>` : '')}
        ${oNguon('loa', 'xanh', 'Facebook', c.dang ? `${c.viec}${c.tong ? ` (${c.xong}/${c.tong})` : ''}` : n.nguon === 'fb' ? `${fb.luc ? nay(fb.luc) + ', ' : ''}${loiFb && fb.hong.length ? `${fb.tk.length - fb.hong.length}/` : ''}${fb.tk.length} tài khoản` : n.nguon ? 'Tạm lấy từ POS Cake' : n.noi ? 'Chưa nối' : 'Nhờ quản lý nối', loiFb && fb.hong.length ? true : loiFb, html`${n.nguon ? nutLay('fb', 'Lấy chi phí mới từ Facebook') : ''}${n.noi ? html`<button type="button" class="nut be ${n.nguon === 'fb' ? 'phu' : 'chinh'}" data-noi-fb>${n.nguon === 'fb' ? 'Tài khoản' : fb.co_khoa ? 'Chọn tài khoản' : 'Nối'}</button>` : ''}`)}`);
      const thieu = n.nguon && fb.dau && tu < fb.dau, tinh = $('.pt-tinh', el), xau = chan || loiFb || pos.loi;
      if (tinh) { ve(tinh, html`<span>${dang() ? 'Đang lấy số mới' : chan ? 'Facebook đang giới hạn' : loiFb ? 'Facebook lỗi, số có thể thiếu' : pos.loi ? 'POS Cake lỗi, có thể thiếu đơn' : thieu ? 'Đầu kỳ chưa có chi phí' : !n.nguon ? 'Chưa nối Facebook' : !pos.bat ? 'POS Cake chưa nối' : `Lấy lúc ${nay(fb.luc || pos.luc)}`}</span>${hinh('toi')}`); tinh.className = `pt-tinh ${dang() ? '' : xau ? 'xau' : thieu || !n.nguon || !pos.bat ? 'vang' : 'tot'}`; }
      ve($('[data-nguon-loi]', el), html`${c.dang || n.nguon !== 'fb' ? '' : canhHan(fb)}${loiFb && fb.hong.length && !(chan && fb.hong.every(h => h.loai === 'gioi_han')) ? canhFb(fb) : ''}${loi ? html`<div class="nhac do kd-nhac">${icon('canh')}<span>${loi}</span></div>` : ''}${thieu ? html`<div class="nhac vang kd-nhac">${icon('canh')}<div>Từ ${fmt.ngay(tu)} đến trước ${fmt.ngay(fb.dau)} chưa có chi phí.<button type="button" class="nut be" data-lay-khoang ${c.dang ? 'disabled' : ''}>${cuaNut('khoang') ? 'Đang lấy' : 'Lấy khoảng này'}</button></div></div>` : ''}`);
    };
    const chiTiet = () => {
      if (!n) return; const [tu, den] = khoang();
      const dt = dienThoai(), m = App.modal({ tieuDe: 'Nguồn số liệu', huongDan: 'ads-pos', than: html`${dt ? html`<div class="pt-ng-loi">${new An($('[data-nguon-loi]', el).innerHTML)}</div>` : ''}<dl class="pt-ng-ct"><dt>Đơn hàng từ POS Cake</dt><dd>${chuPos()}${n.pos.loi ? html`<span class="kd-xau">${n.pos.loi}</span>` : ''}${dt && !n.pos.bat && n.noi ? html`<a class="nut be" href="#ket-noi">Nối POS Cake</a>` : ''}</dd><dt>Chi phí từ Facebook</dt><dd>${chuFb()}${n.fb.loi ? html`<span class="kd-xau">${n.fb.loi}</span>` : ''}${dt && n.noi ? html`<button type="button" class="nut be" data-noi-fb>${n.nguon === 'fb' ? 'Tài khoản, khóa Facebook' : 'Nối Facebook'}</button>` : ''}</dd>${n.nguon === 'fb' ? html`<dt>Giới hạn của Facebook</dt><dd>${{ chan: 'Đang bị giới hạn, chưa lấy được số mới.', mot: `Đang giới hạn ${n.fb.han.tk.join(', ')}.`, gan: `Đã dùng ${n.fb.han.pct}% lượt cho phép, sắp chạm.`, on: `Đã dùng ${n.fb.han.pct}% lượt cho phép, còn thoải mái.` }[n.fb.han.tt] || 'Chưa có thông tin, sẽ biết sau lượt lấy tới.'}</dd>` : ''}</dl>
        ${n.nguon ? html`<p class="mo">CRM tự lấy ${n.nguon === 'pos' ? '3 giờ' : 'mỗi giờ'} một lần. Thấy số của khoảng đang xem chưa đúng thì lấy lại riêng khoảng đó.</p><button type="button" class="nut" data-lay-khoang ${n.chay.dang ? 'disabled' : ''}>${icon('lap')}Lấy lại ${fmt.ngayNgan(tu)} đến ${fmt.ngayNgan(den)}</button>` : ''}` });
      on(m, 'click', '[data-lay-khoang]', async b => { await lay(b, { phan: 'tat', tu, den }); m.close(); });
      on(m, 'click', '[data-lay]', async b => { await lay(b, { phan: b.dataset.lay }); m.close(); }); on(m, 'click', '[data-noi-fb]', async b => { await noiFb(b); m.close(); });
    };
    const xem = async () => {
      clearTimeout(hen);
      try { n = await api.get(G + '/nguon'); } catch (e) { if (cho.size && el.isConnected) hen = setTimeout(() => el.isConnected && xem(), 4000); else if (el.isConnected) App.toast(e.message, 'loi'); return; }
      /* POS Cake chạy ở luồng riêng, có thể vài giây sau mới bắt đầu: xong khi giờ lấy đã đổi, hoặc chờ 15 giây mà không thấy chạy */
      const het = [...cho].filter(([p, v]) => p === 'fb' ? !n.chay.dang : !n.pos.dang && (n.pos.luc !== v.luc || Date.now() - v.tu > 15000)).map(([p]) => p);
      for (const p of het) cho.delete(p);
      /* Số có thể về trước khi màn được gắn vào trang: vẫn vẽ, chỉ thôi hỏi tiếp khi người dùng đã sang màn khác */
      veLai();
      if (dang() || cho.size) hen = setTimeout(() => el.isConnected && xem(), 2000);
      if (het.length) { const loi = het.map(p => n[p].loi).find(Boolean); App.toast(loi || (het.length > 1 ? 'Đã lấy xong số mới' : het[0] === 'pos' ? 'Đã lấy xong đơn POS Cake' : 'Đã lấy xong số Facebook'), loi ? 'loi' : undefined); xong(); }
      else if (truocDang && !dang() && !cho.size) xong(); /* CRM vừa tự lấy xong: thay số, không cần báo */
      truocDang = dang();
    };
    const theo = (nut, phan) => { for (const p of phan) cho.set(p, { nut, luc: n?.pos.luc, tu: Date.now() }); veLai(); clearTimeout(hen); hen = setTimeout(xem, 900); };
    const lay = async (nut, body, ten = body.phan) => { let kq; if (await App.lam(nut, async () => { kq = await api.post(G + '/dong_bo', body); })) { theo(ten, kq.dang_lay); const h = kq.han; if (h?.tt === 'chan') App.toast(`Facebook đang giới hạn, chưa lấy được chi phí mới.${h.het ? ` Thử lại từ ${nay(h.het)}` : ''}`, 'loi'); else if (h?.tt === 'gan') App.toast(`Facebook đã dùng ${h.pct}% lượt cho phép. Đang lấy số, nên giãn các lần bấm`); } };
    const chonTk = ({ tk }) => {
      const m = App.modal({ tieuDe: 'Chọn tài khoản quảng cáo', huongDan: 'ads-pos', nut: 'Lưu và lấy số', than: html`<p class="mo">Chỉ chọn tài khoản chạy cho Msmile. Lần đầu CRM lấy 30 ngày gần nhất.</p><div class="pt-tk">${tk.map(t => html`<label class="${t.tien_te === 'VND' ? '' : 'mo'}"><input type="checkbox" value="${t.id}" ${t.chon ? 'checked' : ''} ${t.tien_te === 'VND' ? '' : 'disabled'}><span>${t.ten}<small>${t.id}${t.chay ? '' : ', đang bị tắt'}${t.tien_te === 'VND' ? '' : `, tính bằng ${t.tien_te} nên chưa lấy được`}</small></span></label>`)}</div>
        <button type="button" class="nut be phu" data-khoa-moi>Dán khóa khác</button>`,
        luu: async () => { await api.post(G + '/tk', { tk: $$('.pt-tk input:checked', m).map(i => i.value) }); theo('fb', ['fb']); } });
      on(m, 'click', '[data-khoa-moi]', () => { m.close(); danKhoa(); });
    };
    const danKhoa = () => App.modal({ tieuDe: 'Nối Facebook', huongDan: 'ads-pos', nut: 'Kiểm tra khóa', than: html`<p>CRM chỉ đọc số. Khóa này không bật tắt camp hay đổi ngân sách được nếu bạn chỉ cấp đúng quyền <b>ads_read</b>.</p><ol class="pt-cach-noi"><li>Cần là quản trị viên của doanh nghiệp giữ tài khoản quảng cáo Msmile. Mở <a href="https://developers.facebook.com/apps" target="_blank" rel="noopener noreferrer">trang Ứng dụng</a>, tạo ứng dụng cho API Tiếp thị, gắn vào đúng doanh nghiệp đó. Có sẵn ứng dụng thì dùng lại.</li><li>Mở <a href="https://business.facebook.com/settings/system-users" target="_blank" rel="noopener noreferrer">Cài đặt doanh nghiệp, mục Người dùng hệ thống</a>, thêm một người dùng hệ thống.</li><li>Bấm Gán tài sản: chọn <b>ứng dụng</b> vừa tạo, rồi chọn các tài khoản quảng cáo Msmile với quyền Xem hiệu quả.</li><li>Bấm Tạo mã, chọn ứng dụng đó, chọn thời hạn, tích quyền ads_read, rồi chép mã. Facebook chỉ hiện mã một lần.</li></ol><p class="mo nho-chu">Không thấy ads_read hoặc không bấm được Tạo mã: thường do chưa gán ứng dụng ở bước 3, hoặc ứng dụng chưa có API Tiếp thị.</p>${o('Khóa Facebook', html`<input name="khoa" type="text" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" placeholder="EAA…" required>`)}<p class="mo nho-chu">Khóa chỉ lưu trên máy chủ CRM, không ai xem lại được. Đừng gửi khóa qua tin nhắn.</p>`,
      luu: async f => { const kq = await api.post(G + '/khoa', { khoa: f.khoa }); xem(); setTimeout(() => chonTk(kq), 50); } });
    const noiFb = async b => { if (!n.fb.co_khoa) return danKhoa(); let kq = null, loi = ''; await App.lam(b, async () => { try { kq = await api.get(G + '/tk'); } catch (e) { loi = e.message; } }); if (kq) chonTk(kq); else { App.toast(loi, 'loi'); danKhoa(); } };
    return { bat() {
      if (daGan) return veLai();
      daGan = true; xem();
      on(el, 'click', '[data-lay]', b => lay(b, { phan: b.dataset.lay }));
      on(el, 'click', '[data-ct-nguon]', chiTiet); on(el, 'click', '[data-lay-khoang]', b => { const [tu, den] = khoang(); lay(b, { phan: 'fb', tu, den }, 'khoang'); });
      on(el, 'click', '[data-noi-fb]', noiFb);
    } };
  };

  const man = M => ({
    async render(el, q) {
      const capCo = M.that ? CAP_QC : CAP;
      let [k, tu, den] = ky.doc(q), loc = Object.fromEntries(LOC.map(x => [x, q[x] || ''])), cap = capCo.some(c => c[0] === q.cap) ? q.cap : 'camp', lan = 0, thoi = null;
      const st = { trang: 1, mo: new Set(), cot: App.cot.moi(), loai: '', luy: nho.lay('pt-luy-ky') || 'ky', phi: 'xem' }, kho = new Map();
      /* duong: các dòng đã bấm qua, từ ngoài vào trong. b: bảng của nấc đang đứng, null là đang ở bảng ngoài cùng */
      let b = null, duong = []; try { duong = JSON.parse(q.vao || '[]').filter(v => Array.isArray(v) && CON[v[0]] && v.length === 4 && v.every(x => typeof x === 'string')).slice(0, 4); } catch { /* đường dẫn chép thiếu thì mở bảng ngoài */ }
      let muc = MUC.some(x => x[0] === q.muc) ? q.muc : duong.length || q.cap ? 'bang' : '';
      const trongLa = () => Object.assign({}, ...duong.map(([c, ten, camp, tk]) => c === 'camp' ? { camp: ten, tk } : c === 'nhom' ? { nhom: ten, camp, tk } : { [c]: ten })), nac = () => duong.length ? CON[duong.at(-1)[0]] : cap;
      const hoiCon = () => ({ ...hoi(), cap: nac(), trong: JSON.stringify(trongLa()) }), layKho = async h => { const k = JSON.stringify(h); if (!kho.has(k)) kho.set(k, await layAds(M.goc, h)); return kho.get(k); };
      const B = () => b || d, nhanCon = r => { b = r && { ...r, that: M.that, vao: trongLa() }; };
      const hoi = () => MS.sach({ tu, den, ...loc, cap }), nhanGoi = () => { GOI = d.ten_goi || GOI; };
      let [d, sh] = await Promise.all([layAds(M.goc, hoi()), M.that || !App.co('ms_nap') ? null : api.get('/api/nhap_sheet', { loai: 'du_an' }).catch(() => null)]);
      const nguon = M.that ? nguonThat(el, () => [tu, den], () => { if (!d.co_du_lieu) return App.lamMoi(); kho.clear(); return lay(); }) : null;
      /* Mở từ menu mà hôm nay chưa có số thì hiện luôn 7 ngày gần nhất có số, khỏi gặp màn trống */
      if (d.co_du_lieu && !q.ky && !d.tong.chi) { if (d.ngay_du >= congNgay(homNay(), -6)) [k, tu, den] = ['7', ...ky.khoang('7')]; else [k, tu, den] = ['chon', congNgay(d.ngay_du, -6), d.ngay_du]; d = await layAds(M.goc, hoi()); }
      const moSheet = async (lam) => { try { sh ||= await api.get('/api/nhap_sheet', { loai: 'du_an' }); hopSheet(sh, (tt, moi) => { sh = tt; if (el.isConnected) lam(moi); }); } catch (e) { App.toast(e.message, 'loi'); } };
      if (!d.co_du_lieu && M.that) { ve(el, html`<div class="dau pt-dau-man">${o1('loc', 'chinh')}<div><h1>${M.ten}</h1><p>Đơn từ POS Cake, chi phí từ Facebook</p></div><div class="pt-ng" data-nguon></div><button type="button" class="nut chinh" data-lay="tat"></button></div><div data-nguon-loi></div><section class="khoi">${trong('Chưa có số quảng cáo', 'Nối Facebook rồi bấm Đồng bộ ngay, CRM lấy 30 ngày gần nhất.')}</section>`); return nguon.bat(); }
      if (!d.co_du_lieu) { ganKy(el, r => App.diToi(M.ma, MS.sach(ky.q(r.ky, r.tu, r.den)))); return ve(el, html`<div class="dau"><h1>${M.ten}</h1></div>${thanhKy(k, tu, den)}${sh && !sh.da_noi ? html`<section class="khoi">${trong('Chưa có số quảng cáo', 'Dán link Google Sheet đang dùng, CRM tự lấy số và cập nhật mỗi ngày.', html`<button type="button" class="nut chinh" data-noi-sheet>Nối Google Sheet</button>`)}</section>` : chuaCo}`), on(el, 'click', '[data-noi-sheet]', () => moSheet(moi => { if (moi) App.lamMoi(); })); }
      const oLoc = (ten, ds, rong, nhan) => html`<select name="${ten}" aria-label="${nhan}"><option value="">${rong}</option>${ds.map(([v, t]) => html`<option value="${v}">${t}</option>`)}</select>`;
      ve(el, html`<div class="dau pt-dau-man">${o1('loc', 'chinh')}<div><h1>${M.ten}</h1><p data-nap></p>${M.that ? html`<button type="button" class="pt-tinh" data-ct-nguon></button>` : ''}</div>${M.that ? html`<div class="pt-ng" data-nguon></div><button type="button" class="nut chinh" data-lay="tat"></button>` : App.co('ms_nap') ? html`<button type="button" class="nut" data-dong-bo></button>` : ''}</div>
        <div class="khoi pt-dieu">${thanhKy(k, tu, den)}<div class="pt-tim">${icon('tim')}<input type="search" name="tim" maxlength="200" autocomplete="off" enterkeyhint="search" placeholder="Tìm mã, camp, Page" aria-label="Tìm mã, camp, nhóm, Page, tài khoản" title="Gõ nhiều chữ để lọc hẹp hơn: BD577 Page 2. Dấu phẩy nghĩa là hoặc: BD577, BD522"></div><button type="button" class="nut pt-mo-tim" data-mo-tim aria-label="Tìm mã, camp, Page">${icon('tim')}</button><button type="button" class="nut pt-mo-loc" data-mo-loc aria-haspopup="dialog"></button><div class="pt-loc" role="group" aria-label="Bộ lọc"><h2>Bộ lọc</h2>${['ma', 'tk', 'page'].map(x => html`<button type="button" class="nut pt-chon" data-chon="${x}" aria-haspopup="dialog" aria-expanded="false"></button>`)}${oLoc('tt', TT, 'Trạng thái', 'Trạng thái camp')}<button type="button" class="nut pt-chon pt-nut-them" data-them-loc aria-haspopup="dialog" aria-expanded="false"></button><div class="pt-them"><h3>Lọc nhanh</h3><div class="pt-nhanh" role="group" aria-label="Lọc nhanh">${NHANH.map(([t, giai], i) => html`<button type="button" class="pt-chip" data-nhanh="${i}" title="${giai}">${t}</button>`)}</div><h3>Thêm điều kiện</h3>${oLoc('kq', KQ, 'Kết quả', 'Kết quả của camp')}${oLoc('chi', CHI, 'Mức chi', 'Mức chi của camp trong khoảng đang xem')}${oLoc('tuoi', TUOI, 'Số ngày chạy', 'Số ngày chạy')}${oLoc('loai', LOAI_C, 'Loại camp', 'Loại camp')}${['nguoi', 'uu'].map(x => html`<button type="button" class="nut pt-chon" data-chon="${x}" aria-haspopup="dialog" aria-expanded="false"></button>`)}</div><button type="button" class="nut phu pt-bo" data-bo-loc title="Bỏ hết điều kiện lọc" hidden>${icon('dong')}<span>Bỏ lọc</span></button><button type="button" class="nut chinh pt-xong" data-xong-loc>Xong</button></div><div class="pt-dang-loc" data-dang-loc></div></div>
        ${M.that ? html`<div data-nguon-loi></div>` : html`<div data-nguon></div>`}<div data-than></div>`);
      const than = $('[data-than]', el), oTim = $('[name=tim]', el);
      const dangLoc = () => LOC.some(x => loc[x]), O_NHANH = ['tt', 'tuoi', 'loai', 'kq', 'chi'], dungNhanh = n => O_NHANH.every(x => loc[x] === (n[x] || ''));
      const veLoc = () => {
        datKy(el, k, tu, den);
        for (const b of $$('[data-chon]', el)) { const x = b.dataset.chon, ds = loc[x].split('|'), [, rong, ten, i] = CHON[x]; b.classList.toggle('dang-loc', !!loc[x]); ve(b, html`${hinh(i)}<span>${!loc[x] ? rong : ds.length > 1 ? `${ds.length} ${ten}` : hien(x, ds[0])}</span>${icon('xuong')}`); }
        for (const s of $$('.pt-loc select', el)) { s.value = loc[s.name]; s.classList.toggle('dang-loc', !!s.value); }
        if (document.activeElement !== oTim) oTim.value = loc.tim;
        oTim.parentElement.classList.toggle('dang-loc', !!loc.tim); $('.pt-bo', el).hidden = !dangLoc();
        const ten = NHAN1, them = THEM.filter(x => loc[x]), dang = LOC.filter(x => x !== 'tim').flatMap(x => !loc[x] ? [] : ten[x] ? [[x, loc[x], ten[x][loc[x]]]] : loc[x].split('|').map(v => [x, v, hien(x, v)]));
          const nt = $('[data-them-loc]', el); ve(nt, html`${icon('loc')}<span>Thêm lọc</span>${them.length ? html`<em>${them.length}</em>` : icon('xuong')}`); nt.classList.toggle('dang-loc', !!them.length); nt.title = dang.filter(x => THEM.includes(x[0])).map(x => x[2]).join(', ');
          $$('[data-nhanh]', el).forEach(b => b.setAttribute('aria-pressed', String(dungNhanh(NHANH[b.dataset.nhanh][2]))));
        ve($('[data-mo-loc]', el), html`${icon('loc')}Lọc${dang.length ? html`<em>${dang.length}</em>` : ''}`); $('[data-mo-loc]', el).classList.toggle('dang-loc', !!dang.length);
        ve($('[data-dang-loc]', el), dang.map(([x, v, t]) => html`<button type="button" data-bo-mot="${x}" data-gt="${v}" aria-label="Bỏ lọc ${t}">${t}${icon('dong')}</button>`));
        $('[data-nap]', el).textContent = M.that && dienThoai() ? `Số đủ tới ${fmt.ngayNgan(d.ngay_du)}` : (den > d.ngay_du ? `Số mới đủ tới ${fmt.ngay(d.ngay_du)}. Ngày sau đó số còn đang đổ về, có thể xấu hơn thật. ` : '') + (M.that ? den > d.ngay_du ? '' : 'Số tự cập nhật trong ngày' : d.nap_luc ? `Nạp lúc ${fmt.gio(d.nap_luc)}.` : '');
      };
      /* Nút đồng bộ và lời nhắc đi theo tình trạng nối Sheet: chưa nối thì mời nối, lấy hỏng thì chỉ chỗ sửa */
      const veNguon = () => {
        if (M.that) return nguon.bat();
        const nut = $('[data-dong-bo]', el), cu = d.ngay_du < congNgay(homNay(), -1), noi = sh?.da_noi;
        if (nut) ve(nut, html`${icon('lap')}${sh && !noi ? 'Nối Google Sheet' : 'Đồng bộ số mới'}`);
        ve($('[data-nguon]', el), noi && sh.loi ? html`<div class="nhac do kd-nhac">${icon('canh')}<div>Lần lấy số gần nhất bị lỗi: ${sh.loi}.<button type="button" class="nut be" data-noi-sheet>Xem và sửa</button></div></div>`
          : cu && !noi ? html`<div class="nhac vang kd-nhac">${icon('canh')}<div>Số quảng cáo mới đủ tới ${fmt.ngay(d.ngay_du)}. ${sh ? html`Nối Google Sheet một lần, CRM tự lấy số mới mỗi ngày.<button type="button" class="nut be chinh" data-noi-sheet>Nối Google Sheet</button>` : App.co('ms_nap') ? '' : 'Nhờ quản lý cập nhật số.'}</div></div>` : '');
      };
      const dongXem = () => B().ds.filter(LOAI.find(x => x[0] === st.loai)[2]);
      const veBang = () => {
        const v = $('.pt-bang', than), d = B(); if (!v) return;
        ve($('[data-duong]', than), duong.length ? html`<button type="button" data-len="0">Tất cả ${capCo.find(c => c[0] === cap)[1].toLowerCase()}</button>${duong.map(([c, ten], i) => html`${hinh('toi')}${i === duong.length - 1 ? html`<b title="${ten}">${hien(c, ten)}</b>` : html`<button type="button" data-len="${i + 1}" title="${ten}">${hien(c, ten)}</button>`}`)}` : '');
        if (than.offsetHeight) than.style.minHeight = than.offsetHeight + 'px'; // bảng mới ngắn hơn thì trang vẫn đứng yên chỗ đang xem
        $$('[data-cap]', than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.cap === nac())));
        const loai = $('.pt-loai', than), hangLoc = loai._hang ||= $('[data-loai-ds]', loai); // giữ lại hàng lọc nhanh vì khung bảng bị vẽ lại mỗi lần
        ve(hangLoc, LOAI.map(([m, t, f]) => [m, t, d.ds.filter(f).length]).filter(([m, , n]) => n || m === st.loai || !['giu', 'nham', 'kt'].includes(m)).map(([m, t, n]) => html`<button type="button" class="pt-chip ${m}" data-loai="${m}" aria-pressed="${String(st.loai === m)}">${CANH[m] ? hinh(CANH[m][0]) : ''}${t} ${dem(n)}</button>`));
        const xep = $('[name=xep]', than); xep.hidden = nac() === 'ngay'; xep.value = !st.cot.xep ? 'chi' : st.cot.xep === 'roas' && !st.cot.giam ? 'roas_thap' : XEP.some(x => x[0] === st.cot.xep) ? st.cot.xep : '';
        const cot = cotCua(d), ds = App.cot.loc(dongXem(), cot, st.cot, { uu: r => r.sao });
        ve($('[data-loc-cot]', than), App.cot.the(cot, st.cot));
        ve(v, ds.length ? bang(d, ds, st, cot) : html`<div class="khoi">${trong(!d.ds.length ? 'Không có dòng nào' : Object.keys(st.cot.loc).length ? 'Không có dòng nào khớp điều kiện lọc cột' : 'Không có dòng nào thuộc loại này')}</div>`);
        /* Máy tính: lọc nhanh nằm cùng hàng với số trang, dính theo bảng cả khi phóng to. Điện thoại: đứng trên danh sách, cạnh ô xếp */
        if (dienThoai()) loai.prepend(hangLoc); else { let t = $('.phan-trang', v); if (!t) { t = document.createElement('div'); t.className = 'phan-trang'; v.prepend(t); } t.insertBefore(hangLoc, $('nav', t)); }
        if (d.cap === 'qc') layMau(ds.slice((st.trang - 1) * soDong(), st.trang * soDong()));
      };
      /* Ảnh mẫu và trạng thái: hỏi đúng các quảng cáo đang nhìn, mỗi quảng cáo một lần */
      const layMau = async ds => {
        const can = ds.filter(r => !r.hoi && /^\d{5,30}$/.test(r.id)); if (!can.length) return;
        can.forEach(r => { r.hoi = true; }); const luc = B();
        try { for (let i = 0; i < can.length; i += 60) { const nhom = can.slice(i, i + 60), kq = await api.post(M.goc + '/mau', { ids: nhom.map(r => r.id) }); for (const r of nhom) { r.anh = kq.anh[r.id] || r.anh; r.bat = kq.bat[r.id] ?? r.bat; } } } catch { return; /* chưa có ảnh thì bảng vẫn đủ số */ }
        if (el.isConnected && B() === luc) giuCho(veBang);
      };
      /* Popup cây chiến dịch, nhóm, quảng cáo. Số lấy bằng đúng bộ lọc của bảng */
      const moCay = (camp, tk, them = {}) => App.cayQC({ goc: M.goc, camp, tk, tenPage: v => goi1('page', v) || v, lay: c => layKho({ ...hoi(), cap: c, trong: JSON.stringify(tk ? { camp, tk } : { camp }) }), ...them });
      /* Thay số mà chỗ đang nhìn không xê dịch: nhớ khối đang ở gần đầu màn, vẽ xong kéo trang cho khối đó về đúng chỗ cũ */
      const giuCho = f => {
        const dinh = $('.pt-dieu', el).getBoundingClientRect().bottom, o = s => $(s, than), cao = s => o(s)?.getBoundingClientRect().top;
        const moc = cao('#pt-chi-tiet') < innerHeight * .7 ? '#pt-chi-tiet' : ['.pt-so', '.pt-tab', '[data-muc-than]'].filter(s => cao(s) <= dinh + 120).at(-1), cu = moc && cao(moc), y0 = scrollY, v = o('.pt-bang'), [ngang, doc] = v ? [v.scrollLeft, v.scrollTop] : [0, 0];
        f(); const m = o('.pt-bang'), giuBang = () => { if (m) { m.scrollLeft = ngang; m.scrollTop = doc; } }; giuBang(); if (!moc || y0 < 4) return;
        const keo = () => { const nay = cao(moc); if (nay == null) return; const lech = nay - cu, thieu = scrollY + lech + innerHeight - document.documentElement.scrollHeight; if (thieu > 0) than.style.minHeight = than.offsetHeight + thieu + 'px'; if (Math.abs(lech) > .5) scrollBy({ top: lech, behavior: 'instant' }); };
        keo(); giuBang();
        const y = scrollY; requestAnimationFrame(() => { if (Math.abs(scrollY - y) < 2) keo(); }); // biểu đồ vẽ xong mới biết chiều cao thật
      };
      const veHero1 = () => { const h = $('[data-hero]', than), m = d.luy.find(x => x.ma === st.luy) || d.luy[0]; thoi?.(); thoi = null; ve(h, veHero(d, m, st.phi)); if (m) thoi = bieuDo($('.pt-bd', h), m, d.ngay_du); };
      /* Chỉ mục đang xem nằm trên trang, đổi mục thì phần cũ bỏ đi */
      const veMuc = () => {
        const v = $('[data-muc-than]', than); if (!v) return;
        thoi?.(); thoi = null; $$('[data-muc]', than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.muc === muc)));
        ve(v, muc === 'phi' ? html`<div data-hero></div>` : muc === 'canh' ? html`<h2 class="pt-muc">Trước khi tắt camp, xem đã</h2>${veCanh(d)}<div class="pt-hai">${xepHang(d, d.top, true)}${xepHang(d, d.yeu, false)}</div>`
          : muc === 'bang' ? html`<div class="pt-dau" id="pt-chi-tiet"><div class="tab" role="group" aria-label="Cấp xem">${capCo.map(([c, t]) => html`<button type="button" data-cap="${c}">${t}</button>`)}</div></div><nav class="pt-duong" aria-label="Đang xem trong" data-duong></nav><div class="pt-loai"><div class="pt-chips" role="group" aria-label="Lọc theo đánh giá" data-loai-ds></div>${chon('xep', XEP, 'chi', { nhan: 'Xếp theo' })}</div><div data-loc-cot></div><div class="bang the pt-bang" tabindex="0" role="region" aria-label="Bảng chi tiết"></div>`
          : html`${veSo(d, tu, den)}<div class="pt-ba">${doiSoat(d.tong)}${nganSach(d)}</div>`);
        if (muc === 'phi') veHero1(); else if (muc === 'bang') veBang();
        else { const h = $('[data-chi-thu]', v), ngay = ngayVe(d, tu, den)[0]; if (h) BD.cot(h, { nhan: ngay.map(x => fmt.ngayNgan(x.ngay)), loat: CHI_THU(ngay), dang: 'tien', cao: 196, moTa: 'Chi quảng cáo và doanh thu từ ads theo ngày' }); }
      };
      const doiMuc = m => { muc = m; ghi(); than.style.minHeight = ''; veMuc(); };
      /* Bấm số hay camp ở mục khác thì sang bảng, đứng ngay đầu bảng */
      const raBang = () => { if (muc === 'bang' && $('.pt-bang', than)) veBang(); else doiMuc('bang'); $('.pt-tab', than)?.scrollIntoView({ block: 'start' }); };
      const veThan = () => {
        const coSo = d.tong.chi || d.dt_tong || d.don_tong, loc1 = dangLoc();
        than.style.minHeight = '';
        const hero = d.luy.some(m => m.chi || m.dt), canh = d.canh.length;
        ve(than, html`${coSo ? html`${veLon(d)}<div class="tab pt-tab" role="group" aria-label="Phần xem">${MUC.map(([k, t]) => html`<button type="button" data-muc="${k}">${t}${k === 'canh' && canh ? html` ${dem(canh)}` : ''}</button>`)}</div><div data-muc-than></div>${cachTinh(d)}`
          : html`<section class="khoi pt-chua-so">${trong(loc1 ? 'Không có số nào khớp bộ lọc' : 'Khoảng này chưa có số', loc1 ? 'Thử bỏ bớt điều kiện lọc hoặc chọn khoảng ngày dài hơn.' : `Số quảng cáo có đủ tới ngày ${fmt.ngay(d.ngay_du)}.`, loc1 ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : MS.nutXem(d.ngay_du))}</section>${hero ? html`<div data-hero></div>` : ''}`}`);
        if (coSo) veMuc(); else if (hero) veHero1();
      };
      /* Lấy số theo bộ lọc mới rồi thay tại chỗ. Bấm liên tiếp thì chỉ nhận lần cuối */
      const ghi = () => MS.ghiQ(M.ma, { ...ky.q(k, tu, den), ...loc, muc, cap: cap === 'camp' ? '' : cap, vao: duong.length ? JSON.stringify(duong) : '' });
      const lay = async (chiBang = false, giuTrang = false) => {
        const n = ++lan, h = hoi(), hc = duong.length ? hoiCon() : null, co1 = x => !x || kho.has(JSON.stringify(x)); ghi(); veLoc();
        try {
          const doc = () => Promise.all([layKho(h), hc && layKho(hc)]), [moi, con] = co1(h) && co1(hc) ? await doc() : await App.nap(chiBang ? $('.pt-bang', than) || than : than, doc);
          if (n !== lan || !el.isConnected) return;
          d = moi; nhanCon(con); nhanGoi(); if (!giuTrang) st.trang = 1; veLoc(); if (M.that) nguon.bat(); if (chiBang && $('.pt-bang', than)) giuCho(veBang); else { Dong.chup(than); giuCho(veThan); Dong.vao(than); }
        } catch (e) { if (n === lan) App.toast(e.message, 'loi'); }
      };
      const doiLoc = x => { loc = { ...loc, ...x }; return lay(); };
      const doiKy1 = r => { k = r.ky; tu = r.tu; den = r.den; if (k !== 'chon') [tu, den] = ky.khoang(k); lay(false, true); };
      nhanGoi(); kho.set(JSON.stringify(hoi()), d); if (duong.length) try { nhanCon(await layKho(hoiCon())); } catch { duong = []; }
      oTim.value = loc.tim; veLoc(); veNguon(); veThan();

      ganKy(el, doiKy1); MS.ganXem(el, doiKy1);
      on(el, 'click', '[data-mo-tim]', () => { if ($('.pt-dieu', el).classList.toggle('mo-tim')) oTim.focus(); });
      on(el, 'click', '[data-muc]', b => { if (b.dataset.muc !== muc) { doiMuc(b.dataset.muc); Dong.vao($('[data-muc-than]', than)); } });
      on(el, 'click', '[data-mo-dong]', b => { const r = st.dang[b.dataset.moDong], mo = !st.mo.delete(r); if (mo) st.mo.add(r); b.setAttribute('aria-expanded', String(mo)); ve($('[data-them]', b.closest('li')), mo ? themDong(B(), r) : ''); });
      const timNgay = () => { const v = oTim.value.trim(); if (v !== loc.tim) doiLoc({ tim: v }); };
      oTim.addEventListener('input', tre(timNgay, 300)); oTim.addEventListener('keydown', e => { if (e.key === 'Enter') { timNgay(); if (camUng()) oTim.blur(); } });
      on(el, 'change', '.pt-loc select', i => doiLoc({ [i.name]: i.value }));
      on(el, 'click', '[data-chon]', b => { const x = b.dataset.chon; moChon(b, x, d.chon[x], loc[x].split('|').filter(Boolean), ds => doiLoc({ [x]: ds.join('|') }), d.dt_chon?.[x]); });
      on(el, 'click', '[data-nhanh]', b => { const n = NHANH[b.dataset.nhanh][2], bo = dungNhanh(n); doiLoc(Object.fromEntries(O_NHANH.map(x => [x, bo ? '' : n[x] || '']))); });
      /* Máy tính: các điều kiện ít dùng nằm trong một khung bật ra. Điện thoại: hiện thẳng trong tấm lọc */
      const khung = $('.pt-them', el), nutThem = $('[data-them-loc]', el);
      on(el, 'click', '[data-them-loc]', () => {
        if (khung.matches(':popover-open')) return khung.hidePopover();
        khung.popover = 'auto'; khung.showPopover(); nutThem.setAttribute('aria-expanded', 'true');
        const r = nutThem.getBoundingClientRect(); khung.style.left = Math.max(8, Math.min(r.right - khung.offsetWidth, innerWidth - khung.offsetWidth - 8)) + 'px'; khung.style.top = Math.max(8, Math.min(r.bottom + 6, innerHeight - khung.offsetHeight - 8)) + 'px';
      });
      khung.addEventListener('toggle', e => { if (e.target === khung && e.newState === 'closed') { khung.removeAttribute('popover'); khung.removeAttribute('style'); nutThem.setAttribute('aria-expanded', 'false'); } });
      on(el, 'click', '[data-ten-page]', () => {
        const ds = d.chon.page.filter(p => /^Page \d+$/.test(p)).sort((a, b) => a.slice(5) - b.slice(5));
        App.modal({ tieuDe: 'Tên Page', huongDan: M.ma, rong: 'nho', nut: 'Lưu', than: html`<p class="mo">CRM tự lấy tên từ Google Sheet và POS nếu có. Gõ vào đây để sửa, cả đội cùng thấy. Để trống thì dùng lại tên tự lấy.</p><div class="luoi mot">${ds.map(p => o(p, html`<input name="${p}" maxlength="80" autocomplete="off" value="${goi1('page', p)}" placeholder="Tên Page">`))}</div>`,
          luu: async f => { await api.post('/api/ads/phan_tich/ten_page', { ten: Object.fromEntries(ds.map(p => [p, f[p] || ''])) }); kho.clear(); lay(); } });
      });
      on(el, 'click', '[data-bo-loc]', () => { oTim.value = ''; doiLoc(Object.fromEntries(LOC.map(x => [x, '']))); });
      on(el, 'click', '[data-bo-mot]', b => { const x = b.dataset.boMot; doiLoc({ [x]: loc[x].split('|').filter(v => v !== b.dataset.gt).join('|') }); });
      /* Điện thoại: các ô lọc nằm trong một tấm trượt từ dưới lên. Vẫn là chính các ô đó, chỉ đổi chỗ hiện */
      const tam = $('.pt-loc', el);
      on(el, 'click', '[data-mo-loc]', () => { tam.popover = 'auto'; tam.showPopover(); });
      on(el, 'click', '[data-xong-loc]', () => tam.hidePopover());
      tam.addEventListener('toggle', e => { if (e.target === tam && e.newState === 'closed') tam.removeAttribute('popover'); });
      on(el, 'click', '[data-loc-theo]', b => { doiLoc({ [b.dataset.locTheo]: b.dataset.gt }); if (dienThoai()) $('.pt-dieu', el).scrollIntoView({ block: 'nearest' }); });
      on(el, 'click', '[data-luy]', b => { st.luy = b.dataset.luy; nho.dat('pt-luy-ky', st.luy); veHero1(); $(`[data-luy="${st.luy}"]`, el)?.focus({ preventScroll: true }); });
      on(el, 'click', '[data-phi]', b => { st.phi = b.dataset.phi; veHero1(); $(`[data-phi="${st.phi}"]`, el)?.focus({ preventScroll: true }); });
      on(el, 'click', '[data-xem-canh]', async b => { st.loai = b.dataset.xemCanh; st.trang = 1; st.cot = App.cot.moi(); await doiCap('camp'); raBang(); });
      const doiCap = c => { const ra = duong.length; duong = []; b = null; if (c === cap && !ra) return; cap = c; st.trang = 1; st.cot = App.cot.moi(); return lay(true); };
      /* Bấm trong bảng thì đi tiếp vào trong; bấm camp ở các khối phía trên thì mở thẳng camp đó ở bảng Chi tiết */
      const vaoTrong = (ds, goc) => { duong = ds; if (goc) cap = goc; st.loai = ''; st.cot = App.cot.moi(); st.trang = 1; if (!ds.length) b = null; return lay(true); };
      on(el, 'click', '[data-vao]', async n => {
        const v = JSON.parse(n.dataset.vao), trongBang = n.closest('.pt-bang');
        if (M.that && v[0] === 'camp') return moCay(v[1], v[3]);
        if (M.that && v[0] === 'nhom') return moCay(v[2], v[3], { nhom: v[1] });
        if (trongBang) { await vaoTrong([...duong, v]); trongBang.scrollTop = trongBang.scrollLeft = 0; if (dienThoai()) $('#pt-chi-tiet', el)?.scrollIntoView({ block: 'start' }); $('[data-duong] button:last-of-type', el)?.focus({ preventScroll: true }); }
        else { await vaoTrong([v], 'camp'); raBang(); }
      });
      on(el, 'click', '[data-len]', n => vaoTrong(duong.slice(0, +n.dataset.len)));
      on(el, 'click', '[data-xem-qc]', n => { const r = B().ds.find(x => x.id === n.dataset.xemQc); if (r) moCay(r.camp, r.tk, { qc: r.id }); });
      on(el, 'click', '[data-cap]', b => { st.loai = ''; doiCap(b.dataset.cap); });
      on(el, 'click', '[data-loai]', b => { st.loai = b.dataset.loai; st.trang = 1; veBang(); $(`[data-loai="${st.loai}"]`, than)?.focus({ preventScroll: true }); });
      on(el, 'click', '[data-xem-phi]', async () => { st.loai = 'phi'; st.trang = 1; await doiCap('camp'); raBang(); });
      on(el, 'click', '[data-toi-so]', async b => {
        const [noi, gt] = b.dataset.toiSo.split(':');
        if (noi === 'don') { let kq = null; if (await App.lam(b, async () => { kq = await api.get(M.goc + '/don', hoi()); })) xemDon(kq, gt, tu, den, M.that); return; }
        st.loai = ''; await doiCap('camp'); st.cot = Object.assign(App.cot.moi(), gt === 'chi' ? {} : { xep: gt, giam: true }); st.trang = 1; raBang();
      });
      on(el, 'change', '[name=xep]', i => { st.cot.xep = i.value === 'chi' ? '' : i.value === 'roas_thap' ? 'roas' : i.value; st.cot.giam = i.value !== 'roas_thap'; st.trang = 1; veBang(); });
      App.cot.gan(than, () => ({ cot: cotCua(B()), ds: dongXem(), st: st.cot }), () => { st.trang = 1; veBang(); });
      const mmDt = matchMedia('(max-width: 860px)'), doiCo = () => { if (el.isConnected) { veLoc(); veThan(); } else mmDt.removeEventListener('change', doiCo); }; mmDt.addEventListener('change', doiCo);
      on(el, 'click', '.phan-trang [data-trang]', b => { st.trang = +b.dataset.trang; veBang(); });
      on(el, 'change', '.phan-trang [name=moi]', () => { st.trang = 1; veBang(); });
      on(el, 'click', '[data-sao]', async b => {
        const bat = b.getAttribute('aria-pressed') !== 'true', { sao: loai, gt } = b.dataset;
        if (!await App.lam(b, () => api.post('/api/ads/phan_tich/sao', { loai, ten: gt, bat }))) return;
        kho.clear();
        for (const r of [...d.ds, ...b?.ds || []]) if ((loai === 'camp' ? r.camp : r.ten) === gt) r.sao = bat;
        B().ds.sort((x, y) => !!y.sao - !!x.sao || y.chi - x.chi || y.dt - x.dt);
        veBang();
      });
      const sauSheet = async moi => { if (moi) { kho.clear(); await lay(); } veNguon(); };
      on(el, 'click', '[data-noi-sheet]', () => moSheet(sauSheet));
      on(el, 'click', '[data-dong-bo]', async b => {
        if (!sh?.da_noi) return moSheet(sauSheet);
        let loi = '', kq = null;
        await App.lam(b, async () => { try { kq = await api.post('/api/nhap_sheet/nap', { loai: 'du_an' }); } catch (e) { loi = e.message; } });
        if (kq) { sh = kq; const n = kq.vua_nap.reduce((t, m) => t + m.moi + m.doi, 0); App.toast(kq.loi ? 'Có bảng chưa lấy được' : n ? `Đã lấy ${fmt.so(n)} dòng mới hoặc vừa đổi` : 'Sheet không có gì mới', kq.loi ? 'loi' : undefined); return sauSheet(true); }
        /* Hỏng thì mở luôn chỗ sửa, có sẵn câu lỗi và nút đổi Sheet */
        sh = await api.get('/api/nhap_sheet', { loai: 'du_an' }).catch(() => ({ ...sh, loi })); veNguon(); if (el.isConnected) moSheet(sauSheet);
      });
      on(el, 'click', '[data-nguong]', () => App.modal({
        tieuDe: 'Ngưỡng đánh giá', huongDan: M.ma, rong: 'nho', nut: 'Lưu', than: html`<p class="mo">Dùng chung cho cả đội.</p><div class="luoi mot">${o('ROAS tốt từ', html`<input name="tot" inputmode="decimal" autocomplete="off" value="${String(d.nguong.tot).replace('.', ',')}">`)}${o('ROAS tối thiểu', html`<input name="toi_thieu" inputmode="decimal" autocomplete="off" value="${String(d.nguong.toi_thieu).replace('.', ',')}">`)}${o('Chi tối thiểu để kết luận (đồng)', html`<input name="chi" inputmode="numeric" autocomplete="off" value="${d.nguong.chi}">`)}</div>`,
        luu: async f => { await api.post('/api/ads/phan_tich/nguong', { tot: f.tot, toi_thieu: f.toi_thieu, chi: String(f.chi).replace(/[^\d]/g, '') }); kho.clear(); lay(); },
      }));
    },
  });
  const SHEET = man({ ma: 'phan-tich', ten: 'Phân tích Ads', goc: '/api/ads/phan_tich' }), THAT = man({ ma: 'ads-pos', ten: 'Ads từ POS, Facebook', goc: '/api/ads/pos_fb', that: true });
  App.page('phan-tich', { ten: 'Phân tích Ads', icon: 'bieudo', nhom: 'Marketing', quyen: ['ms_ads'], async render(el, q) { await SHEET.render(el, q); } });
  App.page('ads-pos', { ten: 'Ads từ POS, Facebook', tenMenu: 'Ads POS, Facebook', icon: 'loc', nhom: 'Marketing', quyen: ['ms_ads'], async render(el, q) { await THAT.render(el, q); } });
})();

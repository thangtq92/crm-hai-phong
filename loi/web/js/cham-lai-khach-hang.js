'use strict';
/* Chăm lại khách hàng: khách mua lần đầu ở mỗi tháng, về sau quay lại bao nhiêu, mang về bao nhiêu tiền.
   Số do bc_cham_lai_khach_hang.py tính, tệp này chỉ vẽ. Bảng nhiệt, hộp danh sách khách lấy của App.bcKhach */
(() => {
  const B = App.bcKhach, { nhiet, it } = B;
  const TAB = [['bang', 'Bảng chăm lại'], ['duong', 'Đường quay lại'], ['san-pham', 'Sản phẩm'], ['nhom', 'So sánh nhóm'], ['toi-ky', 'Khách tới kỳ']];
  const KHUNG = [['6', '6 tháng'], ['12', '12 tháng'], ['24', '24 tháng']];
  const CHIEU = { nguon: 'Nguồn', sp: 'Sản phẩm mua đầu', tinh: 'Tỉnh', gia_tri: 'Giá trị đơn đầu', nguoi: 'Người phụ trách' };
  const NHOM = { nguon: 'Nguồn', tinh: 'Tỉnh', gia_tri: 'Giá trị đơn đầu', so_mon: 'Số món đơn đầu', nguoi: 'Người phụ trách' };
  const SO = { khach: 'Khách', tien: 'Doanh thu', moi: 'Tiền mỗi khách' };
  const TEN_TUOI = { khach: 'Phần trăm khách đã quay lại', tien: 'Doanh thu quay lại so với tiền lần đầu', moi: 'Doanh thu quay lại mỗi khách' };
  const KY = { dung: ['goi', 'la'], sap: ['lich', 'troi'], qua: ['dong_ho', 'cam'] };
  const CAU = { tot: ['xong', 'tot'], canh_bao: ['canh', 'vang'], viec: ['goi', 'viec'] };

  const th = m => `${m.slice(5, 7)}/${m.slice(0, 4)}`, cong = (ds, f) => ds.reduce((t, x) => t + f(x), 0), chia = (a, b) => b ? Math.round(a / b) : 0;
  /* Dưới 10% thì thêm một số lẻ: có dự án quay lại chỉ khoảng 1%. Ít khách thì nói số đếm */
  const pt = (a, b) => { const v = b ? a / b * 100 : 0; return !b ? '–' : (v > 0 && v < .05 ? '<0,1' : v.toLocaleString('vi-VN', { maximumFractionDigits: v < 9.95 ? 1 : 0 })) + '%'; };
  const oTyLe = (a, b) => it(b) ? (b ? `${fmt.so(a)}/${fmt.so(b)}` : '–') : pt(a, b);
  /* Như doiKy nhưng giữ một số lẻ khi chênh lệch nhỏ */
  const lech = v => html`<span class="doi ${v > 0 ? 'tang' : 'giam'}">${v > 0 ? '▲' : '▼'} ${Math.abs(v).toLocaleString('vi-VN', { maximumFractionDigits: Math.abs(v) < 3 ? 1 : 0 })} điểm</span>`;
  const xemDs = () => App.co('khach');
  /* Thuộc tính của ô bấm ra danh sách khách */
  const mo = (q, ban = false) => q && xemDs() ? html`data-xem-ds="${new URLSearchParams(q)}" ${ban ? html`tabindex="0" role="button"` : ''}` : '';
  const tenDs = q => q.loai === 'tuoi' ? `Mua đầu ${th(q.dot)}, quay lại trong ${q.n} ngày` : q.loai === 'toi_ky' ? q.ten
    : !q.dot ? `Khách cũ mua lại trong ${th(q.thang)}` : !q.thang ? `Khách mua đầu ${th(q.dot)}` : q.thang === 'lai' ? `Mua đầu ${th(q.dot)}, đã quay lại` : q.thang === q.dot ? `Mua đầu ${th(q.dot)}, mua thêm ngay trong tháng` : `Mua đầu ${th(q.dot)}, quay lại ${th(q.thang)}`;

  /* ---------- Bảng theo tháng: cột = tháng mua đầu, mỗi tháng mua lại ba hàng ---------- */
  const o2 = (chinh, phu = '') => html`<b>${chinh}</b><small>${phu}</small>`;
  const oThang = c => c == null ? html`<td class="trong-o"></td>` : html`<td class="so ${c.mo && xemDs() ? 'bam' : ''} ${c.khong ? 'khong' : ''}" title="${c.ghi}" ${mo(c.mo, c.ban)}>${o2(c.so, c.phu)}</td>`;
  const hangThang = (mau, ten, giai, tat, os, dau) => html`<tr class="hq-${mau} ${dau ? 'dau-nhom' : ''}"><th scope="row" title="${giai}">${ten}</th>${tat ? html`<td class="so tat" title="${tat.ghi}" ${mo(tat.mo, tat.ban)}>${o2(tat.so, tat.phu)}</td>` : html`<td class="tat"></td>`}${os.map(oThang)}</tr>`;
  const bangThang = d => {
    const D = d.dot, g = BD.tienGon, S = { so: cong(D, x => x.so), dau: cong(D, x => x.tien_dau), lai: cong(D, x => x.lai), tien: cong(D, x => x.tien_lai) };
    const tl = (x, a, b) => it(x.so) ? '' : pt(a, b), itGhi = x => it(x.so) ? `. Đợt này mới có ${x.so} khách, chỉ để tham khảo` : '';
    const tren = html`
      ${hangThang('vang', 'Tổng tiền lần đầu', 'Tiền của lần mua đầu tiên', { so: g(S.dau), ghi: fmt.tien(S.dau) }, D.map(x => ({ so: g(x.tien_dau), ghi: `Mua đầu ${th(x.thang)}: ${fmt.tien(x.tien_dau)}` })), true)}
      ${hangThang('vang', 'Khách mới', 'Khách mua lần đầu trong tháng', { so: fmt.so(S.so), ghi: `${fmt.so(S.so)} khách` }, D.map(x => ({ so: fmt.so(x.so), ghi: `${fmt.so(x.so)} khách mua lần đầu trong ${th(x.thang)}`, mo: x.so && { loai: 'o', dot: x.thang }, ban: true })))}
      ${hangThang('xanh', 'Khách quay lại', 'Khách đã mua thêm vào một ngày khác, tính tới hôm nay', { so: fmt.so(S.lai), phu: it(S.so) ? '' : pt(S.lai, S.so), ghi: `${fmt.so(S.lai)} trong ${fmt.so(S.so)} khách` }, D.map(x => ({ so: fmt.so(x.lai), phu: x.lai ? tl(x, x.lai, x.so) : '', khong: !x.lai, ghi: `${fmt.so(x.lai)} trong ${fmt.so(x.so)} khách mua đầu ${th(x.thang)} đã quay lại${itGhi(x)}`, mo: x.lai && { loai: 'o', dot: x.thang, thang: 'lai' }, ban: true })))}
      ${hangThang('tim', 'Doanh thu quay lại', 'Tiền từ lần mua thứ hai. Phần trăm so với tổng tiền lần đầu', { so: g(S.tien), phu: it(S.so) ? '' : pt(S.tien, S.dau), ghi: fmt.tien(S.tien) }, D.map(x => ({ so: g(x.tien_lai), phu: x.tien_lai ? tl(x, x.tien_lai, x.tien_dau) : '', khong: !x.tien_lai, ghi: `${fmt.tien(x.tien_lai)} từ khách mua đầu ${th(x.thang)}, so với ${fmt.tien(x.tien_dau)} lần đầu${itGhi(x)}` })))}
      ${hangThang('la', 'Doanh thu quay lại mỗi khách', 'Doanh thu quay lại chia cho mọi khách của tháng mua đầu', { so: g(chia(S.tien, S.so)), ghi: fmt.tien(chia(S.tien, S.so)) }, D.map(x => ({ so: g(chia(x.tien_lai, x.so)), khong: !x.tien_lai, ghi: `${fmt.tien(chia(x.tien_lai, x.so))} mỗi khách mua đầu ${th(x.thang)}${itGhi(x)}` })))}`;
    const motThang = ([m, i]) => {
      const t = d.tong_thang[i], os = f => D.map(x => x.o[i] && f(x, x.o[i])), nhan = ten => html`<b>${th(m)}</b> ${ten}`;
      return html`
        ${hangThang('xanh', nhan('Khách'), `Khách quay lại mua trong ${th(m)}`, t && { so: fmt.so(t.khach), mo: t.khach && { loai: 'o', thang: m }, ban: true, ghi: `${fmt.so(t.khach)} khách cũ quay lại trong ${th(m)}, trên ${fmt.so(t.khach_thang)} khách mua trong tháng. Gồm cả khách mua đầu trước khung đang xem` }, os((x, [k]) => ({ so: fmt.so(k), phu: k ? tl(x, k, x.so) : '', khong: !k, ghi: `${fmt.so(k)} trong ${fmt.so(x.so)} khách mua đầu ${th(x.thang)} mua lại trong ${th(m)}${itGhi(x)}`, mo: k && { loai: 'o', dot: x.thang, thang: m }, ban: true })), true)}
        ${hangThang('vang', nhan('Doanh thu'), `Doanh thu quay lại trong ${th(m)}. Phần trăm so với tổng tiền lần đầu`, t && { so: g(t.tien), mo: t.khach && { loai: 'o', thang: m }, ghi: `${fmt.tien(t.tien)}, bằng ${pt(t.tien, t.tien_thang)} doanh thu ${th(m)}. Gồm cả khách mua đầu trước khung đang xem` }, os((x, [k, v]) => ({ so: g(v), phu: v ? tl(x, v, x.tien_dau) : '', khong: !v, ghi: `${fmt.tien(v)} trong ${th(m)} từ khách mua đầu ${th(x.thang)}${itGhi(x)}`, mo: k && { loai: 'o', dot: x.thang, thang: m } })))}
        ${hangThang('la', nhan('Mỗi khách'), `Doanh thu quay lại trong ${th(m)} chia cho mọi khách của tháng mua đầu`, null, os((x, [k, v]) => ({ so: g(chia(v, x.so)), khong: !v, ghi: `${fmt.tien(chia(v, x.so))} mỗi khách mua đầu ${th(x.thang)}${itGhi(x)}`, mo: k && { loai: 'o', dot: x.thang, thang: m } })))}`;
    };
    return ds => html`<table class="hq-thang"><thead><tr><th>Tháng mua đầu</th><th class="phai-chu tat" title="Cộng các tháng">Tất cả</th>${D.map(x => html`<th class="phai-chu" scope="col">${th(x.thang)}${x.dang ? html`<small>chưa hết tháng</small>` : ''}</th>`)}</tr></thead><tbody>${tren}${ds.map(motThang)}</tbody></table>`;
  };

  /* ---------- Bảng theo tuổi khách ---------- */
  const oTuoi = (so, [du, lai, tl, td], n, ten) => {
    if (!du) return null;
    const nho_ = it(du), v = so === 'khach' ? lai / du : so === 'tien' ? td ? tl / td : 0 : tl / du;
    const chu = so === 'khach' ? oTyLe(lai, du) : so === 'tien' ? nho_ ? BD.tienGon(tl) : pt(tl, td) : BD.tienGon(Math.round(tl / du));
    const ghi = so === 'khach' ? `${fmt.so(lai)} trong ${fmt.so(du)} khách quay lại trong ${n} ngày` : so === 'tien' ? `${fmt.tien(tl)} quay lại trong ${n} ngày, bằng ${pt(tl, td)} tiền lần đầu` : `${fmt.tien(Math.round(tl / du))} doanh thu quay lại mỗi khách trong ${n} ngày`;
    return { v: nho_ ? null : v * 100, chu, ghi: `${ten}: ${ghi}${nho_ ? ', ít dữ liệu' : ''}` };
  };
  /* Dòng trung bình máy chủ tính sẵn, nối từng chặng nên không bao giờ đi xuống */
  const oTb = (d, so, j, n) => { const g = d.tb_tuoi[j]; return g && (so === 'khach' ? { v: g[0] * 100, chu: pt(g[0], 1), ghi: `Trung bình ${pt(g[0], 1)} khách quay lại trong ${n} ngày` } : so === 'tien' ? { v: g[1] * 100, chu: pt(g[1], 1), ghi: `Trung bình doanh thu quay lại trong ${n} ngày bằng ${pt(g[1], 1)} tiền lần đầu` } : { v: g[2] * 100, chu: BD.tienGon(g[2]), ghi: `Trung bình ${fmt.tien(g[2])} doanh thu quay lại mỗi khách trong ${n} ngày` }); };
  /* Cột chưa đợt nào đủ tuổi thì bỏ */
  const cotTuoi = d => d.moc.map((n, j) => [n, j]).filter(([, j]) => d.dot.some(x => x.tuoi[j][0]));
  const veTuoi = (cho, d, so, ds) => {
    const cot = cotTuoi(d);
    ve(cho, nhiet({
      tu0: true, cot: cot.map(([n]) => n + ' ngày'), hang: [html`Trung bình<small>${fmt.so(cong(d.dot, x => x.so))} khách</small>`, ...ds.map(x => html`${th(x.thang)}<small>${fmt.so(x.so)} khách</small>`)],
      o: [cot.map(([n, j]) => oTb(d, so, j, n)), ...ds.map(x => cot.map(([n, j]) => oTuoi(so, x.tuoi[j], n, `Mua đầu ${th(x.thang)}`)))],
    }));
    /* Bảng nhiệt dùng chung chỉ vẽ màu: đánh dấu thêm ô đủ một phần và ô bấm được */
    ds.forEach((x, i) => cot.forEach(([n, j], c) => {
      const [du, lai] = x.tuoi[j], td = $('tbody', cho).rows[i + 1].cells[c + 1];
      if (du && du < x.so) { td.classList.add('mot-phan'); td.title += `. Mới ${fmt.so(du)} trong ${fmt.so(x.so)} khách đủ ${n} ngày`; }
      if (lai && xemDs()) { td.dataset.xemDs = new URLSearchParams({ loai: 'tuoi', dot: x.thang, n }); td.tabIndex = 0; td.setAttribute('role', 'button'); td.classList.add('bam'); }
    }));
  };

  /* ---------- Đường quay lại ---------- */
  const veDuong = (cho, d) => {
    const cot = cotTuoi(d), tron = (x, j) => x.tuoi[j][0] === x.so && !it(x.so), diem = x => cot.filter(([, j]) => tron(x, j)).length, tl = ([du, lai]) => Math.round(lai / du * 1000) / 10;
    const co = d.dot.filter(x => diem(x) > 1), dots = (co.length ? co : d.dot.filter(diem)).slice(0, 4);
    const loat = [{ ten: 'Trung bình', truoc: true, mau: 'var(--chu)', so: cot.map(([, j]) => d.tb_tuoi[j] && Math.round(d.tb_tuoi[j][0] * 1000) / 10) },
      ...dots.map((x, i) => ({ ten: `Mua đầu ${th(x.thang)}`, mau: BD.MAU[i], so: cot.map(([, j]) => tron(x, j) ? tl(x.tuoi[j]) : null) }))];
    if (!dots.length && loat[0].so.every(v => v == null)) return ve(cho, html`<section class="khoi">${trong('Chưa đủ dữ liệu để vẽ', `Cần ít nhất ${d.it_mau} khách đã mua lần đầu từ ${d.moc[0]} ngày trước.`)}</section>`);
    const nhan = cot.map(([n]) => n + ' ngày');
    ve(cho, html`<section class="khoi"><div class="khoi-dau"><div>${BD.tieu('Bao nhiêu phần trăm khách đã quay lại')}<p class="nho-chu">Tính từ ngày mua đầu, cộng dồn. Đợt nào mọi khách đều đủ ngày mới vẽ.</p></div>${BD.chuGiai(loat)}</div><div data-bd></div>${BD.bangSo({ nhan, loat, dang: 'pt', dau: 'Sau' })}</section>`);
    BD.duong($('[data-bd]', cho), { nhan, loat, dang: 'pt', cao: 300, moTa: 'Tỷ lệ khách quay lại theo số ngày từ lần mua đầu' });
  };

  /* ---------- Bảng sản phẩm, bảng nhóm ---------- */
  const nhanChac = c => c === 'cao' ? html`<span class="tt tot">Cao hơn chung</span>` : c === 'thap' ? html`<span class="tt chu-y">Thấp hơn chung</span>` : '';
  /* Vạch đứng trên thanh là mức chung, nhìn là biết nhóm nào vượt */
  const oLai = (r, n, max, tb) => html`<td class="hq-lai so" data-nhan="Quay lại trong ${n} ngày" title="${fmt.so(r.lai)} trong ${fmt.so(r.du)} khách đã đủ ${n} ngày"><div><b>${oTyLe(r.lai, r.du)}</b>${it(r.du) ? html`<small>${r.du ? 'ít dữ liệu' : 'chưa đủ ngày'}</small>` : html`<span class="hq-vach ${r.chac || ''}" style="--tb:${tb?.[1] && !it(tb[1]) ? BD.phan(tb[0] / tb[1], max).toFixed(1) + '%' : '-9px'}">${BD.vach(r.lai / r.du, max)}</span>`}${nhanChac(r.chac)}</div></td>`;
  const maxLai = ds => Math.max(.01, ...ds.filter(r => !it(r.du)).map(r => r.lai / r.du));
  const oLtv = (r, n) => html`<td class="phai-chu so" data-nhan="Mỗi khách sau ${n} ngày" title="${r.du ? fmt.tien(r.ltv) : ''}">${r.du ? BD.tienGon(r.ltv) : '–'}</td>`;
  const dauLai = (n, ten) => html`<th>${ten}</th><th class="phai-chu">Khách</th><th title="Chỉ tính khách đã mua đầu từ ${n} ngày trước">Quay lại trong ${n} ngày</th><th class="phai-chu" title="Tổng tiền trung bình một khách đã mua, gồm cả đơn đầu">Mỗi khách sau ${n} ngày</th>`;
  const cauChung = d => d.tb[1] ? html`<p class="mo hq-ghi">Mức chung: ${it(d.tb[1]) ? `${fmt.so(d.tb[0])} trong ${fmt.so(d.tb[1])} khách` : `${pt(d.tb[0], d.tb[1])} khách`} quay lại trong ${d.kpi.n} ngày, là vạch đứng trên mỗi thanh. Chỉ gắn nhãn cao, thấp khi chênh lệch đủ rõ.</p>` : '';
  const veSanPham = (cho, d) => {
    if (!d.sp.length) return ve(cho, html`<section class="khoi">${trong('Chưa có sản phẩm nào để so', 'Đơn cần ghi rõ món thì mới biết khách mua gì lần đầu.')}</section>`);
    const n = d.kpi.n, max = maxLai(d.sp), T = d.sp_tiep;
    ve(cho, html`<div class="hq-muc">${BD.tieu('Khách mua món nào lần đầu thì hay quay lại')}${cauChung(d)}</div><div class="bang the hq-bang" data-b></div>
      ${T?.ma.length ? html`<section class="khoi hq-tiep"><div class="khoi-dau"><div>${BD.tieu('Mua lần đầu rồi mua gì tiếp')}<p class="nho-chu">Hàng là món lần đầu, cột là món ở lần thứ hai. Chỉ tính khách đã quay lại.</p></div></div>${nhiet({
        tu0: true, cot: T.ten.map(t => html`<span class="hq-ten" title="${t}">${t}</span>`), hang: T.ten.map((t, i) => html`<span class="hq-ten" title="${t}">${t}</span><small>${fmt.so(T.tong[i])} khách</small>`),
        o: T.so.map((r, i) => r.map((v, j) => T.tong[i] ? { v: it(T.tong[i]) ? null : v / T.tong[i] * 100, chu: it(T.tong[i]) ? `${v}/${T.tong[i]}` : pt(v, T.tong[i]), ghi: `Lần đầu mua ${T.ten[i]}: ${fmt.so(v)} trong ${fmt.so(T.tong[i])} khách lần hai mua ${i === j ? 'lại đúng món này' : T.ten[j]}` } : null)),
      })}</section>` : ''}`);
    App.chiaTrang($('[data-b]', cho), d.sp, ds => html`<table><thead><tr>${dauLai(n, 'Món mua đầu')}<th class="phai-chu" title="Số ngày thường gặp từ lần một tới lần hai">Quay lại sau</th><th>Lần hai hay mua</th></tr></thead><tbody>${ds.map(r => html`<tr>
      <td class="dau-the"><div class="co-dd">${anhSP(r.ma, 'be')}<b>${r.ten}</b></div></td><td class="phai-chu so" data-nhan="Khách">${fmt.so(r.so)}</td>${oLai(r, n, max, d.tb)}${oLtv(r, n)}
      <td class="phai-chu so" data-nhan="Quay lại sau">${r.cach == null ? '–' : fmt.so(r.cach) + ' ngày'}</td>
      <td class="ca-dong hq-sau" data-nhan="Lần hai hay mua">${r.sau.length ? r.sau.map(([t, s]) => html`<span>${t} <b class="so">${fmt.so(s)}</b></span>`) : html`<span class="mo">Chưa có</span>`}${r.cung[1] ? html`<small>${fmt.so(r.cung[0])} trong ${fmt.so(r.cung[1])} khách mua lại đúng món này</small>` : ''}</td></tr>`)}</tbody></table>`);
  };

  /* Khối "Cách tính" */
  const cachTinh = d => App.modal({ tieuDe: 'Cách tính', keo: true, rong: 'hq-cach', than: html`
    <h3>Đọc bảng thế nào</h3><p>Mỗi khách thuộc về tháng mua lần đầu, mãi không đổi. Nhìn dọc một cột là thấy nhóm khách của tháng đó về sau quay lại ra sao.</p>
    <dl><div><dt>Một lần mua</dt><dd>Đơn không hủy, không hoàn. Nhiều đơn trong một ngày tính là một lần. Có tính đơn cũ đã nạp vào.</dd></div>
      <div><dt>Quay lại</dt><dd>Mua thêm vào một ngày khác, kể cả trong cùng tháng. Tính mọi khách mua thêm, dù đã có ai gọi chăm hay chưa.</dd></div>
      <div><dt>Doanh thu quay lại</dt><dd>Tiền từ lần mua thứ hai. Phần trăm là so với tiền lần mua đầu của chính nhóm đó.</dd></div>
      <div><dt>Tiền mỗi khách</dt><dd>Doanh thu quay lại chia cho mọi khách của tháng mua đầu, kể cả người chưa quay lại.</dd></div>
      <div><dt>Cột Tất cả</dt><dd>Năm hàng đầu là tổng các tháng đang xem. Các hàng tháng bên dưới gồm cả khách mua đầu từ trước đó.</dd></div></dl>
    <h3>Theo tuổi khách</h3><p>Đếm từ ngày mua đầu của từng người, nên so tháng cũ với tháng mới được công bằng. Chỉ tính khách đã đủ số ngày. Ô kẻ chéo là mới có một phần khách đủ ngày, ô trống là chưa ai đủ. Dòng Trung bình cộng dần phần tăng thêm của từng chặng, mỗi chặng chỉ tính khách đã đi hết chặng đó.</p>
    <h3>So với trước</h3><p>Mũi tên chỉ hiện khi chênh lệch đủ tin. Dưới ${d.it_mau} khách thì ghi số đếm, không ghi phần trăm.</p>
    ${d.bat_dau ? html`<h3>Dữ liệu từ ${fmt.ngay(d.bat_dau)}</h3><p>Khách từng mua trước ngày này mà chưa nạp vào CRM sẽ bị tính là khách mới.</p>` : ''}` });

  App.page('cham-lai-khach-hang', {
    ten: 'Chăm lại khách hàng', tenMenu: 'Chăm lại khách', icon: 'tim_yeu', quyen: ['bc_khach_hang'],
    async render(el, q) {
      const co = (ds, v, md) => ds.includes(v) ? v : md, het = App.co('xem_het');
      const st = { so_thang: co(KHUNG.map(x => x[0]), q.so_thang, '12'), chieu: co(Object.keys(CHIEU), q.chieu, ''), gt: q.gt || '', owner: het ? q.owner || '' : '',
        tab: co(TAB.map(x => x[0]), q.tab, 'bang'), kieu: co(['thang', 'tuoi'], q.kieu, 'thang'), so: co(Object.keys(SO), q.so, 'khach'), nhom: co(Object.keys(NHOM), q.nhom, 'nguon') };
      if (!st.chieu || !st.gt) st.chieu = st.gt = '';
      let d = null, luot = 0;
      ve(el, html`<div class="dau"><div><h1>Chăm lại khách hàng</h1><p class="hq-khoang so" aria-live="polite"></p></div><button type="button" class="nut hq-nut-cach" data-cach>Cách tính</button></div>
        <div class="hq-loc" data-loc></div><div class="hq-than"><div data-tren></div><div class="tab gach" role="group" aria-label="Cách xem" data-tab>${TAB.map(([k, t]) => html`<button type="button" data-tab-hq="${k}">${t}</button>`)}</div><div data-ct></div></div>`);
      const than = $('.hq-than', el), ct = $('[data-ct]', el);

      const tham = () => ({ so_thang: st.so_thang, owner: st.owner, ...(st.gt ? { chieu: st.chieu, gt: st.gt } : {}) });
      const dia = () => history.replaceState(null, '', '#cham-lai-khach-hang?' + new URLSearchParams(Object.entries(st).filter(([k, v]) => v && !(k === 'chieu' && !st.gt) && !(['kieu', 'so'].includes(k) && st.tab !== 'bang') && !(k === 'so' && st.kieu !== 'tuoi') && !(k === 'nhom' && st.tab !== 'nhom'))));

      /* ---------- Bộ lọc: máy tính bày hết trên một hàng, điện thoại chỉ còn khung tháng và nút Lọc ---------- */
      const cacChieu = () => Object.entries(CHIEU).filter(([k]) => (k !== 'nguoi' || het) && (d?.lua_chon[k]?.length || k === st.chieu));
      const cacNhom = k => { const ds = (d?.lua_chon[k] || []).map(([i, t, n]) => [i, `${t} (${fmt.so(n)})`]); return k === st.chieu && st.gt && !ds.some(x => String(x[0]) === st.gt) ? [[st.gt, st.gt], ...ds] : ds; };
      const tenGt = () => d?.lua_chon[st.chieu]?.find(x => String(x[0]) === st.gt)?.[1] || st.gt;
      const nvDs = () => App.meta.users.map(u => [u.id, u.name + (u.active ? '' : ' (đã khóa)')]);
      const oChieu = k => chon('chieu', cacChieu(), k, { rong: 'Tất cả khách', nhan: 'Lọc theo' }), oGt = (k, v) => chon('gt', cacNhom(k), v, { rong: 'Chọn nhóm', nhan: CHIEU[k] || 'Nhóm' });
      const veLoc = () => {
        const dang = [st.gt && tenGt(), st.owner && App.tenNV(+st.owner)].filter(Boolean);
        const h = $('[data-loc]', el), cu = h.contains(document.activeElement) && document.activeElement.name;
        ve(h, html`<div class="tab hq-may" role="group" aria-label="Khách mua đầu trong">${KHUNG.map(([k, t]) => html`<button type="button" data-khung="${k}" aria-pressed="${String(k === st.so_thang)}">${t}</button>`)}</div>
          <div class="hq-may">${oChieu(st.chieu)}${st.chieu ? oGt(st.chieu, st.gt) : ''}${het ? chon('owner', nvDs(), st.owner, { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : ''}</div>
          <div class="hq-dt">${chon('so_thang', KHUNG, st.so_thang, { nhan: 'Khách mua đầu trong' })}<button type="button" class="nut ${dang.length ? 'dang-loc' : ''}" data-mo-loc>${icon('loc')}<span class="cat">${dang.join(', ') || 'Tất cả khách'}</span></button></div>
          ${dang.length ? html`<button type="button" class="nut phu" data-bo-loc aria-label="Bỏ lọc">${icon('dong')}<span>Bỏ lọc</span></button>` : ''}`);
        if (cu) $(`.hq-may [name=${cu}]`, h)?.focus();
      };
      const moLoc = () => App.modal({
        tieuDe: 'Lọc khách', rong: 'nho', nut: 'Xem', than: html`<div class="luoi mot">${o('Lọc theo', oChieu(st.chieu))}<div data-o-gt></div>${het ? o('Nhân viên', chon('owner', nvDs(), st.owner, { rong: 'Tất cả nhân viên' })) : ''}</div>`,
        mo: h => { const s = $('[name=chieu]', h), lai = v => ve($('[data-o-gt]', h), s.value ? o(CHIEU[s.value], oGt(s.value, v)) : ''); s.addEventListener('change', () => lai('')); lai(st.gt); },
        luu: async f => { if (f.chieu && !f.gt) throw new Error('Chọn một nhóm, hoặc để Mọi khách'); doi({ chieu: f.chieu, gt: f.gt || '', owner: f.owner || '' }); },
      });

      /* ---------- Phần trên ---------- */
      const veTren = () => {
        const k = d.kpi, [a, b] = k.tl.nay, [a0, b0] = k.tl.truoc, [cu, tong] = k.ty_trong.nay, gap = k.ltv.dau ? k.ltv.nay / k.ltv.dau : 0;
        const so1 = v => v.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
        ve($('[data-tren]', el), html`${it(d.khach) ? html`<p class="nhac hq-it">${icon('canh')}<span>Mới có ${fmt.so(d.khach)} khách, số chỉ để tham khảo.</span></p>` : ''}<div class="dai-so hq-so">
          ${oSo({ ten: `Quay lại trong ${k.n} ngày`, so: oTyLe(a, b), chinh: true, doi: k.tl.chac && b && b0 ? lech(a / b * 100 - a0 / b0 * 100) : '', phu: !b ? 'chưa có khách đủ ngày' : it(b) ? 'ít dữ liệu' : k.tl.chac ? `trước đó ${pt(a0, b0)}` : it(b0) ? `${fmt.so(a)} trong ${fmt.so(b)} khách` : 'chưa khác rõ so với trước', giai: `${fmt.so(a)} trong ${fmt.so(b)} khách vừa đủ ${k.n} ngày trong 90 ngày qua đã quay lại. 90 ngày trước nữa: ${fmt.so(a0)} trong ${fmt.so(b0)}` })}
          ${oSo({ ten: 'Doanh thu từ khách cũ', so: BD.tienGon(cu), phu: tong ? `${pt(cu, tong)} doanh thu 30 ngày qua` : '30 ngày qua', giai: `${fmt.tien(cu)} trên ${fmt.tien(tong)} trong 30 ngày qua. 30 ngày trước đó: ${fmt.tien(k.ty_trong.truoc[0])} trên ${fmt.tien(k.ty_trong.truoc[1])}` })}
          ${oSo({ ten: `Mỗi khách sau ${k.n} ngày`, so: k.ltv.nay ? BD.tienGon(k.ltv.nay) : '–', phu: gap >= 1.05 ? `gấp ${so1(gap)} lần đơn đầu` : gap ? 'gần bằng đơn đầu' : '', giai: `Trung bình một khách đã mua ${fmt.tien(k.ltv.nay)} sau ${k.n} ngày, riêng đơn đầu ${fmt.tien(k.ltv.dau)}${k.ltv.truoc ? `. Nhóm khách trước đó: ${fmt.tien(k.ltv.truoc)}` : ''}` })}
          ${oSo({ ten: 'Thường quay lại sau', so: k.cach.giua == null ? '–' : `${fmt.so(k.cach.giua)} ngày`, phu: k.cach.giua == null ? 'chưa ai quay lại' : it(k.cach.so) ? `mới có ${fmt.so(k.cach.so)} khách quay lại` : `80% quay lại trong ${fmt.so(k.cach.p80)} ngày`, giai: `Tính trên ${fmt.so(k.cach.so)} khách đã quay lại` })}
          ${oSo({ ten: 'Đúng kỳ, nên gọi', so: `${fmt.so(k.toi_ky)} khách`, phu: k.toi_ky && xemDs() ? 'bấm để xem danh sách' : '', href: '#cham-lai-khach-hang?tab=toi-ky', giai: 'Khách đang ở quãng ngày hay mua lại' })}</div>
          ${d.nhan_dinh.length ? html`<section class="khoi hq-biet">${BD.tieu('Điều cần biết')}<ul>${d.nhan_dinh.map(x => html`<li><button type="button" data-toi-tab="${x.tab}"><i class="${(CAU[x.loai] || CAU.viec)[1]}">${icon((CAU[x.loai] || CAU.viec)[0])}</i><span>${x.chu}</span>${icon('phai')}</button></li>`)}</ul></section>` : ''}`);
      };

      /* ---------- Từng tab ---------- */
      const nutChon = (ten, ds, gt, thuoc) => html`<div class="tab" role="group" aria-label="${ten}">${ds.map(([k, t]) => html`<button type="button" data-${thuoc}="${k}" aria-pressed="${String(k === gt)}">${t}</button>`)}</div>`;
      const VE = {
        bang() {
          const tuoi = st.kieu === 'tuoi', dai = d.dot.length > 12;
          ve(ct, html`<div class="hq-kieu">${nutChon('Kiểu bảng', [['thang', 'Theo tháng'], ['tuoi', 'Theo tuổi khách']], st.kieu, 'kieu')}${tuoi ? nutChon('Con số', Object.entries(SO), st.so, 'so') : ''}
            ${tuoi ? '' : html`<p class="mo nho-chu">Cột là tháng khách mua lần đầu, hàng là tháng khách quay lại</p>`}</div><div data-b class="${tuoi ? 'khoi hq-tuoi' : 'bang hq-khung'}">${tuoi ? html`<div class="khoi-dau">${BD.tieu(TEN_TUOI[st.so])}<p class="nho-chu hq-chu-ke"><i class="hq-o-ke"></i>Mới có một phần khách đủ ngày</p></div><div data-tuoi></div>` : ''}</div>`);
          const cho = $(tuoi ? '[data-tuoi]' : '[data-b]', ct);
          if (tuoi) {
            if (!cotTuoi(d).length) return ve(cho, trong(`Chưa có khách nào mua đủ ${d.moc[0]} ngày`, 'Xem kiểu Theo tháng trước, bảng này sẽ tự có số khi khách đủ ngày.'));
            /* Dòng trung bình đứng yên ở đầu mọi trang nên bảng vẽ sau khi chia trang */
            const lai = ds => { veTuoi($('[data-n]', cho), d, st.so, ds); };
            if (!dai) { ve(cho, html`<div data-n></div>`); return lai(d.dot); }
            let trang = 1, moi = 12;
            const veTrang = () => { ve(cho, html`${phanTrang({ tong: d.dot.length, trang, moi })}<div data-n></div>`); lai(d.dot.slice((trang - 1) * moi, trang * moi)); };
            on(cho, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; veTrang(); }); on(cho, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; veTrang(); });
            return veTrang();
          }
          const ds = d.thang.map((m, i) => [m, i]), ve1 = bangThang(d);
          if (ds.length > 12) App.chiaTrang(cho, ds, ve1, 12); else ve(cho, ve1(ds));
        },
        duong() { veDuong(ct, d); },
        'san-pham'() { veSanPham(ct, d); },
        nhom() {
          const cac = Object.entries(NHOM).filter(([k]) => (k !== 'nguoi' || het) && d.nhom[k]), k = cac.some(x => x[0] === st.nhom) ? st.nhom : cac[0][0], ds = d.nhom[k], loc = k in CHIEU, max = maxLai(ds);
          ve(ct, html`<div class="hq-kieu">${nutChon('So theo', cac, k, 'nhom')}</div>${ds.length ? html`<div class="hq-muc">${cauChung(d)}</div><div class="bang the hq-bang" data-b></div>` : html`<section class="khoi">${trong('Chưa có nhóm nào để so')}</section>`}`);
          if (ds.length) App.chiaTrang($('[data-b]', ct), ds, p => html`<table><thead><tr>${dauLai(d.kpi.n, NHOM[k])}</tr></thead><tbody>${p.map(r => { const bam = loc && r.khoa !== '' && r.khoa != null; return html`<tr ${bam ? html`data-id="${r.khoa}" data-chieu="${k}" tabindex="0" title="Xem riêng nhóm này"` : ''}><td class="dau-the"><b>${r.ten}</b></td><td class="phai-chu so" data-nhan="Khách">${fmt.so(r.so)}</td>${oLai(r, d.kpi.n, max, d.tb)}${oLtv(r, d.kpi.n)}</tr>`; })}</tbody></table>`);
        },
        'toi-ky'() {
          ve(ct, html`<div class="o-luoi hq-ky">${d.toi_ky.map(x => html`<section class="khoi r4 tm-${KY[x.khoa]?.[1] || 'xam'} ${x.khoa === 'dung' ? 'chinh' : ''}"><h2><i>${icon(KY[x.khoa]?.[0] || 'lich')}</i>${x.ten}</h2><p class="mo">${x.mo}</p><b class="hq-ky-so so">${fmt.so(x.so)} <small>khách</small></b>
            <p class="mo so">${x.so ? html`Khoảng <b title="${fmt.tien(x.tien)}">${BD.tienGon(x.tien)}</b> nếu mỗi người mua lại một lần` : 'Chưa có khách nào'}</p>
            ${x.so && xemDs() ? html`<button type="button" class="nut ${x.khoa === 'dung' ? 'chinh' : ''}" ${mo({ loai: 'toi_ky', khoa: x.khoa, ten: x.ten })}>${icon('goi')}Xem danh sách để gọi</button>` : ''}</section>`)}</div>`);
        },
      };
      const veTab = () => {
        $$('[data-tab-hq]', el).forEach(b => { const la = b.dataset.tabHq === st.tab, h = b.parentElement; b.setAttribute('aria-pressed', String(la)); if (la) requestAnimationFrame(() => { if (h.scrollWidth > h.clientWidth) h.scrollLeft += b.getBoundingClientRect().left - h.getBoundingClientRect().left - 40; }); });
        /* Khung mới mỗi lần vẽ: các bảng chia trang gắn sự kiện vào khung con nên không chồng nhau */
        VE[st.tab]();
      };
      const sangTab = (t, cuon) => { st.tab = t; dia(); veTab(); if (cuon) $('[data-tab]', el).scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };

      /* ---------- Tải số ---------- */
      const tai = async () => {
        const l = ++luot, kq = await App.nap(than, () => api.get('/api/cham_lai_khach_hang', tham()));
        if (l !== luot) return;
        d = kq; B.itMau = d.it_mau; veLoc();
        /* Tháng chưa có khách mua đầu nào thì không thành cột, nhưng vẫn là một hàng */
        d.dot = d.dot.filter(x => x.so);
        const loc = st.gt || st.owner, rong = !d.khach || !d.dot.length;
        $('.hq-khoang', el).textContent = d.bat_dau ? `${fmt.so(d.khach)} khách đã mua, dữ liệu từ ${fmt.ngay(d.bat_dau)} tới ${fmt.ngay(d.nay)}` : '';
        $('[data-tab]', el).hidden = rong; $('[data-cach]', el).hidden = !d.bat_dau;
        if (rong) { ve($('[data-tren]', el), ''); return ve(ct, html`<section class="khoi">${loc ? trong('Nhóm này chưa có khách nào mua', 'Chọn nhóm khác hoặc xem lại mọi khách.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`)
          : d.bat_dau ? trong(`Không có khách mua lần đầu trong ${st.so_thang} tháng qua`, 'Chọn khung dài hơn để xem khách cũ hơn.') : trong('Chưa có đơn nào', 'Có khách mua hàng thì bảng này tự có số.')}</section>`); }
        veTren(); veTab();
      };
      const doi = async moi => {
        const cu = { ...st }, l = luot + 1; Object.assign(st, moi); veLoc(); dia();
        try { await tai(); } catch (e) { if (l !== luot) return; Object.assign(st, cu); veLoc(); dia(); App.toast(e.message, 'loi'); }
      };
      const moDs = chuoi => {
        const x = Object.fromEntries(new URLSearchParams(chuoi)), { ten, ...loc } = x;
        B.moDanhSach({ ten: tenDs(x), ghi: st.gt ? `Đang lọc ${CHIEU[st.chieu].toLowerCase()}: ${tenGt()}` : '', duong: '/api/cham_lai_khach_hang/ds', q: { ...tham(), ...loc } });
      };

      const LOC = '[data-loc]';
      on(el, 'click', '[data-khung]', b => b.dataset.khung !== st.so_thang && doi({ so_thang: b.dataset.khung }));
      on(el, 'change', `${LOC} [name=so_thang]`, s => doi({ so_thang: s.value }));
      on(el, 'change', `${LOC} [name=owner]`, s => doi({ owner: s.value }));
      /* Mới chọn cách lọc, chưa chọn nhóm: chỉ hiện ô nhóm, chưa tải lại nếu trước đó cũng không lọc */
      on(el, 'change', `${LOC} [name=chieu]`, s => { if (st.gt) doi({ chieu: s.value, gt: '' }); else { st.chieu = s.value; veLoc(); } $(`${LOC} [name=${st.chieu ? 'gt' : 'chieu'}]`, el)?.focus(); });
      on(el, 'change', `${LOC} [name=gt]`, s => doi({ gt: s.value }));
      on(el, 'click', '[data-mo-loc]', moLoc);
      on(el, 'click', '[data-bo-loc]', () => doi({ chieu: '', gt: '', owner: '' }));
      on(el, 'click', '[data-tab-hq]', b => sangTab(b.dataset.tabHq));
      on(el, 'click', '[data-toi-tab]', b => sangTab(b.dataset.toiTab, true));
      on(el, 'click', '.hq-so a.o-so', (a, e) => { e.preventDefault(); if (xemDs() && d.kpi.toi_ky) moDs(new URLSearchParams({ loai: 'toi_ky', khoa: 'dung', ten: d.toi_ky.find(x => x.khoa === 'dung')?.ten || 'Khách đúng kỳ' })); else sangTab('toi-ky', true); });
      for (const k of ['kieu', 'so', 'nhom']) on(el, 'click', `[data-${k}]`, b => { st[k] = b.dataset[k]; dia(); veTab(); $(`[data-${k}="${st[k]}"]`, ct)?.focus({ preventScroll: true }); });
      on(el, 'click', '[data-xem-ds]', b => moDs(b.dataset.xemDs));
      on(el, 'keydown', 'td[data-xem-ds]', (b, e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); moDs(b.dataset.xemDs); } });
      const locNhom = tr => { doi({ chieu: tr.dataset.chieu, gt: tr.dataset.id }); };
      on(el, 'click', 'tr[data-chieu]', tr => { if (!String(getSelection())) locNhom(tr); });
      on(el, 'keydown', 'tr[data-chieu]', (tr, e) => { if (e.key === 'Enter') { e.preventDefault(); locNhom(tr); } });
      on(el, 'click', '[data-cach]', () => d && cachTinh(d));
      veLoc();
      await tai();
    },
  });
})();

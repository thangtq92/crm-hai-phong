'use strict';
/* Báo cáo Doanh số. BCB = phần dùng chung với báo cáo Sản phẩm (bc-san-pham.js). */
const BCB = {
  /* cot: [{ten, v: d => html, csv?: d => giá trị, phai?: số căn phải, an?: ẩn trên điện thoại}] */
  bang: (cot, ds) => html`<div class="bang"><table class="bcb-bang ${cot[0].ten === 'Khách' ? 'bcb-ds' : ''}"><thead><tr>${cot.map(c => html`<th scope="col" class="${c.phai ? 'phai-chu' : ''} ${c.an ? 'bcb-an' : ''}">${c.ten}</th>`)}</tr></thead>
    <tbody>${ds.map(d => html`<tr>${cot.map(c => html`<td class="${c.phai ? 'phai-chu so' : ''} ${c.an ? 'bcb-an' : ''}">${c.v(d)}</td>`)}</tr>`)}</tbody></table></div>`,
  /* Mở hộp chọn cột rồi tải .xlsx (js/xuat.js). ma: tên bảng cố định để nhớ cột đã chọn; ky: khoảng ngày ghi thêm vào tên tệp */
  taiBang(ma, ky, cot, ds) { return App.xuatBang({ ma, ky, cot, ds }); },
  nutTai: id => App.co('xuat_bc') ? html`<button type="button" class="nut-icon bcb-tai" data-tai="${id}" title="Xuất bảng này ra Excel" aria-label="Xuất bảng này ra Excel">${icon('tai')}</button>` : '',
  /* Gắn nút tải: bangTai = { id: [tên tệp, cột, dữ liệu] }. Dữ liệu là hàm thì gọi lúc bấm, để lấy đủ các dòng chưa tải */
  ganTai(than, st, bangTai) { on(than, 'click', '[data-tai]', b => { const [ten, cot, ds, luc] = bangTai[b.dataset.tai]; const ky = luc || st.tu + '-' + st.den; typeof ds === 'function' ? App.lam(b, async () => { BCB.taiBang(ten, ky, cot, await ds()); }) : BCB.taiBang(ten, ky, cot, ds); }); },
  khoi: (rong, ten, than, { phu = '', phai = '' } = {}) => html`<section class="khoi bcb-khoi ${rong}"><div class="khoi-dau">${BD.tieu(ten, { phu })}${phai}</div>${than}</section>`,
  /* Số ít mà ghi tăng 200% thì dễ hiểu lầm: dưới 5 lượt thì ghi thẳng số kỳ trước */
  soNho: (nay, cu, dem, dv, phu) => dem >= 5 ? { doi: doiKy(nay, cu, { nguoc: true }), phu } : { phu: `kỳ trước ${fmt.so(dem)} ${dv}` },
  trong: t => html`<p class="mo bcb-trong">${t}</p>`,
  khach: d => d.customer_id && App.co('khach') ? html`<button type="button" class="bcb-lk" data-khach="${d.customer_id}">${d.name}</button>` : d.name,
  tab: (ten, ds, gt, nhan) => html`<div class="tab bcb-tab" role="group" aria-label="${nhan}">${ds.map(([v, t]) => html`<button type="button" data-${ten}="${v}" aria-pressed="${String(v === gt)}">${t}</button>`)}</div>`,
  bamTab(el, b) { $$('button', b.parentElement).forEach(n => n.setAttribute('aria-pressed', String(n === b))); },

  /* Gộp ngày thành ngày, tuần (thứ Hai đầu tuần), tháng */
  mucXem: '',
  cacMuc(soNgay) { return [['ngay', 'Ngày'], ['tuan', 'Tuần'], ['thang', 'Tháng']].filter(([m]) => m === 'ngay' || soNgay > (m === 'tuan' ? 13 : 45)); },
  muc(soNgay) { const co = BCB.cacMuc(soNgay).map(m => m[0]); return co.includes(BCB.mucXem) ? BCB.mucXem : soNgay <= 31 ? 'ngay' : soNgay <= 190 ? 'tuan' : 'thang'; },
  /* ngay: ['2026-12-01',...] -> { nhan, vao: [ngày thứ i thuộc nhóm nào] } */
  gop(ngay, muc) {
    const khoa = s => muc === 'ngay' ? s : muc === 'thang' ? s.slice(0, 7) : congNgay(s, -((new Date(s + 'T00:00').getDay() + 6) % 7));
    const nhom = [], vao = ngay.map(s => { const k = khoa(s); if (nhom.at(-1)?.k !== k) nhom.push({ k, a: s }); nhom.at(-1).b = s; return nhom.length - 1; });
    const chu = ({ a, b }) => muc === 'thang' ? `T${+a.slice(5, 7)}/${a.slice(2, 4)}` : a === b ? fmt.ngayNgan(a) : `${a.slice(5, 7) === b.slice(5, 7) ? a.slice(8) : fmt.ngayNgan(a)}–${fmt.ngayNgan(b)}`;
    return { nhan: nhom.map(chu), vao };
  },
  cong: (so, vao, n) => { const t = Array(n).fill(0); so.forEach((v, i) => { t[vao[i]] += v; }); return t; },
};

(() => {
  const THU = ['Hai', 'Ba', 'Tư', 'Năm', 'Sáu', 'Bảy', 'CN'], PHIEU = { cho: ['Chờ duyệt', 'chu-y'], duyet: ['Đã duyệt', 'tot'], da_dung: ['Đã dùng', 'tot'], tu_choi: ['Từ chối', 'dung'] };
  const mon = d => (d.loai === 'Đổi' ? 'Đổi hàng: ' : '') + (d.hang || '');
  const tr = n => BD.tienGon(n), soNgayKy = d => Math.round((Date.parse(d.den) - Date.parse(d.tu)) / 864e5) + 1;

  /* Hai đường cùng trục: kỳ này và kỳ trước, xếp theo ngày thứ mấy của kỳ */
  function chuoiKy(d, muc) {
    const nay = d.duong.nay, truoc = d.duong.truoc;
    if (d.theo_gio) {
      const co = nay.map((g, i) => i).filter(i => (i >= 7 && i <= 21) || nay[i][1] || truoc[i][1]), a = co[0], b = co.at(-1) + 1;
      return { nhan: nay.slice(a, b).map(g => +g[0] + 'h'), so: nay.slice(a, b).map(g => d.den === homNay() && +g[0] > new Date().getHours() ? null : g[1]), cu: truoc.slice(a, b).map(g => g[1]) };
    }
    const { nhan, vao } = BCB.gop(nay.map(n => n[0]), muc), n = nhan.length, so = BCB.cong(nay.map(v => v[1]), vao, n);
    if (muc === 'ngay') { /* kỳ trước dài hơn (tháng 31 ngày) thì thêm mốc trống cho đủ */
      const du = truoc.slice(nay.length);
      return { nhan: [...nhan, ...du.map(t => fmt.ngayNgan(t[0]))], so: [...so, ...du.map(() => null)], cu: nhan.concat(du).map((_, i) => truoc[i]?.[1] ?? null) };
    }
    /* Tháng thứ mấy so với tháng thứ mấy; tuần thì theo số ngày kể từ đầu kỳ */
    const vaoCu = muc === 'thang' && d.tu.endsWith('-01') ? BCB.gop(truoc.map(t => t[0]), 'thang').vao : truoc.map((_, i) => vao[i] ?? n - 1);
    return { nhan, so, cu: BCB.cong(truoc.map(t => t[1]), vaoCu.map(i => Math.min(i, n - 1)), n) };
  }

  App.baoCao('doanh-so', {
    ten: 'Doanh số', quyen: 'bc_doanh_so',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao/doanh_so', { tu: st.tu, den: st.den, owner: st.owner });
      const { nay, truoc } = d.tong, soNgay = soNgayKy(d), caDoi = App.co('xem_het'), taiKhach = App.co('khach_xuat'), kyCu = ky.chu(...d.truoc);
      const cuaMoi = { ten: 'Khách mới', so: nay.so_don - nay.so_lai, tien: nay.doanh_thu - nay.tien_lai - nay.tien_doi, truoc: truoc.doanh_thu - truoc.tien_lai - truoc.tien_doi }, cuaLai = { ten: 'Mua lại', so: nay.so_lai, tien: nay.tien_lai, truoc: truoc.tien_lai };

      const COT = {
        moiLai: [{ ten: '', v: r => r.ten }, { ten: 'Đơn', phai: 1, v: r => fmt.so(r.so) }, { ten: 'TB mỗi đơn', phai: 1, v: r => r.so ? fmt.tien(Math.round(r.tien / r.so)) : '–' }, { ten: 'So kỳ trước', phai: 1, v: r => doiKy(r.tien, r.truoc) || '–' }],
        nguon: [{ ten: 'Nguồn', v: r => r.ten }, { ten: 'Đơn', phai: 1, v: r => r.so_don }, { ten: 'Doanh thu', phai: 1, v: r => r.tien }, { ten: 'TB mỗi đơn', phai: 1, v: r => r.so_don ? Math.round(r.tien / r.so_don) : 0 }, { ten: 'Kỳ trước', phai: 1, v: r => r.truoc }],
        tra: [{ ten: '', v: r => r.ten }, { ten: 'Đơn', phai: 1, v: r => fmt.so(r.so_don) }, { ten: 'TB mỗi đơn', phai: 1, an: 1, v: r => r.so_don ? fmt.tien(Math.round(r.tien / r.so_don)) : '–' },
          { ten: 'Đã thu', phai: 1, v: r => fmt.pt(r.da_thu, r.tien) }, { ten: 'Đơn lên đã hủy, hoàn', phai: 1, v: r => fmt.pt(r.hoan_huy, r.so_don + r.hoan_huy) }],
        no: [{ ten: 'Khách', v: r => html`${BCB.khach(r)}<small>#${r.id}, ${r.pay}${caDoi && r.nv ? ', ' + r.nv : ''}</small>`, csv: r => r.name }, { ten: 'Số ngày', phai: 1, v: r => html`<span class="${r.tuoi > 30 ? 'qua-han' : ''}">${r.tuoi} ngày</span>`, csv: r => r.tuoi }, { ten: 'Tiền', phai: 1, v: r => html`<b>${fmt.tien(r.total)}</b>`, csv: r => r.total }],
        phieu: [{ ten: 'Khách', v: r => html`${BCB.khach(r)}<small title="${r.ly_do}">${r.ly_do}</small>` }, { ten: 'Người xin', an: 1, v: r => html`${r.nv || ''}<small>${fmt.ngayNgan(r.created)}</small>` }, { ten: 'Xin giảm', phai: 1, v: r => fmt.tien(r.discount) }, { ten: 'Kết quả', phai: 1, v: r => html`<span class="tt ${PHIEU[r.status]?.[1] || 'dung'}">${PHIEU[r.status]?.[0] || r.status}</span>` }],
        lon: [{ ten: 'Khách', v: r => html`${BCB.khach(r)}<small>#${r.id}, ${fmt.ngayNgan(r.created)}<span class="bcb-chi-dd">, ${mon(r)}</span></small>`, csv: r => r.name }, { ten: 'Mua gì', an: 1, v: mon }, ...(caDoi ? [{ ten: 'Nhân viên', an: 1, v: r => r.nv || '' }] : []),
          { ten: 'Trạng thái', an: 1, v: r => nhanTT(r.status), csv: r => r.status }, { ten: 'Đã giảm', phai: 1, an: 1, v: r => r.discount ? fmt.tien(r.discount) : '–', csv: r => r.discount }, { ten: 'Tổng tiền', phai: 1, v: r => html`<b>${fmt.tien(r.total)}</b>`, csv: r => r.total }],
      };
      const themMa = c => [{ ten: 'Mã đơn', csv: r => r.id }, { ten: 'Ngày đặt', csv: r => fmt.ngay(r.created) }, ...c];
      const muc = BCB.muc(soNgay), cacMuc = BCB.cacMuc(soNgay), nguon = d.nguon.filter(n => n.tien), coDon = nay.so_don > 0, coThu = soNgay >= 7 && coDon;
      const thu = d.thu.map(t => t.so_ngay ? Math.round(t.tien / t.so_ngay) : 0), nhatThu = thu.indexOf(Math.max(...thu)), tenThu = i => i === 6 ? 'Chủ nhật' : 'Thứ ' + THU[i];
      const lyDo = d.ly_do.slice(0, 6), khac = d.ly_do.slice(6), dem = s => d.giam.dem[s]?.so || 0;
      if (khac.length) lyDo.push({ ten: 'Lý do khác', ...Object.fromEntries(['huy', 'hoan', 'tien'].map(k => [k, khac.reduce((t, r) => t + r[k], 0)])) });

      /* Đọc nhanh */
      const lonNhat = nguon[0], tut = nguon.filter(n => n.truoc && n.tien < n.truoc).sort((a, b) => (a.tien - a.truoc) - (b.tien - b.truoc))[0], gia = d.no.nhom.at(-1);
      const ket = BD.ket([BD.viSao(nay, truoc),
        lonNhat && nay.so_don >= 5 && nay.doanh_thu ? { muc: 'tin', chu: `${lonNhat.ten} mang về ${fmt.pt(lonNhat.tien, nay.doanh_thu)} doanh thu`, phu: tut ? `${tut.ten} giảm nhiều nhất, bớt ${tr(tut.truoc - tut.tien)} so với kỳ trước` : `${tr(lonNhat.tien)} từ ${fmt.so(lonNhat.so_don)} đơn` } : null,
        d.no.so ? { muc: gia.so ? 'xau' : 'y', chu: `Còn ${tr(d.no.tien)} chưa thu`, phu: gia.so ? `${fmt.so(gia.so)} đơn đã quá 30 ngày, hỏi lại trước` : `${fmt.so(d.no.so)} đơn, chưa đơn nào quá 30 ngày`, href: App.co('don') ? '#don?loc=chua_thu' : '' } : null]);
      st.soVoi(d.truoc);
      ve(than, html`${coDon || nay.doanh_thu || nay.hoan_huy ? '' : st.rong('đơn nào')}<div class="dai-so bcb-so">
          ${oSo({ ten: 'Doanh thu', so: BD.tienThe(nay.doanh_thu), chinh: true, doi: doiKy(nay.doanh_thu, truoc.doanh_thu), phu: truoc.doanh_thu ? 'kỳ trước ' + tr(truoc.doanh_thu) : '', giai: `${fmt.tien(nay.doanh_thu)}. Đơn đặt trong kỳ, không tính đơn hủy, hoàn. Kỳ trước: ${kyCu}` })}
          ${oSo({ ten: 'Đã thu tiền', so: BD.tienThe(nay.da_thu), doi: doiKy(nay.da_thu, truoc.da_thu), phu: coDon ? fmt.pt(nay.da_thu, nay.doanh_thu) + ' doanh thu' : '', giai: `${fmt.tien(nay.da_thu)}. Tiền đã thu của các đơn đặt trong kỳ. Kỳ trước tính tới cùng thời điểm như hôm nay` })}
          ${oSo({ ten: 'Đã giao', so: BD.tienThe(nay.da_giao), doi: doiKy(nay.da_giao, truoc.da_giao), phu: coDon ? fmt.pt(nay.da_giao, nay.doanh_thu) + ' doanh thu' : '', giai: `${fmt.tien(nay.da_giao)}. Giá trị đơn đặt trong kỳ mà khách đã nhận. Kỳ trước tính tới cùng thời điểm như hôm nay` })}
          ${oSo({ ten: 'Trung bình mỗi đơn', so: BD.tienThe(nay.tb_don), doi: doiKy(nay.tb_don, truoc.tb_don), phu: fmt.so(nay.so_don) + ' đơn', giai: fmt.tien(nay.tb_don) })}
          ${oSo({ ten: 'Hủy, hoàn về trong kỳ', so: fmt.so(nay.hoan_huy) + ' đơn', ...BCB.soNho(nay.hoan_huy, truoc.hoan_huy, truoc.hoan_huy, 'đơn', nay.tien_hoan ? tr(nay.tien_hoan) : ''), giai: 'Đơn bị hủy hoặc hoàn trong kỳ, kể cả đơn đặt từ kỳ trước' })}</div>
        ${ket}<div class="o-luoi">
          ${BCB.khoi('r8', d.theo_gio ? 'Doanh thu theo giờ' : 'Doanh thu theo thời gian', html`<div data-chinh></div>`, { phai: !d.theo_gio && cacMuc.length > 1 ? BCB.tab('gop', cacMuc, muc, 'Gộp theo') : '' })}
          ${BCB.khoi('r4', 'Khách mới hay mua lại', coDon ? html`${Tam.vong({ pt: BD.phan(cuaLai.tien, cuaMoi.tien + cuaLai.tien), so: fmt.pt(cuaLai.tien, cuaMoi.tien + cuaLai.tien), chu: 'tiền mua lại', mau: '#1f8f7a' })}<div class="tm-chu hi-chia bcb-cach">${[['Khách mới', cuaMoi, 'var(--lam-929)'], ['Mua lại', cuaLai, '#1f8f7a']].map(([t, c, m]) => html`<div>${Hinh.cham(m)}<span>${t}</span><b class="so">${tr(c.tien)}</b></div>`)}</div><div class="bcb-cach">${BCB.bang(COT.moiLai, [cuaMoi, cuaLai])}</div>${nay.tien_doi ? html`<p class="mo bcb-chan">Thu thêm khi đổi hàng: ${fmt.tien(nay.tien_doi)}, không tính vào số đơn</p>` : ''}` : BCB.trong('Chưa có đơn trong kỳ này.'))}
          ${BCB.khoi('r6', 'Khách đến từ nguồn nào', nguon.length ? BD.ngang(nguon.map((n, i) => ({ ten: n.ten, nhan: App.oNguon(n.ten, { ds: nguon.map(x => x.ten) }), so: n.tien, phu: n.so_don + ' đơn', mau: Tam.MAU[Math.min(i, 7)] })), { dang: tr }) : BCB.trong('Chưa có đơn trong kỳ này.'), { phai: nguon.length ? BCB.nutTai('nguon') : '' })}
          ${BCB.khoi('r6', 'Khách trả tiền cách nào', d.tra.some(t => t.so_don) ? html`${BD.ty(d.tra.map(t => ({ ten: t.ten, so: t.tien })), { dang: tr })}<div class="bcb-cach">${BCB.bang(COT.tra, d.tra)}</div>` : BCB.trong('Chưa có đơn trong kỳ này.'))}
          ${coThu ? BCB.khoi('r6', 'Thứ nào bán tốt', html`<div data-thu></div>`, { phu: 'trung bình mỗi ngày', phai: thu[nhatThu] ? html`<small>Cao nhất: ${tenThu(nhatThu)}</small>` : '' }) : ''}
          ${BCB.khoi(coThu ? 'r6' : '', 'Vì sao hủy, hoàn về trong kỳ', lyDo.length ? html`${BD.ngang(lyDo.map(r => ({ ten: r.ten, so: r.huy + r.hoan, phu: tr(r.tien), mau: 'var(--m5)' })), { dang: n => n + ' đơn' })}<p class="mo bcb-chan">${fmt.so(d.ly_do.reduce((t, r) => t + r.huy, 0))} đơn hủy trước khi giao xong, ${fmt.so(d.ly_do.reduce((t, r) => t + r.hoan, 0))} đơn hoàn về</p>` : BCB.trong('Không có đơn hủy, hoàn trong kỳ này.'))}
          ${BCB.khoi('r6', 'Đơn chưa thu tiền', html`${d.no.so ? html`<p class="bcb-lon"><b class="so">${fmt.tien(d.no.tien)}</b> ${fmt.so(d.no.so)} đơn</p>${Hinh.cot(d.no.nhom.map((n, i) => ({ ten: n.ten, so: n.tien, phu: n.so ? n.so + ' đơn' : 'không có', mau: ['var(--lam-688)', 'var(--m1)', '#e2852a', 'var(--do)'][i] })), { dang: tr })}<div class="bcb-cach" data-no></div>${d.no.so > d.no.ds.length ? html`<p class="mo bcb-chan">Bảng hiện ${fmt.so(d.no.ds.length)} đơn lâu nhất trên ${fmt.so(d.no.so)} đơn. Tệp Excel có đủ mọi đơn.</p>` : ''}` : BCB.trong('Không còn đơn nào chưa thu.')}${d.no.cho_ck?.so ? html`<p class="bcb-chan">Chờ xác nhận chuyển khoản: <b class="so">${fmt.tien(d.no.cho_ck.tien)}</b>, ${fmt.so(d.no.cho_ck.so)} đơn, chưa cộng vào số trên. ${App.co('don') ? html`<a href="#don?loc=cho_ck">Mở danh sách</a>` : ''}</p>` : ''}`,
            { phu: 'tới hôm nay', phai: html`<span class="nhom-nut">${App.co('don') && d.no.so ? html`<a class="nut phu be" href="#don?loc=chua_thu">Mở đơn hàng</a>` : ''}${taiKhach && d.no.so ? BCB.nutTai('no') : ''}</span>` })}
          ${BCB.khoi('r6', 'Giảm giá', html`<dl class="bcb-dl"><div><dt>Đã giảm</dt><dd class="so">${fmt.tien(nay.giam)}</dd></div><div><dt>Đơn có giảm</dt><dd class="so">${fmt.so(nay.don_giam)} ${coDon ? html`<small>${fmt.pt(nay.don_giam, nay.so_don)}</small>` : ''}</dd></div><div title="Tiền giảm trên tổng tiền hàng trước giảm"><dt>Trên tiền hàng</dt><dd class="so">${nay.tien_hang ? BD.chu('pt', nay.giam / nay.tien_hang * 100) : '–'}</dd></div></dl>
            <h3 class="bcb-h3">Phiếu xin giảm <small class="mo">${d.giam.ds.length ? [['cho', 'chờ duyệt'], ['duyet', 'đã duyệt'], ['da_dung', 'đã dùng'], ['tu_choi', 'từ chối']].filter(([k]) => dem(k)).map(([k, t]) => `${dem(k)} ${t}`).join(', ') : ''}</small></h3><div data-phieu></div>`)}
          ${coDon ? BCB.khoi('', 'Đơn lớn nhất', html`<div data-lon></div>`, { phai: taiKhach ? BCB.nutTai('lon') : '' }) : ''}
        </div>`);

      const veChinh = m => {
        const { nhan, so, cu } = chuoiKy(d, m), cot = nhan.length <= 16, loat = [{ ten: 'Kỳ này', so }, { ten: `Kỳ trước (${kyCu})`, so: cu, ...(cot ? { mau: BD.XAM } : { truoc: true }) }];
        const o = { nhan, loat, dang: 'tien', cao: 250, moTa: 'Doanh thu kỳ này và kỳ trước' }, noi = $('[data-chinh]', than);
        if (![...so, ...cu].some(Boolean)) return ve(noi, BCB.trong('Chưa có đơn trong kỳ này.'));
        ve(noi, html`${BD.chuGiai(loat)}<div class="bcb-do"></div>${BD.bangSo({ ...o, loat: loat.map((l, i) => ({ ...l, ten: i ? 'Kỳ trước' : l.ten })), dau: d.theo_gio ? 'Giờ' : 'Ngày' })}`); (cot ? BD.cot : BD.duong)($('.bcb-do', noi), o);
      };
      veChinh(muc);
      on(than, 'click', '[data-gop]', b => { BCB.mucXem = b.dataset.gop; BCB.bamTab(than, b); veChinh(BCB.mucXem); });
      if (coThu) { const o = { nhan: THU.map((t, i) => i === 6 ? t : 'T' + (i + 2)), loat: [{ ten: 'Doanh thu mỗi ngày', so: thu }], dang: 'tien', cao: 200 }; BD.cot($('[data-thu]', than), o); }
      const chia = (cho, cot, ds) => { const h = $(cho, than); if (h) App.chiaTrang(h, ds, t => BCB.bang(cot, t)); };
      chia('[data-no]', COT.no, d.no.ds); chia('[data-lon]', COT.lon, d.lon);
      if (d.giam.ds.length) chia('[data-phieu]', COT.phieu, d.giam.ds); else ve($('[data-phieu]', than), BCB.trong('Không có phiếu nào trong kỳ này.'));
      on(than, 'click', '.bcb-ds tbody tr', r => { const b = $('[data-khach]', r); if (b) App.moKhach(+b.dataset.khach); }); /* cả dòng bấm được, dễ chạm trên điện thoại */
      const COT_NO = [{ ten: 'Mã đơn', csv: r => r.id }, ...COT.no, { ten: 'Cách trả', csv: r => r.pay }, { ten: 'Trạng thái', csv: r => r.status }, { ten: 'Nhân viên', csv: r => r.nv || '' }];
      /* Bảng chỉ có trang đầu: lúc xuất thì lấy từng trang lớn, tới khi đủ số đơn */
      const noDu = async () => { if (d.no.ds.length >= d.no.so) return d.no.ds; const het = []; for (let t = 1; het.length < d.no.so; t++) { const { no } = await api._layMoi('/api/bao_cao/doanh_so?' + new URLSearchParams({ tu: d.tu, den: d.den, ...(st.owner ? { owner: st.owner } : {}), no_trang: t })); if (!no.ds.length) break; het.push(...no.ds); } return het; };
      BCB.ganTai(than, st, { nguon: ['doanh-so-theo-nguon', COT.nguon, d.nguon], no: ['don-chua-thu', COT_NO, noDu, homNay()], lon: ['don-lon-nhat', themMa(COT.lon), d.lon] });
    },
  });
})();

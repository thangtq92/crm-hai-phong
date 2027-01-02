'use strict';
/* Đơn không gắn với tài khoản nào (id 0), cùng số với dòng này ở báo cáo Nhân sự. pos: phần đã xếp hạng theo tên ghi ở nơi bán */
const ghiChuaRo = (ds, pos = []) => { const x = ds.find(i => !i.id), co = pos.reduce((t, i) => t + i.doanh_thu, 0); return x?.doanh_thu ? html`<p class="mo nho-chu ghi-ql">Chưa rõ người bán: ${fmt.tien(x.doanh_thu)}, ${fmt.so(x.so_don)} đơn. Có trong tổng, ${co > 0 ? `đã xếp hạng ${fmt.tien(co)} theo tên ghi ở nơi bán` : 'không xếp hạng'}.</p>` : ''; };
/* Hình dùng chung cho Dashboard và các báo cáo (kiểu: css/dashboard.css, tiền tố hi-). Mọi hàm trả html, tên khối do màn tự đặt.
   Hinh.pheu([{ten, so}], {cau})   phễu, bước đầu là 100%; cau = kèm dòng nói rơi nhiều nhất ở đâu
   Hinh.buc([{ten, dd, so, chu, phu?, href?}])   bục ba người đầu, cao theo số; ds đã xếp giảm dần, dưới 2 người có số thì trả ''
   Hinh.dai([{ten, so, mau}])   một dải chia phần      Hinh.cham(màu)   chấm màu đứng trước tên, khớp với dải
   Hinh.chia([{ten, so, phu?}])   dải kèm chú giải có số đếm, màu theo thứ tự
   Hinh.cot([{ten, so, chu?, phu?, mau?, khoa?}], {loai})   cột đứng cho mục có thứ tự (khoảng ngày, số lần); có loai thì bấm ra danh sách khách như App.bcKhach.thanh */
const Hinh = (() => {
  const CUP = html`<svg class="hi-cup" viewBox="0 0 48 48" aria-hidden="true"><path class="tai" d="M13 10H5c0 9 3 14 10 15M35 10h8c0 9-3 14-10 15"/><path class="than" d="M12 6h24v11c0 8-5 13-12 13s-12-5-12-13z"/><path class="than" d="M21 29h6v7h-6zM14 36h20v6H14z"/><path class="sang" d="M17 10v8c0 3 1 5 2 6"/></svg>`;
  const pt = (a, b) => b > 0 ? Math.max(0, Math.min(100, a / b * 100)) : 0;
  return {
    pheu(ds, { cau = false } = {}) {
      /* Bước sau đông hơn bước trước (có dự án không ghi bước gọi) thì vẽ khúc thẳng, không nói rơi ở đâu */
      const dau = ds[0].so, mat = ds.map((b, i) => i ? ds[i - 1].so - b.so : 0), nguoc = Math.min(...mat) < 0, max = nguoc ? 0 : Math.max(...mat), rong = v => v > 0 ? Math.max(3, pt(v, dau)) : 1, n = Math.max(1, ds.length - 1), k = mat.indexOf(max);
      return html`<ol class="hi-pheu">${ds.map((b, i) => html`<li class="${max && i === k ? 'tut' : ''}" title="${i ? `Mất ${fmt.so(mat[i])} khách so với bước trước` : ''}"><span>${b.ten}</span><i class="hi-khuc" aria-hidden="true"><i style="--a:${rong(b.so).toFixed(1)}%;--c:${rong((nguoc ? b : ds[i + 1] || b).so).toFixed(1)}%;--x:${Math.round(i / n * 100)}%"></i></i><b class="so">${fmt.so(b.so)}</b><small class="so">${fmt.pt(b.so, dau)}</small></li>`)}</ol>
        ${cau && max ? html`<p class="hi-roi">${icon('canh')}<span>Rơi nhiều nhất sau bước ${ds[k - 1].ten}: <b class="so">${fmt.so(max)}</b> khách</span></p>` : ''}`;
    },
    /* Cúp phía trên, ảnh người đứng trên bục */
    buc(ds) {
      const top = ds.slice(0, 3).filter(x => x.so > 0); if (top.length < 2) return '';
      return html`<div class="hi-buc">${[1, 0, 2].filter(i => top[i]).map(i => { const x = top[i], t = html`${CUP}<b class="cat">${x.ten}</b><strong class="so">${x.chu}</strong>${x.phu ? html`<small class="so">${x.phu}</small>` : ''}<i style="height:${(58 + pt(x.so, top[0].so) * .4).toFixed(0)}px">${x.dd}<em aria-hidden="true">${i + 1}</em></i>`; return x.href ? html`<a class="h${i + 1}" href="${x.href}" title="Hạng ${i + 1}: ${x.ten}">${t}</a>` : html`<div class="h${i + 1}" title="Hạng ${i + 1}: ${x.ten}">${t}</div>`; })}</div>`;
    },
    dai: ds => html`<div class="tm-dai" aria-hidden="true">${ds.filter(x => x.so > 0).map(x => html`<i title="${x.ten}" style="flex:${x.so};background:${x.mau}"></i>`)}</div>`,
    chia(ds) { const co = ds.map((x, i) => ({ mau: Tam.MAU[Math.min(i, 7)], ...x })); return html`${this.dai(co)}<div class="tm-chu hi-chia">${co.map(x => html`<div>${this.cham(x.mau)}<span>${x.ten}</span><b class="so">${fmt.so(x.so)}</b>${x.phu ? html`<small class="so">${x.phu}</small>` : ''}</div>`)}</div>`; },
    cham: mau => html`<i class="hi-cham" style="background:${mau}" aria-hidden="true"></i>`,
    cot(ds, { loai = '', dang = 'so' } = {}) {
      const max = Math.max(0, ...ds.map(x => x.so));
      return html`<div class="tm-cot hi-cot ${ds.some(x => x.phu) ? 'co-phu' : ''}">${ds.map(x => { const t = html`<b class="so">${x.chu ?? BD.chu(dang, x.so)}</b><i style="--h:${(pt(x.so, max) / 100).toFixed(3)}${x.mau ? ';background:' + x.mau : ''}" aria-hidden="true"></i><span>${x.ten}</span>${x.phu ? html`<small class="so">${x.phu}</small>` : ''}`, lop = max && x.so === max ? 'nhat' : '';
        return loai && x.so > 0 && App.co('khach') ? html`<button type="button" class="${lop}" data-ds="${loai}" data-khoa="${x.khoa ?? x.ten}" data-ten="${x.ten}" title="Xem danh sách: ${x.ten}">${t}</button>` : html`<div class="${lop}">${t}</div>`; })}</div>`;
    },
  };
})();

/* Dashboard: xem cả đội thì thấy sức khỏe kinh doanh chung, còn lại chỉ thấy số của mình và phần được mở (máy chủ đã lọc, xem `phan`). Số cùng cách tính với màn Báo cáo nên hai màn luôn khớp */
(() => {
  const LAM_MOI = 5 * 60000;
  const MUC = { 'tong-quan': 'Tổng quan', 'doanh-so': 'Doanh số', 'khach-hang': 'Khách hàng', 'hieu-qua': 'Hiệu quả', 'nhan-su': 'Nhân sự' };
  /* Đường dẫn chỉ có khi người đó vào được màn kia */
  const man = (id, q = '') => App.duocVao(id) ? '#' + id + q : '';
  /* k = tham số kỳ đã ghép sẵn, xem thamKy */
  const bc = (muc, k, them = '') => App.duocVao('bao-cao') && App.co('bc_' + muc.replace('-', '_')) ? `#bao-cao?muc=${muc}&${k}${them}` : '';
  const thamKy = (k, tu, den) => new URLSearchParams(Object.entries(ky.q(k, tu, den)).filter(([, v]) => v)).toString();
  /* Tên gọi của khoảng đang xem và khoảng để so */
  const goiKy = (tu, den) => { const nay = homNay(); return tu !== den ? ['Kỳ này', 'Kỳ trước'] : tu === nay ? ['Hôm nay', 'Hôm qua'] : tu === congNgay(nay, -1) ? ['Hôm qua', 'Hôm kia'] : ['Ngày ' + fmt.ngayNgan(tu), 'Ngày trước đó']; };
  const coSo = t => t.doanh_thu || t.data_moi || t.so_don;
  const tienVua = BD.tienThe; /* thẻ viết gọn, số đủ nằm trong phần giải thích của thẻ */
  const pt = (a, b) => b ? Math.round(a / b * 100) : null;
  /* Kỳ dài thì gộp theo tuần cho đường nhỏ đỡ răng cưa */
  const nho = (ds, chia) => {
    const buoc = ds.length > 45 ? 7 : 1, kq = [];
    for (let i = 0; i < ds.length; i += buoc) { const t = m => m.slice(i, i + buoc).reduce((a, b) => a + b, 0), c = chia && t(chia); kq.push(chia ? (c ? t(ds) / c : 0) : t(ds)); }
    return kq.length > 1 ? BD.tia(kq, { cao: 22 }) : '';
  };

  /* Xem một ngày: đường nhỏ là 7 ngày gần nhất, số còn 0 thì ghi số ngày trước bên cạnh */
  const dsChinh = ({ nay, truoc, mot, phan, pos_goc }, [ten, cu], k) => {
    const duoc = { 'Khách mới': ['khach'], 'Tỷ lệ chốt': ['khach', 'don'] }, thay = t => (duoc[t] || ['don']).every(p => phan.includes(p));
    const a = nay.tong, c = truoc.tong, b = mot?.cung_gio || (truoc.thieu ? {} : c), nen = mot ? mot.nen : nay, { tia } = nen, cot = x => nen.theo_ngay.map(d => d[x]);
    const canh = (gt, chu, thuong = '') => mot && !gt ? `${cu} ${chu}` : thuong, thang = mot ? '. Đường nhỏ: 7 ngày gần nhất' : '';
    return [
      { khoa: 'doanh_so', ten: 'Doanh thu', so: tienVua(a.doanh_thu), du: a.doanh_thu < 1e9 && fmt.tien(a.doanh_thu), doi: doiKy(a.doanh_thu, b.doanh_thu), phu: mot ? `${cu} ${BD.tienGon(c.doanh_thu)}` : '', tia: nho(cot('doanh_thu')), href: bc('doanh-so', k), chinh: true,
        giai: `${ten} ${fmt.tien(a.doanh_thu)}, ${cu.toLowerCase()} ${fmt.tien(c.doanh_thu)}. Đơn tạo trong kỳ, gồm phí giao, trừ đơn hủy và hoàn${thang}` },
      /* POS Cake không ghi lúc nào tiền thu hộ về, nên dự án lấy đơn từ đó nhìn theo tiền hàng khách đã nhận */
      pos_goc ? { khoa: 'thu', ten: 'Đã giao xong', so: tienVua(a.da_giao), phu: canh(a.doanh_thu, BD.tienGon(c.da_giao), a.doanh_thu ? `${fmt.pt(a.da_giao, a.doanh_thu)} doanh thu` : ''), tia: nho(tia.da_giao), href: bc('doanh-so', k),
        giai: `${fmt.tien(a.da_giao)}, phần doanh thu trong kỳ khách đã nhận hàng. ${cu} tính tới cùng thời điểm. POS Cake ghi đã thu tiền ${fmt.tien(a.da_nhan_tien)}${thang}` }
      : { khoa: 'thu', ten: 'Đã thu tiền', so: tienVua(a.da_nhan_tien), phu: canh(a.doanh_thu, BD.tienGon(c.da_nhan_tien), a.doanh_thu ? `${fmt.pt(a.da_nhan_tien, a.doanh_thu)} doanh thu` : ''), tia: nho(tia.da_thu), href: bc('doanh-so', k),
        giai: `${fmt.tien(a.da_nhan_tien)}, phần doanh thu trong kỳ đã ghi nhận thu tiền. ${cu} tính tới cùng thời điểm. Đã giao ${fmt.tien(a.da_giao)}${thang}` },
      { khoa: 'khach_moi', ten: 'Khách mới', so: fmt.so(a.data_moi), doi: doiKy(a.data_moi, b.data_moi), phu: mot ? `${cu} ${fmt.so(c.data_moi)}` : '', tia: nho(cot('data_moi')), href: bc('khach-hang', k), giai: `Khách được thêm trong kỳ. ${cu} ${fmt.so(c.data_moi)}${thang}` },
      { khoa: 'chot', ten: 'Tỷ lệ chốt', so: fmt.pt(a.chot, a.data_moi), doi: a.data_moi ? doiKy(pt(a.chot, a.data_moi), pt(b.chot, b.data_moi), { diem: true }) : '', phu: canh(a.data_moi, fmt.pt(c.chot, c.data_moi), a.data_moi ? `${fmt.so(a.chot)}/${fmt.so(a.data_moi)}` : ''), tia: nho(tia.chot, cot('data_moi')), href: bc('hieu-qua', k),
        giai: `Khách mới trong kỳ có đơn không hủy, không hoàn, chia cho tổng khách mới. Khách kỳ trước có nhiều thời gian để chốt hơn nên thường cao hơn${thang}` },
      { khoa: 'mua_lai', ten: 'Khách mua lại', so: tienVua(a.doanh_thu_mua_lai), du: a.doanh_thu_mua_lai < 1e9 && fmt.tien(a.doanh_thu_mua_lai), doi: doiKy(a.doanh_thu_mua_lai, b.doanh_thu_mua_lai), phu: canh(a.doanh_thu_mua_lai, BD.tienGon(c.doanh_thu_mua_lai), a.doanh_thu ? `${fmt.pt(a.doanh_thu_mua_lai, a.doanh_thu)} DT` : ''), tia: nho(tia.mua_lai), href: bc('khach-hang', k),
        giai: `Doanh thu từ lần mua thứ hai trở đi của mỗi khách, đơn lên cùng ngày mua đầu thì chưa tính: ${fmt.tien(a.doanh_thu_mua_lai)}, ${cu.toLowerCase()} ${fmt.tien(c.doanh_thu_mua_lai)}${thang}` },
      { khoa: 'hoan', ten: mot ? 'Hoàn, hủy về trong ngày' : 'Hoàn, hủy về trong kỳ', so: `${fmt.so(a.hoan_trong_ky)} đơn`, doi: doiKy(a.hoan_trong_ky, b.hoan_trong_ky, { nguoc: true }), phu: canh(a.hoan_trong_ky, `${fmt.so(c.hoan_trong_ky)} đơn`, a.tien_hoan ? BD.tienGon(a.tien_hoan) : ''), tia: nho(tia.hoan), href: bc('doanh-so', k),
        giai: `Đơn bị hủy hoặc hoàn về trong ${mot ? 'ngày' : 'kỳ'}, kể cả đơn lên từ trước, trị giá ${fmt.tien(a.tien_hoan)}. Riêng các đơn lên trong ${mot ? 'ngày' : 'kỳ'}, tới lúc này ${fmt.so(a.hoan_huy)} đơn đã hủy, hoàn: đây là số ở tin tóm tắt và Tổng quan. ${cu} ${fmt.so(c.hoan_trong_ky)} đơn${thang}` },
    ].filter(o => thay(o.ten));
  };
  const oChinh = (d, ...k) => html`<div class="dai-so db-so ${d.phan.includes('don') && d.phan.includes('khach') ? '' : 'it'}">${dsChinh(d, ...k).map(oSo)}</div>`;

  /* Đầu khối: tên và mũi tên sang màn chi tiết */
  const dau = (ten, href, toi, ghi = '') => html`<div class="khoi-dau">${BD.tieu(ten)}${ghi ? html`<small class="db-ghi">${ghi}</small>` : ''}${href ? html`<a class="nut-icon db-den" href="${href}" title="Xem báo cáo ${toi}" aria-label="Xem báo cáo ${toi}">${icon('phai')}</a>` : ''}</div>`;

  /* Ô việc: màu đỏ là phải làm trước, mỗi loại một hình để nhìn là biết */
  const canXuLy = (c, k, rieng) => {
    /* Việc sự cố giao cho quản lý, nên người bán xem khách đang có sự cố ở màn Khách hàng; phiếu xin giảm chỉ người duyệt mới có chỗ mở */
    const muc = [
      [c.su_co, rieng ? 'khách có sự cố' : 'sự cố đang xử lý', rieng ? man('khach', '?loc=su_co') : man('viec', '?kind=su_co'), 'do', 'canh'], [c.qua_han, 'việc quá hạn', man('viec', '?muc=qua_han') || bc('nhan-su', k), 'do', 'dong_ho'], [c.xin_giam, 'phiếu xin giảm giá', App.co('don_giam') ? man('viec') : '', 'do', 'tien'],
      [c.don_tre, 'đơn trễ hẹn giao', man('don', '?loc=tre'), 'do', 'xe'], [c.don_so_hoan, 'đơn chưa gửi có số từng hoàn', man('don', '?loc=so_hoan'), 'do', 'lui'], [c.chua_thu, rieng ? 'đơn bạn bán chưa thu tiền' : 'đơn chưa thu tiền', rieng && bc('doanh-so', k) || man('don', '?loc=chua_thu'), 'cam', 'tien', BD.tienGon(c.tien_chua_thu)], [c.cho_ck || 0, rieng ? 'đơn bạn bán chờ xác nhận chuyển khoản' : 'đơn chờ xác nhận chuyển khoản', man('don', '?loc=cho_ck'), 'cam', 'tien', BD.tienGon(c.tien_cho_ck || 0)],
      [c.chua_giao, 'khách chưa giao ai', man('khach', '?owner=0'), 'xanh', 'khach'],
      ...c.khoa.map(u => [u.so, `khách của ${u.name} (đã khóa)`, man('khach', '?owner=' + u.id), 'xam', 'khoa']),
    ].filter(m => m[0]);
    return html`<section class="khoi db-viec"><div class="khoi-dau">${BD.tieu('Cần xử lý ngay', { giai: 'Tính đến lúc này, không theo kỳ đang chọn' })}<small class="db-ghi">tính tới lúc này</small></div>${muc.length ? html`<ul class="db-can ${muc.length > 4 ? 'hai' : ''}">${muc.map(([n, ten, den, mau, hinh, tien]) => {
      const trong_ = html`<i>${icon(hinh)}</i><span><b class="so">${fmt.so(n)}</b>${tien ? html`<em class="so">${tien}</em>` : ''}<small>${ten}</small></span>`;
      return html`<li class="tm-${mau}">${den ? html`<a href="${den}">${trong_}</a>` : html`<div>${trong_}</div>`}</li>`;
    })}</ul>` : html`<p class="db-on"><i class="o-icon la">${icon('xong')}</i>Không có việc nào tồn đọng</p>`}</section>`;
  };

  /* Bảng gọn dưới bục nhân viên và dưới dải nguồn khách: tên, doanh thu, hai cột số */
  const bang = (ten, cot, ds) => html`<table class="db-bang"><thead><tr><th>${ten}</th><th class="phai-chu">Doanh thu</th>${cot.map(c => html`<th class="phai-chu">${c}</th>`)}</tr></thead>
    <tbody>${ds.map(x => html`<tr><td><div class="co-dd">${x.dd || ''}<div class="db-ten"><div class="cat" title="${x.ten}">${x.href ? html`<a href="${x.href}">${x.nhan ?? x.ten}</a>` : x.nhan ?? x.ten}</div></div></div></td>
      <td class="phai-chu so" title="${fmt.tien(x.dt)}"><b>${BD.tienGon(x.dt)}</b>${x.tl ? html`<small>${x.tl}</small>` : ''}</td>${x.o}</tr>`)}</tbody></table>`;

  const nhanVien = (ds, k, ghi, pos = []) => {
    /* Người bán chỉ có tên ở POS, chưa nối với tài khoản CRM: vẫn xếp hạng theo tiền, không có số chốt và việc quá hạn */
    const [sale, ql] = tachQL(ds, ['doanh_thu', 'so_don']);
    const co = [...sale, ...pos.map(x => ({ name: x.ten, doanh_thu: x.doanh_thu, don: x.so_don, chot: 0, pos: 1 }))].filter(x => x.pos ? x.doanh_thu > 0 : x.id && (x.doanh_thu || x.data_moi || x.viec_qua_han || x.cuoc_goi)).sort((a, b) => b.doanh_thu - a.doanh_thu || b.chot - a.chot), den = bc('nhan-su', k), nguoi = x => den && !x.pos && `${den}&owner=${x.id}`;
    const dd = x => x.pos ? chuDau(x.name) : ddNV(x.id), buc = Hinh.buc(co.map(x => ({ ten: x.name, dd: dd(x), so: x.doanh_thu, chu: BD.tienGon(x.doanh_thu), href: nguoi(x), phu: x.pos ? `${fmt.so(x.don)} đơn` : html`chốt ${fmt.pt(x.chot, x.data_moi)}${x.viec_qua_han ? html`<span class="qua-han">${fmt.so(x.viec_qua_han)} quá hạn</span>` : ''}` })));
    const con = co.slice(buc ? co.slice(0, 3).filter(x => x.doanh_thu > 0).length : 0).slice(0, den ? 3 : 8);
    return html`<section class="khoi">${dau('Xếp hạng nhân viên', den, MUC['nhan-su'], ghi)}${buc}${con.length ? bang('Nhân viên', ['Chốt', 'Quá hạn'], con.map(x => ({
      ten: x.name, dd: dd(x), dt: x.doanh_thu, href: nguoi(x),
      o: x.pos ? html`<td class="phai-chu so mo" colspan="2">${fmt.so(x.don)} đơn</td>` : html`<td class="phai-chu so" title="${fmt.so(x.chot)}/${fmt.so(x.data_moi)} khách mới có đơn">${fmt.pt(x.chot, x.data_moi)}</td><td class="phai-chu so ${x.viec_qua_han ? 'qua-han' : 'mo'}">${fmt.so(x.viec_qua_han)}</td>`,
    }))) : co.length || ql?.doanh_thu ? '' : html`<p class="mo">Chưa có số liệu nhân viên</p>`}${ghiQL(ql)}${ghiChuaRo(ds, pos)}</section>`;
  };

  /* Năm nguồn đứng đầu, phần còn lại gộp một dòng, bấm mới mở. Logo thay tên; hai nguồn chung logo thì App.oNguon kèm tên gọn đủ để phân biệt */
  const nguon = (ds, k, ghi) => {
    const den = bc('hieu-qua', k), co = ds.filter(x => x.data_moi || x.doanh_thu).sort((a, b) => b.doanh_thu - a.doanh_thu || b.data_moi - a.data_moi), n = co.length > 6 ? 5 : co.length;
    const dau5 = co.slice(0, n).map((x, i) => ({ ...x, mau: Tam.MAU[i] })), con = co.slice(n), cong = c => con.reduce((t, x) => t + x[c], 0), tong = co.reduce((t, x) => t + x.doanh_thu, 0);
    const gop = con.length ? [{ name: `${con.length} nguồn khác`, doanh_thu: cong('doanh_thu'), data_moi: cong('data_moi'), chot: cong('chot'), mau: Tam.MAU[7] }] : [], hang = [...dau5, ...gop];
    const ten = co.map(x => x.name), dong = (x, mau) => ({ ten: x.name, nhan: x === gop[0] ? x.name : App.oNguon(x.name, { ds: ten }), dd: mau && Hinh.cham(mau), dt: x.doanh_thu, tl: fmt.pt(x.doanh_thu, tong), o: html`<td class="phai-chu so">${fmt.so(x.data_moi)}</td><td class="phai-chu so">${fmt.pt(x.chot, x.data_moi)}</td>` });
    return html`<section class="khoi db-nguon">${dau('Nguồn khách', den, MUC['hieu-qua'], ghi)}${co.length ? html`${tong > 0 ? Hinh.dai(hang.map(x => ({ ten: x.name, so: x.doanh_thu, mau: x.mau }))) : ''}${bang('Nguồn', ['Khách', 'Chốt'], hang.map(x => dong(x, x.mau)))}${
      con.length ? html`<details><summary>Xem ${fmt.so(con.length)} nguồn khác</summary>${bang('Nguồn', ['Khách', 'Chốt'], con.map(x => dong(x)))}</details>` : ''}` : html`<p class="mo">Chưa có số liệu</p>`}</section>`;
  };

  const pheu = (ds, k, ghi) => html`<section class="khoi">${dau('Phễu khách mới', bc('hieu-qua', k), MUC['hieu-qua'], ghi)}${ds[0].so ? Hinh.pheu(ds.map(b => ({ ten: b.name, so: b.so })), { cau: true }) : html`<p class="mo">Kỳ này chưa có khách mới</p>`}</section>`;

  /* Nhiều ngày: cộng dồn so với kỳ trước, hoặc từng ngày. Một ngày: cộng dồn theo giờ so với ngày trước, hoặc cột 7 ngày gần nhất */
  const KIEU = [['don', 'Cộng dồn'], ['ngay', 'Theo ngày']], KIEU_MOT = [['gio', 'Theo giờ'], ['tuan', '7 ngày gần nhất']];
  const cong = ds => { let t = 0; return ds.map(x => t += x); };
  const theoGio = ({ nay, mot }) => {
    const { gio } = mot, toi = nay.den === homNay() ? new Date().getHours() : 23, co = Array.from({ length: 24 }, (_, i) => i).filter(i => (i >= 7 && i <= 21) || gio.nay[i] || gio.truoc[i]), a = Math.min(co[0], toi), b = Math.max(co.at(-1), toi) + 1;
    return { nhan: Array.from({ length: b - a }, (_, i) => a + i + 'h'), nay: cong(gio.nay).map((v, i) => i > toi ? null : v).slice(a, b), truoc: cong(gio.truoc).slice(a, b) };
  };
  const veBieuDo = (khoi, d, kieu) => {
    const [ten, cu] = goiKy(d.nay.tu, d.nay.den), dt = ds => ds.map(x => x.doanh_thu); let nhan, loat, bang, moTa;
    if (kieu === 'gio') {
      const g = theoGio(d); nhan = g.nhan; loat = bang = [{ ten, so: g.nay }, { ten: cu, so: g.truoc, truoc: true }];
      moTa = `Doanh thu cộng dồn theo giờ, ${ten.toLowerCase()} ${fmt.tien(d.nay.tong.doanh_thu)}, ${cu.toLowerCase()} ${fmt.tien(d.truoc.tong.doanh_thu)}`;
    } else if (kieu === 'don') {
      const nay = d.nay.theo_ngay, a = cong(dt(nay)), b = cong(dt(d.truoc.theo_ngay)), n = Math.max(a.length, b.length), deu = m => Array.from({ length: n }, (_, i) => m[i] ?? null);
      nhan = Array.from({ length: n }, (_, i) => nay[i] ? fmt.ngayNgan(nay[i].ngay) : String(i + 1)); loat = [{ ten, so: deu(a) }, ...(d.truoc.thieu ? [] : [{ ten: cu, so: deu(b), truoc: true }])];
      bang = [{ ten: 'Trong ngày', so: deu(dt(nay)) }, ...loat.map(l => ({ ...l, ten: l.ten + ', cộng dồn' }))]; moTa = `Doanh thu cộng dồn, kỳ này ${fmt.tien(a.at(-1))}${d.truoc.thieu ? '' : `, kỳ trước ${fmt.tien(b.at(-1))}`}`;
    } else { const ds = d.mot ? d.mot.nen.theo_ngay : d.nay.theo_ngay; nhan = ds.map(x => fmt.ngayNgan(x.ngay)); loat = bang = [{ ten: 'Trong ngày', so: dt(ds) }]; moTa = 'Doanh thu từng ngày'; }
    $$('[data-kieu]', khoi).forEach(x => x.setAttribute('aria-pressed', String(x.dataset.kieu === kieu)));
    ve($('.db-giai', khoi), loat.length > 1 ? BD.chuGiai(loat) : '');
    BD[loat.length > 1 || kieu === 'don' ? 'duong' : 'cot']($('.db-do', khoi), { nhan, loat, dang: 'tien', cao: innerWidth <= 860 ? 190 : Math.max(150, Math.min(300, innerHeight - 652)), moTa });
    ve($('.db-so-ngay', khoi), BD.bangSo({ nhan, loat: bang, dang: 'tien', dau: kieu === 'gio' ? 'Giờ' : 'Ngày' }));
  };

  /* Để mở trên màn hình lớn: tự lấy số mới, không cắt ngang lúc đang xem bảng số */
  setInterval(() => { const el = $('#trang > .trang-dashboard'); if (el?._lamMoi && !document.hidden && !App.choDangNhap && !$('details[open]', el) && !$('dialog[open]')) el._lamMoi(); }, LAM_MOI);

  /* Vai trò không có khách, đơn, việc riêng (vd: Marketing): dẫn thẳng tới các màn được mở */
  const veLoi = than => {
    $('.thanh-ky', than.parentNode)?.remove(); $('.db-nhac', than.parentNode)?.remove();
    ve(than, html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Màn hình của bạn')}</div><ul class="db-can">${Object.entries(App.pages).filter(([id, p]) => id !== 'dashboard' && p.ten && App.duocVao(id)).map(([id, p]) => html`<li><a href="#${id}">${icon(p.icon)}<span>${p.ten}</span>${icon('phai')}</a></li>`)}</ul></section>`);
  };

  App.page('dashboard', {
    ten: 'Dashboard', icon: 'dong_ho',
    async render(el, q) {
      let [k, tu, den] = ky.doc(q), kieu = '', luot = 0, dl = null;
      ve(el, html`<div class="dau db-dau"><div><h1>Dashboard</h1><p class="so" aria-live="polite"></p></div></div>${thanhKy(k, tu, den)}${App.meta.du_an.luu_y_bao_cao ? html`<p class="nhac vang db-nhac">${App.meta.du_an.luu_y_bao_cao}</p>` : ''}<div class="db-than"></div>`);
      const than = $('.db-than', el);
      const kieuNay = () => { const co = dl.mot ? KIEU_MOT : KIEU; return co.some(x => x[0] === kieu) ? kieu : dl.mot && !dl.nay.tong.doanh_thu ? 'tuan' : co[0][0]; };
      const veThan = () => {
        if (!dl.phan.length) return veLoi(than);
        const { nay, truoc, mot, can, phan, rieng } = dl, co = p => phan.includes(p), [ten, cuGoc] = goiKy(nay.tu, nay.den), cu = truoc.thieu ? `${cuGoc} (chỉ có số từ ${fmt.ngay(truoc.thieu)})` : cuGoc, tk = thamKy(k, nay.tu, nay.den), nen = mot?.nen, tkNen = nen && thamKy(nay.den === homNay() ? '7' : 'chon', nen.tu, nen.den);
        const p = $('.db-dau p', el);
        p.textContent = (rieng ? 'Số của bạn. ' : '') + (mot?.cung_gio ? `So với hôm qua tới cùng giờ, ${mot.luc}` : truoc.thieu ? `Chưa so được với ${ky.chu(truoc.tu, truoc.den)}: CRM có số từ ${fmt.ngay(truoc.thieu)}` : `So với ${tu === den ? cu.toLowerCase() + ', ' : ''}${ky.chu(truoc.tu, truoc.den)}`); p.title = `Cập nhật lúc ${new Date().toTimeString().slice(0, 5)}, tự lấy số mới mỗi 5 phút`;
        /* Trong ngày chưa có gì thì ba khối dưới lấy số 7 ngày gần nhất làm nền, có ghi rõ */
        const GHI = nay.den === homNay() ? '7 ngày gần nhất' : '7 ngày tới ' + fmt.ngayNgan(nay.den), coTien = nay.tong.doanh_thu || truoc.tong.doanh_thu || nen?.tong.doanh_thu, rong = !coSo(nay.tong);
        const lay = (ham, truong, du) => nen && !du && coSo(nen.tong) ? ham(nen[truong], tkNen, GHI, nen.nv_pos) : ham(nay[truong], tk, '', nay.nv_pos);
        ve(than, html`${rong ? html`<div class="nhac db-nhac db-rong">${icon('lich')}<span>${ten} chưa có đơn hay khách mới.${nen && coSo(nen.tong) ? ` Các khối bên dưới là số ${GHI}.` : ''}</span>${k === 'thang' ? '' : html`<button type="button" class="nut be" data-sang-thang>Xem tháng này</button>`}</div>` : ''}
          ${dl.quan_tri ? html`<div data-qt="tren"></div>` : co('don') || co('khach') ? oChinh(dl, [ten, cu], tk) : ''}
          <div class="db-luoi ${rieng ? 'rieng' : ''}">${co('don') ? html`<section class="khoi db-dt"><div class="khoi-dau">${BD.tieu('Doanh thu')}${!mot && nay.den === homNay() ? html`<small class="so">Hôm nay <b title="${fmt.tien(nay.theo_ngay.at(-1).doanh_thu)}" data-du>${BD.tienThe(nay.theo_ngay.at(-1).doanh_thu)}</b></small>` : ''}<div class="db-giai"></div>${coTien ? html`<div class="tab" role="group" aria-label="Cách xem doanh thu">${(mot ? KIEU_MOT : KIEU).map(([i, t]) => html`<button type="button" data-kieu="${i}">${t}</button>`)}</div>` : ''}</div>
            ${coTien ? html`<div class="db-do"></div><div class="db-so-ngay"></div>` : trong(`${ten} chưa có doanh thu`)}</section>` : ''}
            ${co('viec') || co('don') ? canXuLy(can, tk, rieng) : ''}${rieng ? '' : lay(nhanVien, 'theo_sale', nay.tong.doanh_thu)}${co('don') && co('khach') ? lay(nguon, 'theo_nguon', !rong) : ''}${co('khach') ? lay(pheu, 'pheu', nay.tong.data_moi) : ''}</div>${dl.quan_tri ? html`<div data-qt="duoi"></div>` : ''}`);
        if (dl.quan_tri) App.quanTri(than, { tu: nay.tu, den: nay.den, sp: nay.san_pham, o: dsChinh(dl, [ten, cu], tk), k: tk, soKy: ky.so(k) });
        if (coTien && co('don')) veBieuDo($('.db-dt', than), dl, kieuNay());
      };
      const tai = async () => {
        const l = ++luot; if (k !== 'chon') [tu, den] = ky.khoang(k); /* mở qua nửa đêm thì sang ngày mới */
        const d = await App.nap(than, () => api.get('/api/dashboard', { tu, den, ...ky.so(k) }));
        if (l === luot) { dl = d; veThan(); App.nguonSo($('.thanh-ky', el), tu, den); }
      };
      const danhDau = (ghi = true) => { datKy(el, k, tu, den); if (ghi) history.replaceState(null, '', '#dashboard?' + thamKy(k, tu, den)); };
      const doi = async r => {
        if (r.ky === k && k !== 'chon') return;
        const cu = [k, tu, den]; [k, tu, den] = [r.ky, r.tu, r.den]; danhDau(); const l = luot + 1;
        try { await tai(); } catch (e) { if (l !== luot) return; [k, tu, den] = cu; danhDau(); App.toast(e.message, 'loi'); }
      };
      ganKy(el, doi);
      on(el, 'click', '[data-sang-thang]', () => { const [a, b] = ky.khoang('thang'); doi({ ky: 'thang', tu: a, den: b }); });
      on(el, 'click', '[data-kieu]', b => { kieu = b.dataset.kieu; veBieuDo($('.db-dt', than), dl, kieu); });
      await Promise.all([tai(), App.meta.du_an.ngay_dau && App.ngayDau(el)]); /* chủ công ty thuê phần mềm: năm việc ngày đầu (ngay-dau.js) */
      el._lamMoi = () => $('.qt-hoan :focus', than) ? Promise.resolve() /* đang gõ tỷ lệ hoàn: chưa vẽ lại */ : tai().then(() => danhDau(false)).catch(() => { });
    },
  });
})();

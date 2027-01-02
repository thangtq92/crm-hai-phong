'use strict';
/* Số liệu ở Quản trị: gom kết quả kiểm của mọi dự án người xem được vào, phép riêng của Trung tâm và phép so giữa các nơi (trung_tam/kiem_so.py), việc đã tự tạo (kiem_so_viec.py), số dòng lệch theo ngày (kiem_so_su.py).
   Lệch giữa các nơi mới thấy thì là đang chờ đồng bộ (tt cho, số dòng ở p.cho): nằm ở ô Chưa kiểm được, không cộng vào lệch.
   "Dòng lệch" trên hình chỉ tính mức Cần xử lý ngay và Cần chú ý; gợi ý vẫn nằm trong danh sách. Ô và hình cùng bộ lọc dự án, mảng với danh sách. */
(() => {
  const A = '/tt/api/kiem-so', CHUNG = 'tt';
  /* Phần chưa có phép nào so số. Có thêm phép thì bỏ dòng tương ứng */
  const CHUA_CO = [['Lương', 'Mới báo người thiếu mức lương, bảng chưa trả. Chưa so tiền lương với công và hoa hồng.'], ['Công', 'Mới báo thiếu giờ, vắng không đơn. Chưa so giờ máy chấm với bảng công.'],
    ['Giá vốn', 'Mới báo mã thiếu giá vốn, bán dưới giá vốn. Chưa so giá vốn với POS Cake.'], ['Dự án dịch vụ', 'Chưa so tiến độ, hợp đồng và tiền giữa các màn.']];
  const nang = p => p.tt === 'co' && p.muc !== 'goi_y', cuaDa = p => p.da || CHUNG, ngay = n => fmt.ngayNgan(n);
  const laCua = (v, p) => v.phep.includes(p.ma) && (v.nguon === 'da' ? v.da === p.da : !p.da);
  const nut = v => v.duong ? html`<a class="nut be" href="${v.duong}">Mở ${v.yc}</a>` : html`<span class="tt">${v.yc}</span>`;
  const dongViec = v => html`<div class="ks-yen ks-dv"><span class="ks-ten"><b>${v.ten}</b><small>${v.ten_da ? html`<i class="ks-da">${v.ten_da}</i>` : ''}Tạo ${fmt.gio(v.luc)}${v.khop ? html`, <em class="ks-giam">máy so lại đã khớp lúc ${fmt.gio(v.khop)}</em>` : v.ly ? `, ${v.kiem === 'chua' ? 'chưa kiểm lại được: ' : ''}${v.ly}` : ''}</small></span><span class="tt ${v.khop ? 'tot' : 'moi'}">${v.kiem === 'het' ? KIEM.het : v.ten_tt}</span>${nut(v)}</div>`;

  const KIEM = { khop: 'Đã khớp lại', het: 'Chờ người đóng', xac_nhan: 'Có người xác nhận', chua: 'Chưa kiểm lại được' };
  const chuaViec = c => c ? html`<p class="ks-ghi">Còn ${fmt.so(c.so)} chỗ lệch, ${fmt.so(c.dong)} dòng, chưa thành việc: ${{ mo: `đang có đủ ${c.mo} việc còn lệch. Xong bớt thì lượt kiểm sau tạo tiếp.`, ngay: `hôm nay đã tạo đủ ${c.ngay} việc. Lượt kiểm ngày mai tạo tiếp.`, ca: `hôm nay đã tạo đủ ${c.ngay} việc và đang có đủ ${c.mo} việc còn lệch. Chỗ cần xử lý ngay được tạo trước, từ lượt kiểm ngày mai.` }[c.ly]}</p>` : '';
  const phamVi = p => html`<p class="ks-ghi">Đang so giữa Trung tâm và dự án: hôm nay so ${p.nay.join(', ')}. Từ hôm qua trở về trước, ${fmt.so(p.so_ngay)} ngày, so ${p.cu.join(', ')}. Ngày cũ hơn chỉ so lại khi còn lệch. Chỗ vừa lệch phải còn nguyên qua ${fmt.so(p.cho)} phút và hai lượt kiểm mới tính là sai.</p>`;

  const hinhDa = (x, ten) => x?.logo ? html`<img class="ks-logo" src="${x.logo}" alt="" width="40" height="40">` : html`<i class="ks-logo" aria-hidden="true">${ten.trim().charAt(0).toUpperCase()}</i>`;
  const nhomCua = (d, v) => v.nhom || d.ds.find(p => laCua(v, p))?.nhom || '';

  /* Hàng ô, hàng tấm, gốc chung. ds: phép sau khi lọc dự án và mảng */
  function tren(ds, d, q) {
    const het = d.ds.filter(p => !q.da || cuaDa(p) === q.da), moiDa = d.ds.filter(p => !q.nhom || p.nhom === q.nhom), viec = d.viec.filter(v => (!q.da || (v.da || CHUNG) === q.da) && (!q.nhom || nhomCua(d, v) === q.nhom));
    const dem_ = tt => ds.filter(p => p.tt === tt && p.luc !== '').length, lech = ds.filter(p => p.tt === 'co'), dong = l => KS.cong(l.filter(nang), 'so'), n = dong(ds), cho = dem_('cho'), chua = ds.filter(p => p.luc === '').length + dem_('hong') + dem_('chua_nguon') + cho, khop = viec.filter(v => v.khop).length;
    const su = d.lich_su.map(s => { const so = s.so.filter(o => (!q.da || o.da === q.da) && (!q.nhom || o.nhom === q.nhom)).reduce((t, o) => t + o.n, 0), thieu = s.thieu.filter(m => !q.da || m === q.da).length; return { nhan: ngay(s.ngay), so, chu: `${fmt.so(so)} dòng${thieu ? `, chưa lấy được ${thieu} dự án` : ''}` }; });
    const tenDa = new Map([...d.du_an.map(x => [x.ma, x]), [CHUNG, { ma: CHUNG, ten: 'Chung' }]]);
    const hang = [...tenDa.values()].map(x => ({ khoa: x.ma, ten: x.ten, n: dong(moiDa.filter(p => cuaDa(p) === x.ma)), hinh: hinhDa(x, x.ten) })).filter(x => x.n).sort((a, b) => b.n - a.n).slice(0, 6).map(x => ({ ...x, phu: `${fmt.so(x.n)} dòng`, giai: `${x.ma === CHUNG ? 'Phần chung công ty, không thuộc dự án nào' : x.ten}. Bấm để lọc` }));
    const mang = Object.keys(KS.NHOM).map((k, i) => ({ khoa: k, ten: KS.NGAN[k] || KS.NHOM[k], so: dong(het.filter(p => p.nhom === k)), mau: Tam.MAU[i % Tam.MAU.length] })).map(x => ({ ...x, chu: fmt.so(x.so) })), muc = m => fmt.so(KS.cong(ds.filter(p => p.tt === 'co' && p.muc === m), 'so'));
    const goc = d.goc.filter(g => (!q.da || g.da === q.da) && (!q.nhom || q.nhom === 'khop'));
    return html`<div class="ks-bon">${Tam.nhom({ thuoc: 'data-tt', dang: q.tt || '-', nhan: 'Tình trạng phép kiểm', ds: [
      { khoa: 'khop', ten: 'Khớp', so: dem_('dat'), phu: 'phép tin được', icon: 'xong', mau: 'la' }, { khoa: 'lech', ten: 'Lệch', so: lech.length, phu: `phép, ${fmt.so(KS.cong(lech, 'so'))} dòng`, icon: 'canh', mau: lech.length ? 'do' : 'xam' },
      { khoa: 'chua', ten: 'Chưa kiểm được', so: chua, phu: cho ? `${fmt.so(cho)} phép chờ đồng bộ` : 'chưa biết đúng sai', icon: 'dong_ho', mau: chua ? 'vang' : 'xam' }, ...(d.tao_viec ? [{ khoa: 'viec', ten: 'Đã thành việc', so: viec.length, phu: khop ? `${fmt.so(khop)} việc đã khớp lại` : 'việc đang mở', icon: 'viec', mau: 'xanh' }] : [])] })}</div>
      ${phamVi(d.pham_vi)}${d.tao_viec && (!q.tt || q.tt === 'viec' || q.tt === 'lech') ? chuaViec(d.chua_viec) : ''}
      ${q.da || q.nhom || q.tt ? html`<p class="ks-loc"><span>Đang lọc: <b>${[{ khop: 'Khớp', lech: 'Lệch', chua: 'Chưa kiểm được', viec: 'Đã thành việc' }[q.tt], tenDa.get(q.da)?.ten, KS.NHOM[q.nhom]].filter(Boolean).join(', ')}</b></span><button type="button" class="nut be phu" data-bo-loc>Bỏ lọc</button></p>` : ''}
      ${Tam.luoi([
        Tam.tien({ icon: 'canh', ten: 'Dòng lệch cần xử lý', so: fmt.so(n), phu: su.length > 1 ? '' : su.length ? `Chưa đủ ngày để vẽ, bắt đầu lưu từ ${ngay(d.lich_su[0].ngay)}` : 'Chưa đủ ngày để vẽ', cot: su.length > 1 ? su : [], duoi: [[muc('nguy'), 'xử lý ngay'], [muc('canh'), 'cần chú ý'], [muc('goi_y'), 'gợi ý', 'Gợi ý không cộng vào số lớn']] }),
        hang.length ? Tam.hang({ icon: 'gon', ten: 'Dự án lệch nhiều nhất', thuoc: 'data-da', dang: q.da || '-', ds: hang }) : '',
        mang.some(x => x.so) ? Tam.dai({ icon: 'bieudo', ten: 'Lệch ở mảng số nào', phu: 'số dòng', thuoc: 'data-nhom', dang: q.nhom || '-', nhieu: 9, ds: mang }) : ''])}
      ${q.tt && q.tt !== 'lech' ? '' : goc.map(g => { const v = d.viec.find(x => x.goc === g.goc); return html`<section class="khoi ks-khoi ks-goc"><div class="ks-tieu"><h2>${g.ten}</h2><span class="tt xau">Gốc của ${fmt.so(g.so)} số lệch</span></div>
        <ul class="ks-ds">${g.con.slice(0, 6).map(c => html`<li><b>${c.ten}</b><small>${c.ct}</small></li>`)}</ul><p class="ks-goc-duoi">${v ? nut(v) : ''}<small>${g.so > 6 ? `Còn ${fmt.so(g.so - 6)} dòng nữa ở nhóm Giữa các nơi. ` : ''}Lấy được số từ dự án rồi thì bấm Kiểm lại để so lại các số này.</small></p></section>`; })}
      ${q.tt !== 'viec' || !d.tao_viec ? '' : html`<section class="khoi ks-khoi">${viec.length ? html`<div class="ks-tieu"><h2>Việc tạo từ chỗ lệch</h2><span class="tt moi">${fmt.so(viec.length)} việc</span></div>${viec.map(dongViec)}` : trong('Chưa có việc nào', 'Chỉ chỗ hai con số phải bằng nhau mà khác mới thành việc, sau khi còn nguyên qua hai lượt kiểm. Việc hằng ngày như trễ hẹn, nghi trùng thì xem trong danh sách.')}</section>`}`;
  }

  App.page('kiem-so', {
    ten: 'Số liệu', icon: 'dich',
    async render(el, q) {
      await KS.man(el, q, {
        id: 'kiem-so', tieu: 'Số liệu', tren, chay: () => api.post(A + '/chay'),
        /* Dự án không trả lời: cả bộ phép của nó là chưa kiểm được, phải đếm và hiện như một dòng */
        lay: async () => { const d = await api.get(A); d.ds.push(...d.du_an.filter(x => x.loi).map(x => ({ ma: '_', da: x.ma, ten_da: x.ten, ten: 'Toàn bộ phép kiểm của dự án', nhom: '', muc: '', tt: 'hong', so: null, tien: null, luc: '-', loi: x.loi }))); return d; },
        dong: (p, trang, bo) => api.get(A + '/dong', { ma: p.ma, trang, bo: bo ? 1 : '' }),
        bo: (p, khoa, ly_do) => api.post(A + '/bo', { ma: p.ma, khoa, ly_do }), boLai: (p, khoa) => api.post(A + '/bo-lai', { ma: p.ma, khoa }),
        ngoai: p => p.da ? (p.vao ? `/${p.da}/#kiem-so?ma=${p.ma}` : '') : null,
        nhan: (p, d) => (d.viec.some(v => laCua(v, p)) ? ', đã thành việc' : '') + (p.cho ? `, ${p.tt === 'cho' ? '' : `thêm ${fmt.so(p.cho)} dòng `}đang chờ đồng bộ, chưa tính là sai` : ''),
        viec: (p, d) => { const ds = d.viec.filter(v => laCua(v, p)); return ds.length ? html`<div class="ks-viec">${ds.map(v => html`<span><b>${v.ten_da || 'Đã thành việc'}</b><span class="tt ${v.khop ? 'tot' : 'moi'}">${KIEM[v.kiem] || v.ten_tt}</span>${nut(v)}</span>`)}</div>` : ''; },
        duoi: (d, q) => q.tt && q.tt !== 'chua' ? '' : html`<section class="khoi ks-khoi"><div class="ks-tieu"><h2>Phần chưa có máy kiểm</h2><span class="tt">Số ở đây chưa được so</span></div><ul class="ks-ds">${CHUA_CO.map(([t, c]) => html`<li><b>${t}</b><small>${c}</small></li>`)}</ul></section>`,
      });
    },
  });
})();

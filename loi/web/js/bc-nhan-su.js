'use strict';
/* Báo cáo Nhân sự: cả đội (xếp hạng, ai cần để ý, bảng) hoặc trang riêng của một người. Số do bc_nhan_su.py tính, tệp này chỉ vẽ */
(() => {
  const le1 = n => n == null ? '–' : n.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  const NHIN = { tien: n => n == null ? '–' : fmt.tien(n), so: n => n == null ? '–' : fmt.so(n), pt: n => n == null ? '–' : Math.round(n) + '%', le: le1 };
  /* khóa: tên, dạng, mẫu [trường, tối thiểu, đơn vị] để biết khi nào còn ít, giải thích. nguoc = thấp mới tốt */
  const CS = {
    doanh_thu: { ten: 'Doanh thu', dang: 'tien', giai: 'Đơn tạo trong kỳ, trừ đơn hủy và hoàn, tính cho người bán' },
    so_don: { ten: 'Đơn', dang: 'so', giai: 'Đơn tạo trong kỳ, trừ đơn hủy và hoàn, không đếm đơn đổi' },
    ty_le: { ten: 'Tỷ lệ chốt', dang: 'pt', mau: ['nhan', 30, 'khách'], giai: 'Trong số khách nhận trong kỳ, bao nhiêu khách đã có đơn' },
    dt_khach: { ten: 'Doanh thu mỗi khách', dang: 'tien', mau: ['nhan', 30, 'khách'], giai: 'Doanh thu của khách nhận trong kỳ chia cho số khách nhận. Nhận nhiều hay ít khách đều so được' },
    tb_don: { ten: 'Giá trị đơn', dang: 'tien', mau: ['so_don', 5, 'đơn'], giai: 'Doanh thu chia cho số đơn' },
    nhan: { ten: 'Khách nhận', dang: 'so', giai: 'Khách mới được giao trong kỳ' },
    dang_cham: { ten: 'Đang giữ', dang: 'so', giai: 'Khách đang phụ trách và còn chăm được, tính tới lúc này' },
    lh_ngay: { ten: 'Liên hệ mỗi ngày', dang: 'le', mau: ['ngay_lam', 3, 'ngày'], giai: 'Số lần gọi, nhắn chia cho số ngày có liên hệ khách' },
    noi_pt: { ten: 'Nói chuyện được', dang: 'pt', mau: ['lien_he', 20, 'lần'], giai: 'Lần liên hệ mà khách nói chuyện hoặc hẹn gọi lại' },
    viec_xong: { ten: 'Việc xong', dang: 'so', giai: 'Việc làm xong trong kỳ' },
    qua_han: { ten: 'Quá hạn', dang: 'so', nguoc: true, giai: 'Việc quá hạn chưa làm, tính tới lúc này' },
    dung: { ten: 'Đúng hẹn', dang: 'pt', mau: ['viec_han', 10, 'việc'], giai: 'Việc tới hạn trong kỳ làm đúng ngày hoặc sớm hơn. Quá hạn rồi mới dời thì vẫn là trễ' },
    diem: { ten: 'Điểm cuộc gọi', dang: 'le', mau: ['so_phieu', 3, 'phiếu'], giai: 'Trung bình các phiếu đã chấm đủ, thang 100' },
    so_phieu: { ten: 'Phiếu chấm', dang: 'so', giai: 'Phiếu đã chấm đủ trong kỳ' },
    vi_pham: { ten: 'Vi phạm', dang: 'so', nguoc: true, giai: 'Phiếu có vi phạm' },
    xin_lan: { ten: 'Xin giảm giá', dang: 'so', giai: 'Số lần xin giảm giá trong kỳ' },
    xin_tien: { ten: 'Tiền xin giảm', dang: 'tien', giai: 'Tổng số tiền đã xin giảm, gồm cả lần không được duyệt' },
    xin_duyet: { ten: 'Được duyệt', dang: 'so', giai: 'Số lần xin giảm được duyệt' },
  };
  const nhin = (k, v) => NHIN[CS[k].dang](v);
  const it = (k, d) => { const m = CS[k].mau; return !!m && d[k] != null && d[m[0]] < m[1]; };
  const coSo = d => d.nhan || d.so_don || d.lien_he || d.viec_xong;
  const coBang = d => coSo(d) || d.doanh_thu || d.qua_han || d.so_phieu || d.xin_lan || d.dang_cham;
  const giaiIt = (k, d) => `Mới có ${fmt.so(d[CS[k].mau[0]])} ${CS[k].mau[2]}, chỉ để tham khảo`;
  const tenGon = t => String(t).replace(/\s*\(mẫu\)$/, '');
  /* Người khác (-2), Quản lý (-1), Chưa rõ (0) có màu riêng, không trùng năm người đầu */
  const loatThang = n => n.id > 0 ? { ten: tenGon(n.name) } : { ten: n.name, mau: { '-2': Tam.MAU[5], '-1': Tam.MAU[6] }[n.id] || BD.XAM };
  const thangChu = t => 'T' + +t.slice(5);
  const oCs = (k, nay, truoc, them = {}) => oSo({ ten: CS[k].ten, so: nhin(k, nay[k]), giai: CS[k].giai, doi: nay[k] == null ? '' : doiKy(nay[k], truoc[k], { diem: CS[k].dang === 'pt', nguoc: !!CS[k].nguoc }), ...them });

  App.baoCao('nhan-su', {
    ten: 'Nhân sự', quyen: 'bc_nhan_su',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao/nhan_su', { tu: st.tu, den: st.den, owner: st.owner });
      than.classList.add('bc-nhan-su');
      (d.nguoi ? veNguoi : veDoi)(than, d, st);
      on(than, 'click', '[data-nguoi]', b => { st.di({ owner: b.dataset.nguoi }); scrollTo(0, 0); });
      on(than, 'click', '[data-ca-doi]', () => st.di({ owner: '' }));
      on(than, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
    },
  });

  /* ---------- Cả đội ---------- */
  const HANG = ['doanh_thu', 'ty_le', 'dt_khach', 'so_don', 'tb_don'];
  const NHOM = { ban: ['Bán hàng', ['nhan', 'ty_le', 'so_don', 'tb_don', 'doanh_thu', 'dt_khach']], cham: ['Chăm khách', ['dang_cham', 'lh_ngay', 'noi_pt', 'viec_xong', 'dung', 'qua_han']],
    chat: ['Chất lượng', ['diem', 'so_phieu', 'vi_pham', 'xin_lan', 'xin_tien', 'xin_duyet']] };

  function veDoi(than, d, st) {
    const co = d.ds.filter(coSo), chuaCo = d.ds.filter(n => !coBang(n)), doi = d.doi, cu = d.doi_truoc;
    if (!d.ds.length && !d.chua_ro.doanh_thu && !d.quan_ly) { ve(than, trong('Chưa có nhân viên bán hàng', 'Thêm nhân viên trong Cài đặt rồi chia khách để có số.')); return; }
    /* Đọc nhanh cả đội */
    const dau1 = [...co].sort((a, b) => b.doanh_thu - a.doanh_thu)[0], treNhat = [...d.ds].sort((a, b) => b.qua_han - a.qua_han)[0], tongTre = d.ds.reduce((t, n) => t + (n.qua_han || 0), 0), lechHen = doi.dung != null && cu.dung != null ? Math.round(doi.dung - cu.dung) : 0;
    const ket = BD.ket([dau1?.doanh_thu && co.length > 1 ? { muc: 'tot', chu: `${tenGon(dau1.name)} dẫn đầu doanh thu`, phu: `${BD.tienGon(dau1.doanh_thu)}, ${fmt.pt(dau1.doanh_thu, d.tong.doanh_thu)} của cả đội`, nut: { nguoi: dau1.id } } : null,
      tongTre ? { muc: 'xau', chu: `Nhân viên còn ${fmt.so(tongTre)} việc quá hạn`, phu: `Nhiều nhất: ${tenGon(treNhat.name)}, ${fmt.so(treNhat.qua_han)} việc`, nut: { nguoi: treNhat.id } } : null,
      Math.abs(lechHen) >= 5 ? { muc: lechHen > 0 ? 'tot' : 'y', chu: `Làm đúng hẹn ${lechHen > 0 ? 'tăng' : 'giảm'} ${Math.abs(lechHen)} điểm`, phu: `Kỳ này ${nhin('dung', doi.dung)}, kỳ trước ${nhin('dung', cu.dung)}` } : null]);
    ve(than, html`${co.length || d.chua_ro.doanh_thu || d.quan_ly?.doanh_thu ? '' : st.rong('nhân viên nào có số')}<div class="dai-so">
        ${oSo({ ten: 'Doanh thu cả đội', so: BD.tienThe(d.tong.doanh_thu), chinh: true, doi: doiKy(d.tong.doanh_thu, d.tong_truoc.doanh_thu), phu: `${fmt.so(d.tong.so_don)} đơn, ${d.so_nguoi} người bán`, giai: `${fmt.tien(d.tong.doanh_thu)}. ${CS.doanh_thu.giai}. Gồm cả đơn chưa rõ người bán: ${fmt.tien(d.chua_ro.doanh_thu)}${d.quan_ly?.doanh_thu ? `, đơn của quản lý: ${fmt.tien(d.quan_ly.doanh_thu)}` : ''}` })}
        ${['ty_le', 'lh_ngay', 'dung', 'diem'].map(k => oCs(k, doi, cu, k === 'lh_ngay' ? { ten: 'Liên hệ mỗi người, ngày' } : {}))}</div>
      ${ket}<div class="o-luoi">
        <section class="khoi r8"><div class="khoi-dau">${BD.tieu('Xếp hạng')}<div class="tab" role="group" aria-label="Xếp theo">${HANG.map((k, i) => html`<button type="button" data-hang="${k}" title="${CS[k].giai}" aria-pressed="${String(!i)}">${k === 'dt_khach' ? 'Mỗi khách' : CS[k].ten}</button>`)}</div></div><div data-ve-hang></div></section>
        <section class="khoi r4">${BD.tieu('Cần để ý')}${canDeY(d)}</section>
        <section class="khoi r12"><div class="khoi-dau">${BD.tieu('Chi tiết từng người')}<div class="tab" role="group" aria-label="Nhóm số">${Object.entries(NHOM).map(([k, [t]], i) => html`<button type="button" data-nhom="${k}" aria-pressed="${String(!i)}">${t}</button>`)}</div></div><div data-ve-bang></div>${chuaCo.length ? html`<p class="mo nho-chu bc-nhan-su-chua">Chưa có số trong kỳ: ${chuaCo.slice(0, 10).map(n => tenGon(n.name)).join(', ')}${chuaCo.length > 10 ? ` và ${chuaCo.length - 10} người nữa` : ''}</p>` : ''}</section>
        <section class="khoi r6">${BD.tieu('Liên hệ mỗi ngày')}${nhip(d.nhip)}</section>
        <section class="khoi r6"><div class="khoi-dau">${BD.tieu('Doanh thu 6 tháng')}${d.thang.nguoi.length > 1 ? BD.chuGiai(d.thang.nguoi.map(loatThang)) : ''}</div><div data-ve-thang></div></section></div>`);

    const hang = k => {
      /* Người còn ít số xếp cuối, không đánh số hạng */
      const c = CS[k], ds = co.filter(n => n[k] != null && (n.ban || n[k])).sort((a, b) => it(k, a) - it(k, b) || b[k] - a[k]), max = Math.max(0, ...ds.map(n => n[k])), tb = doi[k];
      let so = 0;
      ve($('[data-ve-hang]', than), ds.length ? html`<ol class="bc-nhan-su-hang" style="--tb:${BD.phan(tb, max).toFixed(1)}%"></ol>` : trong('Kỳ này chưa có số để xếp hạng'));
      if (!ds.length) return;
      App.chiaTrang($('[data-ve-hang]', than), ds.map(n => ({ ...n, hang: it(k, n) ? 0 : ++so })), tr => html`<ol class="bc-nhan-su-hang" style="--tb:${BD.phan(tb, max).toFixed(1)}%">${tr.map(n => html`<li><button type="button" data-nguoi="${n.id}">
          <span class="hang so ${n.hang && n.hang < 4 && n[k] > 0 ? 'nhat h' + n.hang : ''}">${n.hang || '–'}</span>${ddNV(n.id)}
          <span class="ten"><b class="cat">${tenGon(n.name)}</b>${it(k, n) ? html`<small title="${giaiIt(k, n)}">Mới ${fmt.so(n[c.mau[0]])} ${c.mau[2]}</small>` : ''}</span>
          <span class="thanh ${it(k, n) ? 'mo-di' : tb != null && n[k] < tb ? 'kem' : ''}" aria-hidden="true"><i style="width:${BD.phan(n[k], max).toFixed(1)}%"></i></span><b class="gt so">${nhin(k, n[k])}</b></button></li>`)}</ol>
        <p class="bc-nhan-su-tb"><i></i><span>Trung bình đội <b class="so">${nhin(k, tb)}</b>, thanh cam là dưới mức này</span></p>`);
    };
    hang('doanh_thu');
    on(than, 'click', '[data-hang]', b => { bam(than, '[data-hang]', b); hang(b.dataset.hang); });

    const coChua = d.chua_ro.so_don || d.chua_ro.doanh_thu, coQL = !!d.quan_ly && coBang(d.quan_ly);
    let nhom = 'ban', xep = 'doanh_thu', xuoi = false;
    const bang = () => {
      const cot = NHOM[nhom][1], gt = n => n[xep] ?? (xuoi ? Infinity : -Infinity), ds = d.ds.filter(coBang).sort((a, b) => (xuoi ? 1 : -1) * (gt(a) === gt(b) ? 0 : gt(a) - gt(b)) || a.name.localeCompare(b.name, 'vi'));
      if (coQL) ds.push({ ...d.quan_ly, chua: 1, giai: 'Người cấp quản lý gom một dòng, có trong tổng, không xếp hạng cùng sale' });
      /* Luôn đứng cuối, để cộng cột Đơn và Doanh thu bằng tổng cả đội */
      if (nhom === 'ban' && coChua) ds.push({ id: 0, chua: 1, name: 'Chưa rõ người bán', ...d.chua_ro });
      App.chiaTrang(lamMoiO($('[data-ve-bang]', than)), ds, tr => html`<div class="bang the bc-nhan-su-bang"><table><thead><tr><th>Nhân viên</th>${cot.map(k => html`<th class="phai-chu" aria-sort="${xep === k ? (xuoi ? 'ascending' : 'descending') : 'none'}"><button type="button" data-xep="${k}" title="${CS[k].giai}">${CS[k].ten}</button></th>`)}</tr></thead>
        <tbody>${tr.map(n => n.chua ? html`<tr><td class="dau-the" title="${n.giai || 'Đơn không ghi người bán, hoặc người bán ở nơi khác chưa nối với tài khoản CRM'}"><b class="mo">${n.name}</b></td>${cot.map(k => html`<td class="phai-chu so" data-nhan="${CS[k].ten}">${nhin(k, n[k])}</td>`)}</tr>` : html`<tr data-id="${n.id}" data-nguoi="${n.id}"><td class="dau-the"><button type="button" class="co-dd">${ddNV(n.id)}<b class="cat">${tenGon(n.name)}</b></button></td>
          ${cot.map(k => html`<td class="phai-chu so ${k === 'qua_han' && n[k] ? 'qua-han' : ''}" data-nhan="${CS[k].ten}">${k === xep && !it(k, n) && n[k] && CS[k].dang !== 'le' ? BD.oVach(nhin(k, n[k]), n[k], CS[k].dang === 'pt' ? 100 : Math.max(...ds.map(x => x[k] || 0))) : it(k, n) ? html`<span class="mo" title="${giaiIt(k, n)}">${nhin(k, n[k])}<small>ít ${CS[k].mau[2]}</small></span>` : nhin(k, n[k])}</td>`)}</tr>`)}${co.length > 1 ? html`<tr class="dong-tong"><td class="dau-the">Trung bình đội</td>${cot.map(k => html`<td class="phai-chu so" data-nhan="${CS[k].ten}">${CS[k].dang === 'so' ? le1(doi[k]) : nhin(k, doi[k])}</td>`)}</tr>` : ''}</tbody></table></div>`);
    };
    if (coChua || coQL || d.ds.some(coBang)) bang(); else ve($('[data-ve-bang]', than), html`<p class="mo">Kỳ này chưa ai có số.</p>`);
    on(than, 'click', '[data-nhom]', b => { bam(than, '[data-nhom]', b); nhom = b.dataset.nhom; xep = { ban: 'doanh_thu', cham: 'qua_han', chat: 'diem' }[nhom]; xuoi = false; bang(); });
    on(than, 'click', '[data-xep]', b => { const k = b.dataset.xep; xuoi = xep === k && !xuoi; xep = k; bang(); $(`[data-xep="${k}"]`, than)?.focus(); });

    const o = $('[data-ve-thang]', than);
    if (d.thang.nguoi.length) {
      const bd = { nhan: d.thang.ds.map(thangChu), loat: d.thang.nguoi.map(n => ({ ...loatThang(n), so: n.so })), dang: 'tien', cao: 230 };
      ve(o, html`<div></div>${BD.bangSo({ ...bd, dau: 'Tháng' })}`); BD.duong(o.firstElementChild, bd);
    } else ve(o, trong('Chưa có doanh thu trong 6 tháng'));
  }

  const bam = (than, q, nut) => $$(q, than).forEach(b => b.setAttribute('aria-pressed', String(b === nut)));
  /* chiaTrang gắn sự kiện vào khung, vẽ lại thì cần khung mới */
  const lamMoiO = o => { const m = document.createElement('div'); o.replaceChildren(m); return m; };

  function canDeY(d) {
    const ds = d.ds.map(n => {
      const v = [], du = k => n[k] != null && !it(k, n) && d.doi[k] != null;
      if (n.vi_pham) v.push([100, `${n.vi_pham} cuộc gọi có vi phạm`, 1]);
      if (n.qua_han) v.push([40 + n.qua_han, `${fmt.so(n.qua_han)} việc quá hạn`, 1]);
      if (n.ban && !n.lien_he && n.dang_cham) v.push([60, 'Chưa liên hệ khách nào']);
      if (du('ty_le') && n.ty_le < d.doi.ty_le * .8) v.push([30, `Chốt ${nhin('ty_le', n.ty_le)}, đội ${nhin('ty_le', d.doi.ty_le)}`]);
      if (du('dung') && n.dung < d.doi.dung - 8) v.push([25, `Đúng hẹn ${nhin('dung', n.dung)}, đội ${nhin('dung', d.doi.dung)}`]);
      if (du('diem') && n.diem < 70) v.push([35, `Điểm cuộc gọi ${le1(n.diem)}`]);
      return { n, v: v.sort((a, b) => b[0] - a[0]) };
    }).filter(x => x.v.length).sort((a, b) => b.v[0][0] - a.v[0][0]);
    if (!ds.length) return html`<p class="mo">Không ai có việc quá hạn, vi phạm hay thấp hơn hẳn trung bình đội.</p>`;
    return html`<ul class="bc-nhan-su-y">${ds.slice(0, 5).map(({ n, v }) => html`<li><button type="button" data-nguoi="${n.id}">${ddNV(n.id)}<span><b class="cat">${tenGon(n.name)}</b><small>${v.slice(0, 2).map(([, t, do_], i) => html`${i ? ' · ' : ''}<span class="${do_ ? 'qua-han' : ''}">${t}</span>`)}</small></span>${icon('phai')}</button></li>`)}</ul>`;
  }

  const nhip = ({ ngay, ds }) => {
    const co = ds.filter(n => n.so.some(Boolean)), khong = ds.length - co.length;
    if (!co.length) return trong('Chưa có lần liên hệ nào', 'Lần gọi, nhắn được ghi kết quả sẽ hiện ở đây.');
    return html`<div class="bc-nhan-su-nhip">${BD.nhiet({ hang: co.slice(0, 12).map(n => tenGon(n.name)), cot: ngay.map(n => n.slice(8)), so: co.slice(0, 12).map(n => n.so), ghi: (i, j, v) => `${thuNgay(ngay[j])}, ${v || 0} lần` })}</div>
      ${khong ? html`<p class="mo nho-chu">${fmt.so(khong)} người chưa liên hệ khách nào trong 14 ngày.</p>` : ''}`;
  };

  /* ---------- Một người ---------- */
  const SO_VOI = ['doanh_thu', 'ty_le', 'dt_khach', 'tb_don', 'lh_ngay', 'noi_pt', 'dung', 'diem', 'qua_han'];
  const XU = { doanh_thu: ['Doanh thu', 'tien'], ty_le: ['Tỷ lệ chốt', 'pt'], lien_he: ['Liên hệ', 'so'] };
  const XIN = { cho: ['Chờ duyệt', 'chu-y'], duyet: ['Đã duyệt', 'tot'], da_dung: ['Đã dùng', 'tot'], tu_choi: ['Không duyệt', ''] };

  function veNguoi(than, d, st) {
    const { nguoi: u, nay, truoc, tb } = d, het = App.co('xem_het'), ten = tenGon(u.name);
    ve(than, html`${coSo(nay) ? '' : st.rong('số của người này')}<div class="bc-nhan-su-dau">${het ? html`<button type="button" class="nut" data-ca-doi>${icon('trai')}Cả đội</button>` : ''}
        <div class="co-dd">${ddNV(u.id, '')}<div><h2 class="cat">${ten}</h2><small class="mo">${[u.vai, u.active ? '' : 'đã khóa', `đang giữ ${fmt.so(nay.dang_cham)} khách`].filter(Boolean).join(', ')}</small></div></div></div>
      <div class="dai-so">${oCs('doanh_thu', nay, truoc, { chinh: true, phu: `${fmt.so(nay.so_don)} đơn` })}
        ${oCs('ty_le', nay, truoc, { phu: nay.nhan ? `${fmt.so(nay.chot)}/${fmt.so(nay.nhan)} khách${it('ty_le', nay) ? ', còn ít' : ''}` : 'Chưa nhận khách' })}
        ${oCs('lh_ngay', nay, truoc, { phu: nay.ngay_lam ? `${fmt.so(nay.ngay_lam)} ngày có gọi` : '' })}
        ${oCs('dung', nay, truoc, { phu: nay.qua_han ? html`<span class="qua-han">${fmt.so(nay.qua_han)} quá hạn</span>` : '' })}
        ${oCs('diem', nay, truoc, { phu: nay.so_phieu ? `${fmt.so(nay.so_phieu)} phiếu` : 'Chưa có phiếu' })}</div>
      <div class="o-luoi">
        <section class="khoi r7"><div class="khoi-dau">${BD.tieu('6 tháng gần nhất')}<div class="tab" role="group" aria-label="Xem số">${Object.entries(XU).map(([k, [t]], i) => html`<button type="button" data-xu="${k}" aria-pressed="${String(!i)}">${t}</button>`)}</div></div><div data-ve-xu></div></section>
        <section class="khoi r5">${soVoiDoi(d)}</section>
        <section class="khoi r7"><div class="khoi-dau">${BD.tieu('Lịch liên hệ 12 tuần')}<small data-tom-lich></small></div><div data-ve-lich></div></section>
        <section class="khoi r5"><div class="khoi-dau">${BD.tieu('Giảm giá đã xin')}${d.xin.length ? html`<small class="so">${fmt.so(d.xin.length)} lần, ${fmt.tien(nay.xin_tien)}</small>` : ''}</div><div data-ve-xin></div></section></div>`);

    const xu = k => {
      const [t, dang] = XU[k], coTb = d.thang.some(m => m['tb_' + k] != null);
      const loat = [{ ten: t, so: d.thang.map(m => m[k]) }, ...(coTb ? [{ ten: 'Trung bình đội', so: d.thang.map(m => m['tb_' + k]), truoc: true }] : [])], bd = { nhan: d.thang.map(m => thangChu(m.thang)), loat, dang, cao: 290 }, o = $('[data-ve-xu]', than);
      ve(o, html`${coTb ? BD.chuGiai(loat) : ''}<div></div>${BD.bangSo({ ...bd, dau: 'Tháng' })}`); BD.duong($(':scope > div:not(.chu-giai)', o), bd);
    };
    xu('doanh_thu'); on(than, 'click', '[data-xu]', b => { bam(than, '[data-xu]', b); xu(b.dataset.xu); });
    lich(than, d);
    const o = $('[data-ve-xin]', than);
    if (!d.xin.length) ve(o, html`<p class="mo">Kỳ này không xin giảm giá lần nào.</p>`);
    else App.chiaTrang(o, d.xin, tr => html`<ul class="bc-nhan-su-xin">${tr.map(x => html`<li><div><b class="so">${fmt.tien(x.discount)}</b><span class="tt ${XIN[x.status]?.[1] || ''}">${XIN[x.status]?.[0] || x.status}</span></div>
      <p>${x.ly_do}</p><small class="mo">${x.customer_id && App.co('khach') ? html`<button type="button" class="bc-nhan-su-lk" data-khach="${x.customer_id}">${tenGon(x.name)}</button>` : tenGon(x.name)}, ${fmt.ngayNgan(x.created)}</small></li>`)}</ul>`);
  }

  /* Thanh lệch hai phía quanh trung bình đội: phải là tốt hơn, trái là kém hơn */
  function soVoiDoi({ nay, tb, kin }) {
    const ds = SO_VOI.filter(k => coSo(nay) && nay[k] != null && tb[k] != null).map(k => {
      const lech = tb[k] ? (nay[k] - tb[k]) / tb[k] * 100 : nay[k] ? 100 : 0;
      return { k, lech: CS[k].nguoc ? -lech : lech, it: it(k, nay) };
    }).sort((a, b) => a.it - b.it || b.lech - a.lech);
    if (!ds.length) return html`${BD.tieu('So với trung bình đội')}<p class="mo">${!coSo(nay) ? 'Kỳ này chưa có số để so.' : kin ? 'Cần ít nhất 3 người có số trong kỳ mới hiện trung bình đội, để không lộ số của ai.' : 'Kỳ này chưa có số để so.'}</p>`;
    const chac = ds.filter(x => !x.it), manh = chac.filter(x => x.lech >= 10 && x.k !== 'qua_han').slice(0, 2), yeu = chac.filter(x => x.lech <= -10).slice(-2).reverse(), the = (t, l, a) => a.length ? html`<div><span>${t}</span>${a.map(x => html`<span class="tt ${l}">${x.k === 'qua_han' ? 'Việc quá hạn' : CS[x.k].ten}</span>`)}</div>` : '';
    return html`${BD.tieu('So với trung bình đội')}<div class="bc-nhan-su-mk">${the('Mạnh', 'tot', manh)}${the('Cần cải thiện', 'chu-y', yeu)}${!manh.length && !yeu.length ? html`<span class="mo">Ngang trung bình đội ở mọi mặt</span>` : ''}</div>
      <ul class="bc-nhan-su-so">${ds.map(x => html`<li class="${x.it ? 'it' : ''}" title="${CS[x.k].giai}${x.it ? '. ' + giaiIt(x.k, nay) : ''}"><span class="ten">${CS[x.k].ten}${x.it ? html` <small>ít ${CS[x.k].mau[2]}</small>` : ''}</span>
        <span class="lech" aria-hidden="true"><i class="${x.lech < 0 ? 'kem' : 'hon'}" style="width:${(Math.min(60, Math.abs(x.lech)) / 60 * 50).toFixed(1)}%"></i></span>
        <b class="so">${nhin(x.k, nay[x.k])}</b><small class="so">đội ${CS[x.k].dang === 'tien' ? BD.tienGon(tb[x.k]) : CS[x.k].dang === 'so' ? le1(tb[x.k]) : nhin(x.k, tb[x.k])}</small></li>`)}</ul>`;
  }

  function lich(than, d) {
    const { tu, so_tuan, ngay } = d.lich, o = $('[data-ve-lich]', than), THU = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'], den = d.den;
    const cua = (i, j) => congNgay(tu, j * 7 + i), cac = Object.entries(ngay);
    if (!cac.length) { ve(o, trong('Chưa có lần liên hệ nào', 'Lần gọi, nhắn được ghi kết quả sẽ hiện ở đây.')); return; }
    const dong = cac.reduce((a, b) => b[1] > a[1] ? b : a);
    $('[data-tom-lich]', than).textContent = `Nhiều nhất ${dong[1]} lần, ngày ${fmt.ngayNgan(dong[0])}`;
    ve(o, html`<div class="bc-nhan-su-lich">${BD.nhiet({ hang: THU, cot: Array.from({ length: so_tuan }, (_, j) => fmt.ngayNgan(congNgay(tu, j * 7))), so: THU.map((_, i) => Array.from({ length: so_tuan }, (_, j) => ngay[cua(i, j)] || 0)),
      ghi: (i, j, v) => cua(i, j) > den ? 'chưa tới' : `ngày ${fmt.ngayNgan(cua(i, j))}, ${v || 0} lần` })}</div>`);
  }
})();

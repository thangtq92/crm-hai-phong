'use strict';
/* Màn Điều hành (dieu_hanh.py): cả công ty đang thế nào, xử lý gì trước. Màn chỉ vẽ số máy chủ gom từ các màn gốc; số nào cũng là đường dẫn tới đúng màn, đúng bộ lọc.
   Nguồn nào chưa có số thì ghi Chưa có số kèm lý do, không bao giờ vẽ 0 thay cho không biết. */
(() => {
  const URL_ = '/tt/api/dieu-hanh', CHUA = 'Chưa có số', LUI = [3000, 6000, 12000, 20000];
  const KET = { vuot: ['xong', 'tm-la'], dat: ['xong', 'tm-la'], hut: ['canh', 'tm-cam'], thieu: ['dong_ho', 'tm-xam'], som: ['lich', 'tm-xanh'] }, BAC = ['tm-do', 'tm-do', 'tm-cam', 'tm-cam', 'tm-xanh'];
  const ok = p => p.tt === 'ok', gio = s => s ? `${s.slice(11, 16)} ${fmt.ngayNgan(s)}` : '', /* từ 1 tỷ viết hai số lẻ, để khớp với câu kết luận */ tien = n => Math.abs(n) >= 1e9 ? (n / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + ' tỷ' : BD.tienGon(n);
  const lay = (ten, s) => s ? `${ten} lúc ${gio(s)}` : '', dongGio = (...k) => html`<p class="dh-gio">Lấy số: ${k.filter(Boolean).join(', ') || CHUA.toLowerCase()}.</p>`;

  /* ---------- Câu kết luận và hàng ô ---------- */
  const ket = d => { const [i, m] = KET[d.ket_luan.tt]; return html`<div class="dh-ket ${m}"><i>${icon(i)}</i><div><h1>${d.ket_luan.cau}</h1>${d.ket_luan.phu ? html`<p>${d.ket_luan.phu}</p>` : ''}</div><button type="button" class="nut" data-moi>${icon('lap')}Lấy số mới</button></div>`; };
  /* du: còn nơi chưa trả lời mà số đang là 0 thì 0 đó chưa chắc đúng, không viết 0. Nguồn trả lời mà không có số này (null) thì ghi Chưa có số, không kèm câu nào khác. Rê chuột vào ô thấy giờ lấy số */
  const o = (p, khoa, x, phu, du = () => true) => !ok(p) || p[khoa] == null ? { ...x, so: html`<span class="chu">${CHUA}</span>`, phu: ok(p) ? 'nguồn chưa có số này' : p.ly, giai: p.ly } : { ...x, so: du(p) ? p[khoa] : html`<span class="chu">Chưa đủ số</span>`, phu: phu(p), giai: lay('Lấy số', p.kiem_luc || p.luc) };
  const docLoi = a => `mới thấy ${fmt.so(a.moi)} việc, đọc tài liệu yêu cầu hỏng lúc ${gio(a.doc_loi)}`, nhieuViec = a => a.doc_loi ? `mới thấy ${fmt.so(a.moi)} việc` : a.gap ? `${fmt.so(a.gap)} việc Gấp` : 'không có việc Gấp', kiemDu = s => s.lech || s.dat && !s.chua;
  const hangO = d => {
    const p = d.phan, t = p.thang, th = t.thang, du = ok(t) && th.du_bao != null, kl = d.ket_luan;
    const luc = [t, p.duyet, p.so_lieu, p.loi, p.khoa, p.doi].map(x => x.kiem_luc || x.luc).filter(Boolean).sort(), dau = gio(luc[0]), cuoi = gio(luc.at(-1));
    return html`${Tam.nhom({ nhan: 'Sáu con số cần biết', ds: [
      { ten: 'Dự báo tháng này', icon: 'dich', mau: { hut: 'cam', vuot: 'la', dat: 'la' }[kl.tt] || 'xanh', href: '#tong-quan?ky=thang', so: du ? tien(th.du_bao) : html`<span class="chu">${CHUA}</span>`, phu: !ok(t) ? t.ly : th.muc_tieu == null ? 'chưa đặt mục tiêu' : `${du && kl.tt === 'thieu' ? 'tạm tính, ' : ''}mục tiêu ${tien(th.muc_tieu)}`, giai: lay('Mở Tổng quan, kỳ tháng này. Lấy số', t.luc) },
      o(p.duyet, 'moi', { ten: 'Chờ bạn duyệt', icon: 'viec', mau: 'xanh', href: '#so-yeu-cau?tab=duyet&ngan=moi' }, nhieuViec, x => !x.doc_loi),
      o(p.so_lieu, 'lech', { ten: 'Số đang lệch', icon: 'canh', mau: 'cam', href: '#kiem-so?tt=lech' }, x => `${fmt.so(x.dong)} dòng, ${x.cho ? `thêm ${fmt.so(x.cho)} chỗ đang chờ đồng bộ` : `${fmt.so(x.chua)} phép chưa kiểm được`}`, kiemDu),
      o(p.loi, 'mo', { ten: 'Lỗi đang mở', icon: 'may', mau: 'do', href: '#so-loi' }, x => `${fmt.so(x.phan_mem)} lỗi phần mềm`),
      o(p.khoa, 'lam', { ten: 'Khóa cần làm ngay', icon: 'khoa', mau: 'tim', href: '#khoa-ket-noi' }, x => x.tat.length ? `${fmt.so(x.tat.length)} dự án chưa trả lời` : `${fmt.so(x.sap_het)} khóa sắp hết hạn`, x => x.lam || !x.tat.length),
      o(p.doi, 'chua_doc', { ten: 'Giao mà chưa ai đọc', icon: 'dong_ho', mau: 'vang', href: '#van-hanh?ngay=0&o=nhan:thieu' }, x => x.giao == null ? '' : x.giao ? `trên ${fmt.so(x.giao)} việc đã giao` : 'chưa giao việc nào từ CRM'),
    ] })}${dau ? html`<p class="dh-gio dh-gio-o">Câu trên và sáu ô lấy số ${dau === cuoi ? `lúc ${dau}` : `từ ${dau} đến ${cuoi}`}.</p>` : ''}`;
  };

  /* ---------- Bán từng ngày, Nên xử lý trước ---------- */
  const ban = p => {
    if (!ok(p)) return Tam.the({ icon: 'tien', ten: 'Bán từng ngày trong tháng' }, html`<p><b>${CHUA}</b></p><p class="mo">${p.ly}.</p>`);
    const t = p.thang, thieu = p.ngay.filter(n => n.thieu.length), lech = t.du_bao == null || t.muc_tieu == null ? null : t.du_bao - t.muc_tieu, di = s => html`<a href="#tong-quan?ky=thang">${s}</a>`;
    return html`<section class="dh-ban">${Tam.tien({ ten: 'Đã bán tháng này', so: p.ngay.length && t.da_bat != null ? di(tien(t.da_bat)) : CHUA, phu: p.ngay.length ? `tới ${gio(p.so_tu)}` : 'Chưa dự án nào gửi doanh số', href: '#tong-quan?ky=thang',
      cot: p.ngay.map(n => ({ nhan: fmt.ngayNgan(n.ngay), so: n.so, chu: fmt.tien(n.so) + (n.thieu.length ? `, chưa có số của ${n.thieu.join(', ')}` : '') })),
      duoi: [[t.du_bao == null ? CHUA : di(tien(t.du_bao)), 'dự báo cả tháng'], [di(t.muc_tieu == null ? 'Chưa đặt' : tien(t.muc_tieu)), 'mục tiêu'], [lech == null ? CHUA : di(tien(Math.abs(lech))), lech == null ? 'so với mục tiêu' : lech < 0 ? 'còn thiếu' : lech ? 'vượt mục tiêu' : 'vừa đúng mục tiêu']] })}
      ${t.da_tat.length ? html`<p class="dh-gio">Chỉ tính dự án đang bật, không gồm ${t.da_tat.join(', ')} đã tắt.</p>` : ''}
      ${thieu.length ? html`<p class="dh-gio">${fmt.so(thieu.length)} ngày chưa đủ số: ${thieu.slice(-3).map(n => `${fmt.ngayNgan(n.ngay)} thiếu ${n.thieu.join(', ')}`).join('; ')}${thieu.length > 3 ? '...' : ''}</p>` : ''}</section>`;
  };
  const dongViec = (v, i) => html`<li class="${BAC[v.bac]}"><i>${i + 1}</i><div><b>${v.ten}</b><small>${v.vi_sao}</small><small>${v.ten_bac}, nguồn: ${v.nguon}${v.moc ? `, ${v.moc}` : ''}</small></div><p>${v.tien == null ? '' : html`<b class="so">${tien(v.tien)}</b> <small>${v.chu}</small>`}</p><a class="nut" href="${v.duong}" aria-label="${v.nut}: ${v.ten}">${v.nut}</a></li>`;
  const viec = (u, p) => {
    const thieu = Object.entries({ thang: 'Tổng quan', so_lieu: 'Số liệu', loi: 'Sổ lỗi', khoa: 'Kết nối và khóa', he: 'Sức khỏe hệ thống', sang: 'Báo cáo sáng', duyet: 'Duyệt việc', doi: 'Vận hành' }).filter(([k]) => !ok(p[k])).map(([k, t]) => `${t}: ${p[k].ly.charAt(0).toLowerCase() + p[k].ly.slice(1)}`);
    /* nguồn trả lời rồi mà còn thiếu một phần: chưa được nói là không có việc nào */
    const them = (k, co, chu) => ok(p[k]) && co(p[k]) && thieu.push(chu(p[k]));
    them('so_lieu', s => s.chua || !s.dat && !s.lech, s => s.chua ? `Số liệu: ${fmt.so(s.chua)} phép chưa kiểm được` : 'Số liệu: chưa phép nào được kiểm');
    them('khoa', k => k.tat.length, k => `Kết nối và khóa: ${fmt.so(k.tat.length)} dự án chưa trả lời`); them('sang', s => s.an, s => `Báo cáo sáng: ${fmt.so(s.an)} việc chưa hỏi được quyền xem`);
    them('duyet', a => a.doc_loi, a => `Duyệt việc: đọc tài liệu yêu cầu hỏng lúc ${gio(a.doc_loi)}`); them('doi', a => a.chua_doc == null, () => 'Vận hành: chưa có số việc chưa ai nhận');
    return Tam.the({ icon: 'viec', ten: 'Nên xử lý trước', phu: u.tong > u.ds.length ? `${fmt.so(u.ds.length)} trên ${fmt.so(u.tong)} việc` : '' }, html`${u.ds.length ? html`<ol class="dh-viec">${u.ds.map(dongViec)}</ol>`
      : trong(thieu.length ? 'Chưa thấy việc nào trong các nguồn đã đọc được' : 'Không có việc nào cần xử lý trước')}
      ${u.con.length ? html`<details class="dh-cach"><summary>Còn ${fmt.so(u.con.length)} việc nữa</summary><ol class="dh-viec" start="${u.ds.length + 1}">${u.con.map((v, i) => dongViec(v, i + u.ds.length))}</ol></details>` : ''}<details class="dh-cach"><summary>Cách xếp</summary><ol>${u.cach.map(c => html`<li>${c}</li>`)}</ol></details>${thieu.length ? html`<p class="dh-gio">Chưa xét được: ${thieu.join('. ')}.</p>` : ''}`);
  };

  /* ---------- Từng dự án ---------- */
  const oDich = r => {
    if (r.loai !== 'ban') return html`<small>Dự án dịch vụ, không có doanh số</small>`;
    if (r.du_bao == null) return html`<b>${CHUA}</b><small>${r.tat ? 'dự án đã tắt, không dự báo' : r.chua_ban ? 'chưa có đơn nào để dự báo' : r.tre ? 'số đang cũ nên chưa dự báo' : r.co_ban ? 'chưa đủ ngày để dự báo' : 'chưa gửi doanh số'}${r.muc_tieu && !r.tat ? `, mục tiêu ${tien(r.muc_tieu)}` : ''}</small>`;
    const max = Math.max(r.du_bao, r.muc_tieu || 0) * 1.06 || 1, pt = n => (n / max * 100).toFixed(1) + '%';
    return html`<b class="so">${tien(r.du_bao)}</b>${r.muc_tieu == null ? html`<small>chưa đặt mục tiêu</small>` : html`<span class="dh-vach ${r.du_bao < r.muc_tieu ? 'tm-cam' : 'tm-la'}" aria-hidden="true"><i style="width:${pt(r.du_bao)}"></i><u style="left:${pt(r.muc_tieu)}"></u></span><small>mục tiêu ${tien(r.muc_tieu)}, ${r.du_bao === r.muc_tieu ? 'vừa đúng' : `${r.du_bao < r.muc_tieu ? 'thiếu' : 'vượt'} ${tien(Math.abs(r.du_bao - r.muc_tieu))}`}</small>`}`;
  };
  const oSo = (r, p) => { const s = r.so_lieu, a = (lop, chu, phu) => html`<a href="#kiem-so?da=${encodeURIComponent(r.ma)}${lop === 'xau' ? '&tt=lech' : ''}"><span class="tt ${lop}">${chu}</span><small>${phu}</small></a>`;
    return !ok(p) ? html`<b>${CHUA}</b><small>${p.ly}</small>` : !s ? html`<b>${CHUA}</b><small>${r.tat ? 'dự án đã tắt, không kiểm' : 'chưa kiểm dự án này'}</small>` : s.loi ? a('chu-y', 'Chưa kiểm được', s.loi.split('. ')[0]) : s.lech ? a('xau', `Lệch ${fmt.so(s.lech)} phép`, `${fmt.so(s.dong)} dòng`) : s.dat ? a(s.chua ? '' : 'tot', s.chua ? 'Khớp phần đã kiểm' : 'Tin được', `khớp ${fmt.so(s.dat)} phép${s.chua ? `, ${fmt.so(s.chua)} chưa kiểm được` : ''}`) : a('', CHUA, 'chưa phép nào kiểm được'); };
  const oAi = (r, p) => { const a = r.ai, tr = a?.dong.find(x => x[0].startsWith('Tiền')), luot = a?.dong.find(x => x[0].startsWith('Đã đọc')); return a ? html`<a href="${a.duong}"><b class="so">${tr ? tr[1] : CHUA}</b><small>${luot ? luot[1] + ' hôm nay' : 'hôm nay'}</small></a>` : html`<small>${r.ai_tt === 'tat' ? 'Chưa bật AI' : ok(p) ? CHUA : `${CHUA}. ${p.ly}`}</small>`; };
  const dongDa = (r, p) => { const ma = encodeURIComponent(r.ma), co = r.ngay.filter(v => v != null); return html`<tr>
    <td><a href="${r.vao ? `/${ma}/` : '#du-an'}" title="${r.vao ? 'Vào dự án' : 'Mở danh sách dự án'}"><span class="dh-ten">${ttLogo(r)}<span>${r.ten}<small>${r.luc ? `số lúc ${gio(r.luc)}` : 'chưa gửi số lần nào'}</small></span></span></a>${r.tat ? html`<span class="tt">Đã tắt</span>` : r.cho_mo ? html`<span class="tt chu-y">Vừa mở lại, chờ số</span>` : r.tre ? html`<span class="tt chu-y">Số đang cũ</span>` : ''}</td>
    <td data-ten="Dự báo so với mục tiêu">${r.loai === 'ban' ? html`<a href="#tong-quan?ky=thang">${oDich(r)}</a>` : oDich(r)}</td>
    <td data-ten="Bán 14 ngày gần đây">${r.loai !== 'ban' ? html`<small>Không có</small>` : co.length ? html`<a class="dh-gan" href="#tong-quan?ky=thang">${co.length > 1 ? BD.tia(co, { rong: 130, cao: 26 }) : ''}<small>${r.gan == null ? CHUA : tien(r.gan)}${co.length < r.ngay.length ? `, thiếu ${fmt.so(r.ngay.length - co.length)} ngày` : ''}</small></a>` : html`<b>${CHUA}</b>`}</td>
    <td data-ten="Số liệu">${oSo(r, p.so_lieu)}</td>
    <td data-ten="Lỗi đang mở">${r.loi == null ? html`<b>${CHUA}</b>` : html`<a href="#so-loi?ma=${ma}"><b class="so">${fmt.so(r.loi)}</b></a>`}</td>
    <td data-ten="Tiền AI hôm nay">${oAi(r, p.ai)}</td></tr>`; };
  const duAn = d => Tam.the({ icon: 'kho', ten: 'Từng dự án', phu: 'vạch đứng là mục tiêu' }, !d.du_an.length ? (ok(d.phan.thang) ? trong('Chưa có dự án nào', 'Thêm dự án ở màn Dự án.', html`<a class="nut" href="#du-an">Mở Dự án</a>`) : html`<p><b>${CHUA}</b></p><p class="mo">${d.phan.thang.ly}.</p>`) : html`<div class="dh-bang"><table><thead><tr>${['Dự án', 'Dự báo so với mục tiêu', 'Bán 14 ngày gần đây', 'Số liệu', 'Lỗi đang mở', 'Tiền AI hôm nay'].map(t => html`<th scope="col">${t}</th>`)}</tr></thead><tbody>${d.du_an.map(r => dongDa(r, d.phan))}</tbody></table></div>
    ${dongGio(lay('bán', d.phan.thang.luc), lay('số liệu kiểm', d.phan.so_lieu.kiem_luc || d.phan.so_lieu.luc), lay('lỗi', d.phan.loi.luc), lay('AI', d.phan.ai.luc))}`);

  /* ---------- Đội phần mềm, Hệ thống, chưa có số ---------- */
  const bon = (ds, lop = '') => html`<div class="dh-bon ${lop}">${ds.map(([so, ten, href, phu]) => html`<a href="${href}"><b class="${typeof so === 'number' ? 'so' : 'chu'}">${typeof so === 'number' ? fmt.so(so) : so}</b><small>${ten}</small>${phu ? html`<small>${phu}</small>` : ''}</a>`)}</div>`;
  const doi = p => { const a = p.duyet, b = p.doi; if (a.tt === 'khong') return Tam.the({ icon: 'nguoi', ten: 'Đội phần mềm' }, html`<p class="mo">${a.ly}.</p>`);
    const s = (x, k) => (ok(x) ? x[k] : null) ?? CHUA, l = x => ok(x) ? '' : x.ly;
    return Tam.the({ icon: 'nguoi', ten: 'Đội phần mềm', nut: html`<a href="#van-hanh">Mở Vận hành</a>` }, html`${bon([[ok(a) && a.doc_loi ? 'Chưa đủ số' : s(a, 'moi'), 'chờ bạn duyệt', '#so-yeu-cau?tab=duyet&ngan=moi', ok(a) && a.doc_loi ? docLoi(a) : l(a)], [s(a, 'hang'), 'chờ đội nhận', '#so-yeu-cau?tab=duyet&ngan=hang', l(a)], [s(b, 'dang'), 'đang làm', '#van-hanh?ngay=0&o=tt:dang', l(b)], [s(b, 'cho_len'), 'chờ lên bản', '#van-hanh?ngay=0&o=tt:cho_len', l(b)]])}${dongGio(lay('duyệt việc', a.luc), lay('đội', b.luc))}`); };
  const usd = n => n.toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + ' USD';
  const heThong = p => { const h = p.he, k = p.khoa, a = p.ai_doi, s = h.sao;
    const sao = !ok(h) ? [CHUA, 'sao lưu gần nhất', h.ly] : s.hong.length ? ['Đang hỏng', 'bản sao lưu', s.hong.join(', ')] : s.gio == null ? [CHUA, 'sao lưu gần nhất', s.noi ? 'chưa thấy bản nào' : 'chưa kiểm bản sao lưu lần nào'] : [`${fmt.so(s.gio)} giờ trước`, 'sao lưu gần nhất', s.chua.length ? `chưa có bản: ${s.chua.join(', ')}` : `nơi để lâu nhất trong ${fmt.so(s.noi)} nơi`];
    return Tam.the({ icon: 'may', ten: 'Hệ thống', nut: html`<a href="#suc-khoe">Mở Sức khỏe</a>` }, html`${bon([[sao[0], sao[1], '#suc-khoe', sao[2]], [!ok(k) ? CHUA : k.lam || !k.tat.length ? k.lam : 'Chưa đủ số', 'khóa cần làm ngay', '#khoa-ket-noi', !ok(k) ? k.ly : k.tat.length ? `${fmt.so(k.tat.length)} dự án chưa trả lời` : `${fmt.so(k.sap_het)} sắp hết hạn`],
      [!ok(a) ? CHUA : a.co ? a.dung == null ? CHUA : usd(a.dung) : 'Chưa bật', 'AI trò chuyện tháng này', '#phong-lap-trinh?the=doi-bc', !ok(a) ? a.ly : a.co ? a.tran == null ? '' : `trần ${usd(a.tran)}` : 'chưa có khóa AI']], 'dh-ba')}${dongGio(lay('sức khỏe', h.luc), lay('khóa', k.luc), lay('AI', a.luc))}`); };
  const chua = d => Tam.the({ icon: 'dong_ho', ten: 'Chưa có số để kết luận' }, html`<ul class="dh-chua">${d.chua.map(([t, l]) => html`<li><b>${t}</b><small>${l}</small></li>`)}</ul>`);

  const man = d => html`${ket(d)}${hangO(d)}<div class="dh-doi">${ban(d.phan.thang)}${viec(d.uu_tien, d.phan)}</div><div class="dh-da">${duAn(d)}</div><div class="dh-hai">${doi(d.phan)}${heThong(d.phan)}</div>${chua(d)}`;

  App.page('dieu-hanh', {
    ten: 'Điều hành', icon: 'dich',
    async render(el) {
      let d = await api.get(URL_), lan = 0;
      el.classList.add('dh'); ve(el, man(d));
      /* Nguồn chậm lấy tiếp ở nền: hỏi lại vài lượt thưa dần, chỉ vẽ lại khi không ai đang dùng bàn phím hay mở Cách xếp */
      const hoi = async () => {
        if (!el.isConnected && lan) return;
        try { d = await api._layMoi(URL_); } catch { hen(); return; } /* hỏng một lượt thì lượt sau hỏi lại */
        if (!el.isConnected) return;
        if (!el.contains(document.activeElement) && !$('details[open]', el)) ve(el, man(d));
        hen();
      };
      const hen = () => { if (d.dang.length && lan < LUI.length) setTimeout(hoi, LUI[lan++]); };
      on(el, 'click', '[data-moi]', async b => { b.disabled = true; try { d = await App.nap(el, () => api._layMoi(URL_)); lan = 0; ve(el, man(d)); $('[data-moi]', el).focus(); App.toast(d.dang.length ? 'Đang lấy thêm số từ dự án, vài giây nữa tự hiện' : 'Đã lấy số mới'); hen(); } catch (e) { b.disabled = false; App.toast(e.message, 'loi'); } });
      hen();
    },
  });
})();

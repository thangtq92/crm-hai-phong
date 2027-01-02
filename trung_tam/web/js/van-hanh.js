'use strict';
/* Màn Vận hành (van_hanh.py): đội, agent, chia việc, bài học, và lời khai nào có bằng chứng. Mỗi con số mang một khóa (data-o); bấm vào thì danh sách cuối màn hiện đúng những dòng đã đếm ra số đó. Dòng việc và bài học dùng lại của pl-bao-cao.js */
(() => {
  const URL_ = '/tt/api/phong-lap-trinh/van-hanh', CHUA = 'Chưa có số', HINH_NOI = { so: 'tot', doc: 'dang', cho: 'chu-y', ve: 'chu-y' };
  /* Cùng cách với App.gapHinh ở don.js của dự án: máy tính nhớ lựa chọn, điện thoại mặc định thu gọn. Trung tâm không nạp don.js nên viết ở đây */
  let moHinh; const GAP = { mo: () => moHinh ??= !dienThoai() && nho.lay('van-hanh-hinh') !== '0', doi: () => { moHinh = !GAP.mo(); if (!dienThoai()) nho.dat('van-hanh-hinh', moHinh ? '1' : '0'); },
    nut: () => { const t = `${GAP.mo() ? 'Ẩn' : 'Xem'} biểu đồ`; return html`<button type="button" class="nut vh-gap" data-gap aria-expanded="${String(GAP.mo())}" title="${t}" aria-label="${t}">${icon('bieudo')}<span>${t}</span></button>`; } };
  const O = [['', 'Tất cả', 'viec', 'xanh', d => d.so.cau_hoi == null ? '' : d.so.cau_hoi ? `gồm ${fmt.so(d.so.cau_hoi)} câu hỏi` : 'việc trong kỳ'], ['ban:co', 'Có bằng chứng', 'xong', 'la', 'đã xong'], ['ban:thieu', 'Thiếu bằng chứng', 'canh', 'cam', 'đã xong'], ['tt:cho_len', 'Chờ đưa lên', 'len', 'tim', 'đã làm xong'], ['tt:cho_ban', 'Chờ bạn', 'nguoi', 'troi', 'đợi trả lời'], ['tt:dang', 'Đang làm', 'lap', 'ngoc', 'chưa xong'], ['nhan:thieu', 'Chưa ai nhận', 'dong_ho', 'vang', d => d.so['nhan:la'] ? `thêm ${fmt.so(d.so['nhan:la'])} việc chưa rõ` : 'chờ đội đọc']];
  const pt = v => v == null ? CHUA : v.toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%', ngan = n => fmt.ngayNgan(n);
  const so = (d, khoa, chu) => d.so[khoa] ? html`<button type="button" class="vh-so so" data-o="${khoa}" aria-pressed="false" title="Xem danh sách">${chu ?? fmt.so(d.so[khoa])}</button>` : d.so[khoa] == null ? CHUA : '0';
  const nguon = (d, ...k) => html`<p class="vh-nguon">Nguồn: ${k.map((x, i) => html`${i ? '. ' : ''}${d.nguon[x].ten}${d.nguon[x].luc ? `, ${x === 'kiem' ? 'đọc' : 'tính'} lúc ${fmt.gio(d.nguon[x].luc)}` : `, ${CHUA.toLowerCase()}`}`)}.</p>`;

  const dem = (d, khoa, chu) => html`<small>${so(d, khoa)}${d.so[khoa] == null ? '' : ' ' + chu}</small>`;
  /* Tam ghi Chưa có số mỗi khi tấm rỗng. Ở màn này 0 thật và chưa có số là hai điều khác nhau, nên tấm rỗng thì tự ghi */
  const rong = (o, co, chu) => Tam.the(o, html`<p class="mo">${co ? chu : CHUA}.</p>`);
  const tam = (d, khoa, chu, ve_, o) => o.ds.some(x => x.so == null || x.so > 0) && d.so[khoa] ? ve_(o) : rong(o, d.so[khoa] != null, chu);
  const vong = (d, r) => Tam.the({ icon: { ban: 'xong', nguoi_kiem: 'nguoi', token: 'bieudo', chan: 'khoa' }[r.k], ten: r.ten }, !r.tong ? html`<p class="mo">${r.tong == null ? CHUA : r.k === 'chan' ? 'Không có bài học nào trong kỳ này' : 'Không có việc nào trong kỳ này'}.</p>` : html`${Tam.vong({ pt: r.pt, so: pt(r.pt), chu: `trên ${fmt.so(r.tong)}`, mau: Tam.MAU[r.pt < 50 ? 2 : 1] })}
    <div class="vh-doi">${[['co', r.co], ['thieu', r.thieu]].map(([k, t]) => html`<button type="button" class="${k === 'thieu' ? 'tm-cam' : ''}" data-o="${r.k}:${k}" aria-pressed="false"><b class="so">${fmt.so(d.so[`${r.k}:${k}`])}</b><small>${t}</small></button>`)}</div>`);
  const bangTK = d => Tam.the({ icon: 'viec', ten: 'Việc của từng tài khoản đang ở đâu' }, html`<div class="vh-bang"><table><thead><tr><th scope="col">Ai làm</th>${['Xong', 'Chờ lên', 'Chờ bạn', 'Đang làm', 'Ghi agent', 'Có bài học'].map(t => html`<th scope="col">${t}</th>`)}</tr></thead>
    <tbody>${d.tk.map(t => html`<tr><th scope="row">${t.ten}</th>${['xong', 'cho_len', 'cho_ban', 'dang', 'agent', 'bai'].map(k => html`<td class="so">${so(d, `tk:${t.ma}:${k}`)}</td>`)}</tr>`)}</tbody></table></div>`);
  const baiMoi = d => Tam.the({ icon: 'chep', ten: 'Bài học mới nhất' }, d.so.bai == null ? html`<p class="mo">${CHUA}.</p>` : d.bai_moi.length ? html`<ul class="vh-ds">${d.bai_moi.map(b => html`<li><p><b>${b.loi}</b></p><small>${b.lam}</small><small><span class="tt ${b.may ? 'tot' : 'chu-y'}">${b.may ? 'Máy chặn' : 'Phải nhớ'}</span> ${fmt.ngay(b.ngay)}</small></li>`)}</ul>` : html`<p class="mo">Không gặp bài học nào trong kỳ này.</p>`);
  const chuaDu = d => Tam.the({ icon: 'canh', ten: 'Chưa đủ số để kết luận' }, html`<ul class="vh-ds">${d.chua_du.map(c => html`<li><header><b>${c.ten}</b>${c.khoa ? '' : html`<span class="tt">${CHUA}</span>`}</header><small>${c.khoa ? html`${so(d, c.khoa)} ` : ''}${c.ly}</small></li>`)}</ul>`);
  const kiem = d => { const k = d.kiem; if (!k.co) return Tam.the({ icon: 'may', ten: 'Kiểm tự động mỗi ngày' }, html`<p><b>${CHUA}</b></p><p class="mo">${k.loi}.</p>`);
    const o = { icon: 'may', ten: 'Kiểm tự động mỗi ngày', nut: d.so.kiem ? html`<small>đạt ${pt(k.pt)}, ${so(d, 'kiem:hong')} hỏng</small>` : '', thuoc: 'data-o', ds: k.ngay.map(n => ({ khoa: n.khoa, ten: ngan(n.ngay), so: n.pt, chu: pt(n.pt), giai: `${fmt.so(n.dat)} đạt trên ${fmt.so(n.tong)} lượt` })) };
    const noi = html`<p class="vh-khoang">${d.so.kiem ? `Tính trên ${fmt.so(d.so.kiem)} lượt có kết quả, từ ${fmt.gio(k.tu)} tới ${fmt.gio(k.den)}. ` : ''}${k.giu ? html`<b>Thiếu số trước ${fmt.gio(k.giu)}</b>, CRM không còn giữ lượt nào cũ hơn. ` : ''}${k.so_ngay > k.ngay.length ? `Cột chỉ vẽ ${k.ngay.length} ngày gần nhất.` : ''}</p>`;
    /* Mọi lượt đều hỏng thì cột nào cũng 0%, Tam.cot coi là rỗng: ghi bằng chữ */
    return html`<div class="vh-kiem">${k.ngay.some(n => n.pt) ? Tam.cot(o) : rong(o, true, d.so.kiem ? 'Không lượt nào đạt' : 'Không có lượt nào trong kỳ này')}${noi}</div>`; };
  const hinh = d => html`${Tam.luoi([
      Tam.tien({ icon: 'viec', ten: 'Việc và câu hỏi ghi trong Sổ', so: so(d, ''), phu: d.so[''] == null ? '' : html`gồm ${so(d, 'cau_hoi')} câu hỏi, ${d.tu ? `từ ${fmt.ngay(d.tu)} tới nay` : 'từ khi có Sổ yêu cầu'}`, cot: d.viec_ngay.map(x => ({ nhan: ngan(x.ngay), so: x.so, chu: `${fmt.so(x.so)} việc` })), duoi: [[so(d, 'tt:xong'), 'đã xong'], [so(d, 'tt:cho_len'), 'chờ đưa lên'], [so(d, 'vuong'), 'có vướng']] }),
      tam(d, '', 'Không có việc nào ghi tên agent', Tam.hang, { icon: 'nguoi', ten: 'Vai agent được gọi nhiều', phu: 'số việc ghi tên', thuoc: 'data-o', ds: d.vai.slice(0, 6).map(v => ({ so: v.so, khoa: 'vai:' + v.ma, ten: v.ten.slice(v.ten.indexOf(', ') + 2), hinh: plMat(v), giai: v.ten, phu: `${fmt.so(v.so)} việc, mới ${ngan(v.gan)}` })) }),
    ])}${nguon(d, 'viec')}
    <div class="tm-luoi vh-deu">${d.doi_chieu.map(r => vong(d, r))}</div>${nguon(d, 'viec', 'bai')}
    ${Tam.luoi([
      html`<div class="vh-kiem">${tam(d, 'giao', 'Không có việc nào ở ngăn này', Tam.dai, { icon: 'xe', ten: 'Đang ở ngăn Đã giao đội', nut: dem(d, 'giao', 'việc'), thuoc: 'data-o', ds: d.giao.map((g, i) => ({ ...g, so: g.so ?? 0, chu: g.so == null ? CHUA : fmt.so(g.so), mau: [Tam.MAU[1], Tam.MAU[4], Tam.MAU[2], Tam.MAU[7], Tam.MAU[6], Tam.MAU[3]][i] })) })}<p class="vh-khoang">Việc CRM tự đưa về Chờ đội nhận trong kỳ vì không ai đọc: ${so(d, 'tu_ve')}.</p></div>`,
      kiem(d),
      tam(d, 'vuong', 'Không có việc nào vướng', Tam.dai, { icon: 'canh', ten: 'Hay vướng vì đâu', nut: dem(d, 'vuong', 'việc'), thuoc: 'data-o', ds: d.vuong.map(v => ({ ...v, chu: fmt.so(v.so) })) }),
    ])}${nguon(d, 'giao', 've', 'kiem', 'viec')}
    <div class="tm-luoi vh-rong">${tam(d, '', 'Không có việc nào trong kỳ này', Tam.cot, { icon: 'khach', ten: 'Chia việc theo tài khoản', thuoc: 'data-o', ds: d.tk.map(t => ({ khoa: 'tk:' + t.ma, ten: t.ma === 'chua' ? 'Chưa ghi' : t.ma, giai: t.ten, so: t.so })) })}${bangTK(d)}</div>${nguon(d, 'viec')}
    <div class="tm-luoi vh-hoc"><div>${tam(d, 'bai', 'Không gặp bài học nào trong kỳ này', Tam.dai, { icon: 'chep', ten: 'Đội học được gì', nut: dem(d, 'bai', 'bài'), thuoc: 'data-o', ds: d.mang.map(m => ({ ...m, chu: fmt.so(m.so) })) })}${baiMoi(d)}</div>${chuaDu(d)}</div>${nguon(d, 'bai', 'viec')}`;

  const canh = d => d.canh.length ? html`<div class="vh-canh" role="status">${icon('canh')}<div>${d.canh.map(c => html`<p>${c}</p>`)}</div></div>` : '';

  const DONG = {
    viec: (r, t) => html`${plbViec(r, t)}${r.do ? html`<p class="vh-do">Đo được ${fmt.so(r.do.moi)} token mới, ${fmt.so(r.do.agent)} lượt agent, ${fmt.so(r.do.luot)} lượt hỏi.</p>` : ''}`,
    giao: r => html`<div class="vh-dong"><span><b>${r.ten}</b><small>${r.ma}, ${r.noi === 've' ? 'đưa về gần nhất' : 'giao'} ${r.luc ? fmt.gio(r.luc) : 'chưa rõ lúc nào'}${r.doc ? `, đội đọc ${fmt.gio(r.doc)}` : ''}${r.phien.startsWith('https://claude.ai/') ? html`, <a href="${r.phien}" target="_blank" rel="noopener">mở phiên</a>` : ''}</small></span><span class="tt ${HINH_NOI[r.noi]}">${r.ten_noi}</span></div>`,
    get ve() { return this.giao; },
    kiem: r => html`<div class="vh-dong"><span><b>${r.chu || r.nhanh}</b><small>${r.nhanh === 'main' ? 'Bản chính' : r.nhanh}, ${fmt.gio(r.tu)}</small></span><span class="tt ${r.kq === 'dat' ? 'tot' : 'xau'}">${r.kq === 'dat' ? 'Đạt' : 'Hỏng'}</span></div>`,
  };
  const veDS = (r, loc) => !r.co ? trong(CHUA, r.ly) : !r.ds.length ? trong(loc.tim ? 'Không có dòng nào khớp' : 'Không có dòng nào trong kỳ này', '', loc.tim || loc.o ? html`<button type="button" class="nut" data-bo>Xem tất cả</button>` : '')
    : html`${phanTrang({ tong: r.tong, trang: r.trang, moi: r.moi })}${r.loai === 'bai' ? html`<div class="plb-luoi">${r.ds.map(b => plbBai(b, { ten_chan: r.ten_phu.chan, mang: r.ten_phu.mang }))}</div>` : r.ds.map(x => DONG[r.loai](x, r.ten_phu))}`;

  App.page('van-hanh', {
    ten: 'Vận hành', icon: 'bieudo',
    async render(el, q) {
      const loc = { ngay: ['7', '30', '0'].includes(q.ngay) ? q.ngay : '7', o: q.o || '', tim: q.tim || '', trang: +q.trang || 1 };
      let d, luot = 0;
      await Promise.all([PLT.css('phong-lap-trinh').then(() => PLT.css('pl-bao-cao')), taiJs('/tt/js/pl-bao-cao.js')]);
      const ghi = () => history.replaceState(null, '', '#van-hanh' + (s => s && '?' + s)(new URLSearchParams(Object.entries(loc).filter(([k, v]) => v && !(k === 'ngay' && v === '7') && !(k === 'trang' && v === 1))).toString()));
      const danhDau = () => $$('[data-o]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.o === loc.o)));
      const veTren = () => {
        ve($('[data-canh]', el), canh(d));
        ve($('[data-tren]', el), Tam.nhom({ thuoc: 'data-o', dang: loc.o, nhan: 'Lọc việc', ds: O.map(([khoa, ten, icon, mau, phu]) => ({ khoa, ten, icon, mau, phu: typeof phu === 'function' ? phu(d) : phu, so: d.so[khoa], chu: d.so[khoa] == null ? CHUA : fmt.so(d.so[khoa]) })) }));
        ve($('[data-hinh]', el), GAP.mo() ? hinh(d) : ''); ve($('[data-cho-gap]', el), GAP.nut());
        ve($('[data-cho-ngay]', el), chon('o_ngay', d.viec_ngay.filter(x => x.so).reverse().map(x => ['ngay:' + x.ngay, `${ngan(x.ngay)} (${fmt.so(x.so)} việc)`]), loc.o, { rong: 'Mọi ngày', nhan: 'Ngày giao' }));
        danhDau();
      };
      const taiDS = async (cuon = false) => {
        const l = ++luot, noi = $('[data-ds]', el); let r;
        try { r = await App.nap(noi, () => api.get(URL_ + '/danh-sach', { ...loc, moi: soDong() })); } catch (e) { if (l === luot) { ve($('[data-ten-ds]', el), html`<h2>Danh sách</h2>`); ve(noi, trong('Chưa tải được danh sách', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)); } return; }
        if (l !== luot) return;
        ve($('[data-ten-ds]', el), html`<h2>${r.ten}: <span class="so">${r.co ? fmt.so(r.tong) : CHUA.toLowerCase()}</span></h2><p>Nguồn: ${r.nguon}${r.luc ? `, lúc ${fmt.gio(r.luc)}` : ''}.</p>`);
        ve(noi, veDS(r, loc));
        if (cuon) $('.vh-dau', el).scrollIntoView({ block: 'start', behavior: document.documentElement.classList.contains('nhe') || matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      };
      const doi = (them, cuon) => { Object.assign(loc, { trang: 1 }, them); ghi(); danhDau(); const s = $('[name=o_ngay]', el); if (s) s.value = loc.o.startsWith('ngay:') ? loc.o : ''; return taiDS(cuon); };
      d = await api.get(URL_, { ngay: loc.ngay });
      ve(el, html`<div class="dau"><div><h1>Vận hành</h1></div><div class="vh-ky">${plbTab('data-ky', Object.entries(d.ky).sort(([a], [b]) => (+a || 1e9) - (+b || 1e9)), loc.ngay, 'Khoảng thời gian')}<span data-cho-gap></span></div></div>
        <div data-canh></div><div class="vh-tren" data-tren></div><div class="vh-hinh" data-hinh></div>
        <section class="khoi"><div class="vh-dau"><div data-ten-ds></div><span data-cho-ngay></span><input type="search" name="tim" value="${loc.tim}" placeholder="Tìm trong danh sách" aria-label="Tìm trong danh sách" enterkeyhint="search"></div><div data-ds></div></section>`);
      veTren();
      on(el, 'click', '[data-o]', b => doi({ o: b.dataset.o === loc.o ? '' : b.dataset.o, tim: '' }, true).then(() => { $('[name=tim]', el).value = ''; }));
      on(el, 'click', '[data-ky]', b => App.lam(b, async () => { const moi = await api.get(URL_, { ngay: b.dataset.ky }); d = moi; loc.ngay = b.dataset.ky; $$('[data-ky]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veTren(); await doi({}); }));
      on(el, 'click', '[data-gap]', () => { GAP.doi(); veTren(); $('[data-gap]', el).focus(); });
      on(el, 'click', '[data-bo]', () => { $('[name=tim]', el).value = ''; doi({ o: '', tim: '' }); });
      on(el, 'click', '[data-lai]', () => taiDS());
      on(el, 'click', '[data-trang]', b => { loc.trang = +b.dataset.trang; ghi(); taiDS(true); });
      on(el, 'change', '[name=moi]', () => doi({}));
      on(el, 'change', '[name=o_ngay]', s => doi({ o: s.value }));
      on(el, 'change', '[name=tim]', i => doi({ tim: i.value.trim() }));
      await taiDS();
    },
  });
})();

'use strict';
/* Hiệu quả chăm lại: đầu trang trả lời "chăm lại có ra tiền không", dưới là so sánh ba nhóm và từng nhóm. Số do api_cham_lai.py tính, tệp này chỉ vẽ */
(() => {
  const NHOM = [['A', 'Đang theo', 'Đã nói chuyện, chưa mua, vẫn được liên hệ đều'], ['B', 'Data nguội', 'Chưa mua, từ 30 ngày trở lên không ai liên hệ, nay chăm lại'], ['C', 'Khách cũ', 'Đã nhận hàng, chăm để mua lại']];
  const ABC = ['A', 'B', 'C'], IT = 30, CHUA = 'Chưa ghi lý do'; // dưới IT khách thì tỷ lệ chỉ để tham khảo
  const it = d => d.khach < IT;
  const chia = (a, b) => b ? a / b : null;
  const mKhach = d => d.khach ? Math.round(d.doanh_thu / d.khach) : null;
  const lanDon = d => d.don_con ? fmt.so(Math.round(d.lan / d.don_con * 10) / 10) : '–';
  const oTien = n => n == null ? '–' : fmt.tien(n);
  const phan = (a, b) => b ? `${fmt.so(a)}/${fmt.so(b)}` : '';

  /* Mọi con số của một dòng: tên ngắn, cách tính, giá trị, phân số kèm theo. Nơi duy nhất ghi lời giải thích */
  const SO = {
    khach: ['Khách đã chăm', 'Số khách được liên hệ trong kỳ, mỗi khách tính một lần.', d => fmt.so(d.khach), d => d.den_han ? `${phan(d.da_cham_han, d.den_han)} tới hạn` : ''],
    dung_hen: ['Đúng hẹn', 'Việc chăm làm xong đúng ngày hẹn hoặc sớm hơn, chia cho việc tới hạn trong kỳ. Quá hạn rồi mới dời ngày hoặc hủy vẫn là trễ.', d => fmt.pt(d.dung_hen, d.viec), d => phan(d.dung_hen, d.viec) && phan(d.dung_hen, d.viec) + ' việc'],
    noi: ['Nói chuyện được', 'Khách đã nói chuyện hoặc hẹn gọi lại, chia cho khách đã chăm.', d => fmt.pt(d.noi, d.khach), d => phan(d.noi, d.khach) && phan(d.noi, d.khach) + ' khách'],
    tu_choi: ['Từ chối', 'Khách từ chối liên hệ, chia cho khách đã chăm.', d => fmt.pt(d.tu_choi, d.khach), d => phan(d.tu_choi, d.khach) && phan(d.tu_choi, d.khach) + ' khách'],
    don: ['Đơn', 'Đơn nhờ lần chăm trong kỳ, không tính đơn hủy và hoàn.', d => fmt.so(d.don_con), d => d.dang_giao ? `${fmt.so(d.dang_giao)} đang giao` : ''],
    chot: ['Tỷ lệ chốt', 'Khách có đơn không hủy, không hoàn, chia cho khách đã chăm.', d => fmt.pt(d.chot, d.khach), d => phan(d.chot, d.khach) && phan(d.chot, d.khach) + ' khách'],
    giao: ['Giao xong', 'Đơn giao thành công chia cho mọi đơn đã lên, kể cả đơn hủy và hoàn.', d => fmt.pt(d.giao, d.don), d => phan(d.giao, d.don) && phan(d.giao, d.don) + ' đơn'],
    tien: ['Doanh thu', 'Chỉ tính đơn đã giao thành công.', d => fmt.tien(d.doanh_thu), () => ''],
    m_khach: ['Tiền mỗi khách', 'Doanh thu chia cho số khách đã chăm.', d => oTien(mKhach(d)), () => ''],
    lan: ['Lần liên hệ mỗi đơn', 'Số lần liên hệ chia cho số đơn. Càng thấp càng đỡ công.', lanDon, d => `${fmt.so(d.lan)} lần liên hệ`],
  };
  /* Ô bảng; ít khách thì tỷ lệ in mờ */
  const oBang = (d, k, { an = false, dam = false } = {}) => {
    const co = d.khach > 0 || k === 'khach', gt = co ? SO[k][2](d) : '–', mo = d.khach && it(d) && !['khach', 'don', 'tien'].includes(k);
    return html`<td class="phai-chu so ${an ? 'bo-dd' : ''}" data-nhan="${SO[k][0]}" title="${mo ? `Dưới ${IT} khách, chỉ để tham khảo. ` : ''}${co ? SO[k][3](d) : ''}">${mo ? html`<span class="cl-it">${gt}</span>` : dam ? html`<b>${gt}</b>` : gt}${k === 'chot' && co ? thanh(k, d) : ''}</td>`;
  };
  const dauBang = (ten, ks) => html`<thead><tr><th>${ten}</th>${ks.map(k => html`<th class="phai-chu" title="${SO[k][1]}">${SO[k][0]}</th>`)}</tr></thead>`;
  /* Số nào là một tỷ lệ thì có thanh: [tử, mẫu, màu] */
  const TY = { khach: d => [d.da_cham_han, d.den_han, 'xanh'], dung_hen: d => [d.dung_hen, d.viec, 'xanh'], noi: d => [d.noi, d.khach, 'xanh'], tu_choi: d => [d.tu_choi, d.khach, 'do'], chot: d => [d.chot, d.khach, 'la'], giao: d => [d.giao, d.don, 'la'] };
  const thanh = (k, d) => { const [a, b, m] = TY[k]?.(d) || []; return b ? html`<span class="cl-vach ${m}" aria-hidden="true"><i style="width:${BD.phan(a, b).toFixed(1)}%"></i></span>` : ''; };
  /* Gom theo ý: bỏ bao nhiêu công, được gì */
  const Y = [['Công sức', 'goi', 'xanh', ['khach', 'dung_hen', 'noi', 'lan']], ['Kết quả', 'tien', 'la', ['chot', 'don', 'giao', 'tien', 'm_khach', 'tu_choi']]];
  const chiSo = (d, ks) => html`<div class="cl-y">${Y.map(([ten, i, m, cua]) => html`<section><div class="cl-y-dau"><i class="o-icon ${m}" aria-hidden="true">${icon(i)}</i><h3>${ten}</h3></div>
    <dl class="cl-so">${cua.filter(k => ks.includes(k)).map(k => html`<div title="${SO[k][1]}"><dt>${SO[k][0]}</dt><dd class="so ${d.khach && it(d) && !['khach', 'don', 'tien'].includes(k) ? 'cl-it' : ''}">${SO[k][2](d)}</dd>${thanh(k, d)}<dd class="cl-phu so">${SO[k][3](d)}</dd></div>`)}</dl></section>`)}</div>`;
  /* Một dòng đầy đủ mọi số, mở khi bấm vào dòng */
  const xemDong = (d, ten) => App.modal({ tieuDe: ten, than: html`${chiSo(d, Object.keys(SO).filter(k => k !== 'dung_hen' || 'viec' in d))}${d.khach && it(d) ? html`<p class="mo nho-chu">Dưới ${IT} khách, tỷ lệ chỉ để tham khảo.</p>` : ''}` });

  /* ---------- Câu trả lời: ô chọn nhóm khách, tấm tiền, từ chăm tới có đơn, tấm thứ ba tùy đang xem gì ---------- */
  const HINH = { A: ['goi', 'xanh'], B: ['lap', 'troi'], C: ['tim_yeu', 'tim'] };
  const CONG = ['khach', 'noi', 'tu_choi', 'chot', 'don', 'don_con', 'giao', 'dang_giao', 'doanh_thu', 'lan', 'viec', 'dung_hen', 'chua_du', 'den_han', 'da_cham_han'];
  const gopNhom = (t, nhom) => nhom ? t[nhom] : Object.fromEntries(CONG.map(k => [k, ABC.reduce((s, n) => s + t[n][k], 0)]));
  const oNhom = (d, nhom) => { const phu = t => t.don_con ? `${fmt.so(t.don_con)} đơn, ${BD.tienGon(t.doanh_thu)}` : t.khach ? 'Chưa có đơn' : 'Chưa chăm ai', het = gopNhom(d.tong, '');
    return Tam.nhom({ thuoc: 'data-nhom', dang: nhom, nhan: 'Nhóm khách đã chăm', ds: [{ khoa: '', ten: 'So sánh các nhóm', so: het.khach, chu: `${fmt.so(het.khach)} khách`, icon: 'hai_chieu', mau: 'ngoc', phu: phu(het) },
      ...NHOM.map(([khoa, ten, giai]) => ({ khoa, ten, giai, so: d.tong[khoa].khach, chu: `${fmt.so(d.tong[khoa].khach)} khách`, icon: HINH[khoa][0], mau: HINH[khoa][1], phu: phu(d.tong[khoa]) }))] }); };
  /* Tiền theo ngày chăm, gom còn nhiều nhất 16 cột */
  const cotNgay = (d, nhom) => {
    const n = soNgay(d.tu, d.den) + 1, buoc = Math.ceil(n / 16), theo = {}; if (n < 3 || !d.theo_ngay) return [];
    for (const k of nhom ? [nhom] : ABC) for (const x of d.theo_ngay[k]) theo[x.ngay] = (theo[x.ngay] || 0) + x.doanh_thu;
    return Array.from({ length: Math.ceil(n / buoc) }, (_, i) => { const tu = congNgay(d.tu, i * buoc), ds = Array.from({ length: buoc }, (_, j) => congNgay(tu, j)).filter(x => x <= d.den), so = ds.reduce((t, x) => t + (theo[x] || 0), 0); return { nhan: `Chăm ${fmt.ngayNgan(ds[0])}${ds.length > 1 ? ' đến ' + fmt.ngayNgan(ds.at(-1)) : ''}`, so, chu: fmt.tien(so) }; });
  };
  const dauTrang = (d, ngan, nhom) => {
    const t = gopNhom(d.tong, nhom), cu = gopNhom(d.truoc.tong, nhom), M = d.tong.M, chan = Math.min(t.khach, Math.max(0, t.chua_du)), hon = !ngan && t.doanh_thu && cu.doanh_thu ? Math.round((t.doanh_thu - cu.doanh_thu) / cu.doanh_thu * 100) : null, gap = !nhom && M.doanh_thu && t.doanh_thu ? t.doanh_thu / M.doanh_thu : 0;
    const chamDuoc = t.doanh_thu ? '' : ngan ? 'Doanh thu chờ khách nhận hàng' : 'Chưa có đơn nào giao xong';
    const cho = [`${fmt.so(t.chua_du)} khách`, 'Còn có thể ra đơn', `Khách nói chuyện chưa quá ${d.quy_tac.tinh_don} ngày, chưa có đơn, chưa từ chối`], cong1 = [t.don_con ? lanDon(t) + ' lần' : '–', 'Công để có một đơn', `Số lần liên hệ chia cho số đơn${M.don_con ? `. Data mới: ${lanDon(M)} lần` : ''}`];
    /* Chưa có tiền thì con số chính là số khách còn cơ hội ra đơn. Số khách đã chăm đã nằm ở ô trên */
    const tien = t.doanh_thu ? Tam.tien({ icon: 'tien', ten: 'Doanh thu nhờ chăm lại', so: html`<span title="${fmt.tien(t.doanh_thu)}" data-du>${BD.tienThe(t.doanh_thu)}</span>`, phu: [hon == null ? '' : hon ? `${hon > 0 ? 'Tăng' : 'Giảm'} ${fmt.so(Math.abs(hon))}% so với kỳ trước` : 'Bằng kỳ trước', !gap ? '' : gap >= 1.05 ? `gấp ${gap.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} lần data mới` : `bằng ${Math.round(gap * 100)}% data mới`].filter(Boolean).join(', '), cot: cotNgay(d, nhom), duoi: [[fmt.so(t.don_con), 'Đơn nhờ chăm lại', t.dang_giao ? `${fmt.so(t.dang_giao)} đang giao` : ''], cong1, cho] })
      : Tam.tien({ icon: 'dich', ten: 'Còn có thể ra đơn', so: cho[0], phu: chamDuoc, duoi: [[fmt.so(t.lan), 'Lần liên hệ'], [fmt.pt(t.noi, t.khach), 'Nói chuyện được'], [fmt.so(t.don_con), 'Đơn nhờ chăm lại', t.dang_giao ? `${fmt.so(t.dang_giao)} đang giao` : '']] });
    const duong = Tam.cot({ icon: 'loc', ten: 'Từ chăm tới có đơn', phu: t.khach ? `Chốt ${fmt.pt(t.chot, t.khach)}` : '', ds: [['Đã chăm', t.khach], ['Nói chuyện', t.noi], ['Còn chờ', chan], ['Có đơn', t.chot]].map(([ten, so]) => ({ ten, so, giai: `${ten}: ${fmt.so(so)} khách, ${fmt.pt(so, t.khach)} khách đã chăm` })) });
    const ba = !nhom && loatDT(d).some(l => l.so.some(Boolean)) ? Tam.the({ icon: 'bieudo', ten: 'Doanh thu theo nhóm khách', nut: BD.chuGiai(loatDT(d)) }, html`<div data-bd></div>`)
      : Tam.the({ icon: 'lich', ten: 'Làm đúng hẹn', phu: phan(t.dung_hen, t.viec) && phan(t.dung_hen, t.viec) + ' việc' }, html`<div class="cl-hen">${t.viec ? Tam.vong({ pt: t.dung_hen / t.viec * 100, so: fmt.pt(t.dung_hen, t.viec), chu: 'đúng hẹn', mau: t.dung_hen / t.viec < .7 ? '#e2852a' : '#1f8f7a' }) : html`<p class="mo">Chưa có việc chăm nào tới hạn.</p>`}<dl>${['tu_choi', 'giao', 'm_khach', 'lan'].map(k => html`<div title="${SO[k][1]}"><dt>${SO[k][0]}</dt><dd class="so">${SO[k][2](t)}</dd></div>`)}</dl></div>`);
    return Tam.luoi([tien, duong, ba]);
  };
  const loatDT = d => { const so = t => [...ABC, 'M'].map(k => t[k].doanh_thu); return [{ ten: 'Kỳ trước', so: so(d.truoc.tong), mau: BD.XAM }, { ten: 'Kỳ này', so: so(d.tong), mau: BD.MAU[0] }]; };

  /* ---------- So sánh ba nhóm, thêm data mới để đối chiếu ---------- */
  const soSanh = d => {
    const ks = ['khach', 'dung_hen', 'noi', 'tu_choi', 'chot', 'giao', 'tien', 'm_khach', 'lan'], an = ['dung_hen', 'noi', 'tu_choi', 'giao', 'lan'];
    const lech = (t, k) => { const c = d.truoc.tong[t.khoa]; if (!c.khach || !t.khach || it(t) || it(c)) return ''; return k === 'chot' ? doiKy(Math.round(chia(t.chot, t.khach) * 100), Math.round(chia(c.chot, c.khach) * 100), { diem: true }) : doiKy(mKhach(t), mKhach(c)); };
    return html`<div class="bang the cl-tong"><table>${dauBang('Nhóm', ks)}<tbody>${[...ABC, 'M'].map(k => { const t = d.tong[k]; return html`<tr class="${k === 'M' ? 'cl-moi' : ''}" ${k === 'M' ? '' : html`data-id="${k}" tabindex="0"`}><td class="dau-the">${k === 'M' ? html`<b>${t.name}</b>` : html`<div class="co-dd"><i class="o-icon cl-hinh tm-${HINH[k][1]}" aria-hidden="true">${icon(HINH[k][0])}</i><b>${t.name}</b></div>`}<small>${k === 'M' ? 'Để so sánh' : ''}</small></td>${ks.map(c => {
      const td = oBang(t, c, { an: an.includes(c), dam: ['chot', 'm_khach'].includes(c) });
      return c === 'chot' || c === 'm_khach' ? new An(String(td).replace('</td>', _v(html`<small>${lech(t, c)}</small>`) + '</td>')) : td;
    })}</tr>`; })}</tbody></table></div>
      ${d.tu_dat.so ? html`<p class="mo nho-chu cl-ghi">Chưa kể ${fmt.so(d.tu_dat.so)} đơn, ${fmt.tien(d.tu_dat.tien)}, khách tự đặt hoặc đặt sau ${d.quy_tac.tinh_don} ngày.</p>` : ''}`;
  };

  /* Câu "nên dừng ở đâu": chỉ nói điều số đã cho thấy, bỏ qua dòng "Ngoài các mốc" */
  const mocDung = ds => {
    const moc = ds.filter(d => d.khoa != null && d.khach > 0);
    if (!moc.length) return 'Chưa có khách nào được chăm theo mốc trong kỳ này.';
    const tong = a => a.reduce((s, d) => s + d.khach, 0), nho = n => n < IT ? ' Còn ít khách, chỉ tham khảo.' : '';
    const cuoi = moc.findLastIndex(d => d.don_con > 0);
    if (cuoi < 0) return `Chưa mốc nào ra đơn, đã chăm ${fmt.so(tong(moc))} lượt khách.${nho(tong(moc))}`;
    const sau = moc.slice(cuoi + 1), n = tong(sau), khong = sau.some(d => d.don > 0) ? 'chỉ có đơn đã hủy hoặc hoàn' : 'chưa có đơn';
    return `Mốc cuối còn ra đơn: Ngày ${moc[cuoi].khoa}.${n ? ` Sau mốc đó đã chăm ${fmt.so(n)} lượt khách, ${khong}.${nho(n)}` : ''}`;
  };

  /* ---------- Từng nhóm: các cách chia. [khóa, tên tab, tên cột, dữ liệu -> dòng đã xếp, câu kết luận] ---------- */
  const CHIA = {
    moc: ['Mốc chăm', 'Mốc', ct => ct.theo_moc.filter(d => d.khoa != null || d.khach), mocDung],
    /* Khách chưa ghi lý do xếp cuối */
    ly_do: ['Lý do chưa mua', 'Lý do', ct => { const co = ct.theo_ly_do.filter(d => d.khach); return [...co.filter(d => d.name !== CHUA), ...co.filter(d => d.name === CHUA)]; },
      ds => { const n = ds.find(d => d.name === CHUA)?.khach || 0, tong = ds.reduce((t, d) => t + d.khach, 0); return n * 2 > tong ? `Phần lớn khách chưa ghi lý do (${fmt.so(n)} trên ${fmt.so(tong)}). Nhắc sale chọn lý do khi ghi kết quả.` : ''; }],
    /* Người ít khách xếp sau, để một đơn may mắn không đứng đầu */
    nv: ['Nhân viên', 'Nhân viên', ct => ct.theo_nv.filter(d => d.khach).sort((a, b) => !a.khoa - !b.khoa || laQL(a.khoa) - laQL(b.khoa) || it(a) - it(b) || mKhach(b) - mKhach(a) || b.khach - a.khach)],
    nguon: ['Nguồn khách', 'Nguồn', ct => ct.theo_nguon.filter(d => d.khach)],
    tuoi: ['Để nguội bao lâu', 'Thời gian nguội', ct => ct.theo_tuoi],
    dot: ['Đợt chăm lại', 'Đợt', ct => ct.theo_dot],
  };
  const cachChia = nhom => ['moc', 'ly_do', 'nv', 'nguon', ...(nhom === 'B' ? ['tuoi', 'dot'] : [])];
  const COT = ['khach', 'noi', 'tu_choi', 'don', 'chot', 'tien', 'm_khach', 'lan'];
  /* Dòng tốt, dòng kém: tỷ lệ chốt so với mức chung của cả bảng. Chỉ xét dòng đủ khách, và cần từ hai dòng để có cái mà so */
  const xet = ds => {
    const du = ds.filter(d => d.khach && !it(d)), chung = chia(ds.reduce((t, d) => t + d.chot, 0), ds.reduce((t, d) => t + d.khach, 0));
    return d => { if (du.length < 2 || !chung || !du.includes(d)) return ''; const r = d.chot / d.khach / chung; return r >= 1.25 ? 'tot' : r <= .6 ? 'kem' : ''; };
  };
  const bangChia = (ds, ten, nv) => {
    const loai = xet(ds), nhan = d => ({ tot: html`<span class="cl-nhan tot" title="Tỷ lệ chốt cao hơn mức chung của bảng từ 25%">▲ Tốt</span>`, kem: html`<span class="cl-nhan kem" title="Tỷ lệ chốt thấp hơn mức chung của bảng từ 40%">▼ Kém</span>` })[loai(d)] || '';
    const max = Math.max(1, ...ds.map(d => d.khach));
    return phanDs => html`<table class="cl-chia">${dauBang(ten, COT)}<tbody>${phanDs.map(d => html`<tr class="${loai(d)}" data-id="${ds.indexOf(d)}" tabindex="0"><td class="dau-the">${nv ? html`<div class="co-dd">${ddNV(d.khoa)}<b>${d.name}</b>${nhan(d)}</div>` : html`<b>${d.name}</b>${nhan(d)}`}<span class="cl-vach" aria-hidden="true"><i style="width:${(d.khach / max * 100).toFixed(1)}%"></i></span></td>${COT.map(k => oBang(d, k, { an: ['noi', 'tu_choi', 'tien', 'lan'].includes(k), dam: k === 'don' || k === 'm_khach' }))}</tr>`)}</tbody></table>`;
  };

  const cachTinh = d => App.modal({ tieuDe: 'Cách tính', keo: true, rong: 'cl-cach', than: html`
    <h3>Ba nhóm khách</h3><dl>${NHOM.map(n => html`<div><dt>${n[1]}</dt><dd>${n[2]}</dd></div>`)}<div><dt>Data mới</dt><dd>Chưa nói chuyện được lần nào. Chỉ để so sánh, không tính vào chăm lại</dd></div></dl>
    <h3>Đơn nào tính cho lần chăm</h3><p>Đơn lên trong ${d.quy_tac.tinh_don} ngày sau lần nói chuyện gần nhất. Khách tự đặt hoặc đặt sau ${d.quy_tac.tinh_don} ngày thì không tính cho lần chăm nào. Kỳ này có ${fmt.so(d.tu_dat.so)} đơn như vậy, ${fmt.tien(d.tu_dat.tien)}.</p>
    <h3>Kỳ xem</h3><p>Tính theo ngày chăm, không theo ngày lên đơn. Khách vừa chăm còn có thể ra đơn, nên số của kỳ đang chạy sẽ còn tăng.</p>
    <h3>Từng con số</h3><dl>${Object.values(SO).map(s => html`<div><dt>${s[0]}</dt><dd>${s[1]}</dd></div>`)}<div><dt>Còn có thể ra đơn</dt><dd>Khách nói chuyện chưa quá ${d.quy_tac.tinh_don} ngày, chưa có đơn, chưa từ chối.</dd></div></dl>
    <h3>Data nguội</h3><dl><div><dt>Để nguội bao lâu</dt><dd>Số ngày từ lần liên hệ trước tới lần chăm lại.</dd></div><div><dt>Đợt chăm lại</dt><dd>Mỗi lần khách nguội từ ${d.quy_tac.nguoi} ngày rồi được chăm lại là một đợt mới. Đợt 1 là lần theo đầu tiên.</dd></div></dl>
    <h3>Dòng tốt, dòng kém</h3><p>So tỷ lệ chốt của dòng với mức chung của cả bảng: cao hơn từ 25% là tốt, thấp hơn từ 40% là kém. Dòng dưới ${IT} khách thì không xét.</p>
    <h3>Số in mờ</h3><p>Dưới ${IT} khách, tỷ lệ chỉ để tham khảo.</p>` });

  /* Tab đang chọn luôn nằm trong tầm nhìn khi hàng tab vuốt ngang */
  const chonTab = (ds, la) => ds.forEach(b => { b.setAttribute('aria-pressed', la(b)); if (la(b)) requestAnimationFrame(() => { const h = b.parentElement; if (h.scrollWidth > h.clientWidth) h.scrollLeft += b.getBoundingClientRect().left - h.getBoundingClientRect().left - 40; }); });

  App.page('cham-lai', {
    ten: 'Hiệu quả chăm lại', icon: 'lap',
    async render(el, q) {
      const [k0, tu0, den0] = ky.doc(q), st = { ky: k0, tu: tu0, den: den0, nhom: ABC.includes(q.nhom) ? q.nhom : '', xem: CHIA[q.xem] ? q.xem : 'moc' };
      let luot = 0, d = null;
      ve(el, html`<div class="dau"><div><h1>Hiệu quả chăm lại</h1><p class="cl-ky so" aria-live="polite"></p></div><button type="button" class="nut cl-nut-cach" data-cach>Cách tính</button></div>${thanhKy(st.ky, st.tu, st.den)}
        <div data-roi></div><div class="cl-than"><div data-tab></div><div data-dau></div><div data-ct></div></div>`);
      const than = $('.cl-than', el), ct = $('[data-ct]', el);
      if (App.co('xem_het')) api.get('/api/quy_trinh/ngoai').then(r => App.khachRoi(r)).then(h => ve($('[data-roi]', el), h)) /* không xét isConnected: số có sẵn thì về trước lúc màn gắn vào trang */.catch(() => { });

      const goi = () => st.tu !== st.den ? 'Kỳ này' : st.tu === homNay() ? 'Hôm nay' : st.tu === congNgay(homNay(), -1) ? 'Hôm qua' : 'Ngày này';
      const nutThang = () => st.ky === 'thang' ? '' : html`<button type="button" class="nut be" data-sang-thang>Xem tháng này</button>`;
      const coCham = () => [...ABC, 'M'].some(k => d.tong[k].khach || d.tong[k].den_han);
      const veBang = () => {
        const [, cot, lay, ket] = CHIA[st.xem], ds = lay(d.chi_tiet[st.nhom]), cau = ket?.(ds);
        chonTab($$('[data-xem]', ct), b => b.dataset.xem === st.xem);
        const h = ve($('[data-bang]', ct), html`${cau ? html`<p class="cl-ket"><i class="o-icon vang" aria-hidden="true">${icon('dich')}</i><span>${cau}</span></p>` : ''}<div class="bang the" data-b></div>`);
        App.chiaTrang($('[data-b]', h), ds, bangChia(ds, cot, st.xem === 'nv'));
        const mo = tr => { const x = ds[+tr.dataset.id]; xemDong(x, x.name); };
        on(h.lastElementChild, 'click', 'tr[data-id]', mo);
        on(h.lastElementChild, 'keydown', 'tr[data-id]', (tr, e) => { if (e.key === 'Enter') { e.preventDefault(); mo(tr); } });
      };
      const veNhom = () => {
        if (!coCham()) return ve(ct, html`<section class="khoi">${trong(`${goi()} chưa có lần chăm nào`, 'Ghi kết quả gọi, nhắn cho khách thì số hiện ở đây ngay.', nutThang())}</section>`);
        if (!st.nhom) return ve(ct, soSanh(d));
        const t = d.tong[st.nhom];
        if (!cachChia(st.nhom).includes(st.xem)) st.xem = 'moc';
        ve(ct, html`
          ${t.khach ? html`<div class="cl-chia-tab"><div class="tab" role="group" aria-label="Chia theo">${cachChia(st.nhom).map(k => html`<button type="button" data-xem="${k}">${CHIA[k][0]}</button>`)}</div></div><div data-bang></div>` : trong(`${goi()} chưa chăm khách nào trong nhóm này`, '', nutThang())}`);
        if (t.khach) veBang();
      };
      const veDau = () => {
        const co = coCham(), ngan = soNgay(st.tu, st.den) + 1 < d.quy_tac.tinh_don, bd = () => $('[data-bd]', el);
        ve($('[data-tab]', el), co ? oNhom(d, st.nhom) : '');
        /* Đơn về sau lần chăm vài ngày, nên xem một hai ngày thì số đơn luôn thấp */
        ve($('[data-dau]', el), co ? html`${ngan ? html`<div class="nhac cl-nhac">${icon('lich')}<span>${[...ABC, 'M'].some(k => d.tong[k].khach) ? '' : `${goi()} chưa chăm khách nào. `}Đơn được tính trong ${d.quy_tac.tinh_don} ngày sau lần chăm, nên xem ít ngày thì đơn chưa về đủ.</span>${nutThang()}</div>` : ''}${ABC.some(k => d.tong[k].khach || d.tong[k].den_han) ? dauTrang(d, ngan, st.nhom) : ''}` : '');
        const nhan = [...NHOM.map(n => n[1]), 'Data mới'];
        if (bd()) BD.cot(bd(), { nhan: innerWidth <= 1500 ? nhan.map(t => t.replace('Data n', 'N').replace('Data m', 'M')) : nhan, loat: loatDT(d), dang: 'tien', cao: 180, moTa: 'Doanh thu theo nhóm khách, kỳ trước và kỳ này' });
      };
      const dia = () => history.replaceState(null, '', '#cham-lai?' + new URLSearchParams(Object.entries(st).filter(([k, v]) => v && !(['tu', 'den'].includes(k) && st.ky !== 'chon') && !(k === 'xem' && !st.nhom))));
      const tai = async () => {
        const l = ++luot, kq = await App.nap(than, () => api.get('/api/cham_lai', { tu: st.tu, den: st.den }));
        if (l !== luot) return;
        d = kq;
        $('.cl-ky', el).textContent = `So với ${ky.chu(d.truoc.tu, d.truoc.den)}`;
        veDau();
        veNhom();
      };
      const danhDau = () => { datKy(el, st.ky, st.tu, st.den); dia(); };
      const doi = async r => {
        if (r.ky === st.ky && st.ky !== 'chon') return;
        const cu = { ky: st.ky, tu: st.tu, den: st.den }, l = luot + 1; Object.assign(st, r); danhDau();
        try { await tai(); } catch (e) { if (l !== luot) return; Object.assign(st, cu); danhDau(); App.toast(e.message, 'loi'); }
      };
      ganKy(el, doi);
      on(el, 'click', '[data-sang-thang]', () => { const [tu, den] = ky.khoang('thang'); doi({ ky: 'thang', tu, den }); });
      const sangNhom = k => { st.nhom = k; dia(); veDau(); veNhom(); $(`[data-tab] [data-nhom="${k}"]`, el)?.focus({ preventScroll: true }); };
      on(el, 'click', '[data-tab] [data-nhom]', b => sangNhom(b.dataset.nhom));
      on(el, 'click', '.cl-tong tr[data-id]', tr => sangNhom(tr.dataset.id));
      on(el, 'keydown', '.cl-tong tr[data-id]', (tr, e) => { if (e.key === 'Enter') sangNhom(tr.dataset.id); });
      on(el, 'click', '[data-xem]', b => { st.xem = b.dataset.xem; dia(); veBang(); });
      on(el, 'click', '[data-cach]', () => d && cachTinh(d));
      await tai();
    },
  });
})();

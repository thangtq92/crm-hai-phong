'use strict';
/* Sổ yêu cầu: từng câu lệnh đã giao cho Claude, kết quả, vấn đề gặp phải, giải pháp tối ưu. Chỉ người giao việc thấy màn này (so_yeu_cau.py) */
const YC_TT = { xong: ['xong', 'la', 'tot'], cho_len: ['len', 'troi', 'moi'], dang: ['dong_ho', 'cam', 'dang'], cho_ban: ['nguoi', 'tim', 'chu-y'], vuong: ['canh', 'do', 'xau'] };
const ycNhan = (d, ten) => html`<span class="tt ${YC_TT[d.tt][2]}">${ten.tt[d.tt]}</span>`;
const YC_NGUON = { claude: 'chat', doc: 'chep', slack: 'chat', crm: 'nguoi', tu_tim: 'tim', khac: 'dich' };
const ycNoi = (d, ten) => html`<span class="yc-noi ${d.nguon}" title="${d.nguon_ten}">${icon(YC_NGUON[d.nguon])}${ten.nguon[d.nguon]}</span>`;
const ycLau = p => p == null ? '–' : p < 1 ? 'dưới 1 phút' : p < 60 ? `${p} phút` : p < 1440 ? `${Math.floor(p / 60)} giờ${p % 60 ? ` ${p % 60} phút` : ''}` : `${Math.floor(p / 1440)} ngày${p % 1440 >= 60 ? ` ${Math.floor(p % 1440 / 60)} giờ` : ''}`;
const ycMat = d => d.xong_luc ? ycLau(Math.round((new Date(d.xong_luc) - new Date(d.luc)) / 60000)) : '';
/* Giờ xong khác ngày giao thì kèm ngày */
const ycXong = d => d.xong_luc ? d.xong_luc.slice(0, 10) === d.luc.slice(0, 10) ? d.xong_luc.slice(11) : fmt.gio(d.xong_luc) : '';
const ycXongBuoc = b => !!(b.luc || b.xong);
/* Mỗi vạch một bước, vạch đậm là đã qua. Chữ dưới là bước kế tiếp */
const ycVach = d => { const n = d.tien_trinh.filter(ycXongBuoc).length, t = d.tien_trinh.length, sau = d.tien_trinh.find(b => !ycXongBuoc(b)); return html`<span class="yc-vach ${d.tt}" role="img" aria-label="Xong ${n} trong ${t} bước">${d.tien_trinh.map(b => html`<i class="${ycXongBuoc(b) ? 'qua' : ''}" title="${b.ten}"></i>`)}</span><small class="mo">${sau ? `Tiếp: ${sau.ten}` : `Đủ ${t} bước`}</small>`; };
const ycNguon = d => d.tham_chieu.length ? html`<ul class="yc-nguon">${d.tham_chieu.map(t => html`<li>${t.link ? html`<a href="${t.link}" target="_blank" rel="noopener noreferrer">${t.ten}</a>` : t.ten}</li>`)}</ul>` : '';
const ycAnh = n => n.may ? html`<span class="dd be yc-may" title="Claude">${icon('yc_may')}</span>` : html`<span class="yc-ai" title="${n.ten}">${chuDau(n.ten, 'be', n)}</span>`;
App.page('so-yeu-cau', {
  ten: 'Sổ yêu cầu', icon: 'chep',
  async render(el, q) {
    if (q.tab === 'duyet') return ycDuyet(el, q);
    if (q.tab === 'ls-duyet') return ycLichSu(el, q);
    const [k, tu, den] = ky.doc(q, 'het'), trang = +q.trang || 1, loc = { tu, den, kieu: q.kieu, nguon: q.nguon, tt: q.tt, nhom: q.nhom, loai_vd: q.loai_vd, tim: q.tim, ma: q.ma };
    const [d, dy] = await Promise.all([api.get('/tt/api/so-yeu-cau', { ...loc, trang, moi: soDong() }), api.get('/tt/api/so-yeu-cau/duyet', { moi: 1 })]), { tk, ten } = d;
    const di = them => App.diToi('so-yeu-cau', Object.fromEntries(Object.entries({ ...q, trang: '', ma: '', ...them }).filter(([, v]) => v)));
    const bam = (khoa, v) => di({ [khoa]: q[khoa] === v ? '' : v });
    const so = m => tk.tt.find(r => r.khoa === m)?.so || 0, hoc = tk.kieu.find(r => r.khoa === 'tu_hoc')?.so || 0;
    const hinh = tk.tong ? Tam.luoi([
      Tam.tien({ icon: 'chep', ten: 'Việc đã giao', so: fmt.so(tk.viec), phu: 'yêu cầu và câu hỏi', cot: tk.ngay.map(n => ({ nhan: fmt.ngayNgan(n.ngay), so: n.so, chu: `${fmt.so(n.so)} dòng` })),
        duoi: [[tk.viec ? Math.round(tk.xong / tk.viec * 100) + '%' : '–', 'đã xong', `${tk.xong} trong ${tk.viec} việc`], [ycLau(tk.phut), 'thường mất', 'Từ lúc giao tới lúc xong, lấy mức giữa của các việc đã xong'], [fmt.so(hoc), 'Claude tự học', 'Điều Claude tự tìm ra, có nguồn']] }),
      Tam.dai({ icon: 'cot', ten: 'Việc thuộc nhóm nào', thuoc: 'data-nhom', dang: q.nhom, ds: tk.nhom.map(r => ({ ...r, chu: fmt.so(r.so) })) }),
      tk.loai_vd.length ? Tam.dai({ icon: 'canh', ten: 'Hay vướng vì đâu', phu: `${fmt.so(tk.co_vd)} việc có vướng`, thuoc: 'data-vd', dang: q.loai_vd, ds: tk.loai_vd.map(r => ({ ...r, chu: fmt.so(r.so) })) }) : '']) : '';
    const o = (nhan, chu, lop = '') => html`<td data-nhan="${nhan}" class="${lop}"><p class="yc-gon">${chu}</p></td>`;
    ve(el, html`${plThe('so-yeu-cau')}<div class="dau"><h1>Sổ yêu cầu</h1>${ycTab('so', dy.dem.moi)}${d.tong ? html`<button type="button" class="nut" data-tai>${icon('tai')}<span>Tải bảng</span></button>` : ''}</div>
      ${Tam.nhom({ thuoc: 'data-tt', dang: q.tt || '', nhan: 'Trạng thái', ds: [{ khoa: '', ten: 'Tất cả', icon: 'chep', mau: 'xanh', so: tk.tong }, ...Object.entries(ten.tt).map(([m, t]) => ({ khoa: m, ten: t, icon: YC_TT[m][0], mau: YC_TT[m][1], so: so(m), phu: m === 'cho_ban' && tk.da_chuyen ? `${fmt.so(tk.da_chuyen)} đã đưa sang Duyệt việc` : '' }))] })}
      ${hinh ? NS.khoiHinh('so-yeu-cau', 'Báo cáo', hinh) : ''}
      ${thanhKy(k, tu, den, { het: true, them: html`<input type="search" name="tim" placeholder="Tìm trong sổ" aria-label="Tìm trong sổ yêu cầu" value="${q.tim || ''}">${chon('kieu', Object.entries(ten.kieu), q.kieu, { rong: 'Tất cả loại', nhan: 'Loại' })}${chon('nguon', tk.nguon.map(r => [r.khoa, r.ten]), q.nguon, { rong: 'Tất cả nơi giao', nhan: 'Nơi yêu cầu' })}${chon('loai_vd', [['co', 'Có vấn đề'], ...Object.entries(ten.loai_vd).filter(([m]) => m)], q.loai_vd, { rong: 'Tất cả vấn đề', nhan: 'Vấn đề' })}${hinh ? NS.nutHinh('so-yeu-cau') : ''}` })}
      ${q.ma ? html`<p class="nhac">${icon('chep')}<span>Đang xem riêng một yêu cầu.</span><button type="button" class="nut" data-bo-ma>Xem tất cả</button></p>` : ''}<div class="bang the yc-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi: d.moi })}<table><thead><tr><th>Nơi và lúc giao</th><th>Yêu cầu</th><th>Kết quả thực hiện</th><th>Vấn đề gặp phải</th><th>Giải pháp tối ưu</th><th>Tiến trình</th></tr></thead><tbody>${d.ds.map((r, i) => html`${i && d.ds[i - 1].luc.slice(0, 10) === r.luc.slice(0, 10) ? '' : html`<tr class="yc-ngay"><td colspan="6">${thuNgay(r.luc.slice(0, 10))}</td></tr>`}<tr class="yc-dong">
        <td class="yc-khi" data-nhan="Nơi và lúc giao">${ycAnh(r.nguoi)}<div>${ycNoi(r, ten)}<dl><dt>Giao</dt><dd class="so">${r.luc.slice(11)}</dd>${r.xong_luc ? html`<dt>Xong</dt><dd class="so">${ycXong(r)}</dd><dt>Mất</dt><dd>${ycMat(r)}</dd>` : ''}</dl></div></td>
        <td class="dau-the"><button type="button" class="sl-ten" data-mo="${i}"><b class="yc-gon">${r.hoi}</b></button>${ycDai(r.anh, i)}<small class="mo">${ten.nhom[r.nhom]}</small></td>
        ${o('Kết quả thực hiện', r.ket_qua)}${o('Vấn đề gặp phải', r.van_de, r.loai_vd ? 'yc-vd' : 'mo')}${o('Giải pháp tối ưu', r.giai_phap, 'yc-gp')}<td class="yc-tt" data-nhan="Tiến trình">${ycNhan(r, ten)}${r.ban ? html` <small class="mo yc-ban">Bản ${r.ban}</small>` : ''}${ycVach(r)}</td></tr>`)}</tbody></table>`
        : trong(tk.tong ? 'Không có dòng nào khớp' : 'Chưa có yêu cầu nào trong khoảng này')}</div>`);
    ycGanTab(el); NS.ganHinh(el); ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
    for (const [thuoc, khoa] of [['nhom', 'nhom'], ['vd', 'loai_vd']]) on(el, 'click', `[data-${thuoc}]`, b => bam(khoa, b.dataset[thuoc]));
    on(el, 'click', '[data-bo-ma]', () => di({})); if (q.ma && d.ds.length) moNgay(el, () => $('[data-mo]', el).click());
    on(el, 'click', '[data-tt]', b => di({ tt: b.dataset.tt }));
    for (const n of ['kieu', 'nguon', 'loai_vd', 'tim']) on(el, 'change', `[name=${n}]`, s => di({ [n]: s.value.trim() }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
    ycGanAnh(el, d.ds, b => {
      const r = d.ds[+b.dataset.mo], nguon = ycNguon(r);
      return { tieuDe: ten.kieu[r.kieu], noi: { so: r.id }, than: html`<p class="yc-hoi">${r.hoi}</p><p class="yc-hang">${ycNoi(r, ten)}${ycNhan(r, ten)}</p>
        <dl class="yc-moc"><dt>Người yêu cầu</dt><dd class="yc-ai-dong">${ycAnh(r.nguoi)}${r.nguoi.ten}</dd><dt>Nơi yêu cầu</dt><dd>${r.nguon_link ? html`<a href="${r.nguon_link}" target="_blank" rel="noopener noreferrer">${r.nguon_ten}</a>` : r.nguon_ten}</dd><dt>Lúc yêu cầu</dt><dd class="so">${fmt.gio(r.luc)}</dd><dt>Hoàn thành</dt><dd class="so">${r.xong_luc ? `${fmt.gio(r.xong_luc)}, mất ${ycMat(r)}` : r.tt === 'xong' ? 'Đã lên cùng bản mới' : 'Chưa xong'}</dd></dl>
        <section><h3>${icon('viec')}Tiến trình</h3><ol class="yc-buoc">${r.tien_trinh.map(b => html`<li class="${ycXongBuoc(b) ? 'qua' : ''}"><span>${b.ten}</span><small class="mo so">${b.luc ? fmt.gio(b.luc) : ycXongBuoc(b) ? 'Xong' : 'Chưa làm'}</small></li>`)}</ol></section>
        ${[['xong', 'Kết quả thực hiện', r.ket_qua], ['canh', r.loai_vd ? `Vấn đề gặp phải: ${ten.loai_vd[r.loai_vd].toLowerCase()}` : 'Vấn đề gặp phải', r.van_de], ['dich', 'Giải pháp tối ưu', r.giai_phap]].map(([i, t, c]) => html`<section><h3>${icon(i)}${t}</h3><p>${c}</p></section>`)}
        ${nguon ? html`<section><h3>${icon('kho')}Tham chiếu</h3>${nguon}</section>` : ''}${r.ban || r.ma ? html`<p class="mo">${[r.ban && `Bản ${r.ban}`, r.ma && `Mã ${r.ma}`].filter(Boolean).join(', ')}</p>` : ''}` };
    });
    /* Tải đúng phần đang lọc, đủ mọi trang. Ô bắt đầu bằng = + - @ thêm dấu nháy để Excel không hiểu là công thức */
    on(el, 'click', '[data-tai]', n => App.lam(n, async () => {
      const ds = []; for (let t = 1; ds.length < d.tong; t++) { const r = await api.get('/tt/api/so-yeu-cau', { ...loc, trang: t, moi: 100 }); if (!r.ds.length) break; ds.push(...r.ds); }
      const sach = v => String(v ?? '').replace(/\s+/g, ' ').replace(/^(?=[=+\-@])/, "'");
      const s = '\uFEFF' + [['Nơi yêu cầu', 'Lúc yêu cầu', 'Hoàn thành', 'Mất', 'Tiến trình', 'Loại', 'Nhóm việc', 'Yêu cầu', 'Kết quả thực hiện', 'Vấn đề gặp phải', 'Giải pháp tối ưu', 'Trạng thái', 'Bản', 'Mã', 'Phiên', 'Tham chiếu'], ...ds.map(r => [`${ten.nguon[r.nguon]}, ${r.nguon_ten}`, fmt.gio(r.luc), fmt.gio(r.xong_luc), ycMat(r), `${r.tien_trinh.filter(ycXongBuoc).length}/${r.tien_trinh.length} bước`, ten.kieu[r.kieu], ten.nhom[r.nhom], r.hoi, r.ket_qua, r.van_de, r.giai_phap, ten.tt[r.tt], r.ban, r.ma, r.phien, r.tham_chieu.map(t => [t.ten, t.link].filter(Boolean).join(' ')).join('; ')])].map(h => h.map(sach).join('\t')).join('\r\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([Uint16Array.from(s, c => c.charCodeAt(0))], { type: 'text/csv' })); a.download = `so-yeu-cau-${homNay()}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    }, 'Đã tải bảng'));
  },
});

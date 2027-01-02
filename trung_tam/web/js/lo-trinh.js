'use strict';
/* Lộ trình phần mềm: đã làm, đang làm, sắp làm trên một màn, xem theo thời gian hoặc theo mảng tính năng. Chỉ đọc: số lấy từ lịch sử Golive, Sổ yêu cầu, Duyệt việc (lo_trinh.py) */
const LT = '/tt/api/lo-trinh', LT_TEN = { sap: 'Sắp làm', dang: 'Đang làm', xong: 'Đã làm' };
const LT_TT = { dang: 'dang', vuong: 'xau', cho_len: 'moi', gui: 'dang', bo: 'xau', hang: 'tot', moi: 'chu-y', cho_ban: 'chu-y', tam: '' };
const ltNgay = g => !g.den ? '' : !g.tu || g.tu === g.den ? fmt.ngay(g.den) : `${fmt.ngay(g.tu)} đến ${fmt.ngay(g.den)}`;
App.page('lo-trinh', {
  ten: 'Lộ trình phần mềm', icon: 'lich',
  async render(el, q) {
    const xem = ['mang', 'viec'].includes(q.xem) ? q.xem : '', nhom = LT_TEN[q.nhom] ? q.nhom : 'xong', trang = +q.trang || 1;
    const di = them => App.diToi('lo-trinh', Object.fromEntries(Object.entries(them).filter(([, v]) => v)));
    const [d, ...them] = await Promise.all([api.get(LT), ...(xem === 'viec' ? [api.get(LT + '/viec', { nhom, mang: q.mang, gd: nhom === 'xong' ? q.gd : '', tim: q.tim, trang, moi: soDong() })] : xem ? [] : ['sap', 'dang'].map(n => api.get(LT + '/viec', { nhom: n, moi: 5 })))]);
    const TEN = Object.fromEntries(d.mang.map(m => [m.k, m.ten])), { so } = d;
    const nhan = r => html`<span class="tt ${LT_TT[r.tt]}">${r.ten_tt}</span>`;
    const so1 = (noi, ma) => noi === 'so' ? '#so-yeu-cau?ma=' + ma : '#so-yeu-cau?tab=duyet&ma=' + ma;
    /* Một yêu cầu chia nhiều phiếu hoặc gửi nhiều lần là một dòng, bấm ra xem từng phần */
    const phan = v => v.phan ? html`<details class="lt-phan"><summary>Gồm ${v.phan.length} phần</summary><ul>${v.phan.map(p => html`<li><a href="${so1(p.noi, p.ma)}">${p.chu}</a> <span class="mo">${p.ten_tt}</span></li>`)}</ul></details>` : '';
    /* ---------- Theo thời gian: việc sắp tới ở trên, lùi dần về bản đầu tiên ---------- */
    const mo1 = (n, r, giai) => html`<li class="lt-moc ${n}"><section class="tm-the"><h2>${LT_TEN[n]} <span class="lt-so so">${fmt.so(r.tong)}</span></h2><p class="mo">${giai}</p>
      ${r.ds.length ? html`<ul class="lt-viec">${r.ds.map(v => html`<li><p class="yc-gon">${v.chu}</p><small>${nhan(v)}<span class="mo">${TEN[v.mang] || ''}</span></small>${phan(v)}</li>`)}</ul>` : html`<p class="mo">${n === 'dang' ? 'Lúc này không có việc nào đang làm dở.' : 'Chưa có việc nào chờ.'}</p>`}
      ${r.tong > r.ds.length ? html`<button type="button" class="nut be" data-xem="${n}">Xem cả ${fmt.so(r.tong)} việc</button>` : ''}</section></li>`;
    const gd1 = (g, i) => { const nhieu = Object.entries(g.mang).sort((a, b) => b[1] - a[1]).slice(0, 3); return html`<li class="lt-moc xong"><details class="tm-the" data-gd="${g.k}" ${i ? '' : 'open'}><summary><span class="lt-gd"><b>${g.ten}</b><small class="mo">${ltNgay(g)}</small></span><span class="lt-dem"><span><b class="so">${fmt.so(g.moi)}</b> cập nhật</span><span><b class="so">${fmt.so(g.sua)}</b> lỗi đã sửa</span></span><span class="lt-mang">${nhieu.map(([k, n]) => html`<em>${TEN[k]} <b class="so">${n}</b></em>`)}</span></summary><div data-ban></div></details></li>`; };
    const thoiGian = () => { const [sap, dang] = them; return html`<ol class="lt-duong">${mo1('sap', sap, 'Việc đã giao mà chưa ai làm, việc đã duyệt, rồi tới việc còn chờ bạn quyết.')}${mo1('dang', dang, 'Việc trong sổ chưa xong và việc đã giao đội.')}
      ${d.nay ? html`<li class="lt-moc nay"><section class="tm-the"><h2>Đang chạy: bản ${d.nay.so}</h2><p>${d.nay.tom}</p><small class="mo">Lên lúc ${d.nay.luc}</small></section></li>` : ''}${d.giai_doan.map(gd1)}</ol>`; };
    /* ---------- Theo mảng ---------- */
    const theoMang = () => { const max = Math.max(1, ...d.mang.map(m => m.xong)), gd = [...d.giai_doan].reverse(), dam = Math.max(1, ...gd.flatMap(g => Object.values(g.mang)));
      const o = (m, n) => html`<td class="so lt-o" data-nhan="${LT_TEN[n]}">${m[n] ? html`<button type="button" class="lt-bam" data-xem="${n}" data-mang="${m.k}" aria-label="${m.ten}, ${LT_TEN[n].toLowerCase()}: ${m[n]} việc">${fmt.so(m[n])}</button>` : html`<span class="mo">0</span>`}</td>`;
      return html`<div class="bang the lt-bang"><table><thead><tr><th>Mảng tính năng</th><th>Đã làm</th><th>Đang làm</th><th>Sắp làm</th><th>Lần gần nhất</th><th>Làm nhiều vào lúc nào</th></tr></thead><tbody>${d.mang.map(m => html`<tr><td class="dau-the"><b>${m.ten}</b><i class="lt-thanh" style="--c:${(m.xong / max * 100).toFixed(1)}%"></i></td>${o(m, 'xong')}${o(m, 'dang')}${o(m, 'sap')}
        <td data-nhan="Lần gần nhất">${m.ban ? `Bản ${m.ban}` : html`<span class="mo">Chưa có</span>`}</td>
        <td class="ca-dong" data-nhan="Làm nhiều vào lúc nào"><span class="lt-nhiet">${gd.map(g => { const n = g.mang[m.k] || 0; return n ? html`<button type="button" data-xem="xong" data-mang="${m.k}" data-o-gd="${g.k}" title="${g.ten}: ${n} việc" aria-label="${m.ten}, ${g.ten}: ${n} việc" style="--d:${(.18 + .82 * n / dam).toFixed(2)}"></button>` : html`<i title="${g.ten}: không có"></i>`; })}</span></td></tr>`)}</tbody></table></div><p class="mo lt-ghi">Mỗi ô màu là một giai đoạn, từ bản đầu tiên tới nay, càng đậm càng nhiều việc. Mảng do máy xếp theo chữ trong câu nên có thể lệch vài việc.</p>`; };
    /* ---------- Từng việc ---------- */
    const tungViec = () => { const [r] = them, xong = nhom === 'xong';
      return html`<div class="loc"><input type="search" name="tim" placeholder="Tìm việc" aria-label="Tìm việc" value="${q.tim || ''}">${chon('nhom', Object.entries(LT_TEN), nhom, { nhan: 'Đã làm, đang làm hay sắp làm' })}${chon('mang', d.mang.map(m => [m.k, m.ten]), q.mang, { rong: 'Tất cả mảng', nhan: 'Mảng tính năng' })}${xong ? chon('gd', d.giai_doan.map(g => [g.k, g.ten]), q.gd, { rong: 'Mọi giai đoạn', nhan: 'Giai đoạn' }) : ''}</div>
        <div class="bang the lt-ds">${r.ds.length ? html`${phanTrang(r)}<table><thead><tr><th>Việc</th><th>Mảng</th><th>${xong ? 'Loại' : 'Tình trạng'}</th><th>${xong ? 'Bản' : 'Ghi lúc'}</th></tr></thead><tbody>${r.ds.map(v => html`<tr><td class="dau-the"><p class="yc-gon">${v.chu}</p>${phan(v)}</td><td data-nhan="Mảng">${TEN[v.mang]}</td><td data-nhan="${xong ? 'Loại' : 'Tình trạng'}">${xong ? html`<span class="tt ${v.loai === 'sua' ? 'chu-y' : 'tot'}">${v.loai === 'sua' ? 'Sửa lỗi' : 'Cập nhật'}</span>` : nhan(v)}</td><td data-nhan="${xong ? 'Bản' : 'Ghi lúc'}" class="so">${xong ? html`<b>${v.ban}</b> <small class="mo">${v.luc}</small>` : html`${fmt.gio(v.luc)} <a class="lt-sang" href="${so1(v.noi, v.ma)}">${v.noi === 'so' ? 'Mở sổ' : v.ma}</a>`}</td></tr>`)}</tbody></table>` : trong(q.tim || q.mang || q.gd ? 'Không có việc nào khớp' : 'Chưa có việc nào ở đây')}</div>`; };
    ve(el, html`${plThe('lo-trinh')}<div class="dau"><h1>Lộ trình phần mềm</h1><div class="tab" role="group" aria-label="Kiểu xem">${[['', 'Theo thời gian'], ['mang', 'Theo mảng'], ['viec', 'Từng việc']].map(([k, t]) => html`<button type="button" data-kieu="${k}" aria-pressed="${String(k === xem)}">${t}</button>`)}</div></div>
      ${Tam.nhom({ thuoc: 'data-xem', dang: xem === 'viec' ? nhom : '-', nhan: 'Tổng số', ds: [{ khoa: 'xong', ten: `Đã làm, qua ${fmt.so(so.ban)} bản`, icon: 'xong', mau: 'la', so: so.moi + so.sua }, { khoa: 'dang', ten: 'Đang làm', icon: 'dong_ho', mau: 'cam', so: so.dang }, { khoa: 'sap', ten: 'Sắp làm', icon: 'lich', mau: 'tim', so: so.sap }] })}
      ${xem === 'mang' ? theoMang() : xem ? tungViec() : thoiGian()}`);
    /* Bản của một giai đoạn chỉ lấy khi mở ra */
    const moGd = async o => { const noi = $('[data-ban]', o); if (noi.dataset.co) return; noi.dataset.co = 1;
      try { const { ds } = await api.get(LT + '/giai-doan', { gd: o.dataset.gd }); ve(noi, html`<ul class="lt-ban">${ds.map(b => html`<li><b class="so">${b.so}</b><div><p>${b.tom}</p><small class="mo">${b.luc}, ${b.moi} cập nhật${b.sua ? `, ${b.sua} lỗi đã sửa` : ''}</small></div></li>`)}</ul><button type="button" class="nut be" data-xem="xong" data-o-gd="${o.dataset.gd}">Xem từng việc</button>`); }
      catch (e) { delete noi.dataset.co; ve(noi, html`<p class="mo">Chưa lấy được. Đóng rồi mở lại để thử lần nữa.</p>`); } };
    $$('details[data-gd]', el).forEach(o => { o.addEventListener('toggle', () => o.open && moGd(o)); if (o.open) moGd(o); });
    on(el, 'click', '[data-kieu]', b => di({ xem: b.dataset.kieu }));
    on(el, 'click', '[data-xem]', b => di({ xem: 'viec', nhom: b.dataset.xem, mang: b.dataset.mang, gd: b.dataset.oGd }));
    for (const n of ['tim', 'nhom', 'mang', 'gd']) on(el, 'change', `[name=${n}]`, s => di({ xem: 'viec', nhom, mang: q.mang, gd: q.gd, tim: q.tim, [n]: s.value.trim() }));
    on(el, 'change', '[name=moi]', () => di({ ...q, trang: '' }));
    on(el, 'click', '[data-trang]', b => di({ ...q, trang: b.dataset.trang }));
  },
});

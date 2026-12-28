'use strict';
/* Báo cáo tuần: bản nội bộ và bản gửi khách. Bản gửi khách không có tên người làm, chỗ vướng, và hạng mục nội bộ */
(() => {
  const S = { ngay: '', khach: false };
  App.page('bao-cao-tuan', {
    ten: 'Báo cáo tuần', icon: 'lich', quyen: ['xem_het'],
    async render(el) {
      const d = await api.get('/api/dv/tuan', S.ngay ? { ngay: S.ngay } : {}), K = S.khach, t = d.tong, nayTuan = d.tu <= d.nay && d.nay <= d.den;
      const loc = p => K ? { ds: p.ds.filter(h => h.khach_duyet) } : p, ngay = s => fmt.ngay(s).slice(0, 5), ai = h => h.lam_id ? App.tenNV(h.lam_id) : h.lam_ngoai || 'chưa giao';
      const PHAN = [['Đã xong trong tuần', 'xong', d.xong, h => K ? '' : ai(h), 'Tuần này chưa xong hạng mục nào.'], ...(K ? [] : [['Đã gửi duyệt trong tuần', 'len', d.gui, h => `${ai(h)}, ${Dv.TT()[h.tt].toLowerCase()}`]]),
        [K ? 'Đang chờ anh chị duyệt' : `Đang chờ ${Dv.khach()} duyệt`, 'khach', d.khach, h => h.duyet_luc ? `gửi từ ${ngay(h.duyet_luc)}` : ''], ...(K ? [] : [['Trễ hạn', 'canh', d.tre, h => `${ai(h)}, hạn ${ngay(h.han)}`], ['Đang vướng', 'canh', d.vuong, h => `${ai(h)}: ${h.vuong}`]]),
        ...(nayTuan ? [['Còn phải xong trong tuần này', 'viec', d.nay_ds, h => `${K ? '' : ai(h) + ', '}hạn ${ngay(h.han)}`]] : []), ['Kế hoạch tuần tới', 'lich', d.toi, h => `${K ? '' : ai(h) + ', '}hạn ${ngay(h.han)}`, 'Chưa có hạng mục nào có hạn trong tuần tới.']].map(([ten, i, p, phu, rong]) => ({ ten, i, ds: loc(p).ds, so: K ? loc(p).ds.length : p.so, phu, rong })).filter(p => p.so || p.rong);
      const tieu = `Báo cáo tuần ${ngay(d.tu)} đến ${fmt.ngay(d.den)}`, tienDo = `Tiến độ chung: xong ${t.xong}/${t.tong} hạng mục`;
      const chu = () => [`${tieu}, ${App.meta.du_an.ten || TEN_DA}`, ...(K ? [] : [tienDo]), ...PHAN.map(p => `\n${p.ten} (${p.so})\n` + (p.ds.length ? p.ds.map(h => `- ${h.ten}${p.phu(h) ? `: ${p.phu(h)}` : ''}${K && h.link && p.i === 'khach' ? `\n  ${h.link}` : ''}`).join('\n') + (p.so > p.ds.length ? `\n- và ${p.so - p.ds.length} hạng mục khác` : '') : p.rong))].join('\n');
      ve(el, html`<div class="dau"><div><h1>Báo cáo tuần</h1><p class="mo">${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}${nayTuan ? ', tuần này' : ''}</p></div><div class="nhom-nut"><button type="button" class="nut-icon" data-lui="-7" aria-label="Tuần trước">${icon('trai')}</button><button type="button" class="nut-icon" data-lui="7" aria-label="Tuần sau" ${d.den >= d.nay ? 'disabled' : ''}>${icon('phai')}</button><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép báo cáo</button></div></div>
        <div class="tab gach" role="group" aria-label="Bản báo cáo">${[['', 'Nội bộ'], ['1', `Gửi ${Dv.khach()}`]].map(([k, x]) => html`<button type="button" data-ban="${k}" aria-pressed="${String(!!k === K)}">${x}</button>`)}</div>
        ${K ? html`<p class="mo">Bản này bỏ tên người làm, chỗ vướng, việc trễ và hạng mục nội bộ. Đọc lại trước khi gửi.</p>` : Tam.nhom({ nhan: 'Tuần này', ds: [{ ten: 'Xong trong tuần', so: d.xong.so, icon: 'xong', mau: 'la', phu: `${t.xong}/${t.tong} cả dự án` }, { ten: 'Gửi duyệt', so: d.gui.so, icon: 'len', mau: 'xanh', phu: 'trong tuần' }, { ten: 'Trễ hạn', so: d.tre.so, icon: 'canh', mau: d.tre.so ? 'do' : 'xam', phu: 'tới hôm nay' }, { ten: 'Đang vướng', so: d.vuong.so, icon: 'dong_ho', mau: d.vuong.so ? 'cam' : 'xam', phu: 'tới hôm nay' }] })}
        <div class="dv-tuan">${PHAN.map(p => Tam.the({ icon: p.i, ten: p.ten, phu: String(p.so) }, p.ds.length ? html`<ul class="dv-gon">${p.ds.map(h => html`<li data-dv-mo="${h.id}"><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${p.phu(h)}</small></div></li>`)}</ul>${p.so > p.ds.length ? html`<p class="mo">và ${p.so - p.ds.length} hạng mục khác</p>` : ''}` : html`<p class="mo">${p.rong}</p>`))}</div>
        ${nayTuan ? '' : html`<p class="mo">Trễ hạn, đang vướng, chờ duyệt là tình trạng lúc này, không phải của tuần đang xem.</p>`}`);
      Dv.gan(el, () => null);
      on(el, 'click', '[data-lui]', b => { S.ngay = congNgay(d.tu, +b.dataset.lui); App.lamMoi(); });
      on(el, 'click', '[data-ban]', b => { S.khach = !!b.dataset.ban; App.lamMoi(); });
      on(el, 'click', '[data-chep]', () => App.chep(chu(), 'Đã chép báo cáo'));
    },
  });
})();

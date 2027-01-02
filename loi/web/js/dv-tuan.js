'use strict';
/* Báo cáo dự án theo tuần, tháng, quý, năm, cả hợp đồng: bản tuần nội bộ ở đây, bản gửi khách (soạn sẵn, sửa, duyệt) ở dv-bct.js. S.ban: '' tuần nội bộ, 'tuan', 'thang', 'quy', 'nam', 'hd'; S.ky: kỳ đang xem của quý, năm, hợp đồng */
(() => {
  const S = { ngay: '', thang: '', ban: '', tuan: '', ky: {} }, kSo = (n, dv) => n == null ? '–' : dv === 'đồng' ? fmt.tien(n) : `${fmt.so(n)}${dv ? ' ' + dv : ''}`;
  App.page('bao-cao-tuan', {
    ten: 'Báo cáo dự án', icon: 'lich', quyen: ['xem_het'],
    async render(el, q = {}) {
      /* Chuông mở thẳng một báo cáo: ?ban=tuan|thang|quy|nam|hd&ky=<mã kỳ> */
      if (['tuan', 'thang', 'quy', 'nam', 'hd'].includes(q.ban) && q.ky) {
        S.ban = q.ban; if (q.ban === 'tuan') { S.tuan = 'tuan'; S.ngay = q.ky; } else if (q.ban === 'thang') S.thang = q.ky; else S.ky[q.ban] = q.ky;
        setTimeout(() => history.replaceState(history.state, '', '#bao-cao-tuan'));
      }
      /* Đầu màn: chọn kỳ, kỳ trước, kỳ sau. Báo cáo tuần có thêm hai bản Nội bộ, Gửi khách. d của tháng có d.thang, của quý, năm, hợp đồng có d.loai */
      const LOAI = [['tuan', 'Tuần'], ['thang', 'Tháng'], ['quy', 'Quý'], ['nam', 'Năm'], ...(App.co('hop-dong') ? [['hd', 'Cả hợp đồng']] : [])], loai = S.ban || 'tuan', nhan = LOAI.find(l => l[0] === loai)[1];
      const dau = (d, nut = '') => {
        const T = d.thang, hd = loai === 'hd', het = T ? T >= d.nay.slice(0, 7) : d.loai ? !d.sau : d.den >= d.nay, khoang = d.tu ? `${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}` : '';
        const phu = T ? `Tháng ${+T.slice(5)}/${T.slice(0, 4)}, từ ${fmt.ngay(d.tuan[0])} đến ${fmt.ngay(congNgay(d.tuan.at(-1), 6))}` : d.loai && !hd ? `${d.ten}, ${khoang}` : khoang;
        return html`<div class="dau"><div><h1>Báo cáo ${nhan.toLowerCase()}</h1><p class="mo">${phu}${het && !hd ? `, ${nhan.toLowerCase()} này` : ''}</p></div><div class="nhom-nut">${hd ? '' : html`<button type="button" class="nut-icon" data-lui="-1" aria-label="${nhan} trước">${icon('trai')}</button><button type="button" class="nut-icon" data-lui="1" aria-label="${nhan} sau" ${het ? 'disabled' : ''}>${icon('phai')}</button>`}${nut}</div></div>
        <div class="bc-chon"><div class="tab" role="group" aria-label="Kỳ báo cáo">${LOAI.map(([k, x]) => html`<button type="button" data-loai="${k}" aria-pressed="${String(k === loai)}">${x}</button>`)}</div>
          ${loai === 'tuan' ? html`<div class="tab" role="group" aria-label="Bản báo cáo">${[['', 'Nội bộ'], ['tuan', `Gửi ${Dv.khach()}`]].map(([k, x]) => html`<button type="button" data-ban="${k}" aria-pressed="${String(k === S.ban)}">${x}</button>`)}</div>` : ''}
          ${d.cac_hd?.length > 1 ? chon('bc_hd', d.cac_hd.map(h => [h.ma, h.ten]), d.ky, { nhan: 'Hợp đồng' }) : d.cac_hd?.length ? html`<b>${d.cac_hd[0].ten}</b>` : ''}</div>
        ${d.thieu_den ? html`<p class="nhac vang">${icon('canh')}<span>Hợp đồng này chưa có ngày hết, đang tính tới ${fmt.ngay(d.den)}. <a href="#hop-dong">Mở Hợp đồng để bổ sung</a></span></p>` : ''}`;
      };
      const ganDau = d => {
        on(el, 'click', '[data-lui]', b => { const n = +b.dataset.lui; if (d.thang) S.thang = congNgay(d.thang + '-15', n * 30).slice(0, 7); else if (d.loai) S.ky[d.loai] = n < 0 ? d.truoc : d.sau; else S.ngay = congNgay(d.tu, n * 7); App.lamMoi(); });
        on(el, 'click', '[data-loai]', b => { if (b.dataset.loai !== loai) { S.ban = b.dataset.loai === 'tuan' ? S.tuan : b.dataset.loai; App.lamMoi(); } });
        on(el, 'click', '[data-ban]', b => { S.ban = S.tuan = b.dataset.ban; App.lamMoi(); });
        on(el, 'change', '[name=bc_hd]', s => { S.ky.hd = s.value; App.lamMoi(); });
      };
      if (S.ban) return ganDau(await Dv.bct(el, S, dau));
      const d = await api.get('/api/dv/tuan', S.ngay ? { ngay: S.ngay } : {}), t = d.tong, nayTuan = d.tu <= d.nay && d.nay <= d.den;
      const ngay = s => fmt.ngay(s).slice(0, 5), ai = h => DvCung.chu(h, 'chưa giao');
      const PHAN = [['Đã xong trong tuần', 'xong', d.xong, ai, 'Tuần này chưa xong hạng mục nào.'], ['Đã gửi duyệt trong tuần', 'len', d.gui, h => `${ai(h)}, ${Dv.TT()[h.tt].toLowerCase()}`],
        [`Đang chờ ${Dv.khach()} duyệt`, 'khach', d.khach, h => h.duyet_luc ? `gửi từ ${ngay(h.duyet_luc)}` : ''], ['Trễ hạn', 'canh', d.tre, h => `${ai(h)}, hạn ${ngay(h.han)}`], ['Đang vướng', 'canh', d.vuong, h => `${ai(h)}: ${h.vuong}`],
        ...(nayTuan ? [['Còn phải xong trong tuần này', 'viec', d.nay_ds, h => `${ai(h)}, hạn ${ngay(h.han)}`]] : []), ...(congNgay(d.den, 7) >= d.nay ? [['Kế hoạch tuần tới', 'lich', d.toi, h => `${ai(h)}, hạn ${ngay(h.han)}`, 'Chưa có hạng mục nào có hạn trong tuần tới.']] : [])].map(([ten, i, p, phu, rong]) => ({ ten, i, ds: p.ds, so: p.so, phu, rong })).filter(p => p.so || p.rong);
      /* Phần marketing. Dòng có m là loại mục để bấm mở */
      const M = d.mkt, bai = (p, phu) => ({ so: p.so, ds: p.ds.map(b => ({ ...b, m: 'bai', ten: `${b.ten} (${Mk.KENH[b.kenh][0]})`, phu: phu(b) })) }), viet = b => b.viet_id ? `, ${App.tenNV(b.viet_id)}` : ', chưa giao';
      PHAN.push(...[['Bài đã đăng trong tuần', 'xong', bai(M.bai_dang, b => ngay(b.dang_ngay) + viet(b))], ['Bài sắp đăng', 'lich', bai(M.bai_toi, b => `${ngay(b.ngay)}${viet(b)}, ${Mk.TT_BAI[b.tt].toLowerCase()}`)], ['Bài quá ngày chưa đăng', 'canh', bai(M.bai_tre, b => ngay(b.ngay) + viet(b))],
        ['Chiến dịch đang chạy', 'loa', { so: M.cd.length, ds: M.cd.map(c => ({ ...c, m: 'cd', phu: [c.dat == null ? 'chưa có kết quả' : `đạt ${c.dat}% chỉ số, qua ${c.thoi_gian ?? '–'}% thời gian`, `bài ${c.bai_dang}/${c.bai}`].join(', ') })) }],
        [`Chỉ số tháng ${+M.thang.slice(5)}`, 'dich', { so: M.kpi.length, ds: M.kpi.map(x => ({ ...x, m: 'kpi', phu: `${kSo(x.thuc, x.don_vi)}${x.muc == null ? '' : ` trên ${kSo(x.muc, x.don_vi)}`}, ${x.chu.toLowerCase()}` })) }],
        ['Rủi ro mức cao', 'canh', { so: M.rr.length, ds: M.rr.map(r => ({ ...r, m: 'rr', phu: `${r.xl_id ? App.tenNV(r.xl_id) : 'chưa giao'}${r.han ? `, hạn ${ngay(r.han)}` : ''}` })) }]].filter(p => p[2].so).map(([ten, i, p]) => ({ ten, i, ds: p.ds, so: p.so, phu: x => x.phu })));
      const tieu = `Báo cáo tuần ${ngay(d.tu)} đến ${fmt.ngay(d.den)}`, tienDo = `Tiến độ chung: xong ${t.xong}/${t.tong} hạng mục`;
      const chu = () => [`${tieu}, ${App.meta.du_an.ten || TEN_DA}`, tienDo, ...PHAN.map(p => `\n${p.ten} (${p.so})\n` + (p.ds.length ? p.ds.map(h => `- ${h.ten}${p.phu(h) ? `: ${p.phu(h)}` : ''}`).join('\n') + (p.so > p.ds.length ? `\n- và ${p.so - p.ds.length} mục khác` : '') : p.rong))].join('\n');
      ve(el, html`${dau(d, html`<a class="nut" href="#bao-cao-nguoi">${icon('nguoi')}Từng người</a><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép báo cáo</button>`)}
        ${Tam.nhom({ nhan: 'Tuần này', ds: [{ ten: 'Xong trong tuần', so: d.xong.so, icon: 'xong', mau: 'la', phu: `${t.xong}/${t.tong} cả dự án` }, { ten: 'Gửi duyệt', so: d.gui.so, icon: 'len', mau: 'xanh', phu: 'trong tuần' }, { ten: 'Trễ hạn', so: d.tre.so, icon: 'canh', mau: d.tre.so ? 'do' : 'xam', phu: 'tới hôm nay' }, { ten: 'Đang vướng', so: d.vuong.so, icon: 'dong_ho', mau: d.vuong.so ? 'cam' : 'xam', phu: 'tới hôm nay' }] })}
        <div class="dv-tuan">${PHAN.map(p => Tam.the({ icon: p.i, ten: p.ten, phu: String(p.so) }, p.ds.length ? html`<ul class="dv-gon">${p.ds.map(h => html`<li ${new An(h.m ? `data-mk="${h.m}" data-id="${+h.id}"` : `data-dv-mo="${+h.id}"`)}><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${p.phu(h)}</small></div></li>`)}</ul>${p.so > p.ds.length ? html`<p class="mo">và ${p.so - p.ds.length} mục khác</p>` : ''}` : html`<p class="mo">${p.rong}</p>`))}</div>
        ${nayTuan ? '' : html`<p class="mo">Trễ hạn, đang vướng, chờ duyệt là tình trạng lúc này, không phải của tuần đang xem.</p>`}`);
      Dv.gan(el, () => null);
      on(el, 'click', '[data-mk]', b => { const i = +b.dataset.id; if (b.dataset.mk === 'bai') App.duocVao('lich-noi-dung') && App.moBai(i); else App.diToi(...{ cd: ['chien-dich', { mo: i }], kpi: ['kpi', {}], rr: ['rui-ro', { mo: i }] }[b.dataset.mk]); });
      ganDau(d);
      on(el, 'click', '[data-chep]', () => App.chep(chu(), 'Đã chép báo cáo'));
    },
  });
})();

'use strict';
/* Mã win: xếp hạng A–E theo mã, Page, tài khoản, camp. Bấm một dòng để xem vì sao. Dùng App.ads của kinh-doanh.js */
(() => {
  const { co, roas, pt, tien, hoanO, hang, mucBien, chuaCo, bieuDoNgay, chuThich, bangNgay } = App.ads;
  const { vach } = App.bieuDo;
  const CHIEU = [['ma', 'Mã'], ['page', 'Page'], ['tk', 'Tài khoản'], ['camp', 'Camp']];
  const HANG = ['A', 'B', 'C', 'D', 'E', 'Thử thêm'];
  const NGHIA = { A: 'Nhân bản, tăng tiền', B: 'Giữ, tăng nhẹ', C: 'Theo dõi thêm', D: 'Giảm tiền', E: 'Nên tắt', 'Thử thêm': 'Chi còn ít, chưa đủ để xếp hạng' };
  const DIEM = [['loi', 'Lợi nhuận', 35], ['deu', 'Đều ngày nào cũng lãi', 20], ['xu', 'Xu hướng', 15], ['quy', 'Mức chi đủ lớn', 15], ['hoan', 'Ít hoàn', 15]];
  /* Camp: tên camp hiện riêng, tài khoản để dòng nhỏ */
  const ten = x => x.camp || x.ten || (Array.isArray(x.khoa) ? x.khoa[0] : x.khoa) || '–';
  const khoaChu = x => Array.isArray(x.khoa) ? x.khoa.join(' · ') : String(x.khoa ?? x.ten ?? '');
  /* Cắt bớt chứ không làm tròn lên, để 0,996 không hiện thành 1 */
  const lam2 = v => co(v) ? Math.floor(v * 100 + 1e-6) / 100 : null;
  /* Độ đều là phần của 1; hiện thành phần trăm */
  const deu = n => co(n) ? Math.round(n * 100) + '%' : '–';
  /* xu_huong là tỉ số hoặc chữ tùy nơi trả; chữ lấy ở xu_huong_chu */
  const xuHuong = x => { const c = String(x.xu_huong_chu || 'đi ngang'), t = /tăng/i.test(c), g = /giảm/i.test(c); return html`<span class="${t ? 'kd-tot' : g ? 'kd-xau' : 'mo'}">${t ? '▲ ' : g ? '▼ ' : ''}${c[0].toUpperCase() + c.slice(1)}</span>`; };
  const cong = x => (Array.isArray(x.cong) ? x.cong : x.cong ? [x.cong] : []);

  const chiTietDiem = x => html`<section><h3>Vì sao ${x.hang === 'Thử thêm' ? 'chưa xếp hạng' : 'hạng ' + (x.hang || '–')}</h3>${x.ly_do ? html`<p>${x.ly_do}</p>` : ''}
    ${cong(x).length ? html`<div class="nhac vang mw-cong">${icon('canh')}<ul>${cong(x).map(c => html`<li>${c}</li>`)}</ul></div>` : ''}
    ${x.diem_ct ? html`<table class="bc-bang mw-diem"><tbody>${DIEM.map(([k, t, max]) => html`<tr><td>${t}</td><td class="rong">${vach(x.diem_ct[k] || 0, max)}</td><td class="phai-chu so"><b>${fmt.so(Math.round(x.diem_ct[k] || 0))}</b><span class="mo">/${max}</span></td></tr>`)}<tr><td><b>Tổng điểm</b></td><td></td><td class="phai-chu so"><b>${fmt.so(Math.round(x.diem || 0))}</b><span class="mo">/100</span></td></tr></tbody></table>` : ''}</section>`;

  const soChinh = x => {
    const b = mucBien(x.bien);
    const muc = [
      ['ROAS 3 ngày', roas(x.roas3), `${tien(x.dt3)} / chi ${tien(x.chi3)}`], ['ROAS cả kỳ', roas(x.roas_ky), `${tien(x.dt_ky)} / chi ${tien(x.chi_ky)}`],
      ['So hòa vốn', roas(lam2(x.bien)), b ? html`<span class="kd-${b[0]}">${b[1]}</span>, ROAS 3 ngày cần từ ${roas(x.hoa_von)}` : `Hòa vốn ${roas(x.hoa_von)}`],
      ['Tỷ lệ hoàn', hoanO(x.hoan), `${x.mau_nho ? 'Mẫu nhỏ, chưa kết luận' : x.hoan_theo_ma ? 'Lấy theo mã chi nhiều nhất' : 'Theo tiền thu hộ'}. ROAS sau hoàn ${roas(x.roas_sau_hoan)}`],
      ['Đơn', fmt.so(x.don_ky), `${fmt.so(x.don3)} đơn trong 3 ngày`], ['Độ đều', deu(x.deu), xuHuong(x)],
    ];
    return html`<dl class="mw-so">${muc.map(([t, n, nho]) => html`<div><dt>${t}</dt><dd><b>${n}</b><small>${nho}</small></dd></div>`)}</dl>`;
  };

  /* Cặp mã với Page, tài khoản: chỉ hiện phần Page, tài khoản */
  const bangCon = (tieu, ds, cot) => ds?.length ? html`<section><h3>${tieu} ${dem(ds.length)}</h3><div data-con="${cot}"></div></section>` : '';
  const veCon = (host, ds, cot) => App.chiaTrang(host, ds, x => dongCon(x, cot));
  const dongCon = (ds, cot) => html`<div class="bc-cuon"><table class="bc-bang kd-ghim"><thead><tr><th>Tên</th><th>Hạng</th><th class="phai-chu">Chi kỳ</th><th class="phai-chu">Doanh số</th><th class="phai-chu">Đơn</th><th class="phai-chu">ROAS</th></tr></thead>
    <tbody>${ds.map(x => { const chi = x.chi ?? x.chi_ky ?? x.chi3, dt = x.dt ?? x.dt_ky ?? x.dt3; return html`<tr><td title="${khoaChu(x)}">${x[cot] || ten(x)}${x.nhieu_ma ? html`<small>Camp chạy nhiều mã, số là của cả camp</small>` : ''}</td><td>${hang(x.hang)}</td><td class="phai-chu so">${tien(chi)}</td><td class="phai-chu so">${tien(dt)}</td><td class="phai-chu so">${fmt.so(x.don ?? x.don_ky ?? x.don3)}</td><td class="phai-chu so"><b>${roas(x.roas ?? x.roas_ky ?? (chi > 0 ? dt / chi : null))}</b></td></tr>`; })}</tbody></table></div>`;

  const bangBo = (tieu, ds) => {
    const xep = [...(ds || [])].sort((a, b) => b.bo - a.bo), tot = xep.find(x => x.ten && x.ten !== 'Chưa rõ'), tong = xep.reduce((n, x) => n + x.bo, 0);
    return html`<section><h3>${tieu}</h3>${xep.length ? html`<table class="bc-bang"><tbody>${xep.slice(0, 8).map(x => html`<tr><td>${x.ten || 'Chưa rõ'}${x === tot ? html` <span class="tt tot">Bán tốt nhất</span>` : ''}</td><td class="rong">${vach(x.bo, xep[0].bo)}</td><td class="phai-chu so"><b>${fmt.so(x.bo)}</b> bộ</td><td class="phai-chu so mo">${fmt.pt(x.bo, tong)}</td></tr>`)}</tbody></table>` : html`<p class="mo">Chưa có số.</p>`}</section>`;
  };

  /* theo_ngay có thể là danh sách hoặc {ngày:{chi,dt,don}} */
  const theoNgay = v => (Array.isArray(v) ? v : Object.entries(v || {}).map(([ngay, x]) => ({ ngay, ...x }))).map(x => ({ ngay: x.ngay, chi: x.chi || 0, dt_qc: x.dt ?? x.dt_qc ?? 0, dt_khac: 0, roas: x.roas }));

  function moDon(x, chieu, dong) {
    const d = App.modal({ tieuDe: ten(x), keo: true, than: html`<div class="mw-ct"><p class="mw-dau">${x.ma ? anhSP(x.ma) : ''}${hang(x.hang)}<span>${NGHIA[x.hang] || ''}</span>${chieu === 'camp' && Array.isArray(x.khoa) ? html`<span class="mo">Tài khoản ${x.khoa[1]}, ${x.page || 'chưa rõ Page'}, ${x.loai || ''} chạy ${fmt.so(x.tuoi)} ngày</span>` : ''}</p>${soChinh(x)}${chiTietDiem(x)}</div>` });
    d.addEventListener('close', () => dong?.());
  }

  function moMa(ma, ngayDu, dong) {
    let ngung = null;
    const d = App.modal({ tieuDe: ma, keo: true, rong: 'mw-keo', than: html`<div class="mw-ct" aria-busy="true"><p class="mo" role="status">Đang tải...</p></div>` });
    const than = $('.mw-ct', d);
    d.addEventListener('close', () => { ngung?.(); dong?.(); });
    on(d, 'click', 'a[href^="#"]', () => d.dong());
    const tai = async () => {
      try {
        const r = await api.get('/api/ads/ma', { ma });
        if (!d.isConnected) return;
        const x = r.cham, ngay = theoNgay(r.theo_ngay), coNgay = ngay.some(n => n.chi || n.dt_qc), m = r.mua_lai, h = r.hoan;
        ve(than, html`${x ? html`<p class="mw-dau">${anhSP(ma)}${hang(x.hang)}<span>${NGHIA[x.hang] || ''}</span></p>${soChinh(x)}${chiTietDiem(x)}` : html`<div class="nhac vang">${icon('canh')}<span>Mã này chưa chạy quảng cáo trong kỳ nên chưa chấm điểm.</span></div>`}
          <section><div class="bc-dau"><h3>Theo ngày</h3>${coNgay ? chuThich(false) : ''}</div>${coNgay ? html`<div class="bc-do ads-do"></div>${bangNgay(ngay, ngayDu, false)}` : html`<p class="mo">Chưa có số.</p>`}</section>
          <div class="mw-doi">${bangBo('Màu', r.mau_sac)}${bangBo('Size', r.size)}</div>
          <div class="mw-doi"><section><h3>Kéo khách mua lại</h3>${m?.khach ? html`<p class="mw-to">${pt(m.pt)}</p><p class="mo">${fmt.so(m.mua_lai)} trên ${fmt.so(m.khach)} khách mua mã này rồi mua thêm đơn khác.${m.khach < 20 ? ' Mẫu còn nhỏ.' : ''}</p>` : html`<p class="mo">Chưa có khách mua mã này trong CRM.</p>`}</section>
            <section><h3>Hàng hoàn</h3>${h?.don ? html`<p class="mw-to">${hoanO(h.pt)}</p><p class="mo">Tính trên ${fmt.so(h.don)} đơn, thu ${tien(h.thuc_thu)} trên ${tien(h.cod)}.${h.mau_nho ? ' Mẫu còn nhỏ.' : ''}</p>` : html`<p class="mo">Chưa có vận đơn để tính.</p>`}</section></div>
          ${bangCon('Page chạy mã này', r.page, 'page')}${bangCon('Tài khoản chạy mã này', r.tk, 'tk')}${bangCon('Camp chạy mã này', r.camp, 'camp')}
          ${r.to_hop?.length ? html`<section><h3>Cặp nên dùng khi lên camp</h3><div class="mw-cap">${r.to_hop.map(t => html`<span class="tt tot">${(Array.isArray(t.khoa) ? t.khoa.filter(k => k !== ma).join(' · ') : '') || t.ten || t.page || t.tk || t.khoa}${co(t.roas3 ?? t.roas_ky ?? t.roas) ? `, ROAS ${roas(t.roas3 ?? t.roas_ky ?? t.roas)}` : ''}</span>`)}</div></section>` : ''}`);
        for (const h of $$('[data-con]', than)) veCon(h, r[h.dataset.con], h.dataset.con);
        const host = $('.ads-do', than);
        if (host) ngung = bieuDoNgay(host, ngay, { hoaVon: x?.hoa_von, ngayDu, khac: false });
      } catch (e) {
        if (d.isConnected) { ve(than, trong('Chưa tải được mã này', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)); }
      } finally { than.removeAttribute('aria-busy'); }
    };
    on(than, 'click', '[data-lai]', tai);
    tai();
  }

  App.page('ma-win', {
    ten: 'Mã win', icon: 'cup', nhom: 'Quảng cáo', quyen: ['ms_ads'],
    async render(el, q) {
      const st = { chieu: CHIEU.some(c => c[0] === q.chieu) ? q.chieu : 'ma', hang: '', tim: '', trang: 1, cot: App.cot.moi() };
      const cotMW = () => [{ k: 'ten', ten: tenChieu(), loai: 'chu', v: ([x]) => ten(x) + ' ' + khoaChu(x) }, { k: 'hang', ten: 'Hạng', loai: 'chon', v: ([x]) => x.hang }, null, { k: 'diem', ten: 'Điểm', v: ([x]) => x.hang === 'Thử thêm' ? null : x.diem }, { k: 'roas3', ten: 'ROAS 3 ngày', v: ([x]) => x.roas3 }, { k: 'roas_ky', ten: 'ROAS kỳ', v: ([x]) => x.roas_ky }, { k: 'sau', ten: 'Sau hoàn', giai: 'ROAS đã trừ hàng hoàn', v: ([x]) => x.roas_sau_hoan },
        { k: 'bien', ten: 'So hòa vốn', giai: 'ROAS 3 ngày chia cho ROAS hòa vốn. Hòa vốn đã tính phần hàng hoàn của mã. Từ 1 là có lãi, từ 1,2 là lãi chắc', v: ([x]) => x.bien }, { k: 'hoan', ten: 'Hoàn', v: ([x]) => x.hoan }, { k: 'chi3', ten: 'Chi 3 ngày', vd: '150k', v: ([x]) => x.chi3 }, { k: 'dt3', ten: 'Doanh số 3 ngày', vd: '1tr', v: ([x]) => x.dt3 }, null, null];
      let d = null, luot = 0;
      ve(el, html`<div class="dau"><h1>Mã win</h1><div class="tab" role="group" aria-label="Xếp hạng theo">${CHIEU.map(([k, t]) => html`<button type="button" data-chieu="${k}">${t}</button>`)}</div></div>
        <div data-moc></div>
        <div class="loc"><div class="tab" role="group" aria-label="Lọc theo hạng" data-loc-hang></div><input type="search" data-tim placeholder="Tìm tên" aria-label="Tìm trong bảng" autocomplete="off"></div><div class="bc-than" data-ds></div>`);
      const vung = $('[data-ds]', el), oTim = $('[data-tim]', el);
      const url = ma => history.replaceState(null, '', '#ma-win?' + new URLSearchParams({ chieu: st.chieu, ...(ma ? { ma } : {}) }));
      const tenChieu = () => CHIEU.find(c => c[0] === st.chieu)[1];

      const veBang = () => {
        const so = Object.fromEntries(HANG.map(h => [h, d.ds.filter(x => x.hang === h).length]));
        ve($('[data-loc-hang]', el), [['', html`Tất cả ${dem(d.ds.length)}`], ...HANG.filter(h => so[h]).map(h => [h, html`${h} ${dem(so[h])}`])].map(([h, t]) => html`<button type="button" data-h="${h}" title="${NGHIA[h] || ''}" aria-pressed="${String(st.hang === h)}">${t}</button>`));
        const k = st.tim.toLowerCase();
        const cot = cotMW(), dau = App.cot.the(cot.filter(Boolean), st.cot);
        const ds = App.cot.loc(d.ds.map((x, i) => [x, i]).filter(([x]) => (!st.hang || x.hang === st.hang) && (!k || (ten(x) + ' ' + khoaChu(x)).toLowerCase().includes(k)))
          .sort(([a], [b]) => (a.hang === 'Thử thêm') - (b.hang === 'Thử thêm')), cot.filter(Boolean), st.cot); /* chưa xếp hạng thì để cuối, còn lại giữ thứ tự điểm */
        if (!ds.length) { ve(vung, html`${dau}<section class="khoi">${trong(d.ds.length ? 'Không có dòng nào khớp' : 'Kỳ này chưa có số để xếp hạng', d.ds.length ? 'Bỏ bớt điều kiện lọc.' : '')}</section>`); return; }
        const moi = soDong(); st.trang = Math.min(st.trang, Math.ceil(ds.length / moi));
        ve(vung, html`${dau}<div class="bang the mw-bang" tabindex="0" role="region" aria-label="Bảng xếp hạng">${phanTrang({ tong: ds.length, trang: st.trang, moi })}<table><thead><tr>${cot.slice(0, 11).map(c => c ? App.cot.th(c, st.cot) : html`<th>Lý do</th>`)}<th class="phai-chu" title="Số ngày trên hòa vốn chia cho số ngày có chi, trong 7 ngày">Độ đều</th><th>Xu hướng</th></tr></thead>
          <tbody>${ds.slice((st.trang - 1) * moi, st.trang * moi).map(([x, i]) => { const b = mucBien(x.bien); return html`<tr data-id="${i}"><td class="dau-the" title="${khoaChu(x)}"><span class="ms-ma">${['ma', 'camp'].includes(st.chieu) && x.ma ? anhSP(x.ma, 'be') : ''}<span><button type="button" class="mw-ten">${ten(x)}</button>${Array.isArray(x.khoa) && x.khoa[1] ? html`<small>${x.khoa[1]}</small>` : ''}</span></span></td><td class="goc-the">${hang(x.hang)}</td><td class="mw-ly ca-dong">${x.ly_do || cong(x).join('. ')}</td><td class="phai-chu so" data-nhan="Điểm">${x.hang === 'Thử thêm' || !co(x.diem) ? '–' : fmt.so(Math.round(x.diem))}</td><td class="phai-chu so" data-nhan="ROAS 3 ngày"><b>${roas(x.roas3)}</b></td><td class="phai-chu so" data-nhan="ROAS kỳ">${roas(x.roas_ky)}</td><td class="phai-chu so bo-dd">${roas(x.roas_sau_hoan)}</td><td data-nhan="So hòa vốn" class="phai-chu so ${b ? 'kd-' + b[0] : ''}" title="${b ? b[1].slice(2) : ''}">${roas(lam2(x.bien))}${b ? ' ' + b[1][0] : ''}</td><td class="phai-chu so" data-nhan="Hoàn">${hoanO(x.hoan, { mau: x.mau_nho, theoMa: x.hoan_theo_ma })}</td><td class="phai-chu so" data-nhan="Chi 3 ngày">${tien(x.chi3)}</td><td class="phai-chu so" data-nhan="Doanh số 3 ngày">${tien(x.dt3)}<small>${fmt.so(x.don3)} đơn</small></td><td class="phai-chu so bo-dd">${deu(x.deu)}</td><td data-nhan="Xu hướng">${xuHuong(x)}</td></tr>`; })}</tbody></table></div>`);
      };
      const tai = async lanDau => {
        const l = ++luot;
        $$('[data-chieu]', el).forEach(b => b.setAttribute('aria-pressed', b.dataset.chieu === st.chieu));
        try {
          const r = await App.nap(vung, () => api.get('/api/ads/ma_win', { chieu: st.chieu }));
          if (l !== luot) return;
          d = { ...r, ds: r.ds || [] };
          $('.loc', el).hidden = !d.ngay_du;
          ve($('[data-moc]', el), MS.moc(d.ngay_du));
          if (d.ngay_du) veBang(); else ve(vung, chuaCo);
        } catch (e) {
          if (lanDau) throw e;
          if (l === luot) { d = null; ve(vung, html`<section class="khoi">${trong('Chưa tải được bảng xếp hạng', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)}</section>`); }
        }
      };
      on(el, 'click', '[data-chieu]', b => { if (b.dataset.chieu === st.chieu) return; Object.assign(st, { chieu: b.dataset.chieu, hang: '', tim: '', trang: 1, cot: App.cot.moi() }); oTim.value = ''; url(); tai(); });
      on(el, 'click', '[data-h]', b => { if (!d) return; st.hang = b.dataset.h; st.trang = 1; veBang(); $$('[data-h]', el).find(x => x.dataset.h === st.hang)?.focus(); });
      oTim.addEventListener('input', tre(() => { if (!d) return; st.tim = oTim.value.trim(); st.trang = 1; veBang(); }, 150));
      App.cot.gan(vung, () => ({ cot: cotMW().filter(Boolean), ds: d.ds.map((x, i) => [x, i]), st: st.cot }), () => { st.trang = 1; veBang(); });
      on(vung, 'click', '[data-trang]', b => { st.trang = +b.dataset.trang; veBang(); });
      on(vung, 'change', '[name=moi]', () => { st.trang = 1; veBang(); });
      on(el, 'click', '[data-lai]', () => tai());
      const conO = () => App.hien === 'ma-win' && location.hash.startsWith('#ma-win');
      const dongMa = () => { if (conO()) url(); };
      on(vung, 'click', 'tr[data-id]', tr => {
        const x = d?.ds[+tr.dataset.id]; if (!x) return;
        if (st.chieu === 'ma') { const ma = khoaChu(x); url(ma); moMa(ma, d.ngay_du, dongMa); } else moDon(x, st.chieu);
      });
      await tai(true);
      if (q.ma && d?.ngay_du && location.hash.startsWith('#ma-win')) moMa(q.ma, d.ngay_du, dongMa);
    },
  });
})();

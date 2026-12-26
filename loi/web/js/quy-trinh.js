'use strict';
/* Cài đặt > Quy trình chăm lại: các mốc gọi khách chưa mua, đã mua, mốc nào mời mua lại, hết mốc thì bao lâu hỏi lại, lời nhắn mẫu từng mốc */
(() => {
  const BO = [
    ['follow', 'Khách chưa mua', 'Tính từ ngày tư vấn đầu. Ví dụ: tư vấn hôm nay', 'hoi_lai', 1],
    ['cskh', 'Khách đã mua', 'Tính từ ngày nhận hàng. Ví dụ: nhận hôm nay', 'dinh_ky', 0],
  ];
  const TOI_DA = 20, DU_MAU = 30; /* dưới 30 lần mua lại thì chưa đủ để gợi ý */
  let S = null; /* đang sửa: { goc, follow, cskh, ml (dòng mời mua lại), hoi_lai, dinh_ky }. Mốc: { n, ten, loi, cu, cho, mo } */

  const gui = s => ({ phien: s.goc.phien, ...Object.fromEntries(BO.map(([k]) => [k, s[k].map(m => ({ n: m.n, ten: m.ten, loi: m.loi, cu: m.cu }))])), mua_lai: s.ml.n, hoi_lai: s.hoi_lai, dinh_ky: s.dinh_ky });
  const tuGoc = d => {
    const s = { goc: d, hoi_lai: d.hoi_lai, dinh_ky: d.dinh_ky };
    for (const [k] of BO) s[k] = d[k].map(m => ({ ...m, cu: m.n, mo: false }));
    s.ml = s.cskh.find(m => m.n === d.mua_lai);
    s.dau = JSON.stringify(gui(s));
    return s;
  };
  const khac = () => JSON.stringify(gui(S)) !== S.dau;
  const gan = (ds, n) => ds.reduce((a, m) => Math.abs(m.n - n) < Math.abs(a.n - n) ? m : a);
  /* Ngày sẽ gọi nếu khách tư vấn, nhận hàng hôm nay */
  const ngayGoi = (k, m) => !Number.isInteger(m.n) || m.n < 0 || m.n > 999 ? '' : `Gọi ${thuNgay(congNgay(homNay(), m.n))}`;

  const dong = (k, m, i) => html`<li class="qt-moc ${m === S.ml ? 'qt-ml' : ''}" data-i="${i}">
      <label class="qt-ngay"><span>Ngày</span><input type="number" inputmode="numeric" min="${k === 'cskh' ? 0 : 1}" max="999" data-o="n" value="${m.n ?? ''}" aria-label="Số ngày"></label>
      <div class="qt-ten"><input data-o="ten" maxlength="60" value="${m.ten}" placeholder="Việc cần làm" aria-label="Việc cần làm"><small data-khi>${ngayGoi(k, m)}</small></div>
      <div class="qt-lam"><button type="button" class="nut-icon ${m.loi ? 'qt-co' : ''}" data-loi aria-expanded="${String(m.mo)}" title="${m.loi ? 'Lời nhắn mẫu' : 'Thêm lời nhắn mẫu'}" aria-label="Lời nhắn mẫu">${icon('chat')}</button>
        <button type="button" class="nut-icon" data-xoa ${S[k].length === 1 ? 'disabled' : ''} title="Bỏ mốc này" aria-label="Bỏ mốc này">${icon('xoa')}</button></div>
      ${k === 'cskh' || m.cho ? html`<div class="qt-phu">${k === 'cskh' ? html`<label><input type="radio" name="qt-ml" ${m === S.ml ? 'checked' : ''}>Mời mua lại</label>` : ''}${m.cho ? html`<span class="mo so">${fmt.so(m.cho)} việc đang chờ</span>` : ''}</div>` : ''}
      ${m.mo ? html`<label class="qt-loi"><span>Lời nhắn mẫu, sale chép gửi khách</span><textarea data-o="loi" maxlength="2000" rows="4">${m.loi}</textarea></label>` : ''}</li>`;

  const khoi = ([k, ten, mo, ky]) => html`<section class="khoi qt-bo" data-bo="${k}"><div class="khoi-dau"><h2>${ten}</h2><small>${mo}</small></div>
      ${k === 'cskh' ? html`<div data-nhip></div>` : ''}<ol class="qt-ds">${S[k].map((m, i) => dong(k, m, i))}</ol>
      <button type="button" class="nut be" data-them ${S[k].length >= TOI_DA ? 'disabled' : ''}>${icon('them')}Thêm mốc</button>
      <label class="qt-het"><span>${k === 'cskh' ? 'Hết mốc mà chưa mua lại: hỏi thăm mỗi' : 'Hết mốc mà chưa mua: hỏi lại mỗi'}</span><input type="number" inputmode="numeric" min="7" max="365" data-ky="${ky}" value="${S[ky]}"><span>ngày</span></label></section>`;

  /* Nhịp mua lại thật của khách, để chọn mốc mời mua lại theo số chứ không đoán */
  const nhip = () => {
    const d = S.goc.nhip;
    if (d.so < DU_MAU) return html`<p class="qt-nhip mo">Mới có ${fmt.so(d.so)} lần khách mua lại, chưa đủ để gợi ý ngày mời mua lại.</p>`;
    const co = S.cskh.filter(m => Number.isInteger(m.n) && m.n > 0), nen = co.length ? gan(co, d.p50) : S.ml;
    return html`<div class="qt-nhip">${icon('bieudo')}<p>Nửa số khách mua lại đã quay lại trong <b class="so">${fmt.so(d.p50)} ngày</b>, ba phần tư trong <b class="so">${fmt.so(d.p75)} ngày</b> <span class="mo">(${fmt.so(d.so)} lần mua lại)</span>.
      ${nen === S.ml ? `Mốc mời mua lại ngày ${S.ml.n} đang khớp với khách của bạn.` : `Mốc ngày ${nen.n} sát với khách của bạn hơn mốc ngày ${S.ml.n ?? '?'} đang chọn.`}</p>${nen === S.ml ? '' : html`<button type="button" class="nut be" data-nen="${S.cskh.indexOf(nen)}">Chọn ngày ${nen.n}</button>`}</div>`;
  };

  App.veQuyTrinh = async el => {
    const d = await api.get('/api/quy_trinh');
    /* Màn vẽ lại khi đang sửa dở thì giữ chỗ đang sửa */
    if (!(S && S.form?.isConnected && khac() && S.goc.phien === d.phien)) S = tuGoc(d);
    ve(el, html`${App.khachRoi(d.ngoai)}<form class="qt-form" novalidate><p class="qt-ghi">${icon('lich')}<span>Sửa ở đây thì lịch nhắc, Việc hôm nay, Chia khách cũ và báo cáo cùng đổi theo. Khách mua đơn mới thì lịch tính lại từ đầu. Chỉ áp dụng cho lịch tạo từ lúc lưu${d.dang_cho ? `; ${fmt.so(d.dang_cho)} việc đã lên lịch giữ nguyên ngày` : ''}.</span></p>
      <div class="qt-hai" data-hai></div>
      <div class="cai-dat-luu" hidden><span>Có thay đổi chưa lưu</span><button type="button" class="nut" data-bo-doi>Bỏ thay đổi</button><button class="nut chinh">Lưu</button></div></form>`);
    const f = S.form = $('.qt-form', el), hai = $('[data-hai]', f);
    const xem = () => { $('.cai-dat-luu', f).hidden = !khac(); };
    const veNhip = () => ve($('[data-nhip]', hai), nhip());
    const veLai = () => { ve(hai, BO.map(khoi)); veNhip(); xem(); };
    const cua = i => { const li = i.closest('.qt-moc'), k = i.closest('[data-bo]').dataset.bo; return { li, k, ds: S[k], m: li && S[k][+li.dataset.i] }; };
    veLai();
    App.giuLai(f, khac);
    on(f, 'input', '[data-o]', i => {
      const { li, k, m } = cua(i), o = i.dataset.o;
      m[o] = o === 'n' ? (i.value === '' ? null : Number(i.value)) : i.value;
      if (o === 'n') { $('[data-khi]', li).textContent = ngayGoi(k, m); if (k === 'cskh') veNhip(); }
      xem();
    });
    on(f, 'input', '[data-ky]', i => { S[i.dataset.ky] = i.value === '' ? null : Number(i.value); xem(); });
    on(f, 'change', '[name=qt-ml]', i => { S.ml = cua(i).m; $$('.qt-moc', i.closest('ol')).forEach((li, j) => li.classList.toggle('qt-ml', S.cskh[j] === S.ml)); veNhip(); xem(); });
    on(f, 'click', '[data-nen]', b => { S.ml = S.cskh[+b.dataset.nen]; veLai(); });
    on(f, 'click', '[data-loi]', b => { const { m, k, li } = cua(b); m.mo = !m.mo; const i = li.dataset.i; veLai(); const moi = $(`[data-bo="${k}"] [data-i="${i}"]`, hai); $(m.mo ? 'textarea' : '[data-loi]', moi).focus(); });
    on(f, 'click', '[data-xoa]', b => { const { m, ds, k } = cua(b); ds.splice(ds.indexOf(m), 1); if (m === S.ml) S.ml = gan(ds, m.n ?? 45); veLai(); $(`[data-bo="${k}"] [data-them]`, hai).focus(); });
    on(f, 'click', '[data-them]', b => {
      const { k, ds } = cua(b), cuoi = Math.max(0, ...ds.map(m => m.n || 0));
      ds.push({ n: Math.min(999, cuoi + (cuoi < 15 ? 7 : cuoi < 60 ? 15 : 30)), ten: '', loi: '', cu: null, cho: 0, mo: false });
      veLai(); $(`[data-bo="${k}"] .qt-moc:last-child [data-o=ten]`, hai).focus();
    });
    on(f, 'click', '[data-bo-doi]', () => { S = null; App.giuLai(); App.lamMoi(); });
    f.addEventListener('submit', async e => {
      e.preventDefault();
      if (!khac()) return;
      await App.lam($('.cai-dat-luu .chinh', f), async () => {
        for (const [k, ten] of BO) {
          const sai = S[k].findIndex(m => !Number.isInteger(m.n) || !m.ten.trim());
          if (sai >= 0) { const m = S[k][sai]; $(`[data-bo="${k}"] [data-i="${sai}"] [data-o=${Number.isInteger(m.n) ? 'ten' : 'n'}]`, hai).focus(); throw new Error(`${ten}: ${Number.isInteger(m.n) ? `ngày ${m.n} chưa có tên việc` : 'có mốc chưa ghi số ngày'}`); }
        }
        const kq = await api.post('/api/quy_trinh/luu', gui(S));
        S = null; App.giuLai();
        await App.taiMeta(); App.cdV = kq.cd_v;
        await App.lamMoi();
        App.toast('Đã lưu quy trình chăm lại');
      });
    });
  };
})();

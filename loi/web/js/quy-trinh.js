'use strict';
/* Cài đặt > Quy trình chăm lại: các mốc gọi khách chưa mua, đã mua, mốc nào mời mua lại, hết mốc thì bao lâu hỏi lại, lời nhắn mẫu từng mốc */
(() => {
  const BO = [
    ['follow', 'Khách chưa mua', 'Tư vấn lần đầu', 'hoi_lai'],
    ['cskh', 'Khách đã mua', 'Khách nhận hàng', 'dinh_ky'],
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
  const ngayGoi = (k, m) => !Number.isInteger(m.n) || m.n < 0 || m.n > 999 ? '' : thuNgay(congNgay(homNay(), m.n));

  /* Một mốc trên chuỗi. Bấm vào thì mở ra sửa ngay tại chỗ */
  const dong = (k, m, i) => html`<li class="qt-moc ${m === S.ml ? 'qt-ml' : ''} ${m.mo ? 'mo-ra' : ''}" data-i="${i}"><b class="qt-nut so">${m.n ?? '?'}</b>${!m.mo ? html`
      <button type="button" class="qt-xem" data-mo-moc aria-expanded="false" title="Bấm để sửa mốc này"><span><b>${m.ten || 'Chưa ghi việc cần làm'}</b><small>Ngày ${m.n ?? '?'}${ngayGoi(k, m) ? ', ' + ngayGoi(k, m) : ''}</small>
        ${m === S.ml || !m.loi || m.cho ? html`<span class="qt-the">${m === S.ml ? html`<em class="ml">${icon('hai_chieu')}Mời mua lại</em>` : ''}${m.loi ? '' : html`<em>${icon('chat')}Chưa có lời nhắn mẫu</em>`}${m.cho ? html`<em class="so">${icon('dong_ho')}${fmt.so(m.cho)} việc đang chờ</em>` : ''}</span>` : ''}</span>${icon('sua')}</button>` : html`
      <div class="qt-sua"><label class="qt-ngay"><span>Ngày thứ</span><input type="number" inputmode="numeric" min="${k === 'cskh' ? 0 : 1}" max="999" data-o="n" value="${m.n ?? ''}"></label>
        <label class="qt-ten"><span>Việc cần làm</span><input data-o="ten" maxlength="60" value="${m.ten}" placeholder="Ví dụ: Hỏi trải nghiệm"></label><small class="mo ca" data-khi>${ngayGoi(k, m)}</small>
        <label class="ca"><span>Lời nhắn mẫu, sale chép gửi khách</span><textarea data-o="loi" maxlength="2000" rows="4" placeholder="Chưa có">${m.loi}</textarea></label>
        ${k === 'cskh' ? html`<label class="qt-chon ca"><input type="radio" name="qt-ml" ${m === S.ml ? 'checked' : ''}>Mời mua lại ở mốc này</label>` : ''}
        <div class="nhom-nut ca"><button type="button" class="nut be chinh" data-mo-moc aria-expanded="true">Xong</button><button type="button" class="nut be" data-xoa ${S[k].length === 1 ? 'disabled' : ''}>${icon('xoa')}Bỏ mốc này</button>${m.cho ? html`<small class="mo so">${fmt.so(m.cho)} việc đang chờ</small>` : ''}</div></div>`}</li>`;

  const khoi = ([k, ten, dau, ky]) => html`<section class="khoi qt-bo ${k}" data-bo="${k}"><div class="khoi-dau"><h2>${ten} <span class="mo so">(${S[k].length} mốc)</span></h2></div>
      ${k === 'cskh' ? html`<div data-nhip></div>` : ''}<ol class="qt-ds"><li class="qt-dau"><b class="qt-nut">${icon(k === 'cskh' ? 'hop' : 'chat')}</b><p><b>${dau}</b><small>Ví dụ hôm nay, ${fmt.ngay(homNay())}</small></p></li>
      ${S[k].map((m, i) => dong(k, m, i))}
      <li class="qt-them"><button type="button" class="qt-nut" data-them ${S[k].length >= TOI_DA ? 'disabled' : ''} aria-label="Thêm mốc cho ${ten.toLowerCase()}">${icon('them')}</button><button type="button" class="qt-them-chu" data-them ${S[k].length >= TOI_DA ? 'disabled' : ''} tabindex="-1" aria-hidden="true">Thêm mốc</button></li>
      <li class="qt-cuoi"><b class="qt-nut">${icon('lap')}</b><label class="qt-het"><span>${k === 'cskh' ? 'Hết mốc mà chưa mua lại thì hỏi thăm mỗi' : 'Hết mốc mà chưa mua thì hỏi lại mỗi'}</span><input type="number" inputmode="numeric" min="7" max="365" data-ky="${ky}" value="${S[ky]}"><span>ngày</span></label></li></ol></section>`;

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
    ve(el, html`<div data-roi></div><form class="qt-form" novalidate><div class="nhac qt-ghi">${icon('lich')}<span><b>Bấm vào một mốc để sửa.</b> Lịch nhắc, Việc hôm nay, Chia khách cũ và báo cáo đổi theo. Khách mua đơn mới thì tính lại từ đầu. Chỉ áp dụng cho lịch tạo từ lúc lưu${d.dang_cho ? `, ${fmt.so(d.dang_cho)} việc đã lên lịch giữ nguyên ngày` : ''}.</span></div>
      <div class="qt-hai" data-hai></div>
      <div class="cai-dat-luu" hidden><span>Có thay đổi chưa lưu</span><button type="button" class="nut" data-bo-doi>Bỏ thay đổi</button><button class="nut chinh">Lưu</button></div></form>`);
    const oRoi = $('[data-roi]', el); Promise.resolve(App.khachRoi(d.ngoai)).then(h => ve(oRoi, h)).catch(() => { });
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
      if (o === 'n') { $('[data-khi]', li).textContent = ngayGoi(k, m); $('.qt-nut', li).textContent = m.n ?? '?'; if (k === 'cskh') veNhip(); }
      xem();
    });
    on(f, 'input', '[data-ky]', i => { S[i.dataset.ky] = i.value === '' ? null : Number(i.value); xem(); });
    on(f, 'change', '[name=qt-ml]', i => { const { m, li } = cua(i); S.ml = m; veLai(); $(`[data-bo=cskh] [data-i="${li.dataset.i}"] [name=qt-ml]`, hai).focus({ preventScroll: true }); });
    on(f, 'click', '[data-nen]', b => { S.ml = S.cskh[+b.dataset.nen]; veLai(); });
    on(f, 'click', '[data-mo-moc]', b => { const { m, k, li } = cua(b), i = li.dataset.i; m.mo = !m.mo; veLai(); const moi = $(`[data-bo="${k}"] [data-i="${i}"]`, hai); $(m.mo && !dienThoai() ? '[data-o=ten]' : '[data-mo-moc]', moi).focus({ preventScroll: !m.mo }); });
    on(f, 'click', '[data-xoa]', b => { const { m, ds, k } = cua(b); ds.splice(ds.indexOf(m), 1); if (m === S.ml) S.ml = gan(ds, m.n ?? 45); veLai(); $(`[data-bo="${k}"] .qt-nut[data-them]`, hai).focus(); });
    on(f, 'click', '[data-them]', b => {
      const { k, ds } = cua(b), cuoi = Math.max(0, ...ds.map(m => m.n || 0));
      ds.push({ n: Math.min(999, cuoi + (cuoi < 15 ? 7 : cuoi < 60 ? 15 : 30)), ten: '', loi: '', cu: null, cho: 0, mo: true });
      veLai(); $(`[data-bo="${k}"] [data-i="${ds.length - 1}"] [data-o=ten]`, hai).focus();
    });
    on(f, 'click', '[data-bo-doi]', () => { S = null; App.giuLai(); App.lamMoi(); });
    f.addEventListener('submit', async e => {
      e.preventDefault();
      if (!khac()) return;
      await App.lam($('.cai-dat-luu .chinh', f), async () => {
        for (const [k, ten] of BO) {
          const sai = S[k].findIndex(m => !Number.isInteger(m.n) || !m.ten.trim());
          if (sai >= 0) { const m = S[k][sai]; m.mo = true; veLai(); $(`[data-bo="${k}"] [data-i="${sai}"] [data-o=${Number.isInteger(m.n) ? 'ten' : 'n'}]`, hai).focus(); throw new Error(`${ten}: ${Number.isInteger(m.n) ? `ngày ${m.n} chưa có tên việc` : 'có mốc chưa ghi số ngày'}`); }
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

'use strict';
/* Báo cáo công việc nội bộ, từng thành viên, theo ngày, tuần, tháng, quý, năm. Việc do CRM gom, mỗi người tự ghi thêm nhận xét của mình. Nhân viên chỉ thấy phần của mình (máy chủ quyết, d.het). */
(() => {
  /* Phần dài hơn GON + 1 việc thì thu gọn, bấm mới mở hết. DANG_MO nhớ phần đang mở để vẽ lại màn không bị gập */
  const GON = 5, DANG_MO = {}, chuGap = (mo, n) => mo ? 'Thu gọn' : `Xem thêm ${n - GON} việc`;
  const KY = { ngay: 'Ngày', tuan: 'Tuần', thang: 'Tháng', quy: 'Quý', nam: 'Năm' }, S = { ky: 'ngay', ngay: '', ai: '' }, MO = { hm: i => Dv.mo(i), sx: i => App.moSx(i), bai: i => App.moBai(i) };
  App.page('bao-cao-nguoi', {
    ten: 'Báo cáo công việc', icon: 'viec', quyen: ['ke-hoach'],
    async render(el) {
      const d = await api.get('/api/dv/bc-nguoi', { ky: S.ky, ...(S.ngay ? { ngay: S.ngay } : {}) }), kn = KY[d.ky], tenKy = kn.toLowerCase(), le = d.ky === 'ngay', nayKy = d.tu <= d.nay && d.nay <= d.den, ngan = s => fmt.ngay(s).slice(0, 5);
      const PHAN = [['xong', 'Đã xong', 'xong'], ['gui', 'Đã gửi duyệt', 'len'], ['lam', 'Đang làm', 'viec'], ['tre', 'Trễ, chưa gửi duyệt', 'canh'], ['vuong', 'Đang vướng', 'dong_ho'], ['toi', le ? `Việc tiếp theo, tới ${ngan(d.sau)}` : `Việc ${tenKy} sau`, 'lich']];
      const phu = v => [v.phu, v.han && `hạn ${ngan(v.han)}`].filter(Boolean).join(', '), co = n => n.ghi || PHAN.some(([k]) => n.phan[k].so);
      const toi = d.nguoi.find(n => n.id === App.me.id), khac = d.nguoi.filter(n => n !== toi && co(n)), trongTay = d.nguoi.filter(n => n !== toi && !co(n)), het = [...(toi && (co(toi) || !d.het || d.ghi) ? [toi] : []), ...khac];
      if (S.ai && !d.nguoi.some(n => n.id === +S.ai)) S.ai = '';
      const xem = S.ai ? d.nguoi.filter(n => n.id === +S.ai) : het, tong = k => xem.reduce((t, n) => t + n.phan[k].so, 0);
      const [nam, th] = d.tu.split('-'), ky = { ngay: `ngày ${fmt.ngay(d.tu)}`, tuan: `tuần ${ngan(d.tu)} đến ${fmt.ngay(d.den)}`, thang: `tháng ${+th}/${nam}`, quy: `quý ${(+th + 2) / 3}/${nam}`, nam: `năm ${nam}` }[d.ky];
      const chu = () => [`Báo cáo công việc ${ky}, ${App.meta.du_an.ten || TEN_DA}`, ...xem.map(n => [`\n${App.tenNV(n.id)}`, ...PHAN.filter(([k]) => n.phan[k].so).map(([k, ten]) => `${ten} (${n.phan[k].so})\n${n.phan[k].ds.map(v => `- ${v.ten}${phu(v) ? `: ${phu(v)}` : ''}`).join('\n')}${n.phan[k].so > n.phan[k].ds.length ? `\n- và ${n.phan[k].so - n.phan[k].ds.length} việc khác` : ''}`), ...(n.ghi ? [`Nhận xét: ${n.ghi}`] : []), ...(co(n) ? [] : ['Chưa có việc nào'])].join('\n'))].join('\n');
      const dsViec = (n, k) => { const ds = n.phan[k].ds, dai = ds.length > GON + 1, khoa = `${n.id}-${k}`, mo = !!DANG_MO[khoa];
        return html`<ul class="dv-gon" id="bcn-${khoa}">${ds.map((v, i) => html`<li data-m="${v.m}" data-id="${v.id}" ${dai && i >= GON ? html`data-dai ${mo ? '' : 'hidden'}` : ''}><div><button type="button" class="dv-ten">${v.ten}</button><small class="mo">${phu(v)}</small></div></li>`)}</ul>${dai ? html`<button type="button" class="nut phu be bcn-het" data-het="${khoa}" data-n="${ds.length}" aria-controls="bcn-${khoa}" aria-expanded="${String(mo)}">${chuGap(mo, ds.length)}</button>` : ''}`; };
      const the = n => html`<section class="tm-the bcn"><h3>${ddNV(n.id)}<span>${App.tenNV(n.id)}</span></h3>
        ${PHAN.filter(([k]) => n.phan[k].so).map(([k, ten, i]) => html`<div class="bcn-phan" data-p="${k}"><h4>${icon(i)}${ten} <small>${n.phan[k].so}</small></h4>${dsViec(n, k)}${n.phan[k].so > n.phan[k].ds.length ? html`<p class="mo">và ${n.phan[k].so - n.phan[k].ds.length} việc khác chưa hiện ở đây</p>` : ''}</div>`)}
        ${PHAN.some(([k]) => n.phan[k].so) ? '' : html`<p class="mo">Chưa có việc nào trong ${tenKy} này.</p>`}
        ${n === toi && d.ghi ? html`<form class="bcn-ghi" data-ghi><label>Nhận xét của bạn<textarea name="nd" rows="3" maxlength="2000" placeholder="Kết quả đáng nói, đang cần ai giúp gì">${n.ghi}</textarea></label><button class="nut">Lưu nhận xét</button></form>` : n.ghi ? html`<div class="bcn-phan"><h4>${icon('chat')}Nhận xét</h4><p class="xuong">${n.ghi}</p></div>` : ''}</section>`;
      ve(el, html`<div class="dau"><div><h1>Báo cáo công việc</h1><p class="mo">${kn} ${ky.replace(/^\S+ /, '')}${nayKy ? le ? ', hôm nay' : `, ${tenKy} này` : ''}</p></div><div class="nhom-nut"><button type="button" class="nut-icon" data-lui="-1" aria-label="${kn} trước">${icon('trai')}</button><button type="button" class="nut-icon" data-lui="1" aria-label="${kn} sau" ${d.den >= d.nay ? 'disabled' : ''}>${icon('phai')}</button><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép báo cáo</button></div></div>
        <div class="tab gach" role="group" aria-label="Kỳ báo cáo">${Object.entries(KY).map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${String(k === d.ky)}">${t}</button>`)}</div>
        ${d.het ? html`<div class="loc dv-loc">${chon('ai', d.nguoi.map(n => [n.id, App.tenNV(n.id)]), S.ai, { rong: 'Cả đội', nhan: 'Thành viên' })}</div>` : ''}
        ${Tam.nhom({ nhan: 'Tổng hợp', ds: [['xong', 'Đã xong', 'xong', 'la'], ['gui', 'Gửi duyệt', 'len', 'xanh'], ['tre', 'Trễ, chưa gửi duyệt', 'canh', 'do'], ['vuong', 'Đang vướng', 'dong_ho', 'cam']].map(([k, ten, i, mau]) => ({ ten, so: tong(k), icon: i, mau: tong(k) || k === 'xong' || k === 'gui' ? mau : 'xam', phu: k === 'tre' || k === 'vuong' ? 'lúc này' : `trong ${tenKy}` })) })}
        <div class="dv-tuan">${xem.map(the)}</div>
        ${!S.ai && trongTay.length ? html`<p class="mo">Chưa có việc nào: ${trongTay.map(n => App.tenNV(n.id)).join(', ')}.</p>` : ''}
        ${nayKy ? '' : html`<p class="mo">Đang làm, trễ hạn, đang vướng là tình trạng lúc này, không phải của ${tenKy} đang xem.</p>`}`);
      on(el, 'click', '[data-lui]', b => { S.ngay = +b.dataset.lui < 0 ? congNgay(d.tu, -1) : congNgay(d.den, 1); App.lamMoi(); });
      on(el, 'click', '[data-ky]', b => { S.ky = b.dataset.ky; if (nayKy) S.ngay = ''; App.lamMoi(); });
      on(el, 'change', '[name=ai]', s => { S.ai = s.value; App.lamMoi(); });
      on(el, 'click', '[data-m]', b => (b.dataset.m === 'hm' || App.duocVao('lich-noi-dung')) && MO[b.dataset.m](+b.dataset.id));
      on(el, 'click', '[data-het]', b => { const k = b.dataset.het, mo = DANG_MO[k] = !DANG_MO[k]; for (const li of $$(`#bcn-${k} [data-dai]`, el)) li.hidden = !mo; b.setAttribute('aria-expanded', String(mo)); b.textContent = chuGap(mo, b.dataset.n); if (!mo) b.scrollIntoView({ block: 'nearest' }); });
      on(el, 'click', '[data-chep]', () => App.chep(chu(), 'Đã chép báo cáo'));
      on(el, 'submit', '[data-ghi]', (f, e) => { e.preventDefault(); App.lam($('button', f), async () => { await api.post('/api/dv/bc-nguoi', { ky: d.ky, ngay: d.tu, nd: App.form(f).nd }); await App.lamMoi(); }, 'Đã lưu nhận xét'); });
    },
  });
})();

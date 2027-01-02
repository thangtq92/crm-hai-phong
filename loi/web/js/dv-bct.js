'use strict';
/* Bản gửi khách của báo cáo tuần, tháng, quý, năm, cả hợp đồng (S.ban: tuan|thang|quy|nam|hd; trừ tuần, đều có phần gửi thư ở dv-bct-thang.js): soạn sẵn, sửa, duyệt, chép hoặc tải về. Dv.bct(el, S, dau) vẽ cả màn, dau là phần đầu trang do dv-tuan.js đưa sang.
   Màn hiện đúng nguyên văn khách nhận. Nút nào hiện do máy chủ quyết (bc.nut). Chưa duyệt thì không có nút chép, tải. */
Dv.bct = (() => {
  const MAU = ['t0', 't1', 't3'], luc = fmt.gio;
  const giay = (chu, TEN) => html`<article class="bct-giay">${chu.split('\n\n').map((k, i) => {
    const d = k.split('\n'), ds = d.slice(1);
    /* Mục có đầu dòng là danh sách; mục chỉ có một câu ngắn sau tên mục là chưa có gì */
    return i === 0 ? html`<div class="bct-ten"><h2>${d[0]}</h2><small class="mo">${ds.join(' ')}</small></div>` : ds.length && ds.every(x => x.startsWith('- ')) ? html`<section><h3>${d[0]}</h3><ul>${ds.map(x => html`<li>${x.slice(2)}</li>`)}</ul></section>` : TEN.has(d[0]) ? html`<section><h3>${d[0]}</h3><span class="mo">${ds.join(' ')}</span></section>` : html`<p>${k}</p>`;
  })}</article>`;
  const tai = (chu, ten) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + chu.replace(/\n/g, '\r\n')], { type: 'text/plain;charset=utf-8' })); a.download = ten; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); };
  const sua = (d, xong) => App.modal({
    tieuDe: 'Sửa bản gửi khách', rong: 'rong', nut: 'Lưu',
    than: html`${d.bc.tt === 2 ? html`<p class="nhac vang">${icon('canh')}<span>Bản này đã duyệt. Sửa xong phải duyệt lại, bản đã duyệt vẫn được giữ.</span></p>` : ''}
      <div class="bct-sua">${d.phan.map(p => html`<label>${p.ten}<textarea name="${p.khoa}" maxlength="${p.dai}" rows="${Math.min(8, Math.max(2, (d.bc.nd[p.khoa] || '').split('\n').length + 1))}" placeholder="${p.nhac}">${d.bc.nd[p.khoa] || ''}</textarea></label>`)}</div><p class="mo">Mục để trống thì không có trong bản gửi khách.</p>`,
    luu: async nd => { await api.post('/api/dv/bct/luu', { id: d.bc.id, so: d.bc.so, nd }); App.toast('Đã lưu'); xong(); },
  });

  return async (el, S, dau) => {
    const thang = S.ban === 'thang', tuan = S.ban === 'tuan', ky = { tuan: 'Tuần này', thang: 'Tháng này', quy: 'Quý này', nam: 'Năm này', hd: 'Hợp đồng này' }[S.ban];
    const d = await (thang ? api.get('/api/dv/bct/thang', S.thang ? { thang: S.thang } : {}) : tuan ? api.get('/api/dv/bct', S.ngay ? { ngay: S.ngay } : {}) : api.get('/api/dv/bct/ky', { loai: S.ban, ...(S.ky[S.ban] ? { ky: S.ky[S.ban] } : {}) }));
    if (d.cac_hd && !d.ky) { ve(el, html`${dau(d)}<div class="khoi bct-trong">${trong('Chưa có hợp đồng nào đang hiệu lực', 'Thêm hợp đồng, ghi ngày bắt đầu, ngày hết rồi chuyển sang Hiệu lực thì soạn được báo cáo cả hợp đồng.')}<a class="nut chinh" href="#hop-dong">${icon('phai')}Mở Hợp đồng</a></div>`); return d; }
    const b = d.bc, co = k => !!b && b.nut.includes(k), chep = b && b.tt === 2 && d.duyet, TEN = new Set(d.phan.map(p => p.ten));
    const nut = !b ? (d.soan ? html`<button type="button" class="nut chinh" data-bct="soan">${icon('sua')}Soạn báo cáo</button>` : '')
      : html`${co('lay_lai') ? html`<button type="button" class="nut" data-bct="lay-lai">${icon('lap')}Lấy lại số mới</button>` : ''}${co('sua') ? html`<button type="button" class="nut" data-bct="sua">${icon('sua')}Sửa</button>` : ''}${co('tra') ? html`<button type="button" class="nut" data-bct="tra">Trả sửa</button>` : ''}
        ${chep ? html`<button type="button" class="nut" data-bct="tai">${icon('tai')}Tải về</button><button type="button" class="nut chinh" data-bct="chep">${icon('chep')}Chép báo cáo</button>` : ''}${co('gui') ? html`<button type="button" class="nut chinh" data-bct="gui">${icon('len')}Gửi duyệt</button>` : ''}${co('duyet') ? html`<button type="button" class="nut chinh" data-bct="duyet">${icon('xong')}Duyệt</button>` : ''}`;
    const ai = b && (b.tt === 2 && d.duyet ? `${d.duyet.ten} duyệt ${luc(d.duyet.luc)}` : `${b.sua_boi ? App.tenNV(b.sua_boi) : 'CRM'} sửa ${luc(b.updated)}`);
    const thu = !tuan ? Dv.bctThu(d, b, chep ? d.duyet.chu : '') : { khoi: '', gan() {} };
    ve(el, html`${dau(d)}
      ${b ? html`<div class="bct-dau"><span class="dv-tt ${MAU[b.tt]}">${b.ten_tt}</span><small class="mo">${ai}</small><div class="nhom-nut">${nut}</div></div>` : ''}
      ${b?.tra ? html`<p class="nhac vang">${icon('sua')}<span><b>Cần sửa:</b> ${b.tra}</span></p>` : ''}
      ${b?.canh.length ? html`<div class="nhac vang">${icon('canh')}<div><b>Đọc lại trước khi duyệt</b><ul class="bct-canh">${b.canh.map(c => html`<li>${c}</li>`)}</ul></div></div>` : ''}
      ${b?.nhac ? html`<p class="nhac">${icon('dong_ho')}<span>${b.nhac}</span></p>` : ''}
      ${b?.tt === 1 && !co('duyet') ? html`<p class="mo">${co('tra') ? 'Bạn đã sửa bản này nên cần người khác duyệt.' : 'Đang chờ người có quyền duyệt.'}</p>` : ''}
      ${b ? giay(chep ? d.duyet.chu : b.chu, TEN) : html`<div class="khoi bct-trong">${trong(`${ky} chưa soạn bản gửi khách`, d.soan ? 'CRM lấy sẵn việc đã xong, bài đã đăng, chỉ số và việc sắp tới. Bạn đọc lại, sửa rồi gửi duyệt.' + (d.trich ? ` Việc và bài của tuần này trích từ báo cáo tháng ${+d.trich.slice(5)}.` : d.trich_cho ? ` Chưa có báo cáo tháng ${+d.trich_cho.slice(5)} đã duyệt nên việc đã xong, bài đã đăng sẽ để trống. Duyệt báo cáo tháng trước thì hai mục này tự có.` : '') : 'Người lập kế hoạch soạn thì bản sẽ hiện ở đây.')}${nut}</div>`}
      ${b ? html`<p class="mo">CRM không tự gửi cho khách.${b.tt === 2 ? '' : ' Duyệt xong mới chép, tải về được.'}${thang ? ' Tuần nằm giữa hai tháng thì tính vào tháng có ngày thứ Năm của tuần đó.' : tuan ? '' : ' Việc tính theo ngày xong. Cam kết hợp đồng chỉ gồm điều khoản đã bật cho khách xem, không có số tiền.'}</p>` : ''}${thu.khoi}
      ${d.cu.length || d.lich_su.length ? html`<details class="bct-cu"><summary>Bản đã duyệt và lịch sử</summary>${d.cu.length ? html`<ul class="dv-gon">${d.cu.map(c => html`<li data-lan="${c.lan}"><div><button type="button" class="dv-ten">Bản duyệt lần ${c.lan}</button><small class="mo">${c.ten}, ${luc(c.luc)}</small></div></li>`)}</ul>` : ''}
        <ul class="bct-ls">${d.lich_su.map(l => html`<li><small class="mo">${luc(l.luc)}</small> ${l.user_id ? App.tenNV(l.user_id) : 'Người đã nghỉ'}: ${l.viec}${l.nd ? `. ${l.nd}` : ''}</li>`)}</ul></details>` : ''}`);
    const gui = (n, duong, them, bao) => App.lam(n, async () => { try { await api.post('/api/dv/bct/' + duong, { id: b?.id, so: b?.so, ...them }); } finally { App.lamMoi(); } }, bao);
    const VIEC = {
      soan: n => gui(n, thang ? 'thang/soan' : tuan ? 'soan' : 'ky/soan', thang ? { thang: d.thang } : tuan ? { ngay: d.tu } : { loai: d.loai, ky: d.ky }, 'Đã soạn, đọc lại rồi sửa'),
      sua: () => sua(d, () => App.lamMoi()),
      'lay-lai': async n => { if (await App.hoi('Lấy lại số mới?', { nut: 'Lấy lại', nguy: true, giaiThich: `Chữ đã sửa ở các mục sẽ mất, trừ lời mở đầu và lời nhắn thêm.${b.tt === 2 ? ' Bản này phải duyệt lại.' : ''}` })) gui(n, 'lay-lai', {}, 'Đã lấy số mới'); },
      gui: n => gui(n, 'buoc', { viec: 'gui' }, 'Đã gửi duyệt'),
      tra: () => App.modal({ tieuDe: 'Trả lại để sửa', rong: 'nho', nut: 'Trả sửa', than: html`<label>Cần sửa gì<textarea name="nd" maxlength="1000" required></textarea></label>`, luu: async f => { await api.post('/api/dv/bct/buoc', { id: b.id, so: b.so, viec: 'tra', nd: f.nd }); App.toast('Đã trả sửa'); App.lamMoi(); } }),
      duyet: async n => { if (await App.hoi('Duyệt bản này?', { nut: 'Duyệt', giaiThich: b.canh.length ? `Bạn đã đọc lại: ${b.canh.join('. ')}.` : 'Duyệt xong thì chép hoặc tải về để gửi khách.' })) gui(n, 'buoc', { viec: 'duyet', da_xem: b.canh.length > 0 }, 'Đã duyệt'); },
      chep: () => App.chep(d.duyet.chu, 'Đã chép báo cáo'),
      tai: () => tai(d.duyet.chu, thang ? `bao-cao-thang-${d.thang}.txt` : tuan ? `bao-cao-tuan-${d.tu}.txt` : `bao-cao-${{ quy: 'quy', nam: 'nam', hd: 'hop-dong' }[d.loai]}-${d.ky}.txt`),
    };
    on(el, 'click', '[data-bct]', n => VIEC[n.dataset.bct](n));
    on(el, 'click', '[data-lan]', async n => { const r = await api.get('/api/dv/bct/ban', { id: b.id, lan: n.dataset.lan }); App.modal({ tieuDe: `Bản duyệt lần ${r.lan}`, rong: 'rong', than: html`<p class="mo bct-luc">${r.ten} duyệt ${luc(r.luc)}</p>${giay(r.chu, TEN)}` }); });
    thu.gan(el);
    return d;
  };
})();

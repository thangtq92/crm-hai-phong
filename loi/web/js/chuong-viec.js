'use strict';
/* Chuông thông báo, phần tải khi cần: hộp Xem việc và các hộp xử lý một việc. chuong.js gọi qua App.TB.xuLy và nút Xem việc */
(() => {
  const { goi, dat, di, LAM, VIEC } = App.TB;
  const hop = (tieuDe, ten, nut, truong, luu, bao) => App.modal({ tieuDe, rong: 'nho', nut, than: html`<p class="tb-hop-ten">${ten}</p>${truong}`, luu: async f => { await luu(f); App.toast(bao); } });
  /* Hộp viết dài: ô chữ cao, có nút chèn icon */
  const hopChu = (...t) => App.viecChung().then(c => { const d = hop(...t), i = $('textarea', d); c.oIcon(i); if (!camUng()) i.focus(); }, e => App.toast(e.message, 'loi'));
  const oChu = (nhan, goi = '', bat = true, dai = 300) => o(nhan, html`<textarea name="nd" maxlength="${dai}" rows="${dai > 300 ? 6 : 3}" placeholder="${goi}"></textarea>`, { bat });
  /* v: {id, ten, han, duyet, xong_khi, lui}; t: tin (nếu bấm từ chuông); sau() gọi khi đã xong */
  App.TB._xuLy = (nut, k, { v, t }, sau) => {
    const buoc = (viec, ly_do = '') => goi('viec/buoc', { id: v.id, viec, ly_do }), xong = async () => { if (t && !t.doc) dat(await goi('tb/doc', { id: t.id, xac_nhan: true })); App.demViec?.(); sau?.(); }, ten = v?.ten || t?.tieu;
    if (k === 'nhan' || k === 'duyet') return App.lam(nut, async () => { await buoc(k); await xong(); }, k === 'nhan' ? 'Đã nhận việc' : 'Đã duyệt, việc xong');
    if (k === 'lui_duoc' || k === 'lui_khong') return App.lam(nut, async () => { await goi('viec/lui-duyet', { id: v.lui.id, dong_y: k === 'lui_duoc' }); await xong(); }, k === 'lui_duoc' ? 'Đã lùi hạn' : 'Đã giữ hạn cũ');
    if (k === 'xong') return App.viecChung().then(c => c.ketQua({ ten, xong_khi: v.xong_khi, duyet: v.duyet, tieuDe: v.duyet ? 'Gửi duyệt việc này?' : '', nut: v.duyet ? 'Gửi duyệt' : '', bao: v.duyet ? 'Đã gửi duyệt' : 'Đã xong việc', gui: async r => { await goi('viec/buoc', { id: v.id, viec: k, ly_do: r.nd, anh: r.anh, link: r.link }); await xong(); } }), e => App.toast(e.message, 'loi'));
    if (k === 'tra') return hop('Trả lại để làm thêm', html`<b>${ten}</b>`, 'Trả lại', oChu('Cần sửa gì'), async f => { await buoc(k, f.nd); await xong(); }, 'Đã trả lại');
    if (k === 'hoi') return hopChu('Hỏi lại người giao', html`<b>${ten}</b>`, 'Gửi câu hỏi', oChu('Bạn cần hỏi gì', 'Ví dụ: lấy danh sách khách ở đâu?', true, 20000), async f => { await goi('tb/hoi', { ...(v ? { viec: v.id } : { tin: t.id }), nd: f.nd }); sau?.(); }, 'Đã gửi, người giao nhận được ngay');
    if (k === 'tra_loi') return hopChu('Trả lời', html`<b>${t.tieu}</b><small class="mo tb-hoi-nd">${t.nd}</small>`, 'Gửi', oChu('Câu trả lời', 'Viết dài bao nhiêu cũng được', true, 20000), async f => { await goi('tb/tra-loi', { id: t.hoi, nd: f.nd }); await xong(); }, 'Đã trả lời');
    if (k === 'lui') { const toi = congNgay(v.han < homNay() ? homNay() : v.han, 1); return hop('Xin lùi hạn', html`<b>${ten}</b><small class="mo">Hạn đang là ${fmt.ngay(v.han)}</small>`, 'Gửi', html`${o('Lùi tới ngày', oNgay('han', toi, { min: toi }), { bat: true })}${oChu('Lý do')}`, async f => { await goi('viec/lui', { viec: v.id, han: f.han, ly_do: f.nd }); sau?.(); }, 'Đã gửi, chờ người giao đồng ý'); }
  };

  const coLink = s => s.split(/(https?:\/\/[^\s"<>]+)/).map((c, i) => i % 2 ? html`<a href="${c}" target="_blank" rel="noopener noreferrer">${c.length > 60 ? c.slice(0, 57) + '…' : c}</a>` : c);
  /* Đọc đủ việc rồi mới nhận, báo xong, duyệt. t: tin có t.viec.id; sau() gọi khi việc vừa đổi */
  App.TB._xemViec = async (t, sau) => {
    const lay = () => goi('viec/mot?id=' + t.viec.id);
    let D; try { D = await lay(); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: D.viec.ten, than: html`<div class="tb-xem" data-xem-viec></div>` }), khung = $('[data-xem-viec]', d);
    const hien = () => {
      const v = D.viec, n = D.nhanh, lam = n?.lam || [], nd = D.mo_ta || D.buoc.filter(b => b.viec === 'giao').at(-1)?.nd, tu = v.giao?.id === v.ai?.id;
      ve(khung, html`<p class="tb-viec"><span class="tt ${VIEC[v.tt][1]}">${VIEC[v.tt][0]}</span>${v.uu ? html`<span class="tt chu-y">Ưu tiên</span>` : ''}<span class="${v.tre ? 'tre' : ''}">${v.tre ? 'Trễ hạn' : 'Hạn'} ${fmt.ngay(v.han)}</span></p>
        ${v.tra && v.tt < 2 ? html`<p class="nhac vang"><span><b>Cần sửa:</b> ${v.tra}</span></p>` : ''}${n?.lui ? html`<p class="nhac vang"><span><b>Xin lùi tới ${fmt.ngay(n.lui.han)}:</b> ${n.lui.nd}</span></p>` : ''}
        <dl>${nd ? html`<dt>Nội dung</dt><dd>${coLink(nd)}</dd>` : ''}<dt>Xong khi</dt><dd>${v.xong_khi}</dd><dt>Người giao</dt><dd>${tu ? 'Tự đề xuất' : v.giao?.ten || ''}</dd><dt>Phụ trách</dt><dd>${v.ai?.ten || ''}</dd>${v.phoi?.length ? html`<dt>Phối hợp</dt><dd>${v.phoi.map(i => i.ten).join(', ')}</dd>` : ''}${v.ph && v.tt < 2 ? html`<dt>Phản hồi trước</dt><dd>${v.ph.slice(11, 16)} ${fmt.ngay(v.ph)}</dd>` : ''}${D.tep?.length ? html`<dt>Kèm theo</dt><dd>${D.tep.length} ảnh hoặc link, mở phiếu để xem</dd>` : ''}${v.kq_ten ? html`<dt>Phục vụ</dt><dd>${v.kq_ten}</dd>` : ''}</dl>
        <div class="tb-lam">${lam.map((k, i) => html`<button type="button" class="nut ${i ? '' : 'chinh'}" data-lam="${k}">${k === 'xong' && v.duyet ? 'Gửi duyệt' : LAM[k]}</button>`)}<button type="button" class="nut phu" data-man>Mở phiếu việc</button></div>`);
    };
    hien();
    on(d, 'click', '[data-man]', () => { d.dong(); di(t.duong); });
    on(d, 'click', '[data-lam]', b => {
      const k = b.dataset.lam;
      if (k === 'nhan') return App.TB._xuLy(b, k, { v: D.nhanh, t }, async () => { sau?.(); try { D = await lay(); hien(); } catch { d.dong(); } }); /* nhận xong ở lại hộp, thấy ngay việc đã chuyển Đang làm */
      d.dong(); App.TB._xuLy(null, k, { v: D.nhanh, t }, sau);
    });
  };
})();

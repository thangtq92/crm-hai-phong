'use strict';
/* Bài học từ sự cố, một mục của Kho tri thức. DvBh.man(el, q, tab) vẽ cả màn, DvBh.viet(dat) mở hộp viết, dat điền sẵn.
   Nút nào hiện do máy chủ quyết (r.nut). */
const DvBh = (() => {
  const O = [['xay_ra', 'Chuyện gì xảy ra', 'Kể theo thứ tự thời gian, chỉ ghi điều chắc chắn'], ['anh_huong', 'Ảnh hưởng gì', 'Trễ mấy ngày, tốn bao nhiêu, khách phản ứng thế nào'], ['de_lot', 'Vì sao quy trình để lọt', 'Bước nào thiếu, bước nào không ai kiểm'], ['doi_gi', 'Đổi gì để không lặp lại', 'Một thay đổi làm được, kiểm được']];
  const tt = r => r.tt === 0 ? html`<span class="mk-tt cam">Chờ duyệt</span>` : r.tt === 1 ? html`<span class="mk-tt cam">Cần sửa</span>` : r.doi ? html`<span class="mk-tt la">Đã đổi quy trình</span>` : r.hoi_ngay <= homNay() ? html`<span class="mk-tt xanh">Đang hỏi lại</span>` : html`<span class="mk-tt xam">Chưa đổi</span>`;
  const nhacTen = ds => `Bài đang có tên người: ${ds.join(', ')}. Bài học nói về quy trình, nên bỏ tên ra.`;
  const chu = (name, nhan, them = {}) => o(nhan, html`<textarea name="${name}" rows="3" maxlength="1000"></textarea>`, them);

  const man = async (el, q, tab) => {
    const L = { q: '', loc: q.loc || '', tg: DvKy.doc('bai-hoc', q), trang: 1, moi_trang: soDong() };
    ve(el, html`<div class="dau"><h1>Kho tri thức</h1>${App.co('ghi') ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-viet>${icon('them')}Viết bài học</button></div>` : ''}</div>
      <div class="tab gach" role="group" aria-label="Phần" data-tab></div><div data-o></div>
      <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm trong bài học" aria-label="Tìm" enterkeyhint="search">${DvKy.o('bai-hoc', L.tg)}</div>${DvKy.dong('bai-hoc')}<div class="bang the" data-bang></div>`);
    const bang = $('[data-bang]', el);
    const tai = async () => {
      const d = await App.nap(bang, () => api.get('/api/dv/tri/bh', L)), s = d.so; DvKy.cap(el, 'bai-hoc', L.tg, 'ngày viết bài');
      ve($('[data-tab]', el), html`${tab('bh', d.kho)}`);
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: L.loc, nhan: 'Tình trạng', ds: [{ khoa: 'da', ten: 'Đã đổi quy trình', so: s.da, icon: 'xong', mau: 'la', phu: `trên ${s.duyet} bài đã duyệt` }, { khoa: 'chua', ten: 'Chưa đổi', so: s.chua, icon: 'lap', mau: 'xanh', phu: 'bài đã duyệt' },
        { khoa: 'hoi', ten: 'Tới ngày hỏi lại', so: s.hoi, icon: 'dong_ho', mau: s.hoi ? 'cam' : 'xam', phu: App.co('tri_sua') ? 'cả dự án' : 'hỏi bạn' }, { khoa: 'cho', ten: 'Chờ duyệt', so: s.cho, icon: 'viec', mau: s.cho ? 'cam' : 'xam', phu: App.co('tri_sua') ? 'gồm bài cần sửa' : 'bài của bạn' }] }));
      veEm(bang, html`${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang"><thead><tr><th>Chuyện đã xảy ra</th><th>Đổi gì</th><th>Người nhận việc đổi</th><th>Hỏi lại</th><th>Trạng thái</th></tr></thead><tbody>${d.ds.map(r => html`<tr data-mo="${r.id}"><td class="dau-the"><button type="button" class="dv-ten">${r.ten}</button></td><td data-nhan="Đổi gì"><span class="mk-2dong">${r.doi_gi}</span></td>
        <td data-nhan="Người nhận" class="${r.tt < 2 ? 'bo-dd' : ''}">${r.tt < 2 ? html`<span class="mo">Chọn lúc duyệt</span>` : Mk.nguoi(r.doi_id)}</td><td data-nhan="Hỏi lại" class="${r.tt < 2 || r.doi ? 'bo-dd' : ''}">${r.tt < 2 ? '' : r.doi ? html`<span class="mo">Xong ${fmt.ngay(r.doi_luc)}</span>` : html`<span class="${r.toi_han ? 'qua-han' : ''}">${fmt.ngay(r.hoi_ngay)}</span>`}</td><td data-nhan="Trạng thái">${tt(r)}</td></tr>`)}</tbody></table>`
        : trong(L.q || L.loc || L.tg ? 'Không có bài nào khớp' : 'Chưa có bài học nào', L.q || L.loc || L.tg ? '' : 'Có chuyện lỡ thì viết lại bốn ô, để lần sau quy trình chặn được.')}`);
    };
    const dat = o2 => { Object.assign(L, { trang: 1 }, o2); return tai(); };
    on(el, 'click', '[data-phan]', b => App.diToi('tri-thuc', { tab: b.dataset.phan }));
    on(el, 'click', '[data-loc]', b => dat({ loc: L.loc === b.dataset.loc ? '' : b.dataset.loc }));
    on(el, 'change', '[name=tg]', s => dat({ tg: s.value }));
    on(el, 'input', '.loc [name=q]', tre(i => dat({ q: $('.loc [name=q]', el).value.trim() })));
    on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
    on(el, 'change', '.phan-trang [name=moi]', s => dat({ moi_trang: +s.value }));
    on(el, 'click', '[data-viet]', () => viet());
    on(el, 'click', '[data-mo]', r => mo(+r.dataset.mo));
    await tai();
  };

  const chiTiet = r => {
    const co = v => r.nut.includes(v), n = (v, ten, i, chinh) => co(v) ? html`<button type="button" class="nut ${chinh ? 'chinh' : ''}" data-lam="${v}">${icon(i)}${ten}</button>` : '';
    return html`<div class="dv-viec">${tt(r)}</div>
      ${co('chua_doi') ? html`<p class="nhac">${icon('dong_ho')}<span>Quy trình đã đổi như bài học này chưa?</span></p>` : ''}
      ${r.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>Cần sửa:</b> ${r.tra}</span></p>` : ''}${r.co_ten?.length ? html`<p class="nhac vang">${icon('canh')}<span>${nhacTen(r.co_ten)}</span></p>` : ''}
      <div class="dv-viec">${n('duyet', 'Duyệt', 'xong', true)}${n('tra', 'Trả lại', 'lui')}${n('da_doi', 'Đã đổi', 'xong', co('chua_doi'))}${n('chua_doi', 'Chưa đổi', 'dong_ho')}${n('sua', 'Sửa', 'sua', r.tt === 1)}${n('giao', 'Đổi người nhận', 'nguoi')}${n('bo', 'Bỏ', 'xoa')}${n('bo_kho', 'Bỏ khỏi kho', 'xoa')}</div>
      ${O.map(([k, ten]) => html`<h3>${ten}</h3><p class="xuong">${r[k]}</p>`)}
      ${r.tt === 2 ? html`<dl class="dv-tin"><div><dt>Người nhận việc đổi</dt><dd>${Mk.nguoi(r.doi_id)}</dd></div>${r.doi ? html`<div><dt>Đã đổi ngày</dt><dd>${fmt.ngay(r.doi_luc)}</dd></div>` : html`<div><dt>Hỏi lại ngày</dt><dd>${fmt.ngay(r.hoi_ngay)}${r.lan_chua ? html`<small class="mo">Đã trả lời chưa đổi ${r.lan_chua} lần</small>` : ''}</dd></div>`}</dl>` : ''}
      ${r.doi_nd ? html`<h3>Đã đổi thế nào</h3><p class="xuong">${r.doi_nd}</p>` : ''}
      ${r.lich_su ? html`<h3>Lịch sử</h3><ul class="dv-ls">${r.lich_su.map(b => html`<li>${ddNV(b.user_id)}<div><p><b>${App.tenNV(b.user_id)}</b> ${b.viec}<small class="mo">${fmt.gio(b.luc)}</small></p>${b.nd ? html`<p class="xuong">${b.nd}</p>` : ''}</div></li>`)}</ul>` : ''}`;
  };

  const mo = id => Mk.ngan('/api/dv/tri/bh/mot', id, chiTiet, (d, r, lai) => {
    const goi = (duong, b) => api.post('/api/dv/tri/bh/' + duong, { id, ...b });
    const hop = (tieuDe, nut, than, luu) => App.modal({ tieuDe, rong: 'nho', nut, than: html`<div class="luoi mot">${than}</div>`, luu: async f => { App.toast(await luu(f) || 'Đã lưu'); await lai(); } });
    const oNguoi = () => o('Người nhận việc đổi', chon('doi_id', r().nguoi_doi.map(i => [i, App.tenNV(i)]), r().doi_id || '', { rong: 'Chọn người' }), { bat: true, goi: 'Người đi đổi quy trình, không phải người gây ra chuyện' });
    const LAM = {
      duyet: () => hop('Duyệt bài học', 'Duyệt, đưa vào kho', html`${r().co_ten?.length ? html`<p class="nhac vang">${icon('canh')}<span>${nhacTen(r().co_ten)}</span></p>` : ''}${oNguoi()}<p class="mo">Duyệt xong cả đội đọc được. CRM hỏi người nhận sau 30 ngày: đã đổi chưa.</p>`, async f => { const k = await goi('duyet', { doi_id: f.doi_id, updated: r().updated }); return `Đã vào Kho tri thức. Hỏi lại ngày ${fmt.ngay(k.hoi_ngay)}`; }),
      tra: () => hop('Trả lại để sửa', 'Trả lại', chu('nd', 'Cần sửa gì', { bat: true }), async f => { await goi('tra', f); return 'Đã trả lại người viết'; }),
      da_doi: () => hop('Đã đổi quy trình', 'Lưu', chu('nd', 'Đã đổi thế nào', { bat: true }), async f => { await goi('tra-loi', { doi: true, nd: f.nd }); }),
      chua_doi: () => hop('Chưa đổi', 'Hẹn hỏi lại', chu('nd', 'Đang vướng gì', { goi: 'Không bắt buộc' }), async f => { const k = await goi('tra-loi', { doi: false, nd: f.nd }); return `CRM hỏi lại ngày ${fmt.ngay(k.hoi_ngay)}`; }),
      giao: () => hop('Đổi người nhận', 'Lưu', oNguoi(), async f => { await goi('giao', { doi_id: f.doi_id }); }),
      sua: () => viet(r(), lai),
      bo_kho: () => Mk.boMuc(r().ten, '/api/dv/tri/bo', r().tri_id, 'Bài học rời Kho tri thức, CRM thôi hỏi lại và thôi đếm bài này.', async () => { d.dong(); await App.lamMoi(); }),
      bo: () => Mk.boMuc(r().ten, '/api/dv/tri/bh/bo', id, 'Bài học này không còn hiện với ai.', async () => { d.dong(); await App.lamMoi(); }),
    };
    on(d, 'click', '[data-lam]', b => LAM[b.dataset.lam]());
  });

  const viet = (x = {}, sau = () => App.lamMoi()) => {
    const ma = Dv.maMoi();
    App.modal({ tieuDe: x.id ? 'Sửa bài học' : 'Viết bài học', nut: 'Gửi duyệt', than: html`<div class="luoi mot"><p class="nhac">${icon('canh')}<span><b>Đừng ghi tên ai vào bốn ô.</b> Bài học nói về quy trình, không nói về người.</span></p>
      ${O.map(([k, ten, goi]) => o(ten, html`<textarea name="${k}" rows="3" maxlength="1000">${x[k] || ''}</textarea>`, { bat: true, goi }))}</div>`,
      luu: async f => { const k = await Dv.khiLech(api.post('/api/dv/tri/bh', { ...f, ...(x.id ? { id: x.id, updated: x.updated } : { ma_gui: ma }) }), sau); App.toast(k.co_ten.length ? 'Đã gửi duyệt. ' + nhacTen(k.co_ten) : 'Đã gửi duyệt'); await sau(); } });
  };
  return { man, viet, mo };
})();

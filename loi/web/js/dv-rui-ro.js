'use strict';
/* Rủi ro và vấn đề: ma trận khả năng x ảnh hưởng, người xử lý, hạn, cách xử lý */
(() => {
  const TT = ['Chưa xử lý', 'Đang xử lý', 'Đã xong'], MAU = ['xam', 'cam', 'la'], KHA = ['Rất hiếm', 'Hiếm', 'Có thể', 'Dễ xảy ra', 'Gần như chắc'], ANH = ['Rất nhẹ', 'Nhẹ', 'Vừa', 'Nặng', 'Rất nặng'], CAO = { cao: 'Cao', vua: 'Vừa', thap: 'Thấp' };
  const mucO = n => n >= 15 ? 'cao' : n >= 8 ? 'vua' : 'thap', diem = r => html`<span class="mk-diem ${r.cao}" title="${r.loai === 'vd' ? 'Đã xảy ra' : KHA[r.kha - 1]}, ảnh hưởng ${ANH[r.anh - 1].toLowerCase()}"><b class="so">${r.diem}</b>${CAO[r.cao]}</span>`, loai = r => html`<em class="mk-co ${r.loai === 'vd' ? 'do' : 'xam'}">${r.loai === 'vd' ? 'Đã xảy ra' : 'Rủi ro'}</em>`, tt = r => html`<span class="mk-tt ${MAU[r.tt]}">${TT[r.tt]}</span>`;
  App.page('rui-ro', {
    ten: 'Rủi ro và vấn đề', tenMenu: 'Rủi ro', icon: 'canh',
    async render(el, q) {
      const L = { q: '', loai: '', tt: q.tt || 'mo', kha: '', anh: '', tg: DvKy.doc('rui-ro', q), trang: 1, moi_trang: soDong() }; let d;
      ve(el, html`<div class="dau"><h1>Rủi ro và vấn đề</h1>${App.co('ghi') ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-them>${icon('them')}Ghi rủi ro, vấn đề</button></div>` : ''}</div><div data-o></div><div class="mk-rr"><div data-mt></div><div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm" aria-label="Tìm" enterkeyhint="search">${DvKy.o('rui-ro', L.tg)}${chon('loai', [['rr', 'Rủi ro'], ['vd', 'Vấn đề đã xảy ra']], '', { rong: 'Cả hai loại', nhan: 'Loại' })}<span data-o-loc></span></div>${DvKy.dong('rui-ro')}<div class="bang the" data-ds></div></div></div>`);
      const noi = $('[data-ds]', el);
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/rr', L)); const s = d.so; DvKy.cap(el, 'rui-ro', L.tg, 'hạn xử lý');
        veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Tình trạng', ds: [{ khoa: 'mo', ten: 'Đang mở', so: s.mo, icon: 'viec', mau: 'xanh', phu: `${s.rr} rủi ro, ${s.vd} vấn đề` }, { khoa: 'cao', ten: 'Mức cao', so: s.cao, icon: 'canh', mau: s.cao ? 'do' : 'xam', phu: 'từ 15 điểm' }, { khoa: 'tre', ten: 'Quá hạn xử lý', so: s.tre, icon: 'dong_ho', mau: s.tre ? 'cam' : 'xam', phu: s.tre ? 'cần xử lý trước' : 'không có' }, ...(s.den > s.tre || L.tt === 'den' ? [{ khoa: 'den', ten: 'Tới hạn', so: s.den, icon: 'dong_ho', mau: s.den ? 'cam' : 'xam', phu: 'quá hạn và hạn hôm nay' }] : []), { khoa: 2, ten: 'Đã xong', so: s.xong, icon: 'xong', mau: 'la', phu: 'đã xử lý' }] }));
        ve($('[data-mt]', el), Tam.the({ icon: 'cot', ten: 'Mức rủi ro', phu: 'đang mở' }, html`<div class="mk-mt"><span class="mk-mt-y">Khả năng xảy ra</span><div>${[5, 4, 3, 2, 1].map(k => html`<small>${KHA[k - 1]}</small>${[1, 2, 3, 4, 5].map(a => { const n = d.o[`${k}-${a}`] || 0, bat = +L.kha === k && +L.anh === a; return html`<button type="button" class="${mucO(k * a)}" data-o-mt="${k}-${a}" aria-pressed="${String(bat)}" ${n || bat ? '' : 'disabled'} aria-label="${KHA[k - 1]}, ${ANH[a - 1].toLowerCase()}: ${n} mục">${n || ''}</button>`; })}`)}<span></span>${ANH.map(t => html`<small>${t}</small>`)}</div><span class="mk-mt-x">Mức ảnh hưởng</span></div>`));
        ve($('[data-o-loc]', el), L.kha ? html`<button type="button" class="nut" data-bo-o>${KHA[L.kha - 1]}, ${ANH[L.anh - 1].toLowerCase()} ${icon('dong')}</button>` : '');
        veEm(noi, html`${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang"><thead><tr><th>Rủi ro, vấn đề</th><th>Mức</th><th>Người xử lý</th><th>Hạn</th><th>Trạng thái</th></tr></thead><tbody>${d.ds.map(r => html`<tr data-mo="${r.id}"><td class="dau-the"><button type="button" class="dv-ten">${r.ten}</button><span class="dv-dau">${loai(r)}</span>${r.cach ? html`<small class="mo mk-2dong">${r.cach}</small>` : html`<small class="dv-tra">Chưa có cách xử lý</small>`}</td><td data-nhan="Mức">${diem(r)}</td><td data-nhan="Người xử lý">${Mk.nguoi(r.xl_id)}</td><td data-nhan="Hạn">${r.han ? html`<span class="${r.tre ? 'qua-han' : ''}">${fmt.ngay(r.han)}${r.tt < 2 ? html`<small>${hanChu(r.han)}</small>` : ''}</span>` : html`<span class="mo">Chưa có</span>`}</td><td data-nhan="Trạng thái">${tt(r)}</td></tr>`)}</tbody></table>`
          : trong(L.q || L.loai || L.kha || L.tg || L.tt !== 'mo' ? 'Không có mục nào khớp' : 'Chưa ghi rủi ro nào', 'Ghi sớm chuyện có thể làm trễ dự án, kèm người xử lý và hạn.')}`);
      };
      const dat = Mk.ganLoc(el, L, tai);
      on(el, 'click', '[data-o-mt]', b => { const [k, a] = b.dataset.oMt.split('-'), bat = b.getAttribute('aria-pressed') === 'true'; dat(bat ? { kha: '', anh: '' } : { kha: k, anh: a, tt: 'mo' }); });
      on(el, 'click', '[data-bo-o]', () => dat({ kha: '', anh: '' }));
      on(el, 'click', '[data-them]', () => sua());
      on(el, 'click', '[data-mo]', r => mo(+r.dataset.mo));
      await tai();
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#rui-ro'); mo(+q.mo); });
    },
  });

  const chiTiet = r => html`<div class="dv-viec">${loai(r)}${diem(r)}${tt(r)}</div>
    ${r.sua ? html`<div class="dv-viec">${r.tt === 0 ? html`<button type="button" class="nut chinh" data-tt="1">Bắt đầu xử lý</button>` : ''}${r.tt < 2 ? html`<button type="button" class="nut ${r.tt === 1 ? 'chinh' : ''}" data-xong>${icon('xong')}Đã xử lý xong</button>` : html`<button type="button" class="nut" data-tt="1">Mở lại</button>`}${r.loai === 'rr' && r.tt < 2 ? html`<button type="button" class="nut" data-xay-ra>${icon('canh')}Đã xảy ra</button>` : ''}${r.loai === 'vd' && App.duocVao('tri-thuc') ? html`<button type="button" class="nut" data-bai-hoc>${icon('viec')}Viết bài học</button>` : ''}<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>${App.co('hm_giao') ? html`<button type="button" class="nut-icon" data-bo aria-label="Bỏ mục này" title="Bỏ">${icon('xoa')}</button>` : ''}</div>` : ''}
    <dl class="dv-tin"><div><dt>Người xử lý</dt><dd>${Mk.nguoi(r.xl_id)}</dd></div><div><dt>Hạn</dt><dd class="${r.tre ? 'qua-han' : ''}">${r.han ? fmt.ngay(r.han) : 'Chưa có'}</dd></div><div><dt>Khả năng</dt><dd>${r.loai === 'vd' ? 'Đã xảy ra' : KHA[r.kha - 1]}</dd></div><div><dt>Ảnh hưởng</dt><dd>${ANH[r.anh - 1]}</dd></div>${r.cd ? html`<div><dt>Chiến dịch</dt><dd>${r.cd}</dd></div>` : ''}</dl>
    ${r.mo_ta ? html`<h3>Mô tả</h3><p class="xuong">${r.mo_ta}</p>` : ''}<h3>Cách xử lý</h3><p class="xuong ${r.cach ? '' : 'mo'}">${r.cach || 'Chưa ghi.'}</p>${r.kq ? html`<h3>Kết quả</h3><p class="xuong">${r.kq}</p>` : ''}${Mk.lichSu(r.lich_su)}`;
  const mo = id => Mk.ngan('/api/dv/rr/mot', id, chiTiet, (d, r, lai) => {
    Mk.ganGhi(d, 'rr', id, lai);
    on(d, 'click', '[data-tt]', b => App.lam(b, async () => { await api.post('/api/dv/rr/tt', { id, tt: +b.dataset.tt }); await lai(); }, 'Đã lưu'));
    on(d, 'click', '[data-xong]', () => App.modal({ tieuDe: 'Đã xử lý xong', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot">${o('Đã xử lý thế nào', html`<textarea name="kq" rows="3" maxlength="1000"></textarea>`, { bat: true })}</div>`, luu: async f => { await api.post('/api/dv/rr/tt', { id, tt: 2, kq: f.kq }); App.toast('Đã lưu'); await lai(); } }));
    on(d, 'click', '[data-xay-ra]', async () => { if (await App.hoi('Chuyện này đã xảy ra?', { nut: 'Chuyển thành vấn đề', giaiThich: 'Mục này chuyển từ rủi ro sang vấn đề và tính mức cao hơn.' })) await App.lam(null, async () => { const { loai: _, ...x } = r(); await api.post('/api/dv/rr', { ...x, loai: 'vd' }); await lai(); }, 'Đã chuyển'); });
    on(d, 'click', '[data-sua]', () => sua(r(), lai));
    on(d, 'click', '[data-bai-hoc]', () => DvBh.viet({ xay_ra: r().ten }));
    on(d, 'click', '[data-bo]', () => Mk.boMuc(r().ten, '/api/dv/rr/bo', id, 'Mục này không còn hiện. Đã xử lý xong thì bấm Đã xử lý xong, đừng bỏ.', async () => { d.dong(); await App.lamMoi(); }, r().updated));
  });

  const sua = async (r = null, sau = () => App.lamMoi()) => {
    const ql = App.co('hm_giao'), c = ql ? await api.get('/api/dv/cd/chon').catch(() => ({ ds: [] })) : { ds: [] }, x = r || { loai: 'rr', kha: 3, anh: 3 }, ma = Dv.maMoi();
    const cds = x.cd_id && !c.ds.some(m => m.id === x.cd_id) ? [{ id: x.cd_id, ten: x.cd || 'Đang chọn' }, ...c.ds] : c.ds;
    App.modal({ tieuDe: r ? 'Sửa' : 'Ghi rủi ro, vấn đề', nut: 'Lưu', than: html`<div class="luoi">${o('Loại', chon('loai', [['rr', 'Rủi ro: có thể xảy ra'], ['vd', 'Vấn đề: đã xảy ra']], x.loai), { ca: true })}${o('Chuyện gì', html`<input name="ten" maxlength="200" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}
      ${o('Khả năng xảy ra', chon('kha', KHA.map((t, i) => [i + 1, `${i + 1}. ${t}`]), x.kha))}${o('Mức ảnh hưởng', chon('anh', ANH.map((t, i) => [i + 1, `${i + 1}. ${t}`]), x.anh))}${o('Cách xử lý', html`<textarea name="cach" rows="3" maxlength="2000">${x.cach || ''}</textarea>`, { ca: true, goi: 'Làm gì để không xảy ra, hoặc xảy ra rồi thì gỡ thế nào' })}
      ${ql ? o('Người xử lý', chon('xl_id', Mk.dsNguoi(x.xl_id), x.xl_id || '', { rong: 'Chưa giao' })) : r ? '' : html`<label class="kiem ca"><input type="checkbox" name="xl_id"><span>Tôi sẽ xử lý</span></label>`}${o('Hạn xử lý', oNgay('han', x.han))}${ql && cds.length ? o('Chiến dịch', chon('cd_id', cds.map(m => [m.id, m.ten]), x.cd_id || '', { rong: 'Cả dự án' })) : ''}
      ${o('Mô tả thêm', html`<textarea name="mo_ta" rows="2" maxlength="2000">${x.mo_ta || ''}</textarea>`, { ca: true })}</div>`,
      mo: d => { const an = () => { $('[name=kha]', d).closest('.o').hidden = $('[name=loai]', d).value === 'vd'; }; an(); on(d, 'change', '[name=loai]', an); },
      luu: async f => { if (!ql) f.xl_id = r ? r.xl_id : f.xl_id ? App.me.id : ''; await api.post('/api/dv/rr', { ...f, ...(r ? { id: r.id, updated: r.updated } : { ma_gui: ma }) }); App.toast('Đã lưu'); await sau(); } });
  };
})();

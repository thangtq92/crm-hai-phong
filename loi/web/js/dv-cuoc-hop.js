'use strict';
/* Cuộc họp: biên bản, quyết định, việc sau họp tạo thẳng thành hạng mục của kế hoạch */
(() => {
  const dong = s => s.split('\n').map(x => x.replace(/^\s*[-•*]\s*/, '').trim()).filter(Boolean);
  const the = (h, sua) => { const xong = h.viec.filter(v => v.tt === 3).length; return html`<article class="tm-the mk-hop"><div class="mk-hop-ngay"><b class="so">${h.ngay.slice(8)}</b><small>Tháng ${+h.ngay.slice(5, 7)}</small>${h.gio ? html`<span class="so">${h.gio}</span>` : ''}</div><div>
    <header><h2>${h.ten}</h2>${h.link ? html`<a class="nut mk-nho" href="${h.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Tài liệu</a>` : ''}${sua ? html`<button type="button" class="nut-icon" data-viec="${h.id}" aria-label="Thao tác với ${h.ten}">${icon('ba_cham')}</button>` : ''}</header>${h.du ? html`<p class="mo">Dự họp: ${h.du}</p>` : ''}
    <div class="mk-hop-2">${h.quyet ? html`<section><h3>Đã quyết</h3><ul class="mk-quyet">${dong(h.quyet).map(x => html`<li>${icon('xong')}<span>${x}</span></li>`)}</ul></section>` : ''}
    <section><h3>Việc sau họp ${h.viec.length ? html`<small class="mo so">${xong}/${h.viec.length} xong</small>` : ''}</h3>${h.viec.length ? html`<ul class="dv-gon">${h.viec.map(v => html`<li data-hm="${v.id}"><div><button type="button" class="dv-ten">${v.ten}</button><small class="${v.tre ? 'qua-han' : 'mo'}">${v.lam_id ? App.tenNV(v.lam_id) : v.lam_ngoai || 'Chưa giao'}${v.han ? `, hạn ${Mk.ngay(v.han)}` : ''}</small></div><span>${Dv.nhan(v)}</span></li>`)}</ul>` : html`<p class="mo">Chưa có việc nào.</p>`}${sua ? html`<button type="button" class="nut mk-nho" data-them-viec="${h.id}">${icon('them')}Thêm việc</button>` : ''}</section></div>
    ${h.nd ? html`<details><summary>Biên bản</summary><p class="xuong">${h.nd}</p></details>` : ''}</div></article>`; };
  App.page('cuoc-hop', {
    ten: 'Cuộc họp', icon: 'nguoi', quyen: ['cuoc-hop'],
    async render(el, q) {
      const L = { q: '', tg: DvKy.doc('cuoc-hop', q), trang: 1, moi_trang: 10 }; let d;
      ve(el, html`<div class="dau"><h1>Cuộc họp</h1>${App.co('hm_giao') ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-them>${icon('them')}Ghi biên bản</button></div>` : ''}</div><div data-o></div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm cuộc họp" aria-label="Tìm" enterkeyhint="search">${DvKy.o('cuoc-hop', L.tg)}</div>${DvKy.dong('cuoc-hop')}<div data-ds></div>`);
      const noi = $('[data-ds]', el), tim = b => d.ds.find(h => h.id === +b);
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/hop', L)); const s = d.so; DvKy.cap(el, 'cuoc-hop', L.tg, 'ngày họp');
        veEm($('[data-o]', el), s.tat_ca ? Tam.nhom({ nhan: 'Cuộc họp', ds: [{ ten: 'Cuộc họp', so: s.tat_ca, icon: 'nguoi', mau: 'xanh', phu: `${s.thang} trong tháng này` }, { ten: 'Việc sau họp', so: s.viec, icon: 'viec', mau: 'tim', phu: `${s.viec - s.viec_mo} đã xong` }, { ten: 'Còn mở', so: s.viec_mo, icon: 'dong_ho', mau: s.viec_mo ? 'cam' : 'xam', phu: 'chưa xong' }, { ten: 'Trễ hạn', so: s.viec_tre, icon: 'canh', mau: s.viec_tre ? 'do' : 'xam', phu: s.viec_tre ? 'cần thúc' : 'không có' }] }) : '');
        veEm(noi, d.ds.length ? html`${d.tong > 10 ? phanTrang({ ...d, coTrang: [10, 20, 50] }) : ''}<div class="mk-hops">${d.ds.map(h => the(h, d.sua))}</div>` : trong(L.q || L.tg ? 'Không có cuộc họp nào khớp' : 'Chưa có biên bản nào', L.q || L.tg ? '' : 'Ghi điều đã quyết và việc phải làm, việc sẽ vào thẳng Kế hoạch.'));
      };
      Mk.ganLoc(el, L, tai);
      on(el, 'click', '[data-them]', () => sua());
      on(el, 'click', '[data-hm]', b => App.moHangMuc(+b.dataset.hm));
      on(el, 'click', '[data-them-viec]', b => { const h = tim(b.dataset.themViec); App.modal({ tieuDe: 'Thêm việc sau họp', nut: 'Thêm việc', than: html`<p class="mo">${h.ten}</p>${khungViec()}`, mo: ganViec, luu: async (f, hop) => { const r = await api.post('/api/dv/hop/viec', { id: h.id, viec: docViec(hop) }); App.toast(`Đã thêm ${r.so} hạng mục vào kế hoạch`); await App.lamMoi(); } }); });
      on(el, 'click', '[data-viec]', b => { const h = tim(b.dataset.viec); App.menu(b, [{ ten: 'Sửa biên bản', icon: 'sua', lam: () => sua(h) }, { ten: 'Bỏ biên bản', icon: 'xoa', do: true, lam: () => Mk.boMuc(h.ten, '/api/dv/hop/bo', h.id, 'Hạng mục đã tạo từ cuộc họp vẫn còn trong kế hoạch.', () => App.lamMoi(), h.updated) }]); });
      await tai();
    },
  });

  const dongViec = () => html`<div class="mk-sua-viec"><input data-v="ten" maxlength="160" autocomplete="off" placeholder="Việc phải làm" aria-label="Việc phải làm">${new An(String(chon('', Mk.dsNguoi(), '', { rong: 'Chưa giao', nhan: 'Người làm' })).replace('name=""', 'data-v="lam_id"'))}<input type="date" data-v="han" aria-label="Hạn"><button type="button" class="nut-icon" data-bo-viec aria-label="Bỏ dòng này">${icon('dong')}</button></div>`;
  const khungViec = () => html`<div class="mk-viecs" data-viecs><div>${dongViec()}</div><button type="button" class="nut mk-nho" data-dong-viec>${icon('them')}Thêm dòng</button><small class="mo">Mỗi việc thành một hạng mục trong Kế hoạch. Người được giao nhận phiếu giao việc ngay, nên đặt luôn hạn.</small></div>`;
  const docViec = d => $$('.mk-sua-viec', d).map(r => Object.fromEntries($$('[data-v]', r).map(i => [i.dataset.v, i.value.trim()]))).filter(v => v.ten);
  const ganViec = d => { on(d, 'click', '[data-dong-viec]', () => { const t = document.createElement('div'); ve(t, dongViec()); $('[data-viecs] > div', d).append(t.firstElementChild); $$('.mk-sua-viec', d).at(-1).querySelector('input').focus(); }); on(d, 'click', '[data-bo-viec]', b => b.closest('.mk-sua-viec').remove()); };
  const sua = (h = null) => {
    const x = h || { ngay: homNay() }, ma = Dv.maMoi();
    App.modal({ tieuDe: h ? 'Sửa biên bản' : 'Ghi biên bản họp', nut: h ? 'Lưu' : 'Lưu biên bản', than: html`<div class="luoi">${o('Tên cuộc họp', html`<input name="ten" maxlength="160" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}${o('Ngày họp', oNgay('ngay', x.ngay), { bat: true })}${o('Giờ', html`<input type="time" name="gio" value="${x.gio || ''}">`)}${o('Người dự', html`<input name="du" maxlength="500" autocomplete="off" value="${x.du || ''}">`, { ca: true })}
      ${o('Đã quyết những gì', html`<textarea name="quyet" rows="3" maxlength="4000">${x.quyet || ''}</textarea>`, { ca: true, goi: 'Mỗi quyết định một dòng' })}${o('Biên bản', html`<textarea name="nd" rows="4" maxlength="10000">${x.nd || ''}</textarea>`, { ca: true })}${o('Link tài liệu', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.link || ''}">`, { ca: true })}</div>${h ? '' : html`<b class="mk-nhan">Việc sau họp</b>${khungViec()}`}`,
      mo: ganViec, luu: async (f, d) => { const r = await api.post('/api/dv/hop', { ...f, ...(h ? { id: h.id, updated: h.updated } : { ma_gui: ma, viec: docViec(d) }) }); App.toast(r.so_viec ? `Đã lưu, thêm ${r.so_viec} hạng mục vào kế hoạch` : 'Đã lưu'); await App.lamMoi(); } });
  };
})();

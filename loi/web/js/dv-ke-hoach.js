'use strict';
/* Kế hoạch và hạng mục: lọc theo giai đoạn, người, trạng thái; thêm, sửa, giao người làm; sửa giai đoạn */
(() => {
  const TRONG = { q: '', gd: '', tt: '', lam: '', nhom: '', trang: 1 }, L = { ...TRONG };
  App.page('ke-hoach', {
    ten: 'Kế hoạch và hạng mục', tenMenu: 'Kế hoạch', icon: 'cot',
    async render(el, q) {
      if (['gd', 'tt', 'lam', 'nhom'].some(k => k in q)) { Object.assign(L, TRONG, Object.fromEntries(['gd', 'tt', 'lam', 'nhom'].map(k => [k, q[k] || '']))); }
      let d, moi = soDong(), luot = 0; const dt = dienThoai(), giao = App.co('hm_giao');
      ve(el, html`<div class="dau"><h1>Kế hoạch và hạng mục</h1>${giao ? html`<div class="nhom-nut"><button type="button" class="nut" data-gd>${icon('lich')}Giai đoạn</button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm hạng mục</button></div>` : ''}</div>
        <div data-tt></div><div class="loc dv-loc"><input type="search" name="q" value="${L.q}" placeholder="Tìm hạng mục" aria-label="Tìm hạng mục" enterkeyhint="search"><span data-chon></span></div><div class="bang the" data-bang></div>`);
      const bang = $('[data-bang]', el);
      const tai = async () => {
        const l = ++luot, { q: tu, ...con } = L, kq = await App.nap(bang, () => api.get('/api/dv/hm', { ...con, ...(tu ? { q: tu } : {}), moi_trang: moi }));
        if (l !== luot) return;
        d = kq;
        const s = d.so, tt = [['', 'Tất cả', s.tong, 'cot', 'xanh'], ['0', 'Đang làm', s.lam, 'viec', 'troi'], ['1', 'Chờ Hải Phong', s.hp, 'dong_ho', 'cam'], ['2', `Chờ ${Dv.khach()}`, s.khach, 'khach', 'tim'], ['3', 'Xong', s.xong, 'xong', 'la'], ['tre', 'Trễ hạn', s.tre, 'canh', s.tre ? 'do' : 'xam'], ...(L.tt === 'mo' ? [['mo', 'Còn mở', s.tong - s.xong, 'viec', 'troi']] : [])];
        ve($('[data-tt]', el), dt ? '' : Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Trạng thái', ds: tt.map(([khoa, ten, so, i, mau]) => ({ khoa, ten, so, icon: i, mau })) }));
        ve($('[data-chon]', el), html`${dt ? chon('tt', tt.map(([k, t, n]) => [k, `${t} (${n})`]), L.tt, { nhan: 'Trạng thái' }) : ''}${chon('gd', [...d.gd.map(g => [g.id, g.ten]), ['0', 'Chưa xếp giai đoạn']], L.gd, { rong: 'Mọi giai đoạn', nhan: 'Giai đoạn' })}
          ${App.co('xem_het') ? chon('lam', [['toi', 'Phần của tôi'], ...App.meta.users.filter(u => u.active).map(u => [u.id, u.name]), ['ngoai', 'Đội ngoài công ty'], ['chua', 'Chưa giao']], L.lam, { rong: 'Mọi người làm', nhan: 'Người làm' }) : ''}${d.nhom.length ? chon('nhom', d.nhom, L.nhom, { rong: 'Mọi loại', nhan: 'Loại' }) : ''}`);
        const coLoc = L.q || L.gd || L.tt || L.lam || L.nhom;
        ve(bang, html`${phanTrang(d)}${d.ds.length ? Dv.bang(d.ds) : trong(coLoc ? 'Không có hạng mục nào khớp' : App.co('xem_het') ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', coLoc ? 'Đổi hoặc bỏ bớt bộ lọc.' : giao ? 'Bấm Thêm hạng mục để bắt đầu.' : '', coLoc ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : '')}`);
      };
      const dat = o1 => { Object.assign(L, { trang: 1 }, o1); return tai(); };
      Dv.gan(el, id => d.ds.find(h => h.id === id));
      on(el, 'input', '[name=q]', tre(i => dat({ q: $('[name=q]', el).value.trim() })));
      on(el, 'change', '.dv-loc select', s => dat({ [s.name]: s.value }));
      on(el, 'click', '[data-loc]', b => dat({ tt: b.dataset.loc }));
      on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; dat(TRONG); });
      on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
      on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; dat({}); });
      on(el, 'click', '[data-them]', () => Dv.sua(null, undefined, L.gd > 0 ? { gd_id: +L.gd } : {}));
      on(el, 'click', '[data-gd]', () => giaiDoan(d.gd));
      await tai();
      if (q.hm) setTimeout(() => { history.replaceState(history.state, '', '#ke-hoach'); Dv.mo(+q.hm); });
    },
  });

  function giaiDoan(gd) {
    const d = App.modal({ tieuDe: 'Giai đoạn', than: html`<div></div>` }), noi = $('.than > div', d);
    const lai = async () => { gd = (await api.get('/api/dv/chon')).gd; veDs(); App.lamMoi(); };
    const veDs = () => ve(noi, html`${gd.length ? html`<ul class="dv-gd-sua">${gd.map(g => html`<li><div><b>${g.ten}</b><small class="mo">${g.tu || g.den ? `${fmt.ngay(g.tu) || '…'} đến ${fmt.ngay(g.den) || '…'}` : 'Chưa đặt ngày'}</small></div><button type="button" class="nut-icon" data-sua="${g.id}" aria-label="Sửa ${g.ten}">${icon('sua')}</button><button type="button" class="nut-icon" data-xoa="${g.id}" aria-label="Bỏ ${g.ten}">${icon('xoa')}</button></li>`)}</ul>` : html`<p class="mo">Chưa có giai đoạn nào.</p>`}<button type="button" class="nut" data-moi>${icon('them')}Thêm giai đoạn</button>`);
    const sua = g => App.modal({ tieuDe: g ? 'Sửa giai đoạn' : 'Thêm giai đoạn', rong: 'nho', than: html`<div class="luoi mot">${o('Tên giai đoạn', html`<input name="ten" maxlength="80" autocomplete="off" value="${g?.ten || ''}">`, { bat: true })}${o('Từ ngày', oNgay('tu', g?.tu))}${o('Đến ngày', oNgay('den', g?.den))}</div>`,
      luu: async f => { await api.post('/api/dv/gd', { ...f, ...(g ? { id: g.id } : {}) }); await lai(); } });
    veDs();
    on(d, 'click', '[data-moi]', () => sua());
    on(d, 'click', '[data-sua]', b => sua(gd.find(g => g.id === +b.dataset.sua)));
    on(d, 'click', '[data-xoa]', async b => { const g = gd.find(x => x.id === +b.dataset.xoa); if (await App.hoi(`Bỏ giai đoạn ${g.ten}?`, { nut: 'Bỏ giai đoạn', nguy: true, giaiThich: 'Chỉ bỏ được khi không còn hạng mục nào trong giai đoạn.' })) await App.lam(b, async () => { await api.post('/api/dv/gd/bo', { id: g.id }); await lai(); }, 'Đã bỏ giai đoạn'); });
  }
})();

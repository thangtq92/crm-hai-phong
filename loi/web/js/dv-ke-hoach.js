'use strict';
/* Kế hoạch và hạng mục: lọc theo giai đoạn, người, trạng thái; thêm, sửa, giao người làm; sửa giai đoạn */
(() => {
  const TRONG = { q: '', gd: '', tt: '', lam: '', nhom: '', uu: '', cd: '', trang: 1 }, L = { ...TRONG }, KHOA = ['gd', 'tt', 'lam', 'nhom', 'uu', 'cd'], CHON = new Set();
  const XEM = [['ds', 'Danh sách'], ['bang', 'Bảng việc'], ['tg', 'Dòng thời gian']];
  App.page('ke-hoach', {
    ten: 'Kế hoạch và hạng mục', tenMenu: 'Kế hoạch', icon: 'cot',
    async render(el, q) {
      if (KHOA.some(k => k in q)) Object.assign(L, TRONG, Object.fromEntries(KHOA.map(k => [k, q[k] || ''])));
      let xem = XEM.some(x => x[0] === q.xem) ? q.xem : KHOA.some(k => k in q) ? 'ds' : nho.lay('dv-xem') || 'ds';
      let d, moi = soDong(), luot = 0, gom = nho.lay('dv-gom') !== '0', gap = new Set((nho.lay('dv-gap') || '').split(',').filter(Boolean).map(Number)); const dt = dienThoai(), giao = App.co('hm_giao');
      ve(el, html`<div class="dau"><h1>Kế hoạch và hạng mục</h1>${giao ? html`<div class="nhom-nut">${App.duocVao('chien-dich') ? html`<button type="button" class="nut" data-mau>${icon('chep')}Dùng mẫu</button>` : ''}<button type="button" class="nut" data-gd>${icon('lich')}Giai đoạn</button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm hạng mục</button></div>` : ''}</div>
        <div class="tab gach" role="group" aria-label="Cách xem">${XEM.map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(k === xem)}">${t}</button>`)}</div><div class="dv-tt-dau" data-tt></div><div class="loc dv-loc"><input type="search" name="q" value="${L.q}" placeholder="Tìm hạng mục" aria-label="Tìm hạng mục" enterkeyhint="search"><span data-chon></span><label class="kiem dv-gom"><input type="checkbox" data-gom ${gom ? 'checked' : ''}><span>Gom theo giai đoạn</span></label></div><div data-bang></div><div class="dv-noi" data-thanh></div>`);
      const bang = $('[data-bang]', el);
      const tai = async () => {
        const l = ++luot, { q: tu, ...con } = L, loc = { ...con, ...(tu ? { q: tu } : {}) };
        const [kq, khac] = await App.nap(bang, () => Promise.all([api.get('/api/dv/hm', { ...loc, moi_trang: xem === 'ds' ? moi : 1, ...(gom && xem === 'ds' ? { gom: 1, ...(gap.size ? { gap: [...gap].join(',') } : {}) } : {}) }), xem === 'ds' ? null : api.get('/api/dv/' + (xem === 'bang' ? 'bang' : 'thoi-gian'), loc)]));
        if (l !== luot) return;
        d = kq;
        const s = d.so, tt = [['', 'Tất cả', s.tong, 'cot', 'xanh'], ['chua', 'Chưa bắt đầu', s.chua, 'nguoi', 'xam'], ['dang', 'Đang làm', s.lam - s.chua, 'viec', 'troi'], ['1', 'Chờ Hải Phong', s.hp, 'dong_ho', 'cam'], ['2', `Chờ ${Dv.khach()}`, s.khach, 'khach', 'tim'], ['3', 'Xong', s.xong, 'xong', 'la'], ['tre', 'Trễ hạn', s.tre, 'canh', s.tre ? 'do' : 'xam'], ...(s.vuong || L.tt === 'vuong' ? [['vuong', 'Đang vướng', s.vuong, 'canh', 'cam']] : []), ...(s.khong_han || L.tt === 'khong_han' ? [['khong_han', 'Chưa có hạn', s.khong_han, 'lich', 'xam']] : []), ...(L.tt === 'mo' ? [['mo', 'Còn mở', s.tong - s.xong, 'viec', 'troi']] : [])];
        ve($('[data-tt]', el), dt || xem !== 'ds' ? '' : Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Trạng thái', ds: tt.map(([khoa, ten, so, i, mau]) => ({ khoa, ten, so, icon: i, mau })) }));
        ve($('[data-chon]', el), html`${dt && xem === 'ds' ? chon('tt', tt.map(([k, t, n]) => [k, `${t} (${n})`]), L.tt, { nhan: 'Trạng thái' }) : ''}${chon('gd', [...d.gd.map(g => [g.id, g.ten]), ['0', 'Chưa xếp giai đoạn']], L.gd, { rong: 'Mọi giai đoạn', nhan: 'Giai đoạn' })}
          ${App.co('xem_het') ? chon('lam', [['toi', 'Phần của tôi'], ...App.meta.users.filter(u => u.active).map(u => [u.id, u.name]), ['ngoai', 'Đội ngoài công ty'], ['chua', 'Chưa giao']], L.lam, { rong: 'Mọi người làm', nhan: 'Người làm' }) : ''}${d.nhom.length ? chon('nhom', d.nhom, L.nhom, { rong: 'Mọi loại', nhan: 'Loại' }) : ''}${d.cd?.length || L.cd ? chon('cd', (d.cd || []).map(c => [c.id, c.ten]), L.cd, { rong: 'Mọi chiến dịch', nhan: 'Chiến dịch' }) : ''}${chon('uu', Dv.UU.map((t, i) => [i, t]).reverse(), L.uu, { rong: 'Mọi mức ưu tiên', nhan: 'Mức ưu tiên' })}`);
        $('.dv-gom', el).hidden = xem !== 'ds';
        const co = new Set(d.ds.map(h => h.gd ? h.gd_id : 0)), nhom = d.gom?.filter(g => gap.has(g.id) || co.has(g.id)).map(g => ({ ...g, gap: gap.has(g.id), ten: g.id ? d.gd.find(x => x.id === g.id)?.ten : 'Chưa xếp giai đoạn' }));
        const coLoc = L.q || KHOA.some(k => L[k]);
        bang.className = xem === 'ds' ? 'bang the' : '';
        CHON.forEach(i => xem === 'ds' && !d.ds.some(h => h.id === i) && CHON.delete(i)); thanh();
        if (xem !== 'ds') { DvXem[xem](bang, khac, { loc, tai, giao }); return; }
        ve(bang, html`${phanTrang(d)}${d.ds.length || nhom?.length ? Dv.bang(d.ds, giao ? CHON : null, nhom) : trong(coLoc ? 'Không có hạng mục nào khớp' : App.co('xem_het') ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', coLoc ? 'Đổi hoặc bỏ bớt bộ lọc.' : giao ? 'Bấm Thêm hạng mục để bắt đầu.' : '', coLoc ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : '')}`);
      };
      const thanh = () => ve($('[data-thanh]', el), CHON.size && xem === 'ds' ? html`<div class="dv-loat"><b class="so">Đã chọn ${CHON.size}</b><button type="button" class="nut chinh" data-loat>${icon('nguoi')}Giao, đặt hạn</button><button type="button" class="nut" data-bo-chon>Bỏ chọn</button></div>` : '');
      const tich = () => { $$('[data-chon-hm]', bang).forEach(c => { c.checked = CHON.has(+c.dataset.chonHm); }); const h = $('[data-chon-het]', bang); if (h) h.checked = d.ds.length > 0 && d.ds.every(x => CHON.has(x.id)); thanh(); };
      on(el, 'change', '[data-chon-hm]', c => { CHON[c.checked ? 'add' : 'delete'](+c.dataset.chonHm); tich(); });
      on(el, 'change', '[data-chon-het]', c => { d.ds.forEach(h => CHON[c.checked ? 'add' : 'delete'](h.id)); tich(); });
      on(el, 'click', '[data-bo-chon]', () => { CHON.clear(); tich(); });
      on(el, 'click', '[data-loat]', () => DvXem.loat([...CHON], d.ds, () => { CHON.clear(); App.lamMoi(); }));
      on(el, 'click', '[data-xem]', b => { xem = b.dataset.xem; nho.dat('dv-xem', xem); $$('[data-xem]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); if (xem !== 'ds') L.tt = ''; ve(bang, ''); dat({}); });
      const dat = o1 => { Object.assign(L, { trang: 1 }, o1); return tai(); };
      Dv.gan(el, id => d.ds.find(h => h.id === id) || DvXem.tim(id));
      on(el, 'input', '[name=q]', tre(i => dat({ q: $('[name=q]', el).value.trim() })));
      on(el, 'change', '.dv-loc select', s => dat({ [s.name]: s.value }));
      on(el, 'click', '[data-loc]', b => dat({ tt: b.dataset.loc }));
      on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; dat(TRONG); });
      on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
      on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; dat({}); });
      on(el, 'change', '[data-gom]', c => { gom = c.checked; nho.dat('dv-gom', gom ? '1' : '0'); dat({}); });
      on(el, 'click', '[data-gap]', b => { const i = +b.dataset.gap; gap[gap.has(i) ? 'delete' : 'add'](i); nho.dat('dv-gap', [...gap].join(',')); dat({}); });
      on(el, 'click', '[data-mau]', () => App.keMau());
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

'use strict';
/* Kế hoạch và hạng mục: lọc theo bên làm, người, giai đoạn, loại, điều khoản, trạng thái; gom theo nhiều cách; thêm, sửa, giao người làm; sửa giai đoạn.
   Bộ lọc và cách gom được nhớ trên máy của từng người (dv-loc, dv-gom); mở bằng đường dẫn có sẵn bộ lọc thì không ghi đè phần đã nhớ. */
(() => {
  const TRONG = { q: '', gd: '', tt: '', lam: '', nhom: '', uu: '', cd: '', ben: '', dk: '', tg: '', trang: 1 }, L = { ...TRONG }, KHOA = ['gd', 'tt', 'lam', 'nhom', 'uu', 'cd', 'ben', 'dk'], CHON = new Set();
  const XEM = [['ds', 'Danh sách'], ['roadmap', 'Roadmap'], ['bang', 'Bảng việc'], ['tg', 'Dòng thời gian'], ['lich', 'Lịch'], ['ky', 'Theo kỳ'], ['the', 'Thẻ'], ['cay', 'Cây việc'], ['nguoi', 'Theo người']];
  const GOM = () => [['1', 'Giai đoạn'], ['nguoi', 'Người làm chính'], ['ben', 'Bên làm'], ['nhom', 'Loại'], ['cha', 'Việc cha'], ...(App.co('hop-dong') ? [['dk', 'Điều khoản']] : []), ['0', 'Không gom']];
  const tenGom = (g, gom, gd) => ({ 1: () => g.id ? gd.find(x => x.id === g.id)?.ten : 'Chưa xếp giai đoạn', nguoi: () => g.id === '0' ? 'Chưa giao' : g.id === 'n' ? 'Đội ngoài công ty' : g.id[0] === 'a' ? g.ten : g.id[0] === 'u' ? App.tenNV(+g.id.slice(1)) : `${g.ten || Dv.khach()}, phía khách`,
    ben: () => g.id === 'khach' ? `Phía ${Dv.khach()} làm` : 'Hải Phong làm', nhom: () => g.id === '0' ? 'Chưa xếp loại' : g.ten, cha: () => g.id ? g.ten || 'Việc cha đã bỏ' : 'Không thuộc việc cha nào', dk: () => g.id ? g.ten || 'Điều khoản đã bỏ' : 'Chưa gắn điều khoản' })[gom]();
  const docGap = gom => new Set((nho.lay(gom === '1' ? 'dv-gap' : 'dv-gap-' + gom) || '').split(gom === '1' ? ',' : '|').filter(Boolean)), noiGap = (gap, gom) => [...gap].join(['1', 'dk', 'cha'].includes(gom) ? ',' : '|');
  let daNho = false;
  App.page('ke-hoach', {
    ten: 'Kế hoạch và hạng mục', tenMenu: 'Kế hoạch', icon: 'cot',
    async render(el, q) {
      if (KHOA.some(k => k in q)) Object.assign(L, TRONG, Object.fromEntries(KHOA.map(k => [k, q[k] || ''])));
      else if (!daNho) try { const cu = JSON.parse(nho.lay('dv-loc') || '{}'); KHOA.forEach(k => { if (typeof cu[k] === 'string') L[k] = cu[k]; }); } catch { /* phần nhớ hỏng thì bỏ qua */ }
      daNho = true; L.tg = DvKy.doc('ke-hoach', q);
      let xem = XEM.some(x => x[0] === q.xem) ? q.xem : 'ky' in q || KHOA.some(k => k in q) ? 'ds' : nho.lay('dv-xem') || 'ds';
      let d, moi = soDong(), luot = 0, thang = homNay().slice(0, 7), gom = GOM().some(g => g[0] === nho.lay('dv-gom')) ? nho.lay('dv-gom') : '1', gap = docGap(gom); const chonGom = () => html`<label class="dv-gom"><span>Gom theo</span>${chon('gom', GOM(), gom)}</label>`, dt = dienThoai(), giao = App.co('hm_giao');
      ve(el, html`<div class="dau"><h1>Kế hoạch và hạng mục</h1>${giao ? html`<div class="nhom-nut">${App.duocVao('chien-dich') ? html`<button type="button" class="nut" data-mau>${icon('chep')}Dùng mẫu</button>` : ''}<button type="button" class="nut" data-nhap>${icon('len')}Nhập bảng cũ</button><button type="button" class="nut" data-gd>${icon('lich')}Giai đoạn</button><button type="button" class="nut" data-dm>${icon('hop')}Danh mục</button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm hạng mục</button></div>` : ''}</div>
        <div class="tab gach dv-kh-tab" role="group" aria-label="Cách xem">${XEM.map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(k === xem)}">${t}</button>`)}${dt ? '' : chonGom()}</div><div class="dv-tt-dau" data-tt></div><div class="loc dv-loc" data-khong-gom><input type="search" name="q" value="${L.q}" placeholder="Tìm hạng mục" aria-label="Tìm hạng mục" enterkeyhint="search">${DvKy.o('ke-hoach', L.tg)}<span data-chon></span>${dt ? chonGom() : ''}</div>${DvKy.dong('ke-hoach')}<div data-bang></div><div class="dv-noi" data-thanh></div>`);
      const bang = $('[data-bang]', el);
      const tai = async ({ em = false } = {}) => { /* em: mở, gập nhóm. Bảng đứng yên, không mờ */
        const l = ++luot, tuKy = ['lich', 'ky', 'nguoi', 'roadmap'].includes(xem), { q: tu, ...con } = L, loc = { ...con, ...(tu ? { q: tu } : {}), tg: tuKy ? '' : L.tg }; /* Lịch, Theo kỳ, Theo người, Roadmap đã tự có kỳ */
        const [kq, khac] = await (em ? f => f() : f => App.nap(bang, f))(() => Promise.all([api.get('/api/dv/hm', { ...loc, moi_trang: xem === 'ds' ? moi : 1, ...(gom !== '0' && xem === 'ds' ? { gom, ...(gap.size ? { gap: noiGap(gap, gom) } : {}) } : {}) }), xem === 'ds' ? null : api.get('/api/dv/' + { bang: 'bang', tg: 'thoi-gian', lich: 'lich-viec', ky: 'ke-ky', the: 'the', cay: 'cay', nguoi: 'theo-nguoi', roadmap: 'roadmap' }[xem], xem === 'lich' ? { ...loc, thang } : xem === 'ky' ? { ...loc, ...DvXem.kyLoc() } : DvXem.loc[xem] ? { ...loc, ...DvXem.loc[xem]({ tg: L.tg, trang: L.trang, moi }) } : loc)]));
        if (l !== luot) return;
        d = kq; DvKy.cap(el, 'ke-hoach', L.tg, 'hạn', { ngoai: d.ngoai_ky, an: tuKy });
        const s = d.so, tt = [['', 'Tất cả', s.tong, 'cot', 'xanh'], ['chua', 'Chưa bắt đầu', s.chua, 'nguoi', 'xam'], ['dang', 'Đang làm', s.lam - s.chua, 'viec', 'troi'], ['1', 'Chờ Hải Phong', s.hp, 'dong_ho', 'cam'], ['2', `Chờ ${Dv.khach()}`, s.khach, 'khach', 'tim'], ['3', 'Xong', s.xong, 'xong', 'la'], ['tre', 'Trễ hạn', s.tre, 'canh', s.tre ? 'do' : 'xam'], ...(s.khach_tre || L.tt === 'khach_tre' ? [['khach_tre', 'Khách trễ hạn', s.khach_tre, 'dong_ho', 'cam']] : []), ...(s.vuong || L.tt === 'vuong' ? [['vuong', 'Đang vướng', s.vuong, 'canh', 'cam']] : []), ...(s.hoan || L.tt === 'hoan' ? [['hoan', 'Đang hoãn', s.hoan, 'dong_ho', 'xam']] : []), ...(s.khong_han || L.tt === 'khong_han' ? [['khong_han', 'Chưa có hạn', s.khong_han, 'lich', 'xam']] : []), ...(L.tt === 'mo' ? [['mo', 'Còn mở', s.tong - s.xong, 'viec', 'troi']] : [])];
        veEm($('[data-tt]', el), dt || xem !== 'ds' ? '' : Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Trạng thái', ds: tt.map(([khoa, ten, so, i, mau]) => ({ khoa, ten, so, icon: i, mau })) }));
        veEm($('[data-chon]', el), html`${dt && xem === 'ds' ? chon('tt', tt.map(([k, t, n]) => [k, `${t} (${n})`]), L.tt, { nhan: 'Trạng thái' }) : ''}${chon('ben', [['hp', 'Hải Phong'], ['khach', 'Phía khách']], L.ben, { rong: 'Bên làm', nhan: 'Bên làm' })}${chon('gd', [...d.gd.map(g => [g.id, g.ten]), ['0', 'Chưa xếp giai đoạn']], L.gd, { rong: 'Giai đoạn', nhan: 'Giai đoạn' })}
          ${App.co('xem_het') ? chon('lam', [['toi', 'Phần của tôi'], ...App.meta.users.filter(u => u.active).map(u => [u.id, u.name]), ...d.dt.map(p => ['k' + p.id, `${p.ten} (khách)`]), ...(DvAi.bat() ? [['ai', 'Nhân sự AI']] : []), ['ngoai', 'Đội ngoài công ty'], ['chua', 'Chưa giao'], ...(/^c\d+$/.test(L.lam) ? [[L.lam, `${App.tenNV(+L.lam.slice(1))} (làm chính)`]] : /^n(?!goai$)/.test(L.lam) ? [[L.lam, L.lam.slice(1)]] : [])], L.lam, { rong: 'Người làm', nhan: 'Người làm' }) : ''}${d.nhom.length ? chon('nhom', d.nhom, L.nhom, { rong: 'Loại', nhan: 'Loại' }) : ''}${d.dk.length || L.dk ? chon('dk', [...d.dk.map(k => [k.id, [k.so, k.ten].filter(Boolean).join(' ')]), ['0', 'Chưa gắn điều khoản']], L.dk, { rong: 'Điều khoản', nhan: 'Điều khoản hợp đồng' }) : ''}${d.cd?.length || L.cd ? chon('cd', (d.cd || []).map(c => [c.id, c.ten]), L.cd, { rong: 'Chiến dịch', nhan: 'Chiến dịch' }) : ''}${chon('uu', Dv.UU.map((t, i) => [i, t]).reverse(), L.uu, { rong: 'Ưu tiên', nhan: 'Mức ưu tiên' })}${KHOA.some(k => L[k]) || L.tg && !tuKy ? html`<button type="button" class="nut dv-bo-loc" data-bo-loc>Bỏ lọc</button>` : ''}`);
        $('.dv-gom', el).hidden = xem !== 'ds';
        CHON.forEach(i => xem === 'ds' && !d.ds.some(h => h.id === i) && CHON.delete(i)); thanh();
        bang.classList.toggle('bang', xem === 'ds'); if (xem !== 'ds') bang.classList.remove('the'); else if (!bang.classList.contains('lon-the')) bang.classList.add('the'); /* không ghi đè cả className: bảng có thể đang phóng to */
        if (xem !== 'ds') { DvXem[xem](bang, khac, { loc, tai, giao, doiThang: t => { thang = t; return tai(); } }); return; }
        veBang(em);
      };
      const veBang = (vao = false) => {
        const co = new Set(d.ds.map(h => h.gk)), nhom = d.gom?.filter(g => gap.has(String(g.id)) || co.has(g.id)).map(g => ({ ...g, gap: gap.has(String(g.id)), ten: tenGom(g, gom, d.gd) }));
        const coLoc = L.q || L.tg || KHOA.some(k => L[k]);
        veEm(bang, html`${phanTrang(d)}${d.ds.length || nhom?.length ? Dv.bang(d.ds, giao ? CHON : null, nhom, gom === '1') : trong(coLoc ? 'Không có hạng mục nào khớp' : App.co('xem_het') ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', coLoc ? 'Đổi hoặc bỏ bớt bộ lọc.' : giao ? 'Bấm Thêm hạng mục để bắt đầu.' : '', coLoc ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : '')}`, { vao });
      };
      const nhoGap = () => nho.dat(gom === '1' ? 'dv-gap' : 'dv-gap-' + gom, [...gap].join(gom === '1' ? ',' : '|'));
      /* Mở, gập một nhóm: mũi tên xoay ngay, dòng của nhóm đang gập đi ngay, phần còn lại của bảng không bị vẽ lại. Tới đúng trang có nhóm đó, giữ nhóm ở đúng chỗ đang nhìn */
      const moGap = async (b, i) => {
        const dong = gap.has(i), t = b.closest('tbody'), y = b.getBoundingClientRect().top; let truoc = 0, tong = 0, qua = false;
        for (const g of d.gom) { if (String(g.id) === i) qua = true; if (!gap.has(String(g.id))) { tong += g.tong; if (!qua) truoc += g.tong; } }
        L.trang = Math.floor(Math.min(truoc, Math.max(0, tong - 1)) / moi) + 1;
        if (d.tong > d.ds.length) bang.style.minHeight = bang.offsetHeight + 'px'; /* còn trang khác thì dòng mới sẽ lấp vào: giữ chiều cao, trang khỏi co lại rồi giãn ra */
        b.setAttribute('aria-expanded', String(!dong)); t.classList.toggle('gap', dong); if (dong) [...t.rows].slice(1).forEach(r => r.remove());
        try { await tai({ em: true }); } catch (e) { gap[dong ? 'delete' : 'add'](i); nhoGap(); veBang(); return App.toast(e.message, 'loi'); } finally { bang.style.minHeight = ''; }
        const b2 = $$('[data-gap]', bang).find(x => x.dataset.gap === i), lech = b2 ? b2.getBoundingClientRect().top - y : 0; if (Math.abs(lech) > 1) (bang.closest('.dang-phong') || window).scrollBy(0, lech);
      };
      const thanh = () => ve($('[data-thanh]', el), CHON.size && xem === 'ds' ? html`<div class="dv-loat"><b class="so">Đã chọn ${CHON.size}</b><button type="button" class="nut chinh" data-loat>${icon('nguoi')}Giao, đặt hạn</button><button type="button" class="nut" data-bo-chon>Bỏ chọn</button></div>` : '');
      const tich = () => { $$('[data-chon-hm]', bang).forEach(c => { c.checked = CHON.has(+c.dataset.chonHm); }); const h = $('[data-chon-het]', bang); if (h) h.checked = d.ds.length > 0 && d.ds.every(x => CHON.has(x.id)); thanh(); };
      on(el, 'change', '[data-chon-hm]', c => { CHON[c.checked ? 'add' : 'delete'](+c.dataset.chonHm); tich(); });
      on(el, 'change', '[data-chon-het]', c => { d.ds.forEach(h => CHON[c.checked ? 'add' : 'delete'](h.id)); tich(); });
      on(el, 'click', '[data-bo-chon]', () => { CHON.clear(); tich(); });
      on(el, 'click', '[data-loat]', () => DvXem.loat([...CHON], d.ds, () => { CHON.clear(); App.lamMoi(); }));
      on(el, 'click', '[data-xem]', b => { xem = b.dataset.xem; nho.dat('dv-xem', xem); $$('[data-xem]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); DvXem.giuaTab(b); if (xem !== 'ds') L.tt = ''; return dat({}).catch(e => { bang.className = ''; ve(bang, trong('Chưa tải được kiểu xem này', e.message, html`<button type="button" class="nut" data-xem="${xem}">Thử lại</button>`)); }); }); /* kiểu cũ ở yên trên màn tới khi có dữ liệu của kiểu mới */
      const dat = o1 => { Object.assign(L, { trang: 1 }, o1); if (o1.tg === '') DvKy.luu('ke-hoach', ''); if (o1.tg && L.tt === 'khong_han') L.tt = ''; nho.dat('dv-loc', JSON.stringify(Object.fromEntries(KHOA.map(k => [k, L[k]])))); return tai(); };
      Dv.gan(el, id => d.ds.find(h => h.id === id) || DvXem.tim(id));
      on(el, 'input', '[name=q]', tre(i => dat({ q: $('[name=q]', el).value.trim() })));
      on(el, 'change', '.dv-loc select:not([name=gom])', s => dat({ [s.name]: s.value }));
      on(el, 'click', '[data-loc]', b => dat({ tt: b.dataset.loc }));
      on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; dat(TRONG); });
      on(el, 'click', '[data-ky-ngoai]', () => { if (xem !== 'ds') $('[data-xem=ds]', el).click(); dat({ tt: 'khong_han', tg: '' }); });
      on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
      on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; dat({}); });
      on(el, 'change', '[name=gom]', s => { gom = s.value; gap = docGap(gom); nho.dat('dv-gom', gom); dat({}); });
      on(el, 'click', '[data-gap]', b => { const i = b.dataset.gap; gap[gap.has(i) ? 'delete' : 'add'](i); nhoGap(); moGap(b, i); });
      on(el, 'click', '[data-mau]', () => App.keMau());
      on(el, 'click', '[data-dm]', () => App.danhMuc());
      on(el, 'click', '[data-nhap]', () => App.nhapBang('hm'));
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

'use strict';
/* Sản xuất nội dung: bài website, case study, video, sale kit, tin tức, tư liệu. Mỗi loại một chuỗi bước do máy chủ khai (/api/dv/sx/loai); màn không tự ghi tên bước.
   Sx.mot(mã loại), Sx.tt(s), Sx.dau(s), Sx.lam(s), Sx.khach(s) (người mình, người phía khách đang giữ), Sx.dt() (người phía khách để lọc), Sx.nganh() (ngành đang dùng, để gợi ý), Sx.mauChon(cột, chữ) dùng chung với dv-sx-mot.js */
const Sx = (() => {
  let ds = [], ng = [], dt = [];
  const MAU = { lam: ['xam', 'xanh', 'tim', 'troi'], duyet: ['cam'], xong: ['la'] };
  const mot = ma => ds.find(l => l.ma === ma), mau = (l, i) => { const k = l.buoc[i].kieu; return MAU[k][Math.min(l.buoc.slice(0, i).filter(b => b.kieu === k).length, MAU[k].length - 1)]; };
  const nap = async () => { const r = await api.get('/api/dv/sx/loai'); ds = r.ds; ng = r.nganh || []; dt = r.dt || []; return ds; };
  const tt = s => { const l = mot(s.loai); return html`<span class="mk-tt ${mau(l, s.tt)}">${l.buoc[s.tt].ten}</span>`; };
  const dau = s => html`${s.tre ? html`<em class="mk-co do">Trễ</em>` : ''}${s.tra ? html`<em class="mk-co cam">Cần sửa</em>` : ''}`;
  const lam = s => s.lam2_id && s.tt > 2 ? s.lam2_id : s.lam_id || s.lam2_id;
  const khach = s => (s.tt > 2 && s.dt.lam2) || s.dt.lam || s.dt.lam2 || [];
  const mauChon = (c, v) => ['la', 'cam', 'xam'][c.chon.indexOf(v)] || 'xam';
  return { nganh: () => ng, dt: () => dt, khach, mauChon, nap, mot, mau, tt, dau, lam, ds: () => ds };
})();
(() => {
  const XEM = [['bang', 'Theo bước'], ['ds', 'Danh sách'], ['nganh', 'Theo ngành']];
  App.page('san-xuat', {
    ten: 'Sản xuất nội dung', tenMenu: 'Sản xuất', icon: 'sua', quyen: ['lich-noi-dung'],
    async render(el, q) {
      const cac = await Sx.nap(), co = m => cac.some(l => l.ma === m);
      const L = { loai: co(q.loai) ? q.loai : co(nho.lay('sx-loai')) ? nho.lay('sx-loai') : cac[0].ma, q: '', nganh: '', ai: q.ai || '', tg: DvKy.doc('san-xuat', q), tt: q.tt || '', trang: 1, moi_trang: soDong() };
      const coNganh = () => Sx.mot(L.loai).cot.some(c => c.khoa === 'nganh'), xemNho = () => { const k = nho.lay('sx-xem'); return k === 'ds' || k === 'nganh' && coNganh() ? k : 'bang'; }, gap = new Set();
      let xem = q.tt ? 'ds' : xemNho(), d, luot = 0;
      ve(el, html`<div class="dau"><h1>Sản xuất nội dung</h1><div class="nhom-nut">${App.co('hm_giao') ? html`<button type="button" class="nut" data-nhap>${icon('len')}Nhập bảng cũ</button>` : ''}${App.co('ghi') ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm mới</button>` : ''}</div></div>
        <div class="tab gach sx-loai" role="group" aria-label="Loại nội dung">${cac.map(l => html`<button type="button" data-loai="${l.ma}" aria-pressed="${String(l.ma === L.loai)}">${l.ten}${l.mo ? html` <small class="so">${l.mo}</small>` : ''}</button>`)}</div><div class="dv-tt-dau" data-o></div>
        <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên, từ khóa" aria-label="Tìm" enterkeyhint="search">${DvKy.o('san-xuat', L.tg)}${App.co('xem_het') ? chon('ai', [['toi', 'Phần của tôi'], ...Mk.dsNguoi(), ...Mk.locKhach(Sx.dt())], L.ai, { rong: 'Tất cả mọi người', nhan: 'Người làm' }) : ''}${chon('nganh', [], '', { rong: 'Tất cả ngành', nhan: 'Ngành' })}${chon('xem', XEM, xem, { nhan: 'Cách xem' })}</div>${DvKy.dong('san-xuat')}<div data-noi></div>`);
      const noi = $('[data-noi]', el), loai = () => Sx.mot(L.loai), tim = id => (xem === 'bang' ? Object.values(d.cot).flatMap(c => c.ds) : xem === 'nganh' ? d.gom.flatMap(g => g.ds) : d.ds).find(s => s.id === id);
      const ngay = s => s.xong ? fmt.ngay(s.xong_ngay) : s.han ? html`<span class="${s.tre ? 'qua-han' : ''}">${fmt.ngay(s.han)}<small>${hanChu(s.han)}</small></span>` : html`<span class="mo">Chưa có</span>`;
      const nut1 = s => { const v = ['duyet', 'toi'].find(k => s.nut.includes(k)), b = loai().buoc; return v ? html`<button type="button" class="nut ${v === 'duyet' ? 'chinh' : 'giao'}" data-lam="${v}" data-id="${s.id}">${v === 'duyet' ? 'Duyệt' : b[s.tt + 1].kieu === 'duyet' ? 'Gửi duyệt' : b[s.tt + 1].ten}</button>` : ''; };
      const phu = s => loai().cot.filter(c => c.kieu === 'chu' && s.nd[c.khoa]).slice(0, 2).map(c => s.nd[c.khoa]).join(', ');
      /* Loại có ô chọn (tư liệu dự án): trạng thái từng nhóm tư liệu kèm link mở thẳng */
      const tuLieu = s => { const cot = loai().cot, cc = cot.filter(c => c.kieu === 'chon'); return cc.length ? html`<span class="sx-tl">${cc.filter(c => s.nd[c.khoa]).map(c => html`<em class="mk-tt ${Sx.mauChon(c, s.nd[c.khoa])}">${c.gon}: ${s.nd[c.khoa].toLowerCase()}</em>`)}${cot.filter(c => c.kieu === 'link' && s.nd[c.khoa]).map(c => html`<a href="${s.nd[c.khoa]}" target="_blank" rel="noopener noreferrer">${c.ten}</a>`)}</span>` : ''; };
      const dong = s => html`<tr data-mo="${s.id}"><td class="dau-the"><button type="button" class="dv-ten">${s.ten}</button><span class="dv-dau">${Sx.dau(s)}</span>${phu(s) ? html`<small class="mo">${phu(s)}</small>` : ''}${tuLieu(s)}</td><td data-nhan="Người làm">${Mk.hai(Sx.lam(s), Sx.khach(s))}</td><td data-nhan="Bước">${Sx.tt(s)}</td><td data-nhan="${s.xong ? 'Xong ngày' : 'Hạn'}">${ngay(s)}</td><td class="dv-nut ${nut1(s) ? '' : 'bo-dd'}"><div>${nut1(s)}</div></td></tr>`;
      const cotDau = () => html`<thead><tr><th>${loai().ten}</th><th>Người làm</th><th>Bước</th><th>Hạn</th><th><span class="an-chu">Thao tác</span></th></tr></thead>`, dangLoc = () => L.q || L.ai || L.tt || L.nganh || L.tg;
      const rong = () => trong(dangLoc() ? 'Không có mục nào khớp' : `Chưa có mục nào ở ${loai().ten}`, dangLoc() ? 'Đổi hoặc bỏ bớt bộ lọc.' : 'Bấm Thêm mới, hoặc Nhập bảng cũ để chuyển từ Lark, Excel sang.');
      const the = s => html`<article class="dv-the" data-mo="${s.id}"><p>${Sx.dau(s)}</p><button type="button" class="dv-ten">${s.ten}</button>${Mk.khach(Sx.khach(s))}<footer>${Sx.lam(s) ? ddNV(Sx.lam(s)) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<span class="mo">${Sx.lam(s) ? App.tenNV(Sx.lam(s)) : Sx.khach(s).length ? '' : 'Chưa giao'}</span>${s.xong || s.han ? html`<span class="dv-han ${s.tre ? 'qua-han' : ''}">${Mk.ngay(s.xong ? s.xong_ngay : s.han)}</span>` : ''}</footer></article>`;
      const VE = {
        bang: () => html`<div class="dv-kb sx-kb" style="--cot:${loai().buoc.length}">${loai().buoc.map((b, i) => html`<section data-cot="${i}"><h3 class="m-${Sx.mau(loai(), i)}"><i></i>${b.ten}<span class="so">${d.cot[i].so}</span></h3><div data-ds>${d.cot[i].ds.map(the)}${d.cot[i].so ? '' : html`<p class="mo">Trống</p>`}</div>${d.cot[i].so > d.cot[i].ds.length ? html`<button type="button" class="nut" data-them-cot="${i}">Xem thêm ${d.cot[i].so - d.cot[i].ds.length}</button>` : ''}</section>`)}</div>`,
        ds: () => html`<div class="bang the">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang">${cotDau()}<tbody>${d.ds.map(dong)}</tbody></table>` : rong()}</div>`,
        nganh: () => html`<div class="bang the">${d.gom.length ? html`<table class="dv-bang">${cotDau()}${d.gom.map(g => html`<tbody class="dv-nhom ${gap.has(g.khoa) ? 'gap' : ''}"><tr class="dv-nhom-dau"><td colspan="5"><button type="button" data-gap="${g.khoa}" aria-expanded="${String(!gap.has(g.khoa))}">${icon('xuong')}<b>${g.ten || 'Chưa ghi ngành'}</b><span class="dv-thanh"><i style="width:${Math.round(g.xong / g.tong * 100)}%"></i></span><small class="so">${g.xong}/${g.tong} xong</small>${g.tre ? html`<small class="so qua-han">${g.tre} trễ</small>` : ''}</button></td></tr>${gap.has(g.khoa) ? '' : html`${g.ds.map(dong)}${g.tong > g.ds.length ? html`<tr class="sx-them"><td colspan="5"><button type="button" class="nut" data-them-ng="${g.khoa}">Xem thêm ${g.tong - g.ds.length}</button></td></tr>` : ''}`}</tbody>`)}</table>${d.con ? html`<p class="mo">Còn ${d.con} ngành chưa hiện. Tìm theo tên ngành để xem.</p>` : ''}` : rong()}</div>`,
      };
      /* Ô lọc ngành và cách xem theo ngành chỉ có ở loại có ô ngành */
      const oNganh = () => {
        const n = $('[name=nganh]', el), x = $('[name=xem]', el), co = coNganh(), cac = d?.nganh || [], ten = g => g.khoa === '-' ? 'Chưa ghi ngành' : g.ten;
        n.hidden = !co; ve(x, html`${XEM.filter(k => co || k[0] !== 'nganh').map(k => html`<option value="${k[0]}">${k[1]}</option>`)}`); x.value = xem;
        const mat = L.nganh && !cac.some(g => g.khoa === L.nganh);
        ve(n, html`<option value="">Tất cả ngành</option>${cac.map(g => html`<option value="${g.khoa}">${ten(g)} (${g.so})</option>`)}${mat ? html`<option value="${L.nganh}">${ten({ khoa: L.nganh, ten: L.nganh })}</option>` : ''}`); n.value = L.nganh;
      };
      const tai = async () => {
        const l = ++luot, { tt, trang, moi_trang, ...loc } = L, kq = await App.nap(noi, () => api.get('/api/dv/sx' + (xem === 'ds' ? '' : '/' + xem), xem === 'ds' ? L : loc));
        if (l !== luot) return; d = kq; const s = d.so; oNganh(); DvKy.cap(el, 'san-xuat', L.tg, 'hạn');
        veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: xem === 'ds' ? L.tt : '', nhan: 'Tình trạng', ds: [{ khoa: '', ten: 'Tất cả', so: s.tong, icon: 'cot', mau: 'xanh' }, { khoa: 'lam', ten: 'Đang làm', so: s.lam, icon: 'sua', mau: 'troi' }, { khoa: 'cho', ten: 'Chờ duyệt', so: s.cho, icon: 'dong_ho', mau: 'cam' }, { khoa: 'xong', ten: 'Xong', so: s.xong, icon: 'xong', mau: 'la' }, { khoa: 'tre', ten: 'Trễ', so: s.tre, icon: 'canh', mau: s.tre ? 'do' : 'xam' }, { khoa: 'chua', ten: 'Chưa giao', so: s.chua, icon: 'nguoi', mau: s.chua ? 'cam' : 'xam' }] }));
        veEm(noi, VE[xem]());
      };
      const doiXem = k => { xem = k; nho.dat('sx-xem', k); $('[name=xem]', el).value = k; if (k !== 'ds') L.tt = ''; noi.classList.add('cho-doi'); };
      const taiLai = Mk.taiBao(el, noi, tai);
      on(el, 'click', '[data-loc]', () => { if (xem !== 'ds') doiXem('ds'); });
      on(el, 'change', '[name=xem]', s => doiXem(s.value));
      Mk.ganLoc(el, L, () => { delete L.xem; return taiLai(); });
      on(el, 'click', '[data-loai]', b => { Object.assign(L, { loai: b.dataset.loai, tt: '', nganh: '', trang: 1 }); nho.dat('sx-loai', L.loai); xem = xemNho(); gap.clear(); $$('[data-loai]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); noi.classList.add('cho-doi'); taiLai(); });
      on(el, 'click', '[data-them]', b => App.lam(b, () => App.suaSx(null, L.loai)));
      on(el, 'click', '[data-nhap]', () => App.nhapBang(L.loai));
      on(el, 'click', '[data-lam]', b => App.buocSx(tim(+b.dataset.id), b.dataset.lam, () => App.lamMoi()));
      on(el, 'click', '[data-mo]', (b, e) => { if (!e.target.closest('[data-lam], a')) App.lam(b, () => App.moSx(+b.dataset.mo)); });
      on(el, 'click', '[data-them-cot]', b => App.lam(b, async () => { const i = b.dataset.themCot, { tt, trang, moi_trang, ...loc } = L, x = (await api.get('/api/dv/sx/bang', { ...loc, cot: i, tu: d.cot[i].ds.length })).cot[i]; d.cot[i].ds.push(...x.ds); veEm(noi, VE.bang()); }));
      on(el, 'click', '[data-gap]', b => { const k = b.dataset.gap; gap[gap.has(k) ? 'delete' : 'add'](k); veEm(noi, VE.nganh()); $$('[data-gap]', noi).find(x => x.dataset.gap === k)?.focus(); });
      on(el, 'click', '[data-them-ng]', b => App.lam(b, async () => { const k = b.dataset.themNg, g = d.gom.find(x => x.khoa === k), { tt, trang, moi_trang, ...loc } = L, r = (await api.get('/api/dv/sx/nganh', { ...loc, nganh: k, tu: g.ds.length })).gom[0]; g.ds.push(...(r?.ds || [])); veEm(noi, VE.nganh()); }));
      await tai();
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#san-xuat'); App.moSx(+q.mo); });
    },
  });
})();

'use strict';
/* Sản xuất nội dung: bài website, case study, video, sale kit, tin tức, tư liệu. Mỗi loại một chuỗi bước do máy chủ khai (/api/dv/sx/loai); màn không tự ghi tên bước.
   Sx.mot(mã loại), Sx.tt(s), Sx.dau(s) dùng chung với dv-sx-mot.js */
const Sx = (() => {
  let ds = [];
  const MAU = { lam: ['xam', 'xanh', 'tim', 'troi'], duyet: ['cam'], xong: ['la'] };
  const mot = ma => ds.find(l => l.ma === ma), mau = (l, i) => { const k = l.buoc[i].kieu; return MAU[k][Math.min(l.buoc.slice(0, i).filter(b => b.kieu === k).length, MAU[k].length - 1)]; };
  const nap = async () => { ds = (await api.get('/api/dv/sx/loai')).ds; return ds; };
  const tt = s => { const l = mot(s.loai); return html`<span class="mk-tt ${mau(l, s.tt)}">${l.buoc[s.tt].ten}</span>`; };
  const dau = s => html`${s.tre ? html`<em class="mk-co do">Trễ</em>` : ''}${s.tra ? html`<em class="mk-co cam">Cần sửa</em>` : ''}`;
  const lam = s => s.lam2_id && s.tt > 2 ? s.lam2_id : s.lam_id || s.lam2_id;
  return { nap, mot, mau, tt, dau, lam, ds: () => ds };
})();
(() => {
  const XEM = [['bang', 'Theo bước'], ['ds', 'Danh sách']];
  App.page('san-xuat', {
    ten: 'Sản xuất nội dung', tenMenu: 'Sản xuất', icon: 'sua', quyen: ['lich-noi-dung'],
    async render(el, q) {
      const cac = await Sx.nap(), co = m => cac.some(l => l.ma === m);
      const L = { loai: co(q.loai) ? q.loai : co(nho.lay('sx-loai')) ? nho.lay('sx-loai') : cac[0].ma, q: '', ai: q.ai || '', tt: q.tt || '', trang: 1, moi_trang: soDong() };
      let xem = q.tt ? 'ds' : nho.lay('sx-xem') === 'ds' ? 'ds' : 'bang', d, luot = 0;
      ve(el, html`<div class="dau"><h1>Sản xuất nội dung</h1><div class="nhom-nut">${App.co('hm_giao') ? html`<button type="button" class="nut" data-nhap>${icon('len')}Nhập bảng cũ</button>` : ''}${App.co('ghi') ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm mới</button>` : ''}</div></div>
        <div class="tab gach sx-loai" role="group" aria-label="Loại nội dung">${cac.map(l => html`<button type="button" data-loai="${l.ma}" aria-pressed="${String(l.ma === L.loai)}">${l.ten}${l.mo ? html` <small class="so">${l.mo}</small>` : ''}</button>`)}</div><div class="dv-tt-dau" data-o></div>
        <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên, từ khóa" aria-label="Tìm" enterkeyhint="search">${App.co('xem_het') ? chon('ai', [['toi', 'Phần của tôi'], ...Mk.dsNguoi()], L.ai, { rong: 'Tất cả mọi người', nhan: 'Người làm' }) : ''}${chon('xem', XEM, xem, { nhan: 'Cách xem' })}</div><div data-noi></div>`);
      const noi = $('[data-noi]', el), loai = () => Sx.mot(L.loai), tim = id => (xem === 'bang' ? Object.values(d.cot).flatMap(c => c.ds) : d.ds).find(s => s.id === id);
      const ngay = s => s.xong ? fmt.ngay(s.xong_ngay) : s.han ? html`<span class="${s.tre ? 'qua-han' : ''}">${fmt.ngay(s.han)}<small>${hanChu(s.han)}</small></span>` : html`<span class="mo">Chưa có</span>`;
      const nut1 = s => { const v = ['duyet', 'toi'].find(k => s.nut.includes(k)), b = loai().buoc; return v ? html`<button type="button" class="nut ${v === 'duyet' ? 'chinh' : 'giao'}" data-lam="${v}" data-id="${s.id}">${v === 'duyet' ? 'Duyệt' : b[s.tt + 1].kieu === 'duyet' ? 'Gửi duyệt' : b[s.tt + 1].ten}</button>` : ''; };
      const phu = s => loai().cot.filter(c => c.kieu === 'chu' && s.nd[c.khoa]).slice(0, 2).map(c => s.nd[c.khoa]).join(', ');
      const the = s => html`<article class="dv-the" data-mo="${s.id}"><p>${Sx.dau(s)}</p><button type="button" class="dv-ten">${s.ten}</button><footer>${Sx.lam(s) ? ddNV(Sx.lam(s)) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<span class="mo">${Sx.lam(s) ? App.tenNV(Sx.lam(s)) : 'Chưa giao'}</span>${s.xong || s.han ? html`<span class="dv-han ${s.tre ? 'qua-han' : ''}">${Mk.ngay(s.xong ? s.xong_ngay : s.han)}</span>` : ''}</footer></article>`;
      const VE = {
        bang: () => html`<div class="dv-kb sx-kb" style="--cot:${loai().buoc.length}">${loai().buoc.map((b, i) => html`<section data-cot="${i}"><h3 class="m-${Sx.mau(loai(), i)}"><i></i>${b.ten}<span class="so">${d.cot[i].so}</span></h3><div data-ds>${d.cot[i].ds.map(the)}${d.cot[i].so ? '' : html`<p class="mo">Trống</p>`}</div>${d.cot[i].so > d.cot[i].ds.length ? html`<button type="button" class="nut" data-them-cot="${i}">Xem thêm ${d.cot[i].so - d.cot[i].ds.length}</button>` : ''}</section>`)}</div>`,
        ds: () => html`<div class="bang the">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang"><thead><tr><th>${loai().ten}</th><th>Người làm</th><th>Bước</th><th>Hạn</th><th><span class="an-chu">Thao tác</span></th></tr></thead><tbody>${d.ds.map(s => html`<tr data-mo="${s.id}"><td class="dau-the"><button type="button" class="dv-ten">${s.ten}</button><span class="dv-dau">${Sx.dau(s)}</span>${phu(s) ? html`<small class="mo">${phu(s)}</small>` : ''}</td><td data-nhan="Người làm">${Mk.nguoi(Sx.lam(s))}</td><td data-nhan="Bước">${Sx.tt(s)}</td><td data-nhan="${s.xong ? 'Xong ngày' : 'Hạn'}">${ngay(s)}</td><td class="dv-nut ${nut1(s) ? '' : 'bo-dd'}"><div>${nut1(s)}</div></td></tr>`)}</tbody></table>`
          : trong(L.q || L.ai || L.tt ? 'Không có mục nào khớp' : `Chưa có mục nào ở ${loai().ten}`, L.q || L.ai || L.tt ? 'Đổi hoặc bỏ bớt bộ lọc.' : 'Bấm Thêm mới, hoặc Nhập bảng cũ để chuyển từ Lark, Excel sang.')}</div>`,
      };
      const tai = async () => {
        const l = ++luot, { tt, trang, moi_trang, ...loc } = L, kq = await App.nap(noi, () => api.get('/api/dv/sx' + (xem === 'bang' ? '/bang' : ''), xem === 'bang' ? loc : L));
        if (l !== luot) return; d = kq; const s = d.so;
        ve($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: xem === 'ds' ? L.tt : '', nhan: 'Tình trạng', ds: [{ khoa: '', ten: 'Tất cả', so: s.tong, icon: 'cot', mau: 'xanh' }, { khoa: 'lam', ten: 'Đang làm', so: s.lam, icon: 'sua', mau: 'troi' }, { khoa: 'cho', ten: 'Chờ duyệt', so: s.cho, icon: 'dong_ho', mau: 'cam' }, { khoa: 'xong', ten: 'Xong', so: s.xong, icon: 'xong', mau: 'la' }, { khoa: 'tre', ten: 'Trễ', so: s.tre, icon: 'canh', mau: s.tre ? 'do' : 'xam' }, { khoa: 'chua', ten: 'Chưa giao', so: s.chua, icon: 'nguoi', mau: s.chua ? 'cam' : 'xam' }] }));
        ve(noi, VE[xem]());
      };
      const doiXem = k => { xem = k; nho.dat('sx-xem', k); $('[name=xem]', el).value = k; if (k === 'bang') L.tt = ''; ve(noi, ''); };
      const taiLai = Mk.taiBao(el, noi, tai);
      on(el, 'click', '[data-loc]', () => { if (xem !== 'ds') doiXem('ds'); });
      on(el, 'change', '[name=xem]', s => doiXem(s.value));
      Mk.ganLoc(el, L, () => { delete L.xem; return taiLai(); });
      on(el, 'click', '[data-loai]', b => { Object.assign(L, { loai: b.dataset.loai, tt: '', trang: 1 }); nho.dat('sx-loai', L.loai); $$('[data-loai]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); ve(noi, ''); taiLai(); });
      on(el, 'click', '[data-them]', b => App.lam(b, () => App.suaSx(null, L.loai)));
      on(el, 'click', '[data-nhap]', () => App.nhapBang(L.loai));
      on(el, 'click', '[data-lam]', b => App.buocSx(tim(+b.dataset.id), b.dataset.lam, () => App.lamMoi()));
      on(el, 'click', '[data-mo]', (b, e) => { if (!e.target.closest('[data-lam], a')) App.lam(b, () => App.moSx(+b.dataset.mo)); });
      on(el, 'click', '[data-them-cot]', b => App.lam(b, async () => { const i = b.dataset.themCot, { tt, trang, moi_trang, ...loc } = L, x = (await api.get('/api/dv/sx/bang', { ...loc, cot: i, tu: d.cot[i].ds.length })).cot[i]; d.cot[i].ds.push(...x.ds); ve(noi, VE.bang()); }));
      await tai();
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#san-xuat'); App.moSx(+q.mo); });
    },
  });
})();

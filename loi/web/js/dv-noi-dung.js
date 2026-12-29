'use strict';
/* Lịch nội dung: lịch tháng, bảng theo trạng thái, danh sách. Kéo bài sang ngày khác là dời ngày, sang cột khác là làm bước tương ứng */
(() => {
  const XEM = [['lich', 'Lịch tháng'], ['bang', 'Theo trạng thái'], ['ds', 'Danh sách']], THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'], MOI_O = 3;
  const dau = b => b.tre ? html`<em class="mk-co do">Quá ngày</em>` : b.gap ? html`<em class="mk-co cam">Sắp đăng, chưa duyệt</em>` : b.tra ? html`<em class="mk-co cam">Cần sửa</em>` : '';
  const vien = b => html`<button type="button" class="mk-vien t${b.tt} ${b.tre ? 'tre' : ''}" data-mo="${b.id}" draggable="${String(b.tt < 5 && b.nut.includes('sua'))}" title="${b.ten}, ${Mk.KENH[b.kenh][0]}, ${Mk.TT_BAI[b.tt].toLowerCase()}">${Mk.o1(b.kenh)}<span>${b.ten}</span></button>`;
  App.page('lich-noi-dung', {
    ten: 'Lịch nội dung', icon: 'lich',
    async render(el, q) {
      const L = { q: '', kenh: '', cd: '', nh: q.nh || '', viet: '', tg: DvKy.doc('lich-noi-dung', q), tt: q.tt || '', trang: 1, moi_trang: soDong() }, dt = dienThoai(), het = App.co('xem_het');
      let xem = q.tt || 'ky' in q && !q.xem ? 'ds' : XEM.some(x => x[0] === q.xem) ? q.xem : nho.lay('mk-xem') || 'lich', thang = homNay().slice(0, 7), d, luot = 0;
      const [cd, ch] = await Promise.all([api.get('/api/dv/cd/chon').catch(() => ({ ds: [] })), api.get('/api/dv/bai/chon').catch(() => ({}))]);
      ve(el, html`<div class="dau"><h1>Lịch nội dung</h1>${App.co('ghi') ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-them>${icon('them')}Thêm bài</button></div>` : ''}</div><div class="dv-tt-dau" data-o></div>
        <div class="mk-thanh-xem"><div class="tab gach" role="group" aria-label="Cách xem">${XEM.map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(k === xem)}">${t}</button>`)}</div><div class="mk-thang" data-thang></div></div>
        <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm bài" aria-label="Tìm bài" enterkeyhint="search">${DvKy.o('lich-noi-dung', L.tg)}${chon('kenh', Object.entries(Mk.KENH).map(([k, v]) => [k, v[0]]), '', { rong: 'Tất cả kênh', nhan: 'Kênh' })}${cd.ds.length ? chon('cd', cd.ds.map(c => [c.id, c.ten]), '', { rong: 'Tất cả chiến dịch', nhan: 'Chiến dịch' }) : ''}${ch.nh?.length ? chon('nh', ch.nh.map(k => [k.id, k.ten]), L.nh, { rong: 'Tất cả kênh lãnh đạo', nhan: 'Kênh lãnh đạo' }) : ''}${het ? chon('viet', [['toi', 'Bài của tôi'], ...Mk.dsNguoi(), ...Mk.locKhach(ch.dt)], '', { rong: 'Tất cả người viết', nhan: 'Người viết' }) : ''}</div>${DvKy.dong('lich-noi-dung')}<div data-noi></div>`);
      const noi = $('[data-noi]', el), tatCa = () => xem === 'bang' ? Object.values(d.cot).flatMap(c => c.ds) : d.ds, tim = id => tatCa().find(b => b.id === id);
      const VE = {
        lich() {
          const ngay = Array.from({ length: soNgay(d.tu, d.den) + 1 }, (_, i) => congNgay(d.tu, i)), theo = Object.groupBy ? Object.groupBy(d.ds, b => b.ngay) : d.ds.reduce((o2, b) => ((o2[b.ngay] ||= []).push(b), o2), {}), nay = homNay();
          const chua = d.chua_ngay ? html`<p class="mk-duoi"><button type="button" class="nut mk-nho" data-xem-ds>${d.chua_ngay} bài chưa có ngày đăng</button></p>` : '';
          if (dt) { const co = ngay.filter(n => theo[n] && n.startsWith(d.thang)); return html`${co.length ? co.map(n => html`<section class="tm-the mk-ngay ${n === nay ? 'nay' : ''}"><h3>${THU[(new Date(n + 'T00:00').getDay() + 6) % 7]}, ${Mk.ngay(n)}</h3><ul class="dv-gon">${theo[n].map(dong)}</ul></section>`) : trong('Tháng này chưa có bài nào')}${chua}`; }
          return html`<div class="mk-lich"><div class="mk-lich-dau">${THU.map(t => html`<span>${t}</span>`)}</div><div class="mk-lich-o">${ngay.map(n => { const ds = theo[n] || []; return html`<div class="${n.startsWith(d.thang) ? '' : 'ngoai'} ${n === nay ? 'nay' : ''}" data-ngay="${n}"><header><b class="so">${+n.slice(8)}</b>${App.co('ghi') ? html`<button type="button" data-them="${n}" aria-label="Thêm bài ngày ${Mk.ngay(n)}">${icon('them')}</button>` : ''}</header>${ds.slice(0, MOI_O).map(vien)}${ds.length > MOI_O ? html`<button type="button" class="mk-nua" data-nua="${n}">${ds.length - MOI_O} bài nữa</button>` : ''}</div>`; })}</div></div>
            <p class="mk-ghichu">${Mk.TT_BAI.map((t, i) => html`<span class="mk-vien t${i}">${t}</span>`)}<small class="mo">Kéo bài sang ngày khác để dời ngày đăng</small></p>${d.thieu ? html`<p class="mo">Tháng này nhiều hơn 400 bài, lọc bớt để xem đủ.</p>` : ''}${chua}`;
        },
        bang: () => html`<div class="dv-kb mk-kb">${Mk.TT_BAI.map((t, i) => html`<section data-cot="${i}"><h3 class="m-${Mk.MAU_BAI[i]}"><i></i>${t}<span class="so">${d.cot[i].so}</span></h3><div data-ds>${d.cot[i].ds.map(b => html`<article class="dv-the" data-mo="${b.id}" draggable="true"><p>${Mk.o1(b.kenh)}${dau(b)}</p><button type="button" class="dv-ten">${b.ten}</button>${Mk.khach(b.dt.viet)}<footer>${b.viet_id ? ddNV(b.viet_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<span class="mo">${b.viet_id ? App.tenNV(b.viet_id) : b.dt.viet ? '' : 'Chưa giao'}</span>${b.ngay ? html`<span class="dv-han ${b.tre ? 'qua-han' : ''}">${Mk.ngay(b.tt === 5 ? b.dang_ngay : b.ngay)}</span>` : ''}</footer></article>`)}${d.cot[i].so ? '' : html`<p class="mo">Trống</p>`}</div>${d.cot[i].so > d.cot[i].ds.length ? html`<button type="button" class="nut" data-them-cot="${i}">Xem thêm ${d.cot[i].so - d.cot[i].ds.length}</button>` : ''}</section>`)}</div>`,
        ds: () => html`<div class="bang the">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang mk-bang-bai"><thead><tr><th>Bài</th><th>Kênh</th><th>Người viết</th><th>Ngày đăng</th><th>Trạng thái</th><th><span class="an-chu">Thao tác</span></th></tr></thead><tbody>${d.ds.map(b => html`<tr data-mo="${b.id}"><td class="dau-the"><button type="button" class="dv-ten">${b.ten}</button><span class="dv-dau">${dau(b)}</span>${b.nh || b.cd ? html`<small class="mo">${[b.nh, b.cd].filter(Boolean).join(', ')}</small>` : ''}</td><td data-nhan="Kênh">${Mk.kenh(b.kenh)}</td><td data-nhan="Người viết">${Mk.hai(b.viet_id, b.dt.viet)}</td><td data-nhan="Ngày đăng"><span class="${b.tre ? 'qua-han' : ''}">${b.tt === 5 ? fmt.ngay(b.dang_ngay) : b.ngay ? html`${fmt.ngay(b.ngay)}${b.gio ? ` ${b.gio}` : ''}` : html`<span class="mo">Chưa đặt</span>`}</span></td><td data-nhan="Trạng thái">${Mk.ttBai(b)}</td><td class="dv-nut ${nut1(b) ? '' : 'bo-dd'}"><div>${nut1(b)}</div></td></tr>`)}</tbody></table>` : trong(L.q || L.kenh || L.cd || L.nh || L.viet || L.tt || L.tg ? 'Không có bài nào khớp' : 'Chưa có bài nào', 'Bấm Thêm bài để ghi ý tưởng đầu tiên.')}</div>`,
      };
      const nut1 = b => { const v = ['duyet', 'dang', 'gui'].find(k => b.nut.includes(k)); return v ? html`<button type="button" class="nut ${v === 'duyet' ? 'chinh' : 'giao'}" data-lam="${v}" data-id="${b.id}">${{ duyet: 'Duyệt', dang: 'Ghi đã đăng', gui: 'Gửi duyệt' }[v]}</button>` : ''; };
      const dong = b => html`<li data-mo="${b.id}"><div class="mk-dong">${Mk.o1(b.kenh)}<div><button type="button" class="dv-ten">${b.ten}</button><small class="mo">${[b.gio, b.viet_id && App.tenNV(b.viet_id), ...(b.dt.viet || []).map(p => `${p.ten} (khách)`)].filter(Boolean).join(', ') || 'Chưa giao'}</small></div></div><span>${Mk.ttBai(b)}</span></li>`;
      const tai = async () => {
        const l = ++luot, { tt, trang, moi_trang, ...loc } = L;
        const kq = await App.nap(noi, () => api.get('/api/dv/bai' + { lich: '/lich', bang: '/bang', ds: '' }[xem], xem === 'ds' ? L : xem === 'lich' ? { ...loc, tg: '', thang } : loc)); /* lịch tháng đã tự có tháng */
        if (l !== luot) return; d = kq; const s = d.so; DvKy.cap(el, 'lich-noi-dung', L.tg, 'ngày đăng', { an: xem === 'lich' });
        veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: xem === 'ds' ? L.tt : '', nhan: 'Tình trạng', ds: [{ khoa: '', ten: 'Tất cả bài', so: s.tong, icon: 'lich', mau: 'xanh' }, { khoa: 'lam', ten: 'Đang soạn', so: s.lam, icon: 'sua', mau: 'troi' }, { khoa: 3, ten: 'Chờ duyệt', so: s.cho, icon: 'dong_ho', mau: 'cam' }, { khoa: 4, ten: 'Đã lên lịch', so: s.lich, icon: 'lich', mau: 'tim' }, { khoa: 5, ten: 'Đã đăng', so: s.dang, icon: 'xong', mau: 'la' }, { khoa: 'gap', ten: 'Cần duyệt gấp', so: s.gap, icon: 'canh', mau: s.gap ? 'cam' : 'xam' }, { khoa: 'tre', ten: 'Quá ngày', so: s.tre, icon: 'canh', mau: s.tre ? 'do' : 'xam' }] }));
        ve($('[data-thang]', el), xem === 'lich' ? html`<button type="button" class="nut-icon" data-lui="-1" aria-label="Tháng trước">${icon('trai')}</button><b>Tháng ${+thang.slice(5)}/${thang.slice(0, 4)}</b><button type="button" class="nut-icon" data-lui="1" aria-label="Tháng sau">${icon('phai')}</button>${thang === homNay().slice(0, 7) ? '' : html`<button type="button" class="nut mk-nho" data-nay>Tháng này</button>`}` : '');
        veEm(noi, VE[xem]());
      };
      const boTg = () => { L.tg = ''; DvKy.luu('lich-noi-dung', ''); }; /* số ở lịch tháng đếm mọi lúc, bấm vào thì danh sách cũng phải là mọi lúc */
      const doiXem = k => { xem = k; nho.dat('mk-xem', k); $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.xem === k))); };
      on(el, 'click', '[data-loc]', () => { if (xem === 'lich') boTg(); if (xem !== 'ds') { doiXem('ds'); noi.classList.add('cho-doi'); } }); /* bấm ô đếm là muốn xem đúng các bài đó: chuyển sang danh sách */
      const taiLai = Mk.taiBao(el, noi, tai); Mk.ganLoc(el, L, taiLai);
      on(el, 'click', '[data-xem]', b => { doiXem(b.dataset.xem); if (xem !== 'ds') L.tt = ''; noi.classList.add('cho-doi'); taiLai(); });
      on(el, 'click', '[data-xem-ds]', () => { boTg(); doiXem('ds'); L.tt = 'lam'; L.trang = 1; noi.classList.add('cho-doi'); taiLai(); });
      on(el, 'click', '[data-lui]', b => { const [y, m] = thang.split('-').map(Number), x = new Date(y, m - 1 + +b.dataset.lui, 1); thang = `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`; taiLai(); });
      on(el, 'click', '[data-nay]', () => { thang = homNay().slice(0, 7); taiLai(); });
      on(el, 'click', '[data-them]', b => App.lam(b, () => App.suaBai(null, b.dataset.them ? { ngay: b.dataset.them } : { ...(L.kenh ? { kenh: L.kenh } : {}), ...(L.cd ? { cd_id: +L.cd } : {}), ...(L.nh ? { kenh: 'in', nh_id: +L.nh } : {}) })));
      on(el, 'click', '[data-lam]', b => App.buocBai(+b.dataset.id, b.dataset.lam, () => App.lamMoi()));
      on(el, 'click', '[data-mo]', (b, e) => { if (!e.target.closest('[data-lam], a')) App.lam(b, () => App.moBai(+b.dataset.mo)); });
      on(el, 'click', '[data-nua]', b => { const n = b.dataset.nua, h = App.modal({ tieuDe: `Bài ngày ${fmt.ngay(n)}`, than: html`<ul class="dv-gon">${d.ds.filter(x => x.ngay === n).map(dong)}</ul>` }); on(h, 'click', '[data-mo]', x => { h.dong(); App.moBai(+x.dataset.mo); }); });
      on(el, 'click', '[data-them-cot]', b => App.lam(b, async () => { const i = b.dataset.themCot, { tt, trang, moi_trang, ...loc } = L, x = (await api.get('/api/dv/bai/bang', { ...loc, cot: i, tu: d.cot[i].ds.length })).cot[i]; d.cot[i].ds.push(...x.ds); veEm(noi, VE.bang()); }));
      /* Kéo thả dùng chung cho lịch và bảng */
      let dang = null; const DICH = '[data-ngay], [data-cot]', noiCu = b => xem === 'lich' ? b.ngay : String(b.tt), noiMoi = c => c.dataset.ngay || c.dataset.cot;
      on(noi, 'dragstart', '[draggable=true]', (t, e) => { dang = tim(+t.dataset.mo); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dang.ten); t.classList.add('keo'); });
      on(noi, 'dragend', '[draggable=true]', t => { t.classList.remove('keo'); $$('.nhan', noi).forEach(c => c.classList.remove('nhan')); dang = null; });
      on(noi, 'dragover', DICH, (c, e) => { if (!dang || noiMoi(c) === noiCu(dang)) return; e.preventDefault(); $$('.nhan', noi).forEach(x => x !== c && x.classList.remove('nhan')); c.classList.add('nhan'); });
      on(noi, 'drop', DICH, (c, e) => {
        e.preventDefault(); const b = dang, toi = noiMoi(c); if (!b || toi === noiCu(b)) return;
        if (xem === 'lich') return App.lam(null, async () => { await api.post('/api/dv/bai/ngay', { id: b.id, ngay: toi }); await tai(); }, `Đã dời sang ${Mk.ngay(toi)}`);
        const n = +toi, v = n <= 2 && b.tt <= 2 ? 'chuyen' : n === 3 && b.tt <= 2 ? 'gui' : n === 4 && b.tt === 3 ? 'duyet' : n === 5 && b.tt === 4 ? 'dang' : n === 1 && b.tt === 3 ? (b.nut.includes('tra') ? 'tra' : 'rut') : n === 1 && b.tt > 3 ? 'mo_lai' : '';
        if (!v) return App.toast('Bài phải đi lần lượt từng bước', 'loi');
        if (!b.nut.includes(v)) return App.toast(v === 'duyet' ? 'Bạn không duyệt được bài này' : 'Bạn không có quyền làm bước này', 'loi');
        if (v === 'chuyen') return App.lam(null, async () => { await api.post('/api/dv/bai/buoc', { id: b.id, viec: v, toi: n }); await tai(); }, `Đã chuyển sang ${Mk.TT_BAI[n]}`);
        App.buocBai(b.id, v, () => App.lamMoi());
      });
      await tai();
    },
  });
})();

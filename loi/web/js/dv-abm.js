'use strict';
/* Khách mục tiêu (ABM), chỉ dùng nội bộ: danh sách, theo giai đoạn, theo thị trường, phễu; hai tab phụ ở dv-abm-tra.js, ngăn chi tiết ở dv-abm-mot.js.
   Abm.nap() tải danh mục (giai đoạn, hạng, vai, kênh... do máy chủ khai), Abm.k() đọc danh mục, còn lại là các nhãn dùng chung ba tệp. */
const Abm = (() => {
  let k = null;
  const MAU_GD = ['xam', 'xanh', 'tim', 'troi', 'cam', 'la', 'do', 'xam'], MAU_AVL = { chua: 'xam', nop: 'cam', duyet: 'la', tu_choi: 'do' };
  const nap = async () => k = await api.get('/api/dv/abm/khai');
  const gd = i => html`<span class="mk-tt ${MAU_GD[i]}">${k.gd[i]}</span>`;
  const hang = h => h ? html`<i class="abm-hang h-${h}" title="Hạng ${k.hang[h]}">${h}</i>` : html`<i class="abm-hang" title="Chưa xếp hạng">?</i>`;
  const avl = x => x.avl ? html`<span class="mk-tt ${MAU_AVL[x.avl]}">${k.avl[x.avl]}</span>` : html`<span class="mo">${x.avl_chu || 'Chưa ghi'}</span>`;
  const diem = x => x.diem == null ? html`<span class="mo">Chưa chấm đủ</span>` : html`<span class="so"><b>${x.diem}</b>/100</span>`;
  const co = x => html`${x.thieu ? html`<em class="mk-co cam">Thiếu người quyết định</em>` : ''}${x.lau ? html`<em class="mk-co cam">30 ngày chưa chạm</em>` : ''}`;
  const doi = ds => Object.entries(ds);
  /* Cả danh sách khách và phần giao việc chỉ dành cho cấp quản lý, khớp thay_het, la_ql ở dv_abm.py */
  const het = () => App.co('xem_het') && App.co('hm_duyet'), ql = () => het() && App.co('hm_giao') && App.co('ghi');
  return { nap, het, ql, k: () => k, gd, MAU_GD, hang, avl, diem, co, doi };
})();
(() => {
  const TAB = [['kh', 'Khách'], ['td', 'Thông điệp theo vai trò'], ['tc', 'Tiêu chuẩn theo thị trường']], XEM = [['ds', 'Bảng'], ['bang', 'Theo giai đoạn'], ['thi-truong', 'Theo thị trường'], ['pheu', 'Phễu']];
  const tiep = x => x.tiep ? html`<span class="${x.tiep.qua ? 'qua-han' : ''}">${fmt.ngay(x.tiep.ngay)}<small>${x.tiep.qua ? 'Quá hạn. ' : ''}${x.tiep.nd}</small></span>` : html`<span class="mo">${x.gd > 4 ? '' : 'Chưa có'}</span>`;

  const manKhach = async (el, q) => {
    const k = Abm.k(), L = { q: '', hang: q.hang || '', thi_truong: '', nhom: '', gd: q.gd || '', ai: q.ai || '', avl: '', tg: DvKy.doc('khach-muc-tieu', q), tt: q.tt || '', trang: 1, moi_trang: soDong() }, gap = new Set();
    let xem = q.tt ? 'ds' : XEM.some(x => x[0] === nho.lay('abm-xem')) ? nho.lay('abm-xem') : 'ds', d, luot = 0;
    const muc = ds => [...ds.map(x => [x.ten, `${x.ten} (${x.so})`]), ['-', 'Chưa ghi']];
    ve(el, html`<div class="dv-tt-dau" data-o></div>
      <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên, mã, nước" aria-label="Tìm khách" enterkeyhint="search">${chon('xem', XEM, xem, { nhan: 'Cách xem' })}${chon('hang', [...Abm.doi(k.hang), ['-', 'Chưa xếp hạng']], L.hang, { rong: 'Mọi hạng', nhan: 'Hạng khách' })}${chon('thi_truong', muc(k.thi_truong), '', { rong: 'Tất cả thị trường', nhan: 'Thị trường' })}${chon('nhom', muc(k.nhom), '', { rong: 'Tất cả nhóm', nhan: 'Nhóm sản phẩm' })}${chon('gd', k.gd.map((t, i) => [i, t]), L.gd, { rong: 'Mọi giai đoạn', nhan: 'Giai đoạn' })}${Abm.het() ? chon('ai', [['toi', 'Phần của tôi'], ['-', 'Chưa giao'], ...Mk.dsNguoi()], L.ai, { rong: 'Tất cả mọi người', nhan: 'Người phụ trách' }) : ''}${chon('avl', [...Abm.doi(k.avl), ['-', 'Chưa ghi']], '', { rong: 'Mọi mức AVL', nhan: 'Danh sách nhà cung cấp (AVL)' })}${DvKy.o('khach-muc-tieu', L.tg)}</div>${DvKy.dong('khach-muc-tieu')}<div data-noi></div>`);
    const noi = $('[data-noi]', el), gui = () => { const { trang, moi_trang, tt, tg, ...loc } = L; return xem === 'ds' ? { ...loc, tt, trang, moi_trang } : xem === 'pheu' ? { ...loc, tg } : loc; };
    const dangLoc = () => ['q', 'hang', 'thi_truong', 'nhom', 'gd', 'ai', 'avl', 'tt'].some(x => L[x]);
    const rong = () => trong(dangLoc() ? 'Không có khách nào khớp' : 'Chưa có khách mục tiêu nào', dangLoc() ? 'Đổi hoặc bỏ bớt bộ lọc.' : Abm.ql() ? 'Bấm Thêm khách, hoặc Nhập từ Excel để đưa cả danh sách vào.' : 'Khi bạn phụ trách một khách hoặc được giao việc tiếp cận, khách hiện ở đây.');
    const dau = html`<thead><tr><th>Khách</th><th>Giai đoạn</th><th>Người phụ trách</th><th>Điểm</th><th>AVL</th><th>Chạm gần nhất</th><th>Việc tiếp theo</th></tr></thead>`;
    const dong = x => html`<tr data-mo="${x.id}"><td class="dau-the"><span class="abm-ten">${Abm.hang(x.hang)}<button type="button" class="dv-ten">${x.ten}</button></span><span class="dv-dau">${Abm.co(x)}</span><small class="mo">${[x.ma, x.nuoc, x.thi_truong !== x.nuoc && x.thi_truong, x.nhom].filter(Boolean).join(', ')}</small></td><td data-nhan="Giai đoạn">${Abm.gd(x.gd)}</td><td data-nhan="Phụ trách">${Mk.nguoi(x.lam_id)}</td><td data-nhan="Điểm" class="bo-dd">${Abm.diem(x)}</td><td data-nhan="AVL" class="bo-dd">${Abm.avl(x)}</td><td data-nhan="Chạm gần nhất" class="bo-dd">${x.cham_cuoi ? fmt.ngay(x.cham_cuoi) : html`<span class="mo">Chưa chạm</span>`}</td><td data-nhan="Việc tiếp theo" class="abm-tiep">${tiep(x)}</td></tr>`;
    const the = x => html`<article class="dv-the abm-the" data-mo="${x.id}"><p>${Abm.co(x)}</p><span class="abm-ten">${Abm.hang(x.hang)}<button type="button" class="dv-ten">${x.ten}</button></span>${x.tiep ? html`<small class="${x.tiep.qua ? 'qua-han' : 'mo'}">${Mk.ngay(x.tiep.ngay)}: ${x.tiep.nd.slice(0, 80)}</small>` : ''}<footer>${x.lam_id ? ddNV(x.lam_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<span class="mo">${x.lam_id ? App.tenNV(x.lam_id) : 'Chưa giao'}</span>${x.diem == null ? '' : html`<b class="so" title="Điểm trên 100">${x.diem}</b>`}</footer></article>`;
    const VE = {
      ds: () => html`<div class="bang the">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang abm-bang">${dau}<tbody>${d.ds.map(dong)}</tbody></table>` : rong()}</div>`,
      bang: () => html`<div class="dv-kb sx-kb" style="--cot:${k.gd.length}">${k.gd.map((t, i) => html`<section data-cot="${i}"><h3 class="m-${Abm.MAU_GD[i]}"><i></i>${t}<span class="so">${d.cot[i].so}</span></h3><div data-ds>${d.cot[i].ds.map(the)}${d.cot[i].so ? '' : html`<p class="mo">Trống</p>`}</div>${d.cot[i].so > d.cot[i].ds.length ? html`<button type="button" class="nut" data-them-cot="${i}">Xem thêm ${d.cot[i].so - d.cot[i].ds.length}</button>` : ''}</section>`)}</div>`,
      'thi-truong': () => html`<div class="bang the">${d.gom.length ? html`<table class="dv-bang abm-bang">${dau}${d.gom.map(g => html`<tbody class="dv-nhom ${gap.has(g.khoa) ? 'gap' : ''}"><tr class="dv-nhom-dau"><td colspan="7"><button type="button" data-gap="${g.khoa}" aria-expanded="${String(!gap.has(g.khoa))}">${icon('xuong')}<b>${g.ten || 'Chưa ghi thị trường'}</b><small class="so">${g.tong} khách</small>${g.a ? html`<small class="so">${g.a} hạng A</small>` : ''}${g.bao_gia ? html`<small class="so">${g.bao_gia} có báo giá</small>` : ''}${g.thang ? html`<small class="so">${g.thang} thắng</small>` : ''}</button></td></tr>${gap.has(g.khoa) ? '' : html`${g.ds.map(dong)}${g.tong > g.ds.length ? html`<tr class="sx-them"><td colspan="7"><button type="button" class="nut" data-them-cum="${g.khoa}">Xem thêm ${g.tong - g.ds.length}</button></td></tr>` : ''}`}</tbody>`)}</table>${d.con ? html`<p class="mo">Còn ${d.con} thị trường chưa hiện. Lọc theo thị trường để xem.</p>` : ''}` : rong()}</div>`,
      pheu: () => d.tong ? html`<section class="tm-the abm-pheu"><h3>${icon('loc')}<span>Bao nhiêu khách đã đi tới từng mốc</span><small>trên ${fmt.so(d.tong)} khách</small></h3><ol>${d.ds.map(m => html`<li><span>${m.ten}</span><i aria-hidden="true"><b style="width:${(m.so / d.tong * 100).toFixed(1)}%"></b></i><b class="so">${fmt.so(m.so)}</b><small class="so mo">${fmt.pt(m.so, d.tong)}</small></li>`)}</ol><p class="mo">Mỗi khách chỉ tính một lần ở mỗi mốc, dù tiếp cận bao nhiêu lần. Các mốc đếm riêng nên mốc sau có thể nhiều hơn mốc trước khi việc trước đó chưa được ghi lại.</p></section>` : rong(),
    };
    const tai = async () => {
      const l = ++luot, kq = await App.nap(noi, () => api.get('/api/dv/abm' + (xem === 'ds' ? '' : '/' + xem), gui()));
      if (l !== luot) return; d = kq; const s = d.so; DvKy.cap(el, 'khach-muc-tieu', L.tg, 'ngày của từng mốc', { an: xem !== 'pheu' });
      const O = (khoa, ten, so, ic, mau) => ({ khoa, ten, so, icon: ic, mau: !so && khoa ? 'xam' : mau });
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: xem === 'ds' ? L.tt : '', nhan: 'Tình trạng', ds: [O('', 'Tổng khách', s.tong, 'dich', 'xanh'), O('dang', 'Đang tiếp cận', s.dang, 'chat', 'troi'), O('bao_gia', 'Có báo giá', s.bao_gia, 'tien', 'la'), O('qua', 'Việc quá hạn', s.qua, 'canh', 'do'), O('lau', '30 ngày chưa chạm', s.lau, 'dong_ho', 'cam'), O('thieu', 'Thiếu người quyết định', s.thieu, 'khach', 'cam'), O('chua', 'Chưa giao', s.chua, 'nguoi', 'cam')] }));
      veEm(noi, VE[xem]());
    };
    const taiLai = Mk.taiBao(el, noi, tai), doiXem = x => { xem = x; nho.dat('abm-xem', x); $('[name=xem]', el).value = x; if (x !== 'ds') L.tt = ''; ve(noi, ''); };
    on(el, 'click', '[data-loc]', () => { if (xem !== 'ds') doiXem('ds'); });
    on(el, 'change', '[name=xem]', s => doiXem(s.value));
    Mk.ganLoc(el, L, () => { delete L.xem; return taiLai(); });
    on(el, 'click', '[data-mo]', b => App.lam(b, () => App.moAbm(+b.dataset.mo)));
    on(el, 'click', '[data-gap]', b => { const g = b.dataset.gap; gap[gap.has(g) ? 'delete' : 'add'](g); veEm(noi, VE['thi-truong']()); $$('[data-gap]', noi).find(x => x.dataset.gap === g)?.focus(); });
    on(el, 'click', '[data-them-cot]', b => App.lam(b, async () => { const i = b.dataset.themCot, x = (await api.get('/api/dv/abm/bang', { ...gui(), cot: i, tu: d.cot[i].ds.length })).cot[i]; d.cot[i].ds.push(...x.ds); veEm(noi, VE.bang()); }));
    on(el, 'click', '[data-them-cum]', b => App.lam(b, async () => { const g = d.gom.find(x => x.khoa === b.dataset.themCum), r = (await api.get('/api/dv/abm/thi-truong', { ...gui(), cum: g.khoa, tu: g.ds.length })).gom[0]; g.ds.push(...(r?.ds || [])); veEm(noi, VE['thi-truong']()); }));
    await tai();
  };

  App.page('khach-muc-tieu', {
    ten: 'Khách mục tiêu', icon: 'dich', quyen: ['chien-dich'],
    async render(el, q) {
      await Abm.nap();
      const tab = TAB.some(t => t[0] === q.tab) ? q.tab : 'kh', ql = Abm.ql();
      ve(el, html`<div class="dau"><div><h1>Khách mục tiêu</h1></div><div class="nhom-nut">${ql ? html`<button type="button" class="nut" data-nhap>${icon('len')}Nhập từ Excel</button>` : ''}${tab === 'kh' ? App.co('ghi') ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm khách</button>` : '' : ql ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm dòng</button>` : ''}</div></div>
        <p class="abm-noi-bo">${icon('khoa')}<b>Chỉ dùng nội bộ</b><span>Không gửi màn này ra ngoài đội.</span></p>
        <nav class="tab gach" aria-label="Phần">${TAB.map(([m, t]) => html`<button type="button" data-tab="${m}" aria-pressed="${String(m === tab)}">${t}</button>`)}</nav><div data-tab-noi></div>`);
      on(el, 'click', '[data-tab]', b => { location.hash = b.dataset.tab === 'kh' ? '#khach-muc-tieu' : '#khach-muc-tieu?tab=' + b.dataset.tab; });
      on(el, 'click', '[data-nhap]', () => App.nhapAbm());
      on(el, 'click', '[data-them]', b => App.lam(b, () => tab === 'kh' ? App.suaAbm() : App.suaTraAbm(tab)));
      const noi = $('[data-tab-noi]', el);
      await (tab === 'kh' ? manKhach(noi, q) : App.manTraAbm(noi, tab));
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#khach-muc-tieu'); App.moAbm(+q.mo); });
    },
  });
})();

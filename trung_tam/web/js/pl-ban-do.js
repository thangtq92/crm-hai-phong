'use strict';
/* Thẻ Bản đồ 5D của Phòng Công nghệ: dữ liệu đi từ đâu tới đâu, chỗ nào đang chạy hay vướng, agent nào đang làm. Số từ pl_ban_do.py, tự đổi bằng plHoi, hình và máy quay ở pl-ban-do-canh.js.
   Thứ đang chọn dùng chung một chuỗi với hình: n|<nơi>, d|<đường>, a|<phòng>|<agent> */
const B5D = '/tt/api/phong-lap-trinh/ban-do', B5D_BUOC = 3800, B5D_CHUA = 6; /* mili giây mỗi bước chạy thử; số dòng Chỗ chưa tự chạy hiện trước */
const B5D_TT = { tot: 'tot', canh: 'chu-y', nguy: 'xau', tat: '', ranh: 'dang' }, B5D_XEP = ['hong', 'dang', 'doan', 'cho', 'ranh', 'khong_ro', 'tat', 'chua'];
const B5D_DEM = { hong: 'vướng', dang: 'đang làm', doan: 'chưa chắc đang chạy', cho: 'đang chờ', ranh: 'sẵn sàng', tat: 'đang tắt', chua: 'chưa nạp', khong_ro: 'chưa đọc được' };
const b5dNhan = (muc, chu) => html`<span class="tt ${B5D_TT[muc] || ''}">${chu || B5D_MUC[muc][0]}</span>`, b5dMo = (dich, chu) => dich ? html`<a class="nut be" href="${dich}">${chu}</a>` : '';
const b5dCap = r => r.vua ? b5dNhan('tot', 'Đang chạy') : r.muc === 'tot' ? '' : b5dNhan(r.muc, r.muc === 'tat' ? 'Đang tắt' : '');
const b5dO = (ten, chu) => chu ? html`<div><dt>${ten}</dt><dd>${chu}</dd></div>` : '';

const b5dTheDay = (d, r, ten) => html`<div class="b5d-the"><h3>${b5dDau(r.muc)}${ten(r.tu)} ${icon('phai')}<span class="an-chu">tới</span> ${ten(r.den)} ${b5dNhan(r.muc, r.vua ? 'Đang chạy' : r.muc === 'tat' ? 'Đang tắt' : '')}</h3>
  <dl>${b5dO('Chở gì', r.cho)}${b5dO('Cách chạy', [r.cach, r.nhip].filter(Boolean).join('. '))}${b5dO('Lần gần nhất', r.luc ? fmt.gio(r.luc) : 'Chưa có số')}${b5dO('Số lượng', r.lan == null ? 'Chưa có số' : `${fmt.so(r.lan)} ${r.don_vi}${r.hong ? `, hỏng ${fmt.so(r.hong)}` : ''}`)}${b5dO(r.muc === 'canh' || r.muc === 'nguy' ? 'Vướng gì' : 'Ghi chú', r.chu || (r.muc === 'canh' || r.muc === 'nguy' ? 'Mở nơi xử lý để xem lý do' : ''))}</dl>${b5dMo(r.dich, r.muc === 'canh' || r.muc === 'nguy' ? 'Mở nơi xử lý' : 'Mở màn này')}</div>`;
const b5dTheNoi = (d, n, ten) => {
  const day = d.day.filter(r => r.tu === n.id || r.den === n.id), chua = (n.o || []).filter(m => !day.some(r => r.tu === m || r.den === m)), nut = (ds, k) => ds.length ? html`<ul>${ds.map(r => html`<li><button type="button" class="b5d-lien" data-b5d-chon="d|${r.id}">${b5dDau(r.muc)}${ten(r[k])}<small class="mo">${r.cho}</small></button></li>`)}</ul>` : '';
  return html`<div class="b5d-the"><h3>${b5dDau(n.muc)}${n.ten} ${b5dNhan(n.muc, n.muc === 'tat' && n.chu ? n.chu : '')}</h3><p class="mo">${n.viec}${n.muc !== 'tat' && n.chu ? `. ${n.chu}` : ''}</p>
    <dl>${b5dO('Gửi đi', nut(day.filter(r => r.tu === n.id), 'den'))}${b5dO('Nhận về', nut(day.filter(r => r.den === n.id), 'tu'))}${b5dO('Có thể nối thêm', chua.map(ten).join(', '))}</dl>${b5dMo(n.dich, `Mở ${n.ten}`)}</div>`; };
const b5dTheAi = (p, v) => html`<div class="b5d-the"><h3>${plMat(v)}${v.nguoi}, ${v.ten} ${b5dNhan(B5D_AI[v.tt], v.ten_tt)}</h3><p class="mo">${v.viec}</p>
  <dl>${b5dO('Nhận gì', v.nhan)}${b5dO('Trả gì', v.tra)}${b5dO('Số việc', v.so ? `Đang làm ${v.so.dang}, chờ ${v.so.cho}, vướng ${v.so.hong}, xong ${v.so.xong}` : 'Chưa có số')}${b5dO('Tình hình', v.chu)}</dl>${b5dMo(p.dich, `Mở ${p.ten}`)}</div>`;

const veBanDo = async (el, q) => {
  let d = await api.get(B5D), chon = '', S = null, thu = null, hen = 0, het = false;
  const im = matchMedia('(prefers-reduced-motion: reduce)').matches, dong = new Set(dienThoai() ? d.nut.map(n => n.id) : []), o = k => $(`[data-b5d-${k}]`, el);
  let kieu = [q.canh, nho.lay('b5d_kieu')].find(k => B5D_KIEU[k]) || 'toi';
  ve(el, html`${plThe('phong-lap-trinh', 'ban-do')}<div class="dau"><div><h1>Bản đồ 5D</h1><p>Dữ liệu đi từ đâu tới đâu, chỗ nào đang vướng, agent nào đang làm. <span class="b5d-luc" data-b5d-luc></span></p></div></div>
    <ul class="gh-tom" data-b5d-tom></ul>
    <section class="khoi c5"><div class="c5-dau"><div class="tab" role="group" aria-label="Kiểu nhìn">${Object.entries(B5D_KIEU).map(([k, c]) => html`<button type="button" data-b5d-kieu="${k}">${c.ten}</button>`)}</div><p class="mo">Bấm một nơi hoặc một dây để xem. Kéo để xoay.</p></div>
      <div class="c5-khung b5d-khung"><canvas tabindex="0" role="img" aria-label="Bản đồ dữ liệu: hệ thống ngoài, Trung tâm, các dự án, bốn phòng AI và người dùng. Các danh sách bên dưới có đủ thông tin. Phím mũi tên để xoay, cộng trừ để phóng."></canvas><div class="c5-nhan" aria-hidden="true"></div>
        <div class="c5-nut"><button type="button" data-b5d-may="gan" aria-label="Lại gần">${icon('them')}</button><button type="button" data-b5d-may="xa" aria-label="Ra xa"><span aria-hidden="true">−</span></button>${im ? '' : html`<button type="button" data-b5d-may="chay" aria-label="Cho hình chuyển động" aria-pressed="true">${icon('lap')}</button>`}<button type="button" data-b5d-may="dau" aria-label="Về góc nhìn đầu">${icon('lui')}</button></div>
        <ul class="c5-chu" data-b5d-chu></ul><div data-b5d-buoc></div></div>
      <div class="b5d-tin" data-b5d-tin aria-live="polite"></div>
      <div class="b5d-thu"><h2>Chạy thử một luồng</h2><p class="mo">Minh họa đường đi của dữ liệu, không phải số thật.</p><div class="b5d-luong" data-b5d-luong></div></div></section>
    <div class="b5d-hai"><section class="khoi"><div class="khoi-dau"><h2>Đang vướng</h2></div><div data-b5d-vuong></div></section><section class="khoi"><div class="khoi-dau"><h2>Chỗ chưa tự chạy</h2></div><div data-b5d-chua></div></section></div>
    <section class="khoi"><div class="khoi-dau"><h2>Agent đang làm gì</h2><small>Bấm một agent để xem nhận gì, trả gì</small></div><div class="b5d-phong" data-b5d-phong></div></section>
    <section class="khoi"><div class="khoi-dau"><h2>Luồng dữ liệu</h2><small>Gom theo nơi gửi. Bấm một dòng để xem trên bản đồ</small></div><div class="b5d-ds" data-b5d-ds></div></section>`);

  const ten = id => d.nut.find(n => n.id === id)?.ten || '', phongCua = m => d.phong.find(p => p.ma === m), xau = r => r.muc === 'nguy' || r.muc === 'canh';
  const luong = () => thu && d.luong.find(l => l.ma === thu.ma);
  const con = () => { const [l, a, b] = chon.split('|'); return l === 'n' ? d.nut.some(n => n.id === a) : l === 'd' ? d.day.some(r => r.id === a) : !!phongCua(a)?.vai.some(v => v.ma === b); };

  const veTin = () => { const [l, a, b] = chon.split('|'), t = o('tin'); t.hidden = !!thu || !chon; if (t.hidden) return plVa(t, '');
    plVa(t, html`${l === 'd' ? b5dTheDay(d, d.day.find(r => r.id === a), ten) : l === 'n' ? b5dTheNoi(d, d.nut.find(n => n.id === a), ten) : b5dTheAi(phongCua(a), phongCua(a).vai.find(v => v.ma === b))}<button type="button" class="nut be b5d-dong" data-b5d-bo aria-label="Đóng thẻ này"><span aria-hidden="true">×</span></button>`); };
  const vePhong = () => plVa(o('phong'), html`${d.phong.map(p => { const chua = p.vai.every(v => v.tt === 'chua'), mu = p.vai.every(v => v.tt === 'khong_ro'), ds = [...p.vai].sort((x, y) => B5D_XEP.indexOf(x.tt) - B5D_XEP.indexOf(y.tt)), [l, m, a] = chon.split('|'), v = l === 'a' && m === p.ma && p.vai.find(x => x.ma === a);
    return html`<section><header><h3>${p.ten}${p.du_an ? html` <small class="mo">${p.du_an}</small>` : ''}</h3><a class="nut be" href="${p.dich}">Mở phòng</a></header>
      ${p.loi ? html`<p class="nhac vang">${icon('canh')}<span>${p.loi}</span></p>` : ''}${chua ? html`<p class="mo">Chưa nạp agent nào. Mở phòng để nạp ${p.vai.length} agent.</p>` : mu ? p.loi ? '' : html`<p class="mo">Chưa đọc được tình trạng agent.</p>` : html`<p class="b5d-dem">${B5D_XEP.filter(k => p.dem[k]).map(k => html`<span>${b5dDau(B5D_AI[k])}<b class="so">${p.dem[k]}</b> ${B5D_DEM[k]}</span>`)}</p>
      <ul class="b5d-ai">${ds.map(x => html`<li><button type="button" data-b5d-ai="a|${p.ma}|${x.ma}" class="${x.tt}" aria-pressed="${v === x}">${plMat(x)}<span><b>${x.goi}</b><small>${x.ngan}</small><small>${b5dDau(B5D_AI[x.tt])}${x.ten_tt}</small></span></button></li>`)}</ul>${v ? b5dTheAi(p, v) : ''}`}</section>`; })}`);
  const veDs = () => plVa(o('ds'), html`${d.nut.map(n => [n, d.day.filter(r => r.tu === n.id)]).filter(x => x[1].length).map(([n, ds]) => html`<details data-b5d-nhom="${n.id}" ${dong.has(n.id) ? '' : 'open'}><summary>${b5dDau(n.muc)}<b>${n.ten}</b><small class="mo">${ds.length} luồng${ds.some(xau) ? `, ${ds.filter(xau).length} vướng` : ''}</small>${icon('xuong')}</summary><ul>${ds.map(r => html`<li><button type="button" class="b5d-dong-day" data-b5d-chon="d|${r.id}" aria-pressed="${chon === 'd|' + r.id}">${b5dDau(r.muc)}<span><b>Tới ${ten(r.den)}</b><small>${r.cho}</small></span>${b5dCap(r)}</button></li>`)}</ul></details>`)}`);
  const veDuoi = () => {
    plVa(o('vuong'), d.vuong.length ? html`<ul class="b5d-viec">${d.vuong.map(v => { const k = v.day ? 'd|' + v.day : v.nut ? 'n|' + v.nut : ''; return html`<li>${b5dDau(v.muc)}<button type="button" data-b5d-chon="${k}" ${k ? '' : 'disabled'}><b>${v.chu}</b><small>${v.cach}</small></button>${b5dMo(v.dich, 'Xử lý')}</li>`; })}</ul>` : html`<p class="b5d-yen">${icon('xong')}Không có chỗ nào vướng</p>`);
    plVa(o('chua'), d.chua.length ? html`<ul class="b5d-viec">${d.chua.slice(0, het ? undefined : B5D_CHUA).map(c => html`<li>${b5dDau('tat')}<span><b>${c.chu}</b><small>${c.cach}</small></span>${b5dMo(c.dich, 'Mở')}</li>`)}</ul>${!het && d.chua.length > B5D_CHUA ? html`<button type="button" class="nut be" data-b5d-het>Xem thêm ${d.chua.length - B5D_CHUA} chỗ</button>` : ''}` : html`<p class="b5d-yen">${icon('xong')}Mọi chỗ đều đã tự chạy</p>`);
  };
  const veSo = () => {
    const chay = d.day.filter(r => r.vua).length, vuong = d.vuong.length, lam = d.phong.reduce((a, p) => a + p.vai.filter(v => v.tt === 'dang').length, 0), tong = d.phong.reduce((a, p) => a + p.vai.length, 0);
    plVa(o('tom'), html`<li><small>Luồng đang chạy</small><b class="so">${chay}</b><em>trên ${d.day.length} luồng</em></li><li class="${vuong ? 'xau' : ''}"><small>Chỗ đang vướng</small><b class="so">${vuong}</b><em>${vuong ? 'Kèm cách xử lý ở dưới' : 'Không có chỗ nào'}</em></li><li><small>Agent đang làm</small><b class="so">${lam}</b><em>trên ${tong} agent</em></li><li><small>Chỗ chưa tự chạy</small><b class="so">${d.chua.length}</b><em>${d.chua.length ? 'Còn phải nối hoặc bấm tay' : 'Đã nối đủ'}</em></li>`);
    veTin(); vePhong(); veDs(); veDuoi(); veThu();
  };

  /* Chạy thử: từng bước sáng nơi gửi, dây, nơi nhận. Bật giảm chuyển động thì không tự chuyển bước, người xem bấm Tiến */
  const veThu = () => {
    const l = luong(), n = l?.buoc.length, b = l?.buoc[thu.i];
    plVa(o('luong'), html`${d.luong.map(x => html`<button type="button" data-b5d-thu="${x.ma}" aria-pressed="${x === l}"><b>${x.ten}</b><small>${x.ta}</small></button>`)}`);
    plVa(o('buoc'), b ? html`<div class="b5d-chay"><ol aria-hidden="true">${l.buoc.map((x, i) => html`<li class="${i < thu.i ? 'qua' : i === thu.i ? 'nay' : ''} ${x.co ? '' : 'khong'}"></li>`)}</ol>
      <div class="b5d-loi" aria-live="polite"><p><b class="so">Bước ${thu.i + 1}/${n}</b> <span>${ten(b.tu)} ${icon('phai')}<span class="an-chu">tới</span> ${ten(b.den)}</span>${b.co ? '' : html` <span class="tt">Chưa nối</span>`}</p><p>${b.chu}</p></div>
      <div class="b5d-dk"><button type="button" class="nut" data-b5d-di="-1" ${thu.i ? '' : 'disabled'}>${icon('trai')}<span>Lùi</span></button>${im ? '' : html`<button type="button" class="nut" data-b5d-di="0"><span>${thu.chay ? 'Dừng' : thu.i === n - 1 ? 'Chạy lại' : 'Chạy tiếp'}</span></button>`}<button type="button" class="nut" data-b5d-di="1" ${thu.i < n - 1 ? '' : 'disabled'}>${icon('phai')}<span>Tiến</span></button><button type="button" class="nut" data-b5d-thoat><span>Đóng</span></button></div></div>` : ''); $('.b5d-khung', el).classList.toggle('b5d-dang', !!b);
  };
  const hienThu = () => { clearTimeout(hen); veTin(); veThu(); S?.dung(true); if (thu?.chay) hen = setTimeout(tiep, B5D_BUOC); };
  const tiep = () => { if (!el.isConnected || !thu) return; if (document.hidden) return void (hen = setTimeout(tiep, B5D_BUOC)); if (thu.i >= luong().buoc.length - 1) { thu.chay = false; return veThu(); } thu.i++; hienThu(); };
  const thoat = () => { clearTimeout(hen); thu = null; };

  const toi = (noi, block) => noi.scrollIntoView({ block, behavior: im ? 'auto' : 'smooth' });
  const datChon = (k, cuon) => { thoat(); chon = k && k !== chon ? k : ''; veTin(); veThu(); vePhong(); veDs(); S?.dung(true); if (chon && cuon !== 'dung') toi(o('tin'), cuon ? 'end' : 'nearest'); };
  const datKieu = k => { kieu = k; const K = B5D_KIEU[k], g = $('.b5d-khung', el); g.style.background = K.nen; g.classList.toggle('c5-sang', !!K.sang); $$('[data-b5d-kieu]', el).forEach(b => b.setAttribute('aria-pressed', b.dataset.b5dKieu === k));
    ve(o('chu'), html`${['tot', 'canh', 'nguy', 'tat'].map(m => html`<li>${b5dDau(m)}${B5D_MUC[m][0]}</li>`)}<li>${b5dDau('ranh')}${B5D_RANH[0]}</li>${im ? '' : html`<li><i class="b5d-hat"></i>Hạt chạy: vừa có dữ liệu</li>`}`); };

  datKieu(kieu); veSo();
  S = b5dSan(el, { khi: k => { if (k || chon || thu) datChon(k); }, lam: doc => { const l = luong(); return b5dLam(d, { chon: thu ? '' : chon, buoc: l ? { ...l.buoc[thu.i], qua: l.buoc.slice(0, thu.i) } : null, kieu, doc, im }); } });
  on(el, 'click', '[data-b5d-kieu]', b => { nho.dat('b5d_kieu', b.dataset.b5dKieu); datKieu(b.dataset.b5dKieu); S?.dung(); });
  on(el, 'click', '[data-b5d-chon]', b => datChon(b.dataset.b5dChon, true)); on(el, 'click', '[data-b5d-ai]', b => { datChon(b.dataset.b5dAi, 'dung'); const t = $('.b5d-phong .b5d-the', el); if (t) toi(t, 'nearest'); }); on(el, 'click', '[data-b5d-bo]', () => { datChon(''); $('canvas', el)?.focus({ preventScroll: true }); });
  on(el, 'click', '[data-b5d-het]', () => { het = true; veDuoi(); $$('[data-b5d-chua] a', el)[B5D_CHUA]?.focus({ preventScroll: true }); });
  on(el, 'click', '[data-b5d-thu]', b => { chon = ''; thu = { ma: b.dataset.b5dThu, i: 0, chay: !im }; vePhong(); veDs(); hienThu(); toi($('.b5d-khung', el), dienThoai() ? 'start' : 'nearest'); });
  on(el, 'click', '[data-b5d-di]', b => { const v = +b.dataset.b5dDi; if (v) { thu.i += v; thu.chay = false; } else { if (!thu.chay && thu.i === luong().buoc.length - 1) thu.i = 0; thu.chay = !thu.chay; } hienThu(); });
  on(el, 'click', '[data-b5d-thoat]', () => { const m = thu.ma; thoat(); hienThu(); $(`[data-b5d-thu="${m}"]`, el)?.focus({ preventScroll: true }); });
  el.addEventListener('toggle', e => { const k = e.target.dataset?.b5dNhom; if (k) e.target.open ? dong.delete(k) : dong.add(k); }, true);
  plHoi(el, B5D + '/nhip', { dau: d.dau, bao: (tot, luc) => { const c = o('luc'), g = luc.toTimeString(); if (!c) return; c.classList.toggle('mat', !tot); c.textContent = tot ? `Số lúc ${g.slice(0, 8)}, tự làm mới` : `Mất kết nối, đang xem số lúc ${g.slice(0, 5)}`; }, lay: async () => {
    d = (await plDoc(B5D)).d; if (chon && !con()) chon = ''; if (thu && !(thu.i < luong()?.buoc.length)) thoat(); veSo(); S?.dung(); return d.dau; } });
};

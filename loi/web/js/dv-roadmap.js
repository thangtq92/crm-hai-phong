'use strict';
/* Kiểu xem Roadmap của Kế hoạch (DvXem.roadmap): đường đi từ quý này tới bốn quý sau. Ba kiểu trình bày: Hành trình (mở từng quý), Cột quý (kéo thẻ giữa các quý), Dải (mỗi danh mục, giai đoạn hoặc người một dải).
   Quý lấy theo hạn nên đổi quý là đổi hạn. Máy chủ: /api/dv/roadmap, /api/dv/roadmap/dich. Kiểu và cách chia nhớ trên máy từng người. Bấm một việc do Dv.gan lo. */
(() => {
  const KIEU = [['duong', 'Hành trình', 'bieudo', 'Mở từng quý, xem đích và việc'], ['cot', 'Cột quý', 'cot', 'Các quý cạnh nhau'], ['dai', 'Dải', 'menu', 'So từng nhóm việc qua các quý']], THEO = [['nhom', 'Danh mục'], ['gd', 'Giai đoạn'], ['nguoi', 'Người làm']];
  const nhoDung = (khoa, ds) => ds.some(x => x[0] === nho.lay(khoa)) ? nho.lay(khoa) : ds[0][0], MOI = { cot: 8, dai: 3, duong: 6 };
  let kieu = nhoDung('dv-rm-kieu', KIEU), theo = nhoDung('dv-rm-theo', THEO), dang = ''; const mo = new Set(); /* dang: quý đang mở; mo: ô đang hiện hết việc */
  DvXem.loc.roadmap = () => ({ theo });

  const laQuy = c => !!c.tu, gonQuy = (d, c) => c === d.chang[0] ? 'Quý này' : laQuy(c) ? `Q${c.q.slice(6)}/${c.q.slice(0, 4)}` : c.ten;
  const tenHang = h => h.ten ? (h.cha ? `${h.cha} / ${h.ten}` : h.ten) : theo === 'nhom' ? 'Chưa xếp danh mục' : theo === 'gd' ? 'Chưa xếp giai đoạn' : ({ 0: 'Chưa giao', a: 'Nhân sự AI', n: 'Đội ngoài công ty', k: `Phía ${Dv.khach()}` })[h.id] || App.tenNV(+h.id.slice(1));
  const hinhHang = h => theo === 'nguoi' ? (h.id[0] === 'u' ? ddNV(+h.id.slice(1)) : html`<i class="o-icon ${h.id === '0' ? 'cam' : 'xam'}">${icon(h.id === 'k' ? 'khach' : 'nguoi')}</i>`) : html`<i class="rm-mau"></i>`;
  const so = c => html`<span class="rm-so so">${c.tong} việc${c.gap ? html`<b class="rm-gap">${c.gap} gấp</b>` : ''}</span>`;
  const conHan = (d, h) => { if (!h.han) return ''; const n = soNgay(d.nay, h.han); return html`<span class="rm-han so ${n <= 7 ? 'gan' : ''}" title="Hạn ${fmt.ngay(h.han)}">${n < 0 ? `Quá ${-n} ngày` : n === 0 ? 'Hôm nay' : n <= 45 ? `Còn ${n} ngày` : fmt.ngay(h.han).slice(0, 5)}</span>`; };
  const ai = h => h.lam_id ? ddNV(h.lam_id) : html`<i class="o-icon xam" title="${DvCung.meo(h)}">${icon(Dv.khachLam(h) ? 'khach' : 'nguoi')}</i>`;
  const phu = h => [theo === 'nhom' ? h.gd : h.nhom, h.lam_id || h.lam_ngoai || Dv.khachLam(h) ? DvCung.chu(h) : 'Chưa giao'].filter(Boolean).join(', ');
  const viec = (d, h, keo, day) => html`<button type="button" class="rm-viec ${day ? 'day' : ''} ${h.gap ? 'gap' : ''}" data-dv-mo="${h.id}" ${keo ? html`draggable="true"` : ''}><span class="rm-ten"><b>${h.ten}</b>${day ? html`<small>${phu(h)}</small>` : ''}</span>${conHan(d, h)}${ai(h)}</button>`;
  const them = (k, n) => mo.has(k) ? html`<button type="button" class="rm-nut" data-rm-them="${k}">Thu gọn</button>` : html`<button type="button" class="rm-nut" data-rm-them="${k}">Xem thêm ${n} việc</button>`;
  /* Danh sách rút gọn của một ô. tong: số thật của ô, có thể hơn số dòng máy chủ gửi */
  const ds1 = (ds, k, n, ve1) => html`${(mo.has(k) ? ds : ds.slice(0, n)).map(ve1)}${ds.length > n ? them(k, ds.length - n) : ''}`;
  const dich = (c, giao) => !laQuy(c) || !c.dich && !giao ? '' : html`<div class="rm-dich">${c.dich ? html`<b>${c.dich.ten}</b>${c.dich.dich ? html`<p>${c.dich.dich}</p>` : ''}` : ''}${giao ? html`<button type="button" class="rm-nut" data-rm-dich="${c.q}">${icon(c.dich ? 'sua' : 'them')}${c.dich ? 'Sửa đích' : 'Đặt đích'}</button>` : ''}</div>`;
  const toi = c => c.q === 'khong' ? 'Đặt hạn để đưa vào một quý' : `Xong thì đạt ${c.toi}%`;

  /* ---- Hành trình: mốc phần trăm trên đường đi, bấm một quý để xem đích và việc gom theo nhóm ---- */
  const duong = (d, R) => {
    const i = Math.max(0, d.chang.findIndex(c => c.q === dang)), c = d.chang[i], n = d.chang.length, X = j => 60 + 1080 / n * j, Y = p => 128 - (p - d.bat) / Math.max(1, 100 - d.bat) * 92;
    const diem = [[X(0), Y(d.bat)], ...d.chang.map((k, j) => [X(j + 1), Y(k.toi)])], net = diem.slice(1).reduce((t, [x, y], j) => { const [a, b] = diem[j], g = (x - a) / 2; return `${t}C${a + g} ${b} ${x - g} ${y} ${x} ${y}`; }, `M${diem[0][0]} ${diem[0][1]}`), vt = ([x, y]) => `left:${(x / 12).toFixed(2)}%;top:${(y / 2).toFixed(2)}%`;
    const nhom = d.hang.map(h => [h, R.o(c.q, h.id)]).filter(x => x[1].length);
    return html`${R.dt ? '' : html`<div class="rm-duong"><svg viewBox="0 0 1200 200" preserveAspectRatio="none" aria-hidden="true"><path class="nen" d="${`M0 ${diem[0][1]}L${net.slice(1)}`}H1200V200H0Z"/><path class="net" d="${net}"/></svg><div class="rm-moc nay" style="${vt(diem[0])}"><i></i><b>${d.bat}%</b><small>Hôm nay</small></div>${d.chang.map((k, j) => html`<button type="button" class="rm-moc" data-rm-quy="${k.q}" aria-pressed="${String(k === c)}" style="${vt(diem[j + 1])}"><i></i><b>${k.toi}%</b><small>${gonQuy(d, k)}</small></button>`)}</div>`}
      ${R.dt ? html`<div class="rm-quy" role="group" aria-label="Chọn quý">${d.chang.map(k => html`<button type="button" data-rm-quy="${k.q}" aria-pressed="${String(k === c)}"><b>${gonQuy(d, k)}</b><small class="so">${k.tong} việc</small></button>`)}</div>` : ''}
      <div class="rm-chang"><aside><h2>${c.ten}</h2><p>${so(c)}</p><p class="mo">${toi(c)}</p>${dich(c, R.giao)}</aside><div class="rm-nhom">${nhom.length ? nhom.map(([h, ds]) => html`<section><h3>${hinhHang(h)}<span>${tenHang(h)}</span><small class="so">${ds.length}</small></h3>${ds1(ds, `d|${h.id}|${c.q}`, MOI.duong, v => viec(d, v, false, true))}</section>`) : trong('Quý này chưa có việc nào tới hạn', R.giao ? 'Đặt hạn cho hạng mục trong quý thì việc hiện ở đây.' : '')}</div></div>`;
  };

  /* ---- Cột quý ---- */
  const cot = (d, R) => html`<div class="rm-cot" tabindex="0" role="region" aria-label="Các quý">${d.chang.map((c, i) => { const ds = R.o(c.q); return html`<section class="${i ? '' : 'nay'} ${laQuy(c) ? '' : 'sau'}" ${laQuy(c) ? html`data-rm-o="${c.q}"` : ''}><header><h2>${gonQuy(d, c)}</h2>${so(c)}<span class="kk-thanh" aria-hidden="true"><i style="width:${c.q === 'khong' ? 0 : c.toi}%"></i></span><small class="mo">${toi(c)}</small></header>${dich(c, R.giao)}<div class="rm-ds">${ds.length ? ds1(ds, `c|${c.q}`, MOI.cot, h => viec(d, h, R.keo, true)) : html`<p class="mo rm-trong">Chưa có việc</p>`}</div></section>`; })}</div>`;

  /* ---- Dải: máy tính là bảng nhóm nhân quý, điện thoại là từng nhóm một, chỉ hiện quý có việc ---- */
  const dauDai = h => html`<div class="rm-hang"><b>${hinhHang(h)}<span>${tenHang(h)}</span></b><span class="kk-thanh" aria-hidden="true"><i style="width:${Math.round(h.xong / Math.max(1, h.tong) * 100)}%"></i></span><small class="mo so">${h.xong}/${h.tong} xong</small></div>`;
  const dai = (d, R) => { const hang = d.hang.filter(h => h.tong > h.xong); return R.dt ? html`<div class="rm-dai-dt">${hang.map(h => html`<section class="tm-the">${dauDai(h)}${d.chang.map(c => [c, R.o(c.q, h.id)]).filter(x => x[1].length).map(([c, ds]) => html`<h3>${gonQuy(d, c)}<small class="so">${ds.length} việc</small></h3>${ds1(ds, `h|${h.id}|${c.q}`, MOI.dai, v => viec(d, v, false, true))}`)}</section>`)}</div>`
    : html`<div class="rm-khung" tabindex="0" role="region" aria-label="Nhóm việc qua các quý"><div class="rm-dai" style="--cot:${d.chang.length}"><div></div>${d.chang.map((c, i) => html`<div class="rm-dau-cot ${i ? '' : 'nay'}"><b>${gonQuy(d, c)}</b>${so(c)}</div>`)}${hang.map(h => html`${dauDai(h)}${d.chang.map(c => html`<div class="rm-o" ${laQuy(c) ? html`data-rm-o="${c.q}"` : ''}>${ds1(R.o(c.q, h.id), `h|${h.id}|${c.q}`, MOI.dai, v => viec(d, v, R.keo))}</div>`)}`)}</div></div>`; };

  const datDich = (c, tai) => App.modal({ tieuDe: `Đích của ${c.ten.toLowerCase()}`, rong: 'nho', than: html`<div class="luoi mot">${o('Tên chặng', html`<input name="ten" maxlength="80" autocomplete="off" value="${c.dich?.ten || ''}" placeholder="Ví dụ: Đủ bộ tài liệu bán hàng">`)}${o('Hết quý thì phải có gì', html`<textarea name="dich" rows="4" maxlength="500" placeholder="Điều nhìn vào là biết đã tới đích">${c.dich?.dich || ''}</textarea>`, { goi: c.dich ? 'Xóa trắng cả hai ô thì bỏ đích. Cả dự án cùng thấy.' : 'Cả dự án cùng thấy.' })}</div>`,
    luu: async f => { await api.post('/api/dv/roadmap/dich', { quy: c.q, ten: f.ten, dich: f.dich }); App.toast('Đã lưu đích'); await tai(); } });
  /* Kéo sang quý khác: hạn là lời hẹn với người làm nên luôn hỏi ngày rồi mới đổi */
  const doiQuy = (d, h, c, tai) => { const min = c.tu > d.nay ? c.tu : d.nay; App.modal({ tieuDe: `Chuyển sang ${c.ten.toLowerCase()}`, rong: 'nho', nut: 'Đổi hạn', than: html`<div class="luoi mot"><p><b>${h.ten}</b></p>${o('Hạn mới', oNgay('han', c.den, { min, max: c.den }), { bat: true, goi: h.han ? `Hạn đang là ${fmt.ngay(h.han)}. Người làm sẽ thấy hạn mới.` : 'Việc này chưa có hạn.' })}</div>`,
    luu: async f => { if (!f.han || f.han < min || f.han > c.den) throw new Error(`Chọn ngày từ ${fmt.ngay(min)} đến ${fmt.ngay(c.den)}`); await api.post('/api/dv/hm/loat', { ids: [h.id], dat: { han: f.han }, lui: 0 }); App.toast(`Đã chuyển sang ${c.ten.toLowerCase()}`); await tai(); } }); };

  DvXem.roadmap = (el, d, { loc, tai, giao }) => {
    DvXem.dat(d.ds);
    if (!d.tong) { const co = Object.values(loc).some(Boolean); return ve(el, trong(co ? 'Không có hạng mục nào khớp' : 'Chưa có hạng mục nào', co ? 'Đổi hoặc bỏ bớt bộ lọc.' : 'Thêm hạng mục có hạn thì Roadmap tự hiện.', co ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : '')); }
    if (!d.chang.some(c => c.q === dang)) dang = (d.chang.find(c => c.tong) || d.chang[0]).q;
    const R = { dt: dienThoai(), giao, keo: giao && !camUng(), o: (q, h) => d.ds.filter(v => v.q === q && (h === undefined || v.hg === h)) }, con = d.tong - d.xong, quy = d.chang.filter(laQuy);
    const o1 = (t, v, lop = '') => html`<div class="${lop}"><dt>${t}</dt><dd class="so">${v}</dd></div>`;
    ve(el, html`<div class="rm"><section class="rm-tong"><header><p class="rm-cau"><b>${d.bat}%</b> đã xong, còn <b>${con}</b> việc</p>${R.dt ? '' : html`<dl>${o1('Gấp', d.gap, d.gap ? 'gap' : '')}${o1('Đã giao', d.giao)}${o1('Chưa giao', con - d.giao)}</dl>`}${kieu === 'cot' ? '' : html`<label class="rm-theo"><span>Chia theo</span>${chon('rm_theo', THEO, theo)}</label>`}<div class="tab rm-kieu" role="group" aria-label="Kiểu trình bày">${KIEU.map(([k, t, i, m]) => html`<button type="button" data-rm-kieu="${k}" aria-pressed="${String(k === kieu)}" title="${m}">${icon(i)}${t}</button>`)}</div></header>
        <div class="rm-tien" role="img" aria-label="Đã xong ${d.bat}%, ${quy.map(c => `hết ${c.ten.toLowerCase()} đạt ${c.toi}%`).join(', ')}"><i class="co" style="width:${d.bat}%"></i>${quy.map((c, j) => html`<i class="q${j}" style="width:${c.toi - (j ? quy[j - 1].toi : d.bat)}%" title="${c.ten}: đạt ${c.toi}%"></i>`)}</div></section>
      ${d.thieu ? html`<p class="nhac">${icon('canh')}<span>Còn ${d.thieu} việc chưa hiện vì quá dài. Lọc bớt để xem đủ. Các con số vẫn đếm đủ.</span></p>` : ''}
      ${con ? { duong, cot, dai }[kieu](d, R) : trong('Mọi hạng mục đã xong', 'Thêm hạng mục mới thì Roadmap tự nối tiếp.')}
      <p class="mo rm-ghi">Việc vào quý theo hạn, việc quá hạn nằm ở quý này. Gấp là ưu tiên Gấp, hoặc hạn còn 7 ngày trở xuống.${R.keo && kieu !== 'duong' ? ' Kéo thẻ sang quý khác để đổi hạn.' : giao ? ' Mở một việc để đổi hạn.' : ''}</p></div>`);
    const rm = $('.rm', el), veLai = chon1 => { const x = $('.rm-khung, .rm-cot', rm)?.scrollLeft || 0; DvXem.roadmap(el, d, { loc, tai, giao }); const k = $('.rm-khung, .rm-cot', el); if (k) k.scrollLeft = x; if (chon1) $(chon1, el)?.focus({ preventScroll: true }); };
    const dau = $('.rm-quy [aria-pressed=true]', rm); if (dau) dau.parentElement.scrollLeft = dau.offsetLeft - (dau.parentElement.clientWidth - dau.offsetWidth) / 2;
    on(rm, 'click', '[data-rm-kieu]', b => { kieu = b.dataset.rmKieu; nho.dat('dv-rm-kieu', kieu); veLai('.rm-kieu [aria-pressed=true]'); });
    on(rm, 'click', '[data-rm-quy]', b => { dang = b.dataset.rmQuy; veLai(`[data-rm-quy="${dang}"]`); });
    on(rm, 'click', '[data-rm-them]', b => { const k = b.dataset.rmThem; mo[mo.has(k) ? 'delete' : 'add'](k); veLai(`[data-rm-them="${CSS.escape(k)}"]`); });
    on(rm, 'click', '[data-rm-dich]', b => datDich(d.chang.find(c => c.q === b.dataset.rmDich), tai));
    on(rm, 'change', '[name=rm_theo]', s => { theo = s.value; nho.dat('dv-rm-theo', theo); mo.clear(); return tai(); });
    if (!R.keo) return;
    let keo = null; const tat = () => $$('.nhan', rm).forEach(x => x.classList.remove('nhan'));
    on(rm, 'dragstart', '.rm-viec', (b, e) => { keo = DvXem.tim(+b.dataset.dvMo); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', keo.ten); b.classList.add('keo'); });
    on(rm, 'dragend', '.rm-viec', b => { keo = null; b.classList.remove('keo'); tat(); });
    on(rm, 'dragover', '[data-rm-o]', (c, e) => { tat(); if (keo && keo.q !== c.dataset.rmO) { e.preventDefault(); c.classList.add('nhan'); } });
    on(rm, 'drop', '[data-rm-o]', (c, e) => { e.preventDefault(); tat(); const h = keo; if (h && h.q !== c.dataset.rmO) doiQuy(d, h, d.chang.find(k => k.q === c.dataset.rmO), tai); });
  };
})();

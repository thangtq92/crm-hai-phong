'use strict';
/* Cấu trúc mã (màn #cau-truc): một thẻ của Phòng Công nghệ. Theo dự án ở cau-truc-du-an.js, theo mảng và theo vai ở cau-truc-mang.js, từng tệp ở cau-truc-tep.js */
const CTM = '/tt/api/cau-truc', CT_XEM = [['', 'Theo dự án'], ['tinh-nang', 'So dự án'], ['bang', 'Bảng phân tích'], ['loi', 'Lõi và dự án'], ['db', 'Cơ sở dữ liệu'], ['ke-hoach', 'Kế hoạch tổng thể'], ['5d', 'Không gian 5D'], ['vai', 'Nên tối ưu'], ['mang', 'Nối giữa các mảng'], ['so-do', 'Toàn hệ thống'], ['tep', 'Từng tệp']], CT_LOP = { man: 'ct_man', api: 'hai_chieu', trong: 'may', bang: 'ct_bang' };
Object.assign(_i, { ct_man: 'M3 5h18v12H3zM8 21h8M12 17v4', ct_bang: 'M4 6c0-1.700 3.600-3 8-3s8 1.300 8 3-3.600 3-8 3-8-1.300-8-3zM4 6v12c0 1.700 3.600 3 8 3s8-1.300 8-3V6M4 12c0 1.700 3.600 3 8 3s8-1.300 8-3' });
const CT_MUC = { canh: ['Nên sửa', 'chu-y'], xem: ['Nên xem', 'xanh'], biet: ['Cần biết', ''], tot: ['Ổn', 'tot'] };
const CTM_COT = { can_thu: 'Tệp đổi', chua_kiem: 'Độ nặng', hay_loi: 'Lần sửa lỗi', ham_thua: 'Số dòng', css_thua: 'Kiểu thừa', lap: 'Số chỗ', bang_im: 'Nơi ghi', nhieu_ghi: 'Nơi ghi', chi_dang_nhap: 'Dòng', cn_loi: 'Lượt hỏng và lỗi', cn_cham: 'ms lúc chậm', cn_im: 'Số API', dai: 'Số dòng', ham_dai: 'Số dòng', trung: 'Dòng thừa', nong: 'Lần sửa', cung: 'Lần sửa chung', nut: 'Nơi dựa vào', vong: 'Tệp trong vòng', nguoc: 'Lần gọi', api_thua: 'Dòng', mo_coi: 'Số dòng' };
const ctTen = t => t.split('/').at(-1).replace(/^tt:/, ''), ctO = (v, l) => `${v}/${l}`;
const ctDay = t => { const c = t.split('/'); c.pop(); return c.join(' / '); };
/* Kiểu dáng và phần 5D nặng, chỉ tải khi mở tới */
let _ctKieu; const ctTaiKieu = () => _ctKieu ||= new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/cau-truc.css', onload: ok, onerror: () => { e.remove(); _ctKieu = null; hong(new Error(loiMang())); } }); document.head.append(e); });
const ctTai5D = async (...a) => { await plTaiTheo(['cau-truc-5d-ve', 'cau-truc-5d-canh', 'cau-truc-5d-san', 'cau-truc-5d']); return ct5D(...a); };
const ctTaiLoi = async (...a) => { await plTaiTheo(['cau-truc-5d-ve', 'cau-truc-5d-canh', 'cau-truc-5d-san', 'cau-truc-loi']); return ctLoi(...a); };
const ctTaiBang = async (...a) => { await taiJs('/tt/js/cau-truc-bang.js'); return ctBang(...a); };
const ctTaiTN = async (...a) => { await taiJs('/tt/js/cau-truc-tinh-nang.js'); return ctTinhNang(...a); };
const ctTaiDb = async (...a) => { await plTaiTheo(['cau-truc-5d-ve', 'cau-truc-5d-canh', 'cau-truc-5d-san', 'cau-truc-db']); return ctDb(...a); };
const veCauTruc = async (el, q) => {
  const di = o => App.diToi('cau-truc', Object.fromEntries(Object.entries(o).filter(([, v]) => v)));
  const dau = html`${plThe('cau-truc')}<div class="dau"><h1>Cấu trúc mã</h1></div>`;
  const [d] = await Promise.all([api.get(CTM), ctTaiKieu(), ctTaiDa()]);
  if (d.cho) {
    ve(el, html`${dau}${trong('Đang đọc mã lần đầu', 'Chừng nửa phút là có. Màn này tự hiện khi đọc xong.')}`);
    return setTimeout(() => el.isConnected && $('.trong', el) && location.hash.startsWith('#cau-truc') && veCauTruc(el, q).catch(() => {}), 4000);
  }
  _ctDot = d.dot; const xem = CT_XEM.some(([k]) => k === q.xem) ? q.xem : '', ten = Object.fromEntries(d.vung), lop = Object.fromEntries(d.lop);
  ve(el, html`${dau}
    <div class="ctm-dau"><div class="tab" role="group" aria-label="Cách xem">${CT_XEM.map(([k, t]) => html`<button type="button" data-ctm-xem="${k}" aria-pressed="${k === xem}">${t}</button>`)}</div>
      <p class="mo">${fmt.so(d.tong.tep)} tệp, ${fmt.so(d.tong.dong)} dòng, ${fmt.so(d.tong.duong)} đường API, ${fmt.so(d.tong.bang)} bảng dữ liệu, ${fmt.so(d.tong.day)} mối nối. ${d.dang ? 'Mã vừa đổi, đang đọc lại.' : `Đọc lúc ${fmt.gio(d.luc)}.`}</p></div>
    <div data-ctm-noi></div>`);
  ctGanSua(el); const noi = $('[data-ctm-noi]', el);
  on(el, 'click', '[data-ctm-xem]', b => di({ xem: b.dataset.ctmXem }));
  on(el, 'click', '[data-ctm-tep]', b => ctMoTep(b.dataset.ctmTep));
  on(el, 'click', '[data-ctm-mocn]', b => { const [ma, cn] = b.dataset.ctmMocn.split('|'); di({ ma, cn }); });
  const cach = { '': ctDuAn, '5d': ctTai5D, loi: ctTaiLoi, bang: ctTaiBang, 'tinh-nang': ctTaiTN, db: ctTaiDb, vai: ctVai, mang: ctMang, tep: ctTungTep, 'ke-hoach': ctKeHoach }[xem];
  if (cach) return cach(noi, d, q, di);
  /* ---------- Sơ đồ: hàng là vùng, cột là lớp, dây dày theo số mối nối ---------- */
  const o = Object.fromEntries(d.khoi.map(k => [ctO(k.vung, k.lop), k])), nhat = Math.max(...d.khoi.map(k => k.tep)), day = d.day.map(([a, b, n]) => ({ a, b, n }));
  const tenO = k => { const [v, l] = k.split('/'); return `${lop[l]}, ${ten[v]}`; };
  ve(noi, html`<section class="khoi ctm-khoi"><div class="ctm-so" style="--hang:${d.vung.length}"><svg class="ctm-day" aria-hidden="true"></svg><i class="ctm-goc"></i>${d.lop.map(([k, t]) => html`<b class="ctm-cot">${icon(CT_LOP[k])}${t}</b>`)}
      ${d.vung.map(([v, t]) => html`<b class="ctm-hang">${t}</b>${d.lop.map(([l]) => { const k = o[ctO(v, l)]; return k ? html`<button type="button" class="ctm-o ctm-${l}" data-ctm-o="${ctO(v, l)}" aria-pressed="false" style="--day:${Math.round(100 * Math.sqrt(k.tep / nhat))}%"><b>${fmt.so(k.tep)}</b><span><i class="ctm-nhan">${lop[l]}</i>${l === 'bang' ? 'bảng' : html`tệp, ${fmt.so(k.dong)} dòng`}</span>${k.canh ? html`<small>${k.canh} nên sửa</small>` : ''}</button>` : html`<i class="ctm-khong"></i>`; })}`)}</div>
      <p class="mo ctm-chu"><i>Dây chạy từ nơi gọi sang nơi được gọi, càng dày càng nhiều mối nối. </i>Bấm một ô để xem nó nối với đâu, gồm tệp nào. Chỗ nên sửa của mọi ô nằm chung trong <a class="ctm-dot" href="#cau-truc?xem=ke-hoach">Kế hoạch tổng thể</a>.</p></section>
    <div data-ctm-chon></div>`);
  const so = $('.ctm-so', noi), svg = $('.ctm-day', noi); let dang = '';
  const veDay = () => {
    const g = so.getBoundingClientRect(), cho = {};
    if (!g.width) return;
    for (const b of $$('.ctm-o', so)) { const r = b.getBoundingClientRect(); cho[b.dataset.ctmO] = { x1: r.left - g.left, x2: r.right - g.left, y: r.top - g.top + r.height / 2, y1: r.top - g.top, y2: r.bottom - g.top, x: r.left - g.left + r.width / 2 }; }
    const lon = Math.max(...day.map(r => r.n));
    svg.setAttribute('viewBox', `0 0 ${g.width} ${g.height}`);
    ve(svg, html`${day.map(({ a, b, n }) => { const p = cho[a], r = cho[b]; if (!p || !r) return '';
      const sang = p.x2 < r.x1, cung = Math.abs(p.x - r.x) < 9, x1 = cung ? p.x : sang ? p.x2 : p.x1, x2 = cung ? r.x : sang ? r.x1 : r.x2, xuong = r.y > p.y, y1 = cung ? (xuong ? p.y2 : p.y1) : p.y, y2 = cung ? (xuong ? r.y1 : r.y2) : r.y, g2 = (x1 + x2) / 2, qua = !cung && Math.abs(x2 - x1) > (p.x2 - p.x1) * 1.4, v = Math.max(p.y2, r.y2) + 13, h = sang ? 44 : -44;
      return html`<path class="${dang ? dang === a ? 'di' : dang === b ? 'toi' : 'tat' : ''}" d="M${x1} ${y1}${cung ? `C${x1 + 26} ${y1} ${x2 + 26} ${y2}` : qua ? `C${x1 + h * .7} ${y1} ${x1 + h * .3} ${v} ${x1 + h} ${v}L${x2 - h} ${v}C${x2 - h * .3} ${v} ${x2 - h * .7} ${y2} ` : `C${g2} ${y1} ${g2} ${y2}`} ${x2} ${y2}" stroke-width="${(1.5 + 9 * Math.sqrt(n / lon)).toFixed(1)}"/>`; })}`);
  };
  const chonO = async (k, cuon) => {
    dang = k === dang ? '' : k; $$('.ctm-o', so).forEach(b => b.setAttribute('aria-pressed', b.dataset.ctmO === dang)); veDay();
    const host = $('[data-ctm-chon]', noi); if (!dang) return ve(host, '');
    const [v, l] = dang.split('/'), ra = day.filter(r => r.a === dang), vao = day.filter(r => r.b === dang), r = await api.get(CTM + '/ds', { vung: v, lop: l, xep: 'noi' });
    if (dang !== k) return;
    const cot = (t, ds, x) => html`<div><h3>${t}</h3>${ds.length ? html`<ul>${ds.slice(0, 6).map(i => html`<li><button type="button" class="ctm-lien" data-ctm-toi="${i[x]}">${tenO(i[x])}</button><b class="so">${fmt.so(i.n)}</b></li>`)}</ul>` : html`<p class="mo">Không có</p>`}</div>`;
    ve(host, html`<section class="khoi"><div class="khoi-dau"><h2>${tenO(dang)}</h2><button type="button" class="nut be" data-ctm-het="${dang}">Xem cả ${fmt.so(r.tong)} ${l === 'bang' ? 'bảng' : 'tệp'}</button></div>
      <div class="ctm-ba">${cot('Được gọi từ', vao, 'a')}${cot('Gọi tới', ra, 'b')}<div><h3>${l === 'bang' ? 'Bảng nhiều nơi dùng nhất' : 'Tệp nhiều nơi dựa vào nhất'}</h3><ul>${r.ds.slice(0, 6).map(i => html`<li><button type="button" class="ctm-lien" data-ctm-tep="${i.t}">${ctTen(i.t)}</button><b class="so">${fmt.so(i.noi)}</b></li>`)}</ul></div></div></section>`);
    if (cuon && matchMedia('(max-width: 860px)').matches) host.scrollIntoView({ block: 'start', behavior: 'smooth' });
  };
  on(noi, 'click', '[data-ctm-o]', b => chonO(b.dataset.ctmO, true)); on(noi, 'click', '[data-ctm-toi]', b => chonO(b.dataset.ctmToi));
  on(noi, 'click', '[data-ctm-het]', b => { const [vung, l] = b.dataset.ctmHet.split('/'); di({ xem: 'tep', vung, lop: l, xep: 'noi' }); });
  const ro = new ResizeObserver(() => el.isConnected ? veDay() : ro.disconnect()); ro.observe(so);
};
/* ---------- Từng phép soi của một vai; dev và leader có thêm bảng tệp đáng làm trước ---------- */
const ctToiUu = (noi, d, di) => {
  const lon = Math.max(1, ...d.truoc.map(t => t.dong)), git = d.git.lan ? `Số lần sửa đếm trên git, ${fmt.so(d.git.lan)} lần từ ${fmt.ngay(d.git.tu)} đến ${fmt.ngay(d.git.den)}.` : 'Bản này chưa kèm lịch sử git nên chưa đếm được số lần sửa.';
  ve(noi, html`${!['dev', 'leader'].includes(d.laVai) ? '' : html`<section class="khoi"><div class="khoi-dau"><h2>Nên làm trước</h2></div><p class="mo">Xếp theo tệp vừa dài, vừa hay sửa, vừa nhiều nơi dựa vào. ${git}</p>
      <ol class="ctm-truoc">${d.truoc.map(t => html`<li><button type="button" class="ctm-lien" data-ctm-tep="${t.tep}"><b>${ctTen(t.tep)}</b><small class="mo">${ctDay(t.tep)}</small></button><i class="ctm-thanh" style="--day:${Math.round(100 * t.dong / lon)}%"></i><span>${fmt.so(t.dong)} dòng</span><span>${fmt.so(t.sua)} lần sửa</span><span>${fmt.so(t.noi)} nơi dựa vào</span>${ctDot([])}</li>`)}</ol></section>`}
    <div class="ctm-phep">${[...d.phep].sort((a, b) => 'canh xem biet tot'.indexOf(a.muc) - 'canh xem biet tot'.indexOf(b.muc)).map(p => html`<details class="khoi" data-ctm-phep="${p.k}" ${p.so ? '' : 'data-rong'}><summary><b class="ctm-dem">${fmt.so(p.so)}</b><span><strong>${p.ten}</strong><small class="mo">${p.so ? p.vi : 'Không có chỗ nào.'}</small></span><span class="tt ${CT_MUC[p.muc][1]}">${CT_MUC[p.muc][0]}</span></summary><div data-ctm-ds></div></details>`)}</div>`);
  const mo = async o => { const host = $('[data-ctm-ds]', o); if (host.dataset.co) return; host.dataset.co = 1;
    if (o.hasAttribute('data-rong')) return ve(host, html`<p class="mo">Phép này đang sạch.</p>`);
    try { const p = await api.get(CTM + '/phep', { k: o.dataset.ctmPhep });
      ve(host, html`<div class="ctm-lam"><p><b>Cách làm:</b> ${p.lam}</p>${d.dot[p.k] ? ctDot([p.k]) : ''}</div><div class="bang the" data-ctm-bang></div>${p.so > p.ds.length ? html`<p class="mo">Đang hiện ${p.ds.length} chỗ nặng nhất trong ${fmt.so(p.so)} chỗ.</p>` : ''}`);
      const giaoDuoc = _ctGiao && ['cn_loi', 'cn_cham'].includes(p.k);
      App.chiaTrang($('[data-ctm-bang]', host), p.ds, t => html`<table><thead><tr><th>${p.ds.some(r => r.man) ? 'Chức năng' : 'Tệp'}</th><th class="phai-chu">${CTM_COT[p.k]}</th><th>Chi tiết</th>${giaoDuoc ? html`<th></th>` : ''}</tr></thead><tbody>${t.map(r => html`<tr><td class="dau-the">${r.man ? html`<button type="button" class="ctm-lien" data-ctm-mocn="${(r.ma || (r.vung === 'loi' ? '' : r.vung)) + '|' + r.man}"><b>${r.ct.split(': ')[r.ma ? 1 : 0]}</b><small class="mo">${r.ma ? r.ct.split(': ')[0] : ctTen(r.tep)}</small></button>` : html`<button type="button" class="ctm-lien" data-ctm-tep="${r.tep}"><b>${ctTen(r.tep)}</b><small class="mo">${ctDay(r.tep)}</small></button>`}</td><td class="so phai-chu" data-nhan="${CTM_COT[p.k]}">${fmt.so(r.so)}</td><td class="ctm-ct" data-nhan="Chi tiết">${(r.ma ? ctTen(r.tep) : r.man ? r.ct.split(': ').slice(1).join(': ') : r.ct) || 'Không'}</td>${giaoDuoc ? html`<td class="ctm-nutgiao">${r.man && r.ma ? ctNut('cn', `${r.ma}|${r.man}`, 'Giao sửa') : ''}</td>` : ''}</tr>`)}</tbody></table>`); }
    catch (e) { delete host.dataset.co; ve(host, html`<p class="mo">Chưa lấy được. Đóng rồi mở lại để thử lần nữa.</p>`); } };
  $$('details[data-ctm-phep]', noi).forEach(o => o.addEventListener('toggle', () => o.open && mo(o)));
};

App.page('cau-truc', {
  ten: 'Cấu trúc mã', icon: 'may',
  render(el, q) { return veCauTruc(el, q); },
});

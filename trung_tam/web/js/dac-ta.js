'use strict';
/* Hồ sơ sản phẩm: đặc tả và kế hoạch CRM Hải Phong Core, chia từng phần để sửa, duyệt, yêu cầu sửa, giao đội (dac_ta.py). Hộp sửa: dac-ta-hop.js. Hội đồng phản biện: hoi-dong.js */
const DT = '/tt/api/lo-trinh/dac-ta';
const DT_TT = { cho: ['Chờ duyệt', 'chu-y', 'dong_ho'], duyet: ['Đã duyệt', 'tot', 'xong'], sua: ['Chờ đội sửa', 'dang', 'sua'] };
const DT_VIEC = { hang: 'moi', gui: 'dang', xong: 'tot', moi: 'chu-y', tam: '', loai: '' };
/* Chữ của đặc tả: ### tiêu đề nhỏ, - gạch đầu dòng, 1. đánh số, | bảng |, **đậm**. Mọi chữ đi qua html`` nên không chèn được mã */
const dtDong = t => t.split('**').map((p, i) => { const k = p.split(/CẦN CHỐT:?/), v = k.map((c, j) => j ? html`<mark class="dt-chot">Cần chốt</mark>${c}` : c); return i % 2 ? html`<b>${v}</b>` : v; });
const dtChu = chu => {
  const ra = [], d = chu.split('\n'); let i = 0;
  const gom = mau => { const ds = []; while (i < d.length && mau.test(d[i])) ds.push(d[i++]); return ds; };
  while (i < d.length) {
    if (!d[i].trim()) { i++; continue; }
    if (d[i].startsWith('### ')) ra.push(html`<h4>${dtDong(d[i++].slice(4))}</h4>`);
    else if (/^- /.test(d[i])) ra.push(html`<ul>${gom(/^- /).map(t => html`<li>${dtDong(t.slice(2))}</li>`)}</ul>`);
    else if (/^\d+\. /.test(d[i])) ra.push(html`<ol>${gom(/^\d+\. /).map(t => html`<li>${dtDong(t.replace(/^\d+\. /, ''))}</li>`)}</ol>`);
    else if (d[i].startsWith('|')) { const [dau, ...con] = gom(/^\|/).filter(t => !/^\|[\s:|-]+\|?$/.test(t)).map(t => t.replace(/^\||\|\s*$/g, '').split('|').map(c => c.trim())); ra.push(html`<div class="dt-bang"><table><thead><tr>${(dau || []).map(c => html`<th>${dtDong(c)}</th>`)}</tr></thead><tbody>${con.map(h => html`<tr>${h.map((c, j) => html`<td data-nhan="${dau[j] || ''}">${dtDong(c)}</td>`)}</tr>`)}</tbody></table></div>`); }
    else { const ds = [d[i++]]; while (i < d.length && d[i].trim() && !/^(### |- |\d+\. |\|)/.test(d[i])) ds.push(d[i++]); ra.push(html`<p>${dtDong(ds.join(' '))}</p>`); }
  }
  return ra;
};
const dtTt = r => html`<span class="tt ${DT_TT[r.tt][1]}">${DT_TT[r.tt][0]}</span>`;
const DT_AI = { lc: 'Tài khoản lc', th: 'Tài khoản th', qt: 'Tài khoản qt' }, dtAi = t => DT_AI[t] || t; /* mã tài khoản viết mã, khai ở CLAUDE.md */
const dtXong = r => r.yc ? r.yc.tt === 'xong' : !!r.xong;
const dtMo = new Set(); /* các phần đang mở, giữ qua mỗi lần vẽ lại */
App.page('dac-ta', {
  ten: 'Hồ sơ sản phẩm', icon: 'chep',
  async render(el, q) {
    if (q.the === 'hoi-dong') return hdTrang(el, q);
    const [d, hd] = await Promise.all([api.get(DT), api.get(HD).catch(() => ({ y: [], ghe: [], hong: true }))]), kh = q.the === 'ke-hoach', theoNguoi = q.theo === 'nguoi';
    const cua = Object.fromEntries(d.ds.map(r => [r.ma, r])), ds = d.ds.filter(r => r.ma.startsWith('KH-') === kh), dem = f => ds.filter(f).length;
    const LOC = { cho: r => r.tt === 'cho', sua: r => r.tt === 'sua', duyet: r => r.tt === 'duyet', can: r => r.can, xong: dtXong, tre: r => r.den && r.den < d.nay && !dtXong(r) };
    const loc = Object.hasOwn(LOC, q.loc || '') && (kh || !['xong', 'tre'].includes(q.loc)) ? q.loc : '', hien = loc ? ds.filter(LOC[loc]) : ds;
    const di = them => App.diToi('dac-ta', Object.fromEntries(Object.entries({ the: kh ? 'ke-hoach' : '', theo: theoNguoi ? 'nguoi' : '', loc, ...them }).filter(([, v]) => v)));
    const gui = async (b, cau) => { const k = await api.post(DT, b); App.toast(typeof cau === 'function' ? cau(k) : cau); await App.lamMoi(); return k; };
    /* ---------- Một phần ---------- */
    const nutChinh = r => r.tt !== 'duyet' ? html`<button type="button" class="nut chinh" data-duyet="${r.ma}">${icon('xong')}<span>Duyệt</span></button>`
      : r.loai === 'ma' && (!r.yc || r.yc.tt === 'loai') ? html`<button type="button" class="nut chinh" data-giao="${r.ma}">${icon('len')}<span>Giao đội làm</span></button>`
        : r.loai === 'nguoi' ? html`<button type="button" class="nut ${r.xong ? '' : 'chinh'}" data-xong="${r.ma}">${icon(r.xong ? 'lui' : 'xong')}<span>${r.xong ? 'Mở lại' : 'Đánh dấu xong'}</span></button>` : '';
    const nhac = r => html`${r.gop ? html`<p class="nhac">${icon('sua')}<span>Đã nhờ đội sửa: ${r.gop}</span></p>` : ''}${r.doi_sau ? html`<p class="nhac vang">${icon('canh')}<span>Nội dung đã đổi sau lần duyệt trước. Đọc lại rồi duyệt.</span></p>` : ''}${r.goc_moi ? html`<p class="nhac vang">${icon('canh')}<span>Đội vừa viết bản mới, màn vẫn đang dùng bản bạn sửa. Muốn lấy bản của đội thì mở nút ba chấm.</span></p>` : ''}`;
    const nut = r => html`<div class="dt-nut">${nutChinh(r)}<button type="button" class="nut" data-sua="${r.ma}">${icon('sua')}<span>Sửa</span></button><button type="button" class="nut" data-gop="${r.ma}">${icon('chat')}<span>Nhờ đội sửa</span></button><button type="button" class="nut-icon" data-them="${r.ma}" aria-haspopup="menu" aria-label="Việc khác với ${r.ma}" title="Việc khác">${icon('ba_cham')}</button></div>`;
    const vien = (r, phu, than) => html`<details class="dt-phan tm-the" id="p-${r.ma}" data-p="${r.ma}" ${dtMo.has(r.ma) ? 'open' : ''}><summary><i class="dt-dau ${r.tt}" aria-hidden="true">${icon(DT_TT[r.tt][2])}</i><span class="dt-ten"><b>${r.ten}</b><small class="mo"><span class="so">${r.ma}</span>${phu}</small></span><span class="dt-nhan">${hdNhan(r, hd)}${r.can ? html`<span class="tt chu-y">Cần chốt</span>` : ''}${dtTt(r)}</span>${icon('xuong')}</summary><div class="dt-than">${nhac(r)}${than}${hdPhan(r, hd)}${nut(r)}</div></details>`;
    const phan = r => vien(r, html`${r.sua ? ', bạn đã sửa' : ''}${r.duyet_luc ? `, duyệt ${fmt.gio(r.duyet_luc)}` : ''}`, html`<div class="dt-chu">${dtChu(r.chu)}</div>`);
    const dsCau = (ten, lop, ic, v) => html`<section class="dt-cau ${lop}"><h4>${icon(ic)}${ten}</h4><ul>${v.map(c => html`<li>${c}</li>`)}</ul></section>`;
    const sauCon = r => (r.sau || []).filter(m => cua[m] && !dtXong(cua[m]));
    const tinh = r => dtXong(r) ? html`<span class="tt tot">Đã xong</span>` : r.yc ? html`<a class="tt ${DT_VIEC[r.yc.tt]}" href="#so-yeu-cau?tab=duyet&ma=${r.yc.ma}">${r.yc.ten}</a>` : '';
    const viec = r => vien(r, html`, ${dtAi(r.ai)}${r.den ? html`, <span class="${LOC.tre(r) ? 'xau' : ''}">${LOC.tre(r) ? 'quá hẹn ' : 'hẹn '}${fmt.ngay(r.den)}</span>` : ''} ${tinh(r)}`, html`<p>${r.chu}</p>
      <dl class="dt-so"><div><dt>Người làm</dt><dd>${dtAi(r.ai)}</dd></div><div><dt>Người kiểm</dt><dd>${r.kiem}</dd></div><div><dt>Cỡ việc</dt><dd>${r.co}</dd></div><div><dt>Hẹn xong</dt><dd>${r.den ? fmt.ngay(r.den) : d.chang.find(c => c.k === r.chang)?.tu ? 'Chưa đặt ngày' : 'Khi chạm mốc'}</dd></div></dl>
      <div class="dt-ba">${dsCau('Phải làm', 'phai', 'xong', r.phai)}${dsCau('Không được làm', 'khong', 'dong', r.khong)}${dsCau('Xong khi', 'xong', 'diem', r.xong_khi)}</div>
      <p class="mo dt-lien">Theo đặc tả: ${r.sp.map((m, i) => html`${i ? ', ' : ''}<a href="#dac-ta" data-toi="${m}">${cua[m]?.ten || m}</a>`)}.${r.sau.length ? html` Làm sau: ${r.sau.map((m, i) => html`${i ? ', ' : ''}<a href="#dac-ta?the=ke-hoach" data-toi="${m}">${m} ${cua[m]?.ten || ''}</a>`)}.` : ''}</p>`);
    /* ---------- Bố cục ---------- */
    const nhom = (khoa, ten, mo, rs, ham) => rs.length ? html`<section class="dt-nhom" id="n-${khoa}"><header><div><h2>${ten}</h2>${mo ? html`<p class="mo">${mo}</p>` : ''}</div>${(n => n > 1 ? html`<button type="button" class="nut" data-duyet-nhom="${rs.filter(r => r.tt === 'cho').map(r => r.ma).join()}">Duyệt ${n} phần đang chờ</button>` : '')(rs.filter(r => r.tt === 'cho').length)}</header>${rs.map(ham)}</section>` : '';
    const NH = [...new Set(ds.map(r => r.nhom))], NG = [...new Set(ds.map(r => r.ai))];
    const mucLuc = () => html`<nav class="dt-muc" aria-label="Mục lục">${NH.map(n => html`<b>${n}</b>${ds.filter(r => r.nhom === n).map(r => html`<button type="button" data-toi="${r.ma}"><i class="dt-cham ${r.tt}"></i><span>${r.ten}</span></button>`)}`)}</nav>`;
    const duong = () => html`<ol class="dt-duong">${d.chang.map(c => { const rs = ds.filter(r => r.chang === c.k), x = rs.filter(dtXong).length, nay = c.tu && c.tu <= d.nay && d.nay <= c.den; return html`<li class="${nay ? 'nay' : ''}"><button type="button" data-chang="${c.k}"><small>${c.tu ? `${fmt.ngay(c.tu)} đến ${fmt.ngay(c.den)}` : 'Chưa đặt ngày'}${nay ? html`<span class="tt dang">Đang ở đây</span>` : ''}</small><b>${c.ten}</b><span class="dt-vach"><i style="width:${rs.length ? Math.round(x / rs.length * 100) : 0}%"></i></span><small>Xong ${x} trên ${rs.length} việc</small></button></li>`; })}</ol>`;
    const o1 = (khoa, ten, ic, mau) => ({ khoa, ten, icon: ic, mau, so: dem(LOC[khoa]) });
    ve(el, html`${plThe('dac-ta', kh ? 'ke-hoach' : '')}<div class="dau"><h1>${kh ? 'Kế hoạch và lộ trình' : 'Đặc tả sản phẩm'}</h1>${kh ? html`<div class="tab" role="group" aria-label="Xếp theo">${[['', 'Theo chặng'], ['nguoi', 'Theo người làm']].map(([k, t]) => html`<button type="button" data-theo="${k}" aria-pressed="${String((k === 'nguoi') === theoNguoi)}">${t}</button>`)}</div>` : ''}<button type="button" class="nut" data-het>${icon('xuong')}<span>${hien.length && hien.every(r => dtMo.has(r.ma)) ? 'Thu gọn hết' : 'Mở hết'}</span></button></div>
      <p class="mo dt-loi">CRM Hải Phong Core, phần mềm bán theo gói cho nhiều công ty. Phần nào cũng sửa được ngay tại chỗ. Sửa sau khi duyệt thì phần đó chờ duyệt lại.</p>
      ${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Lọc theo tình trạng', ds: kh ? [o1('cho', 'Chờ duyệt', 'dong_ho', 'cam'), o1('duyet', 'Đã duyệt', 'xong', 'la'), o1('sua', 'Chờ đội sửa', 'sua', 'xanh'), o1('tre', 'Quá hẹn', 'canh', 'do'), o1('xong', 'Đã xong', 'diem', 'tim')] : [o1('cho', 'Chờ duyệt', 'dong_ho', 'cam'), o1('duyet', 'Đã duyệt', 'xong', 'la'), o1('sua', 'Chờ đội sửa', 'sua', 'xanh'), o1('can', 'Còn điểm cần chốt', 'canh', 'tim')] })}
      ${kh && !theoNguoi ? duong() : ''}
      <div class="${kh ? '' : 'dt-hai'}">${kh ? '' : mucLuc()}<div>${!hien.length ? trong('Không có phần nào ở mục này', 'Bấm lại ô đang chọn để xem tất cả.') : kh ? theoNguoi ? NG.map((n, i) => nhom('ng' + i, dtAi(n), '', hien.filter(r => r.ai === n), viec)) : d.chang.map(c => nhom(c.k, c.ten, c.dich, hien.filter(r => r.chang === c.k), viec)) : NH.map((n, i) => nhom('nh' + i, n, '', hien.filter(r => r.nhom === n), phan))}</div></div>`);
    /* ---------- Bấm ---------- */
    const toi = ma => { const p = $('#p-' + ma, el); if (!p) return false; dtMo.add(ma); p.open = true; p.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); $('summary', p).focus({ preventScroll: true }); return true; };
    $$('details[data-p]', el).forEach(p => p.addEventListener('toggle', () => dtMo[p.open ? 'add' : 'delete'](p.dataset.p)));
    hdBam(el, hd, cua, gui);
    if (q.ma) moNgay(el, () => toi(q.ma));
    on(el, 'click', '[data-toi]', (b, e) => { e.preventDefault(); if (!toi(b.dataset.toi)) App.diToi('dac-ta', { ...(b.dataset.toi.startsWith('KH-') ? { the: 'ke-hoach' } : {}), ma: b.dataset.toi }); });
    on(el, 'click', '[data-chang]', b => $('#n-' + b.dataset.chang, el)?.scrollIntoView({ block: 'start', behavior: 'smooth' }));
    on(el, 'click', '[data-theo]', b => di({ theo: b.dataset.theo })); on(el, 'click', '[data-loc]', b => di({ loc: b.dataset.loc === loc ? '' : b.dataset.loc }));
    on(el, 'click', '[data-het]', b => { const mo = !hien.every(r => dtMo.has(r.ma)); for (const r of hien) { dtMo[mo ? 'add' : 'delete'](r.ma); $('#p-' + r.ma, el).open = mo; } $('span', b).textContent = mo ? 'Thu gọn hết' : 'Mở hết'; });
    on(el, 'click', '[data-duyet]', b => App.lam(b, () => { const r = cua[b.dataset.duyet]; return gui({ viec: 'duyet', ds: [{ ma: r.ma, dau: r.dau }] }, `Đã duyệt ${r.ma}`); }));
    on(el, 'click', '[data-duyet-nhom]', b => App.lam(b, async () => { const rs = b.dataset.duyetNhom.split(',').map(m => cua[m]), can = rs.filter(r => r.can).length; if (await App.hoi(`Duyệt ${rs.length} phần đang chờ?`, { nut: 'Duyệt', giaiThich: `${rs.map(r => r.ten).join('; ')}.${can ? ` Có ${can} phần còn điểm cần chốt.` : ''}` })) await gui({ viec: 'duyet', ds: rs.map(r => ({ ma: r.ma, dau: r.dau })) }, k => `Đã duyệt ${k.so} phần`); }));
    on(el, 'click', '[data-sua]', b => App.lam(b, () => dtSua(cua[b.dataset.sua], d, gui)));
    on(el, 'click', '[data-gop]', b => App.lam(b, () => dtGop(cua[b.dataset.gop], gui)));
    on(el, 'click', '[data-giao]', b => App.lam(b, () => { const r = cua[b.dataset.giao]; return dtGiao(r, d, sauCon(r).map(m => `${m} ${cua[m].ten}`), gui); }));
    on(el, 'click', '[data-xong]', b => App.lam(b, () => { const r = cua[b.dataset.xong]; return gui({ viec: r.xong ? 'mo_lai' : 'xong', ma: r.ma, dau: r.dau }, r.xong ? `Đã mở lại ${r.ma}` : `Đã đánh dấu xong ${r.ma}`); }));
    on(el, 'click', '[data-them]', b => { const r = cua[b.dataset.them], lam = (viec, cau) => () => App.lam(b, () => gui({ viec, ma: r.ma, dau: r.dau }, cau)); App.menu(b, [{ ten: 'Lịch sử sửa, duyệt', icon: 'dong_ho', lam: () => App.lam(b, () => dtLichSu(r)) }, { ten: 'Chép nội dung', icon: 'chep', lam: () => App.chep(`${r.ma}. ${r.ten}\n${r.chu}`, 'Đã chép') }, ...(r.tt === 'duyet' ? [{ ten: 'Bỏ duyệt', icon: 'lui', lam: lam('bo', `Đã bỏ duyệt ${r.ma}`) }] : []), ...(r.sua ? [{ ten: 'Lấy bản của đội', icon: 'lap', lam: () => App.lam(b, async () => { if (await App.hoi(`Bỏ phần bạn đã sửa ở ${r.ma}?`, { nut: 'Lấy bản của đội', giaiThich: 'Bản bạn sửa vẫn nằm trong lịch sử, chép lại được.' })) await gui({ viec: 'goc', ma: r.ma, dau: r.dau }, `Đã lấy bản của đội cho ${r.ma}`); }) }] : [])]); });
  },
});

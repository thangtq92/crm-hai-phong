'use strict';
/* Các cách xem khác của Kế hoạch (bảng việc, dòng thời gian, lịch tháng) và hộp giao nhiều hạng mục. DvXem.bang(el, d, {loc, tai, giao}), DvXem.tg(...), DvXem.loat(ids, ds, xong), DvXem.tim(id) */
const DvXem = (() => {
  let co = [];
  const tim = id => co.find(h => h.id === id);

  /* ---------- Bảng việc: kéo thẻ sang cột khác là làm bước tương ứng, máy chủ vẫn kiểm quyền ---------- */
  const COT = () => [['chua', 'Chưa giao', 'xam'], ['lam', 'Đang làm', 'xanh'], ['hp', 'Chờ Hải Phong', 'cam'], ['khach', `Chờ ${Dv.khach()}`, 'tim'], ['xong', 'Xong', 'la']];
  const KEO = { 'lam>hp': 'gui', 'hp>khach': 'duyet', 'hp>xong': 'duyet', 'hp>lam': 'tra', 'khach>xong': 'khach_duyet', 'khach>lam': 'khach_tra', 'xong>lam': 'mo_lai' };
  const the = h => html`<article class="dv-the" data-dv-mo="${h.id}" draggable="true"><p>${Dv.dau(h)}</p><button type="button" class="dv-ten">${h.ten}</button><footer>${h.lam_id ? ddNV(h.lam_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<span class="mo" title="${DvCung.meo(h)}">${DvCung.chu({ ...h, cung: [] })}</span>${h.cung.length ? html`<b class="cl-them so" title="${DvCung.meo(h)}">+${h.cung.length}</b>` : ''}${h.khach_tre ? html`<span class="dv-han dv-tra" title="${Dv.khachGiu(h)}">Khách trễ</span>` : h.han ? html`<span class="dv-han ${h.tre ? 'qua-han' : ''}">${fmt.ngay(h.han).slice(0, 5)}</span>` : ''}</footer></article>`;
  const bang = (el, d, { loc, tai, giao }) => {
    co = Object.values(d).flatMap(c => c.ds);
    ve(el, html`<div class="dv-kb">${COT().map(([k, ten, mau]) => html`<section data-cot="${k}"><h3 class="m-${mau}"><i></i>${ten}<span class="so">${d[k].so}</span></h3><div data-ds>${d[k].ds.map(the)}${d[k].so ? '' : html`<p class="mo">Trống</p>`}</div>${d[k].so > d[k].ds.length ? html`<button type="button" class="nut" data-them-cot="${k}">Xem thêm ${d[k].so - d[k].ds.length}</button>` : ''}</section>`)}</div>`);
    const kb = $('.dv-kb', el); let dang = null, tu = '';
    on(kb, 'click', '[data-them-cot]', b => App.lam(b, async () => { const k = b.dataset.themCot, x = (await api.get('/api/dv/bang', { ...loc, cot: k, tu: d[k].ds.length }))[k]; d[k].ds.push(...x.ds); bang(el, d, { loc, tai, giao }); }));
    on(kb, 'dragstart', '.dv-the', (t, e) => { dang = tim(+t.dataset.dvMo); tu = t.closest('[data-cot]').dataset.cot; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dang.ten); t.classList.add('keo'); });
    on(kb, 'dragend', '.dv-the', t => { t.classList.remove('keo'); $$('.nhan', kb).forEach(c => c.classList.remove('nhan')); dang = null; });
    on(kb, 'dragover', '[data-cot]', (c, e) => { if (!dang || c.dataset.cot === tu) return; e.preventDefault(); $$('.nhan', kb).forEach(x => x !== c && x.classList.remove('nhan')); c.classList.add('nhan'); });
    on(kb, 'drop', '[data-cot]', (c, e) => {
      e.preventDefault(); const h = dang, toi = c.dataset.cot; if (!h || toi === tu) return;
      if (tu === 'chua' && toi === 'lam') return giao ? Dv.sua(h) : App.toast('Bạn chưa có quyền giao việc', 'loi');
      const v = KEO[`${tu}>${toi}`];
      if (!v) return App.toast(tu === 'chua' ? 'Giao người làm trước' : 'Hạng mục phải đi lần lượt từng bước', 'loi');
      if (!h.nut.includes(v)) return App.toast(v === 'duyet' && DvCung.la(h, App.me.id) ? 'Phần bạn làm thì người khác duyệt' : 'Bạn không có quyền làm bước này', 'loi');
      Dv.buoc(h, v);
    });
  };

  /* ---------- Dòng thời gian ---------- */
  const tg = (el, d, { loc } = {}) => {
    co = d.ds;
    if (!d.ds.length && loc?.tg) return ve(el, trong('Không có hạng mục nào tới hạn trong kỳ này', 'Đổi kỳ hoặc bấm Xem mọi lúc.'));
    if (!d.ds.length) return ve(el, trong('Chưa có hạng mục nào có hạn', 'Đặt hạn cho hạng mục thì mới vẽ được dòng thời gian.', html`<a class="nut" href="#ke-hoach?tt=khong_han">Xem ${d.khong_han} hạng mục chưa có hạn</a>`));
    const nay = homNay(), dau = h => h.tu && h.tu < h.han ? h.tu : h.han, ngay = [...d.ds.flatMap(h => [dau(h), h.han]), nay].sort(), tu = congNgay(ngay[0], -3), n = Math.max(28, soNgay(tu, congNgay(ngay.at(-1), 7))), vt = s => (soNgay(tu, s) / n * 100).toFixed(2) + '%';
    const buoc = n > 200 ? 0 : n > 70 ? 14 : 7, moc = []; /* 0: mỗi tháng một mốc */
    for (let i = 0; i < n; i++) { const s = congNgay(tu, i); if (buoc ? soNgay('2024-01-01', s) % buoc === 0 : s.endsWith('-01')) moc.push(s); }
    const nhom = new Map(); d.ds.forEach(h => { const k = h.gd || 'Chưa xếp giai đoạn'; nhom.set(k, [...(nhom.get(k) || []), h]); });
    ve(el, html`<div class="dv-tg" style="--rong:${Math.max(560, moc.length * 74)}px"><div class="dv-tg-hang dv-tg-moc"><span>${d.ds.length < d.tong ? `${d.ds.length} trên ${d.tong} hạng mục` : `${d.tong} hạng mục`}</span><div>${moc.map(s => html`<small style="left:${vt(s)}">${s.slice(8)}/${s.slice(5, 7)}</small>`)}<b style="left:${vt(nay)}">Hôm nay</b></div></div>
      ${[...nhom].map(([ten, ds]) => html`<h3>${ten}<small class="so">${ds.filter(h => h.tt === 3).length}/${ds.length} xong</small></h3>${ds.map(h => html`<div class="dv-tg-hang" data-dv-mo="${h.id}"><span><button type="button" class="dv-ten">${h.ten}</button><small class="mo" title="${DvCung.meo(h)}">${DvCung.chu(h)}</small></span><div>${moc.map(s => html`<i class="k" style="left:${vt(s)}"></i>`)}<i class="nay" style="left:${vt(nay)}"></i><em class="t${h.tre ? 're' : h.tt} ${dau(h) === h.han ? 'diem' : ''}" style="left:${vt(dau(h))};width:${((soNgay(dau(h), h.han) + 1) / n * 100).toFixed(2)}%" title="${h.ten}: ${dau(h) === h.han ? '' : fmt.ngay(h.tu) + ' đến '}${fmt.ngay(h.han)}"></em></div></div>`)}`)}</div>
      <p class="dv-tg-chu"><span class="t0">Đang làm</span><span class="t1">Chờ Hải Phong</span><span class="t2">Chờ ${Dv.khach()}</span><span class="t3">Xong</span><span class="tre">Trễ hạn</span>${d.khong_han ? html`<a href="#ke-hoach?tt=khong_han">${d.khong_han} hạng mục chưa có hạn nên chưa hiện</a>` : ''}</p>`);
    const khung = $('.dv-tg', el), b = $('.dv-tg-moc b', el); const toi = () => { khung.scrollLeft = Math.max(0, b.offsetLeft - (khung.clientWidth - $('.dv-tg-moc > span', el).offsetWidth) / 3); }; toi(); requestAnimationFrame(toi);
  };

  /* ---------- Giao, đặt hạn cho nhiều hạng mục ---------- */
  const loat = async (ids, ds, xong) => {
    let c; try { [c] = await Promise.all([api.get('/api/dv/chon'), DvAi.nap()]); } catch (e) { return App.toast(e.message, 'loi'); }
    const nguoi = App.meta.users.filter(u => u.active), chua = ds.filter(h => ids.includes(h.id)).every(h => h.chua), thieu = ds.filter(h => ids.includes(h.id) && !h.han).length, GIU = 'Giữ nguyên';
    App.modal({ tieuDe: ids.length === 1 ? 'Giao người làm' : `Giao, đặt hạn ${ids.length} hạng mục`, nut: 'Áp dụng', than: html`<div class="luoi"><p class="mo ca">${ids.length === 1 ? html`<b>${ds.find(h => h.id === ids[0])?.ten}</b>. ` : ''}Chỉ những ô bạn chọn mới đổi. ${ids.length === 1 ? (thieu ? 'Hạng mục này chưa có hạn, nên đặt luôn nếu đã biết.' : '') : thieu ? `${thieu} hạng mục chưa có hạn, nên đặt luôn nếu đã biết.` : ''}</p>
      ${DvAi.bat() ? html`${o('Giao cho nhân sự AI', DvAi.oChon('ai', nguoi.length < 2 && chua ? 'tu' : '', GIU), { ca: true, goi: html`<span data-ai-goi></span>` })}<div class="ca" data-ai-nhac hidden>${DvAi.nhacCho()}</div>` : ''}
      ${o(DvAi.bat() ? 'Hoặc người trong dự án' : 'Người làm', chon('lam_id', nguoi.map(u => [u.id, u.name]), '', { rong: GIU }), { goi: 'Họ nhận phiếu giao việc ngay' })}${o('Người duyệt Hải Phong', chon('duyet_id', nguoi.filter(u => c.nguoi_duyet.includes(u.id)).map(u => [u.id, u.name]), '', { rong: GIU }))}
      ${o('Hạn chung', oNgay('han'))}${o('Hoặc dời hạn đang có', chon('lui', [[-7, 'Sớm hơn 7 ngày'], [-3, 'Sớm hơn 3 ngày'], [3, 'Lùi 3 ngày'], [7, 'Lùi 7 ngày'], [14, 'Lùi 14 ngày'], [30, 'Lùi 30 ngày']], '', { rong: 'Không dời' }), { goi: 'Lùi hạn thì hạn gốc vẫn được giữ' })}
      ${o('Giai đoạn', chon('gd_id', c.gd.map(g => [g.id, g.ten]), '', { rong: GIU }))}${o('Ưu tiên', chon('uu', Dv.UU.map((t, i) => [i, t]), '', { rong: GIU }))}${c.cd.length ? o('Chiến dịch', chon('cd_id', c.cd.map(m => [m.id, m.ten]), '', { rong: GIU })) : ''}</div>`,
      mo: d => { if (!DvAi.bat()) return; const a = $('[name=ai]', d), n = $('[name=lam_id]', d), xem = () => { $('[data-ai-goi]', d).textContent = a.value ? DvAi.goi(a.value) : 'AI làm thật, tự giao tiếp cho nhau, xong thì chờ bạn duyệt'; $('[data-ai-nhac]', d).hidden = !a.value; }; a.onchange = () => { if (a.value) n.value = ''; xem(); }; n.onchange = () => { if (n.value) a.value = ''; xem(); }; xem(); },
      luu: async f => {
        const { lui, ...dat } = f, co1 = Object.fromEntries(Object.entries(dat).filter(([, v]) => v !== '' && v != null));
        if (!lui && !Object.keys(co1).length) throw new Error('Chọn ít nhất một mục để đổi');
        const r = await api.post('/api/dv/hm/loat', { ids, dat: co1, lui: +lui || 0 }); if (r.ai) DvAi.bao(r.ai); else App.toast(`Đã đổi ${r.so} hạng mục${r.bo_qua ? `. ${r.bo_qua} hạng mục đã xong giữ nguyên người và hạn` : ''}`); xong();
      } });
  };
  /* ---------- Lịch tháng: hạng mục đặt ở ngày tới hạn ---------- */
  const THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'], MOI_O = 4, MAU = [1, 3, 2, 5];
  const lich = (el, d, { doiThang }) => {
    co = d.ds;
    const ngay = Array.from({ length: soNgay(d.tu, d.den) + 1 }, (_, i) => congNgay(d.tu, i)), theo = d.ds.reduce((k, h) => ((k[h.han] ||= []).push(h), k), {}), nay = homNay();
    const vien = h => html`<button type="button" class="mk-vien dv-vien t${h.chua ? 0 : MAU[h.tt]} ${h.tre ? 'tre' : ''}" data-dv-mo="${h.id}" title="${[h.ten, DvCung.meo(h)].filter(Boolean).join('. ')}">${h.lam_id ? ddNV(h.lam_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}${h.cung.length ? html`<b class="cl-them so">+${h.cung.length}</b>` : ''}<span>${h.ten}</span></button>`;
    const thanh = html`<div class="mk-thang"><button type="button" class="nut-icon" data-lui="-1" aria-label="Tháng trước">${icon('trai')}</button><b>Tháng ${+d.thang.slice(5)}/${d.thang.slice(0, 4)}</b><button type="button" class="nut-icon" data-lui="1" aria-label="Tháng sau">${icon('phai')}</button></div>`;
    const cac = ngay.filter(n => theo[n] && n.startsWith(d.thang)), than = dienThoai() ? (cac.length ? cac.map(n => html`<section class="tm-the mk-ngay ${n === nay ? 'nay' : ''}"><h3>${THU[(new Date(n + 'T00:00').getDay() + 6) % 7]}, ${fmt.ngay(n).slice(0, 5)}</h3>${theo[n].map(vien)}</section>`) : trong('Tháng này chưa có hạng mục nào tới hạn'))
      : html`<div class="mk-lich"><div class="mk-lich-dau">${THU.map(t => html`<span>${t}</span>`)}</div><div class="mk-lich-o">${ngay.map(n => { const ds = theo[n] || []; return html`<div class="${n.startsWith(d.thang) ? '' : 'ngoai'} ${n === nay ? 'nay' : ''}"><header><b class="so">${+n.slice(8)}</b></header>${ds.slice(0, MOI_O).map(vien)}${ds.length > MOI_O ? html`<button type="button" class="mk-nua" data-nua="${n}">${ds.length - MOI_O} việc nữa</button>` : ''}</div>`; })}</div></div>`;
    ve(el, html`<div class="dv-lich">${thanh}${than}<p class="mk-ghichu"><span class="mk-vien t0">Chưa bắt đầu</span><span class="mk-vien t1">Đang làm</span><span class="mk-vien t3">Chờ Hải Phong</span><span class="mk-vien t2">Chờ ${Dv.khach()}</span><span class="mk-vien t5">Xong</span></p>${d.thieu ? html`<p class="mo">Tháng này nhiều hơn 400 việc, lọc bớt để xem đủ.</p>` : ''}${d.khong_han ? html`<p class="mk-duoi"><a href="#ke-hoach?tt=khong_han">${d.khong_han} hạng mục chưa có hạn nên chưa hiện</a></p>` : ''}</div>`);
    const kh = $('.dv-lich', el);
    on(kh, 'click', '[data-lui]', b => { const [y, m] = d.thang.split('-').map(Number), x = new Date(y, m - 1 + +b.dataset.lui, 1); doiThang(`${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`); });
    on(kh, 'click', '[data-nua]', b => { const n = b.dataset.nua, h = App.modal({ tieuDe: `Tới hạn ngày ${fmt.ngay(n)}`, than: html`<div>${theo[n].map(vien)}</div>` }); on(h, 'click', '[data-dv-mo]', v => { h.dong(); Dv.mo(+v.dataset.dvMo); }); });
  };
  const dat = ds => { co = ds; }; /* tệp khác thêm kiểu xem thì báo các dòng đang hiện */
  return { bang, tg, lich, loat, tim, dat };
})();

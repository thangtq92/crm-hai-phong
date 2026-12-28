'use strict';
/* Chat nội bộ: danh sách bên trái. Ba lối tắt, lọc, từng khúc thu gọn mở rộng được, tìm người, nhóm, tin; bấm phải hoặc chạm giữ một dòng để ghim, tắt báo.
   Màn chính (trao-doi-man.js) đưa sang NB.o = { goc, xx } */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V, goi = NB.goi, HIEN = 12;
  Object.assign(_i, { nb_doc: 'M3 12l5 5L19 6' });
  let loc = 'tat', q = '', luotTim = 0; const het = new Set(), thu = new Set((nho.lay('cnb-thu') || '').split(',').filter(Boolean));
  const O = () => $('[data-ds]', NB.o.goc()), loi = e => App.toast(e.message, 'loi');
  const phong = () => [...S.phong.values()].filter(p => NB.trong(p) && (p.kieu === 'nhom' || p.cuoi || p.id === S.p || NB.L.xemNhap('p' + p.id))).sort((a, b) => (b.cuoi_luc || b.tao).localeCompare(a.cuoi_luc || a.tao));

  const muc = (x, i, ten, n, do_) => html`<button type="button" class="cnb-muc" data-x="${x}" ${NB.o.xx() === x ? html`aria-current="true"` : ''}>${icon(i)}<b>${ten}</b>${n ? html`<em class="${do_ ? 'do' : ''}">${n > 99 ? '99+' : n}</em>` : ''}</button>`;
  /* Một khúc: đang thu gọn thì vẫn hiện dòng có tin chưa đọc và phòng đang mở, để không lỡ tin; dài thì hiện 12 dòng rồi mới mở thêm */
  const khuc = (k, ten, ds, nut) => {
    if (!ds.length && !nut) return [];
    const gon = thu.has(k) && !!ds.length, can = p => p.chua || p.nhac || p.id === S.p, ra = ds.filter((p, i) => can(p) || !gon && (i < HIEN || het.has(k))), con = ds.length - ra.length;
    return [['k' + k, html`<div class="cnb-khuc"><button type="button" class="cnb-khuc-ten" data-khuc="${k}" aria-expanded="${String(!gon)}"><h2>${ten}</h2>${gon ? html`<small>${ds.length}</small>` : ''}${icon('xuong')}</button>${nut || ''}</div>`], ...ra.map(p => ['p' + p.id, V.dongPhong(p)]),
      ...(!gon && (con || het.has(k) && ds.length > HIEN) ? [['m' + k, html`<button type="button" class="cnb-them" data-het="${k}">${con ? `Xem thêm ${con}` : 'Thu bớt'}</button>`]] : [])];
  };
  /* Nhóm ngoài dự án đang mở: không nêu tên, chỉ một dòng kèm số tin mới, bấm thì mở ở Trung tâm */
  const ngoai = () => { const ds = [...S.phong.values()].filter(p => !NB.trong(p)), n = ds.reduce((s, p) => s + (p.tat ? p.nhac : p.chua), 0); return ds.length ? [['ngoai', html`<button type="button" class="cnb-goi-tao" data-o-tt title="Nhóm ngoài dự án này chỉ hiện ở Trung tâm">${icon('khoa')}Nhóm ngoài dự án này${n ? html`<b>${n} tin mới</b>` : ''}</button>`]] : []; };
  NB.veDs = () => {
    const o = NB.o.goc() && O(); if (!o || q) return;
    const s = NB.so(), tat = phong(), chua = tat.filter(p => p.chua), nhac = tat.filter(p => p.nhac); if (loc === 'nhac' && !nhac.length || loc === 'chua' && !chua.length && !tat.some(p => p.id === S.p)) loc = 'tat';
    const nutLoc = (k, t, n) => html`<button type="button" data-loc="${k}" aria-pressed="${String(loc === k)}">${t}${n ? html` <b>${n}</b>` : ''}</button>`;
    const dau = [['mucs', html`<div class="cnb-mucs">${muc('cd', 'nb_chu_de', 'Chủ đề', s.chu_de, true)}${muc('viec', 'viec', 'Việc', s.viec)}${muc('tb', 'chuong', 'Thông báo', 0)}</div>`], ['loc', html`<div class="cnb-loc" role="group" aria-label="Lọc cuộc trò chuyện">${nutLoc('tat', 'Tất cả')}${nutLoc('chua', 'Chưa đọc', chua.length)}${nhac.length ? nutLoc('nhac', 'Nhắc tôi', nhac.length) : ''}</div>`]];
    const y = o.scrollTop; let ds;
    if (loc !== 'tat') { const l = (loc === 'chua' ? tat.filter(p => p.chua || p.id === S.p) : nhac); ds = l.map(p => ['p' + p.id, V.dongPhong(p)]); }
    else {
      const ghim = tat.filter(p => p.ghim), nhom = tat.filter(p => !p.ghim && p.kieu === 'nhom'), rieng = tat.filter(p => !p.ghim && p.kieu !== 'nhom');
      ds = [...khuc('ghim', 'Đã ghim', ghim), ...khuc('nhom', 'Nhóm', nhom, html`<button type="button" data-tao title="Tạo nhóm" aria-label="Tạo nhóm">${icon('them')}</button>`), ...(nhom.length + ghim.length ? [] : [['tao', html`<button type="button" class="cnb-goi-tao" data-tao>${icon('them')}Tạo nhóm đầu tiên</button>`]]), ...ngoai(),
        ...khuc('rieng', 'Nhắn riêng', rieng, html`<button type="button" data-rieng title="Nhắn cho một người" aria-label="Nhắn cho một người">${icon('them')}</button>`), ...(rieng.length ? [] : [['nguoi', html`<div>${NB.dongNguoi([...S.nguoi.values()].filter(n => !n.nghi && n.id !== S.toi).slice(0, 30))}</div>`]])];
    }
    if (o._tim) { ve(o, ''); o._tim = false; } V.khop(o, [...dau, ...ds]); o.scrollTop = y;
  };
  NB.veOn = () => { for (const b of $$('[data-ds] [data-p]', NB.o.goc())) { const p = S.phong.get(+b.dataset.p); if (p?.kieu === 'rieng') $('.cnb-on', b)?.classList.toggle('co', NB.on.has(V.kia(p))); } };

  /* ---------- Tìm ---------- */
  const tim = async () => {
    const luot = ++luotTim, o = O(), k = V.boDau(q); if (!k) { q = ''; return NB.veDs(); }
    const ph = [...S.phong.values()].filter(p => p.kieu === 'nhom' && NB.trong(p) && V.boDau(p.ten).includes(k)), ng = [...S.nguoi.values()].filter(n => !n.nghi && V.boDau(n.ten).includes(k)).slice(0, 20), dau = t => html`<div class="cnb-khuc"><h2>${t}</h2></div>`;
    const v = tin => { o._tim = true; ve(o, html`${ph.length ? html`${dau('Nhóm')}${ph.map(V.dongPhong)}` : ''}${ng.length ? html`${dau('Người')}${NB.dongNguoi(ng)}` : ''}${dau('Tin nhắn')}${!tin ? html`<p class="mo cnb-khong">Đang tìm</p>` : tin.length ? tin.map(t => { const p = S.phong.get(t.p); return p ? html`<button type="button" class="cnb-p" data-toi-tin="${t.id}" data-tp="${t.p}">${V.dd(t.tk_id)}<span class="cnb-p-ten"><b>${V.ten(t.tk_id)}${p.kieu === 'nhom' ? html` <small>trong ${p.ten}</small>` : ''}</b><small>${V.gon(t)}</small></span><span class="cnb-p-phai"><time>${V.luc(t.luc)}</time></span></button>` : ''; }) : html`<p class="mo cnb-khong">Không có tin nào khớp</p>`}`); };
    v(null); if (k.length < 2) return v([]);
    try { const r = await goi(`tim?da=${NB.MA}&q=${encodeURIComponent(q)}`); if (luot === luotTim && q) v(r.ds); } catch (e) { loi(e); }
  };
  NB.boTim = () => { const i = $('[data-tim]', NB.o.goc()); if (i) i.value = ''; q = ''; luotTim++; NB.veDs(); };

  /* ---------- Bảng lệnh của một dòng ---------- */
  NB.menuPhong = b => {
    const p = S.phong.get(+b.dataset.p); if (!p) return;
    const tuy = (k, v, bao) => App.lam(null, async () => { const r = await goi('tuy', { id: p.id, [k]: v }); if (r.phong) S.phong.set(p.id, r.phong); NB.veDs(); }, bao);
    App.menu(b, [p.chua && { ten: 'Đánh dấu đã đọc', icon: 'nb_doc', lam: () => App.lam(null, async () => { const r = await goi('xem', { p: p.id, den: p.cuoi_id }); p.doc_den = p.cuoi_id; p.chua = p.nhac = 0; NB.datSo(r.so); NB.veDs(); }) },
      { ten: p.ghim ? 'Bỏ ghim' : 'Ghim lên đầu', icon: 'nb_ghim', lam: () => tuy('ghim', !p.ghim) }, { ten: p.tat ? 'Bật báo lại' : 'Tắt báo, trừ khi có người nhắc tôi', icon: p.tat ? 'chuong' : 'nb_tat', lam: () => tuy('tat', !p.tat, p.tat ? 'Đã bật báo' : 'Đã tắt báo') },
      { ten: p.kieu === 'nhom' ? 'Thông tin nhóm' : 'Thông tin', icon: 'ba_cham', lam: () => NB.hopTin(p.id) }]);
  };

  NB.ganDs = goc => {
    on(goc, 'input', '[data-tim]', tre(() => { q = $('[data-tim]', goc).value.trim(); tim(); }, 200));
    on(goc, 'click', '[data-khuc]', b => { const k = b.dataset.khuc; thu.delete(k) || thu.add(k); nho.dat('cnb-thu', [...thu].join(',')); NB.veDs(); });
    on(goc, 'click', '[data-het]', b => { const k = b.dataset.het; het.delete(k) || het.add(k); NB.veDs(); });
    on(goc, 'click', '[data-loc]', b => { loc = b.dataset.loc; NB.veDs(); });
    goc.addEventListener('contextmenu', e => { const b = e.target.closest('[data-ds] [data-p]'); if (b) { e.preventDefault(); if (!camUng()) NB.menuPhong(b); } });
  };
})();

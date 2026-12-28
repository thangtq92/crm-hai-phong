'use strict';
/* Chat nội bộ: bảng lệnh của một tin (bấm giữ, bấm phải, nút ba chấm), chọn nhiều tin, chép, thu hồi, xóa ở phía mình, ghim đầu phòng.
   Màn chính (trao-doi-man.js) đưa sang NB.o = { goc, thaIcon, sua, boNhap, veLai } */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V, goi = NB.goi, TRAN = 50, TRAN_CHUYEN = 20;
  Object.assign(_i, { nb_chon: 'M4 7l2 2 3-4M4 16l2 2 3-4M13 8h7M13 17h7', nb_thu: 'M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3' });
  const loi = e => App.toast(e.message, 'loi'), noiRo = p => p?.kieu === 'nhom' ? 'cả nhóm' : 'cả hai người';
  const duocGo = (t, p) => !t.xoa && !t.an && (t.tk_id === S.toi || p?.kieu === 'nhom' && !!p.truong);
  const nhan = r => { if (r.phong) S.phong.set(r.phong.id, r.phong); if (r.so) NB.datSo(r.so); if (r.ds) NB.nhanTin(r.ds); NB.veDs(); NB.vePhong(); };

  /* ---------- Chép, thu hồi, xóa: dùng chung cho một tin và nhiều tin ---------- */
  const chep = ds => {
    const co = ds.filter(t => !t.xoa && !t.an), chu = t => NB.chuThuong(t.nd, V.ten) || (t.anh ? `[${t.anh.length} ảnh]` : '');
    if (!co.length) return App.toast('Tin đã thu hồi nên không còn gì để chép', 'loi');
    App.chep(co.length === 1 ? chu(co[0]) : co.map(t => `${V.ten(t.tk_id)}, ${V.gio(t.luc)} ${fmt.ngay(t.luc.slice(0, 10))}\n${chu(t)}`).join('\n\n'), co.length > 1 ? `Đã chép ${co.length} tin` : 'Đã chép'); return true;
  };
  const go = async (ds, p) => {
    const n = ds.length, nguoi = ds.some(t => t.tk_id !== S.toi);
    if (!await App.hoi(n > 1 ? `Thu hồi ${n} tin cho ${noiRo(p)}?` : `Thu hồi tin này cho ${noiRo(p)}?`, { nut: 'Thu hồi', nguy: true, giaiThich: `Không ai trong cuộc trò chuyện xem được nội dung và ảnh nữa, chỉ còn dòng “Tin đã thu hồi”.${nguoi ? ' Trong đó có tin của người khác, bạn gỡ được vì là trưởng nhóm.' : ''}` })) return;
    try { const r = await goi('thu-hoi', { ds: ds.map(t => t.id) }); ds.forEach(t => NB.o.boNhap(t.id)); nhan(r); App.toast(n > 1 ? `Đã thu hồi ${n} tin` : 'Đã thu hồi'); return true; } catch (e) { loi(e); }
  };
  const xoa = async ds => {
    const n = ds.length;
    if (!await App.hoi(n > 1 ? `Xóa ${n} tin ở phía bạn?` : 'Xóa tin này ở phía bạn?', { nut: 'Xóa ở phía tôi', nguy: true, giaiThich: 'Chỉ mình bạn không còn thấy, trên mọi máy của bạn. Người khác vẫn đọc được. Không lấy lại được.' })) return;
    try { const r = await goi('xoa', { ds: ds.map(t => t.id) }); ds.forEach(t => NB.o.boNhap(t.id)); nhan(r); App.toast(n > 1 ? `Đã xóa ${n} tin ở phía bạn` : 'Đã xóa ở phía bạn'); return true; } catch (e) { loi(e); }
  };

  /* ---------- Ghim ---------- */
  const cuaGhim = (t, p) => p?.tin_ghim?.find(g => g.id === t.id), duocBo = (g, p) => p.kieu !== 'nhom' || !!p.truong || g.boi === S.toi;
  const ghim = async (id, co) => { try { nhan(await goi('ghim', { id, co })); App.toast(co ? 'Đã ghim lên đầu cuộc trò chuyện' : 'Đã bỏ ghim'); } catch (e) { loi(e); } };
  NB.veGhim = p => { const ds = p.tin_ghim || [], g = ds[0]; return g ? html`<div class="cnb-ghim"><button type="button" class="cnb-ghim-tin" data-toi-tin="${g.id}" data-tp="${p.id}" title="Tới tin đã ghim">${icon('nb_ghim')}<span><b>${V.ten(g.tk_id)}</b><small>${V.gon(g)}</small></span></button><button type="button" class="cnb-ghim-het" data-ghim-het aria-label="Xem các tin đã ghim">${ds.length > 1 ? `${ds.length} tin ghim` : ''}${icon(ds.length > 1 ? 'xuong' : 'ba_cham')}</button></div>` : ''; };
  NB.hopGhim = p => {
    const than = () => html`<ul class="cnb-ghim-ds">${(S.phong.get(p.id)?.tin_ghim || []).map(g => html`<li><button type="button" data-t="${g.id}">${V.dd(g.tk_id)}<span><b>${V.ten(g.tk_id)}</b><span>${V.gon(g)}</span><small>${V.luc(g.luc)} · ${g.boi === S.toi ? 'Bạn' : V.ten(g.boi)} ghim</small></span></button>${duocBo(g, S.phong.get(p.id)) ? html`<button type="button" class="nut be" data-bo="${g.id}">Bỏ ghim</button>` : ''}</li>`)}</ul>`;
    const d = App.modal({ tieuDe: 'Tin đã ghim', rong: 'nho', than: html`<div data-than-ghim>${than()}</div>` });
    on(d, 'click', '[data-t]', b => { d.dong(); NB.den({ p: p.id, tin: +b.dataset.t }); });
    on(d, 'click', '[data-bo]', b => App.lam(b, async () => { await ghim(+b.dataset.bo, false); if (S.phong.get(p.id)?.tin_ghim?.length) ve($('[data-than-ghim]', d), than()); else d.dong(); }));
  };

  /* ---------- Khen: người viết tin, hoặc người đã làm xong việc trong tin. Công ty chưa nhập giá trị thì S.khen là false ---------- */
  const khenAi = t => (!S.khen ? [] : t.kieu === 'viec' ? (t.viec?.ai || []).filter(a => a[1]).map(a => a[0]) : t.kieu === 'tin' && !t.chuyen && t.tk_id ? [t.tk_id] : []).filter(i => i !== S.toi && !V.ng(i).nghi);
  const khen = t => taiJs('/tt/js/loi-khen.js').then(() => App.moKhen({ tin: t.id }, khenAi(t).map(i => ({ id: i, ten: V.ten(i) })))).catch(loi);

  /* ---------- Bảng lệnh ---------- */
  const lenh = (t, noi) => {
    const p = S.phong.get(t.p), toi = t.tk_id === S.toi, g = cuaGhim(t, p), song = !t.xoa && !t.an;
    return {
      o: [song && ['Trả lời', 'nb_tl', 'm-xanh', () => NB.o.trich(t, noi)], song && noi !== 'cd' && ['Chủ đề', 'nb_chu_de', 'm-tim', () => NB.den({ p: t.p, cd: t.goc_id || t.id })], song && ['Chuyển tiếp', 'nb_chuyen', 'm-xanh', () => NB.hopChuyen([t])], song && t.nd && ['Chép', 'chep', 'm-xanh', () => chep([t])],
        song && (!g || duocBo(g, p)) && [g ? 'Bỏ ghim' : 'Ghim', 'nb_ghim', 'm-cam', () => ghim(t.id, !g)], ['Chọn nhiều', 'nb_chon', 'm-la', () => NB.chonNhieu(noi, t.id)], song && t.kieu !== 'viec' && ['Giao việc', 'viec', 'm-la', () => NB.hopViec(p, NB.chuThuong(t.nd, V.ten), (t.nd || '').includes('<@all>') ? p.tv.map(v => v[0]).filter(i => i !== NB.S.toi) : [...(t.nd || '').matchAll(/<@(\d+)>/g)].map(m => +m[1]))],
        song && khenAi(t).length && ['Khen', 'xong', 'm-la', () => khen(t)], song && ['Ai đã xem', 'nb_mat', 'm-tim', () => NB.hopXem(t, p)], song && !toi && noi !== 'cd' && ['Để chưa đọc', 'chuong', 'm-cam', () => goi('xem', { p: t.p, den: t.id, chua: true }).then(r => { NB.datSo(r.so); NB.den({}); }).catch(loi)], song && toi && ['tin', 'viec'].includes(t.kieu) && !t.chuyen && ['Sửa', 'sua', 'm-xanh', () => NB.o.sua(t, noi)]].filter(Boolean),
      go: [duocGo(t, p) && ['Thu hồi', `Gỡ cho ${noiRo(p)}`, 'nb_thu', () => go([t], p)], ['Xóa', 'Chỉ ẩn ở phía bạn', 'xoa', () => xoa([t])]].filter(Boolean), song,
    };
  };
  NB.moLenh = (t, noi, neo) => {
    const l = lenh(t, noi), dt = dienThoai() || !neo;
    const than = html`${l.song ? html`<div class="cnb-tam-icon">${['👀', '👍', '❤️', '😂', '🙏'].map(i => html`<button type="button" data-i="${i}" title="${V.NGHIA[i] || ''}" aria-label="${V.NGHIA[i] || 'Thả ' + i}" aria-pressed="${String(!!t.icon?.[i]?.includes(S.toi))}">${i}</button>`)}<button type="button" data-them-i aria-label="Thêm icon">${icon('nb_cuoi')}</button></div>` : ''}
      <div class="cnb-luoi">${l.o.map(([ten, i, mau], k) => html`<button type="button" data-k="${k}" class="${mau}">${icon(i)}<span>${ten}</span></button>`)}</div><div class="cnb-go">${l.go.map(([ten, giai, i], k) => html`<button type="button" data-g="${k}">${icon(i)}<span><b>${ten}</b><small>${giai}</small></span></button>`)}</div>`;
    let d, dong;
    if (dt) { d = App.modal({ tieuDe: t.tk_id === S.toi ? 'Tin của bạn' : 'Tin của ' + V.ten(t.tk_id), rong: 'nho', than }); dong = () => d.dong(); } else {
      d = document.createElement('div'); d.className = 'cnb-lenh'; d.popover = 'auto'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Thao tác với tin'); ve(d, than); document.body.append(d); d.showPopover(); dong = () => d.hidePopover();
      const r = neo.getBoundingClientRect?.() || { left: neo.x, right: neo.x + d.offsetWidth, top: neo.y, bottom: neo.y }, cao = d.offsetHeight;
      d.style.left = Math.max(8, Math.min(innerWidth - d.offsetWidth - 8, r.right - d.offsetWidth)) + 'px'; d.style.top = Math.max(8, r.bottom + 6 + cao > innerHeight - 8 ? Math.min(r.top - cao - 6, innerHeight - cao - 8) : r.bottom + 6) + 'px';
      d.addEventListener('toggle', e => { if (e.newState === 'closed') d.remove(); }); $('.cnb-luoi button', d)?.focus({ preventScroll: true });
    }
    on(d, 'click', '[data-i]', b => { dong(); NB.o.thaIcon(t, b.dataset.i); }); on(d, 'click', '[data-them-i]', b => NB.chonIcon(b, i => { dong(); NB.o.thaIcon(t, i); }));
    on(d, 'click', '[data-k]', b => { dong(); l.o[b.dataset.k][3](); }); on(d, 'click', '[data-g]', b => { dong(); l.go[b.dataset.g][3](); });
  };

  /* ---------- Chọn nhiều. S.chon = { noi: 'phong' | 'cd', ids: Set } ---------- */
  const dsNoi = () => { const c = S.chon?.noi === 'cd' && S.cd.get(S.goc); return S.chon?.noi === 'cd' ? c ? [c.goc, ...c.ds] : [] : S.tin.get(S.p)?.ds || []; };
  const daChon = () => dsNoi().filter(t => S.chon.ids.has(t.id) && !t.an);
  const veThanh = () => {
    const goc = NB.o.goc(), c = S.chon; goc.classList.toggle('chon-phong', c?.noi === 'phong'); goc.classList.toggle('chon-cd', c?.noi === 'cd'); $$('.cnb-thanh', goc).forEach(e => e.remove()); if (!c) return;
    const ds = daChon(), p = S.phong.get(S.p), chet = ds.some(t => t.xoa), n = ds.length, khongGo = ds.filter(t => !duocGo(t, p)).length;
    const nut = (k, ten, i, vi, giai = '') => html`<button type="button" data-ch="${k}" class="${giai ? 'go' : ''}" ${!n || vi ? html`aria-disabled="true"` : ''} data-vi="${n ? vi || '' : 'Chọn ít nhất một tin'}">${icon(i)}<span>${ten}${giai ? html`<small>${giai}</small>` : ''}</span></button>`;
    const e = document.createElement('div'); e.className = 'cnb-thanh'; e.setAttribute('role', 'toolbar'); e.setAttribute('aria-label', 'Thao tác với các tin đã chọn');
    ve(e, html`<div class="cnb-thanh-dau"><b aria-live="polite">Đã chọn ${n} tin</b><button type="button" data-ch="thoi">Hủy chọn</button></div><div class="cnb-thanh-nut">${nut('chep', 'Chép', 'chep', n && ds.every(t => t.xoa) && 'Tin đã thu hồi nên không còn gì để chép')}${nut('chuyen', 'Chuyển tiếp', 'nb_chuyen', chet ? 'Bỏ chọn tin đã thu hồi rồi chuyển tiếp' : n > TRAN_CHUYEN && `Mỗi lần chuyển tiếp nhiều nhất ${TRAN_CHUYEN} tin`)}
      ${nut('go', 'Thu hồi', 'nb_thu', khongGo && (chet ? 'Bỏ chọn tin đã thu hồi rồi' : `Có ${khongGo} tin của người khác. Bạn chỉ thu hồi được tin mình gửi`), `Gỡ cho ${noiRo(p)}`)}${nut('xoa', 'Xóa', 'xoa', '', 'Chỉ phía bạn')}</div>`);
    $(c.noi === 'cd' ? '[data-soan2]' : '[data-soan]', goc)?.before(e);
  };
  NB.veChon = () => { if (S.chon) veThanh(); };
  NB.thoiChon = () => { if (!S.chon) return; S.chon = null; veThanh(); NB.o.veLai(); };
  NB.chonNhieu = (noi, id) => { S.chon = { noi, ids: new Set([id]) }; veThanh(); NB.o.veLai(); };
  const bat = id => { const s = S.chon.ids; if (!s.delete(id)) { if (s.size >= TRAN) return App.toast(`Mỗi lần chọn nhiều nhất ${TRAN} tin`, 'loi'); s.add(id); } veThanh(); NB.o.veLai(); };
  NB.ganChon = goc => {
    goc.addEventListener('click', async e => {
      const c = S.chon; if (!c) return; const b = e.target.closest('[data-ch]');
      if (b) {
        e.stopPropagation(); if (b.dataset.ch === 'thoi') return NB.thoiChon(); if (b.getAttribute('aria-disabled')) return App.toast(b.dataset.vi, 'loi');
        const ds = daChon(), k = b.dataset.ch, xong = k === 'chep' ? chep(ds) : k === 'go' ? await go(ds, S.phong.get(S.p)) : k === 'xoa' ? await xoa(ds) : NB.hopChuyen(ds, () => NB.thoiChon()) && false;
        if (xong && S.chon === c) NB.thoiChon(); return;
      }
      const h = e.target.closest('.cnb-tin'); if (!h || !!h.closest('[data-ben]') !== (c.noi === 'cd')) return;
      e.preventDefault(); e.stopPropagation(); if (/^\d+$/.test(h.dataset.tin)) bat(+h.dataset.tin);
    }, true);
  };
})();

'use strict';
/* Chat nội bộ: các hộp mở từ một tin (chọn người, chuyển tiếp, ai đã xem, xem ảnh, giao việc) */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V;

  /* Chọn nhiều người: tìm, chọn nhanh cả phòng hoặc dự án. o: { chon: Set, bo: [id] không cho chọn, phong: true = chọn cả cuộc trò chuyện (khóa 'p<id>') } */
  NB.chonNguoi = (khoi, { chon, bo = [], phong = false, ds, doi }) => {
    const ng = (ds || [...S.nguoi.values()].filter(n => !n.nghi).map(n => n.id)).filter(i => !bo.includes(i)), co = new Set(ng), nhanh = ds ? [] : S.nhanh.map(n => ({ ten: n.ten, ai: n.ai.filter(i => co.has(i)) })).filter(n => n.ai.length);
    const muc = [...(phong ? [...S.phong.values()].filter(p => p.kieu === 'nhom').sort((a, b) => b.cuoi_luc.localeCompare(a.cuoi_luc)).map(p => ['p' + p.id, p.ten, V.ddPhong(p, 'be'), p.tv.length + ' người']) : []), ...ng.map(i => [i, V.ten(i) + (i === S.toi ? ' (bạn)' : ''), V.dd(i, 'be'), V.ng(i).phong || ''])];
    ve(khoi, html`<div class="cnb-chon"><div class="cnb-chon-tim">${icon('tim')}<input type="search" placeholder="${phong ? 'Tìm người hoặc nhóm' : 'Tìm người'}" aria-label="Tìm" autocomplete="off"></div>${nhanh.length ? html`<div class="cnb-chon-nhanh" aria-label="Chọn nhanh">${nhanh.map((n, i) => html`<button type="button" data-nhanh="${i}" aria-pressed="false">${n.ten} <small>${n.ai.length}</small></button>`)}</div>` : ''}
      <div class="cnb-chon-ds">${muc.map(([k, t, h, p]) => html`<label data-t="${V.boDau(t)}">${h}<span><b>${t}</b><small>${p}</small></span><input type="checkbox" value="${k}"></label>`)}<p class="mo" data-khong hidden>Không có ai khớp</p></div><p class="cnb-chon-dem" data-dem-chon></p></div>`);
    const dong = () => {
      $$('.cnb-chon-ds input', khoi).forEach(i => { i.checked = chon.has(isNaN(i.value) ? i.value : +i.value); });
      $$('[data-nhanh]', khoi).forEach(b => b.setAttribute('aria-pressed', String(nhanh[b.dataset.nhanh].ai.every(i => chon.has(i))))); $('[data-dem-chon]', khoi).textContent = chon.size ? `Đã chọn ${chon.size}` : ''; doi?.();
    };
    on(khoi, 'change', '.cnb-chon-ds input', i => { const k = isNaN(i.value) ? i.value : +i.value; i.checked ? chon.add(k) : chon.delete(k); dong(); });
    on(khoi, 'click', '[data-nhanh]', b => { const ai = nhanh[b.dataset.nhanh].ai, het = ai.every(i => chon.has(i)); ai.forEach(i => het ? chon.delete(i) : chon.add(i)); dong(); });
    on(khoi, 'input', '[type=search]', i => { const q = V.boDau(i.value); let n = 0; $$('label', khoi).forEach(l => { l.hidden = !!q && !l.dataset.t.includes(q); n += !l.hidden; }); $('[data-khong]', khoi).hidden = !!n; });
    khoi.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.type === 'search') { e.preventDefault(); $('label:not([hidden]) input', khoi)?.click(); } });
    dong();
  };
  const trich = t => html`<blockquote class="cnb-trich"><b>${V.ten(t.tk_id)}</b><p>${V.gon(t).slice(0, 220)}</p>${t.anh ? html`<div>${t.anh.slice(0, 4).map(a => html`<img src="${V.url(a[0], true)}" alt="">`)}</div>` : ''}</blockquote>`;

  NB.hopChuyen = (ds, xong) => {
    const chon = new Set(), kem = NB.khoaTheo();
    App.modal({
      tieuDe: ds.length > 1 ? `Chuyển tiếp ${ds.length} tin` : 'Chuyển tiếp tin', nut: 'Chuyển tiếp', than: html`${ds.slice(0, 2).map(trich)}${ds.length > 2 ? html`<p class="mo cnb-goi-y">và ${ds.length - 2} tin nữa, giữ đúng thứ tự cũ</p>` : ''}<div data-chon></div><label class="o ca"><span>Lời nhắn kèm theo</span><textarea name="kem" rows="2" maxlength="2000" placeholder="Không bắt buộc"></textarea></label>`,
      mo: d => NB.chonNguoi($('[data-chon]', d), { chon, phong: true }),
      luu: async f => {
        if (!chon.size) throw new Error('Chọn người hoặc nhóm để chuyển tới'); if (chon.size > 10) throw new Error('Mỗi lần chuyển tới nhiều nhất 10 nơi');
        const r = await NB.goi('chuyen', kem({ ds: ds.map(t => t.id), phong: [...chon].filter(k => typeof k === 'string').map(k => +k.slice(1)), nguoi: [...chon].filter(k => typeof k === 'number'), kem: f.kem }));
        r.phong.forEach(p => S.phong.set(p.id, p)); NB.veDs(); xong?.(); const p = r.phong[0];
        App.toast(r.phong.length > 1 ? `Đã chuyển tới ${r.phong.length} nơi` : `Đã chuyển tới ${V.tenPhong(p)}`, 'ok', { lau: 5000, nut: p ? [['Mở', () => NB.den({ p: p.id })]] : [] });
      },
    });
  };

  /* Ai đã xem, ai đã nhận, ai phản hồi */
  NB.hopXem = (t, p) => {
    const ai = t.goc_id && !t.ca_nhom ? null : p.tv.filter(v => v[0] !== t.tk_id), xem = ai?.filter(v => v[3] >= t.id), nhan = ai?.filter(v => v[3] < t.id && v[2] >= t.id), chua = ai?.filter(v => v[2] < t.id);
    const icon_ = Object.entries(t.icon || {}), dong = (i, them = '') => html`<li>${V.dd(i, 'be')}<b>${i === S.toi ? 'Bạn' : V.ten(i)}</b><small>${them}</small></li>`;
    const nhom = (ten, ds, giai) => ds?.length ? html`<h3 class="cnb-xem-ten">${ten} <small>${ds.length}</small></h3>${giai ? html`<p class="mo">${giai}</p>` : ''}<ul class="cnb-xem">${ds.map(v => dong(v[0], (t.tl?.ai.includes(v[0]) ? 'đã trả lời ' : '') + icon_.filter(([, a]) => a.includes(v[0])).map(([i]) => i).join(' ')))}</ul>` : '';
    App.modal({ tieuDe: 'Ai đã xem tin này', rong: 'nho', than: html`${ai ? html`${nhom('Đã xem', xem)}${nhom('Đã nhận, chưa xem', nhan)}${nhom('Chưa nhận', chua, 'Chưa mở CRM từ lúc có tin này.')}` : html`<p class="mo">Tin trong chủ đề chỉ ghi người đã xem ở dưới tin.</p>`}` });
  };

  NB.hopAnh = (t, i) => {
    const d = document.createElement('dialog'); d.className = 'cnb-xem-anh'; d.setAttribute('aria-label', 'Xem ảnh');
    const v = () => { const a = t.anh[i]; ve(d, html`<header><b>${V.ten(t.tk_id)}</b><small>${V.ngay(t.luc)} ${V.gio(t.luc)}${t.anh.length > 1 ? ` · ảnh ${i + 1}/${t.anh.length}` : ''}</small><a class="nut-icon" href="${V.url(a[0])}&tai=1" download title="Tải ảnh" aria-label="Tải ảnh">${icon('tai')}</a><button type="button" class="nut-icon" data-dong aria-label="Đóng">${icon('dong')}</button></header>
      <div class="cnb-xem-khung"><img src="${V.url(a[0])}" alt="Ảnh ${i + 1}">${t.anh.length > 1 ? html`<button type="button" data-qua="-1" aria-label="Ảnh trước">${icon('trai')}</button><button type="button" data-qua="1" aria-label="Ảnh sau">${icon('phai')}</button>` : ''}</div>`); };
    const qua = n => { i = (i + n + t.anh.length) % t.anh.length; v(); };
    v(); document.body.append(d); on(d, 'click', '[data-dong]', () => d.close()); on(d, 'click', '[data-qua]', b => qua(+b.dataset.qua));
    d.addEventListener('click', e => { if (e.target === d || e.target.matches('.cnb-xem-khung')) d.close(); }); d.addEventListener('close', () => d.remove());
    d.addEventListener('keydown', e => { if (t.anh.length > 1 && ['ArrowLeft', 'ArrowRight'].includes(e.key)) qua(e.key === 'ArrowLeft' ? -1 : 1); });
    let x = 0; d.addEventListener('touchstart', e => { x = e.touches[0].clientX; }, { passive: true }); d.addEventListener('touchend', e => { const k = e.changedTouches[0].clientX - x; if (t.anh.length > 1 && Math.abs(k) > 60) qua(k < 0 ? 1 : -1); });
    d.showModal();
  };

  /* Giao việc: tên việc, người nhận trong cuộc trò chuyện, hạn */
  const moc = (ngay, gio) => `${ngay}T${gio}`, bayGio = (them = 0) => { const n = new Date(Date.now() + them * 60000); return moc(_iso(n), n.toTimeString().slice(0, 5)); };
  NB.hopViec = (p, nd = '', ai = [], xong) => {
    const trong_ = p.tv.map(v => v[0]).filter(i => !V.ng(i).nghi), chon = new Set(ai.filter(i => trong_.includes(i))); if (!chon.size && p.kieu === 'rieng') chon.add(V.kia(p));
    const kem = NB.khoaTheo(), mai = congNgay(homNay(), 1), nhanh = [['1 giờ nữa', bayGio(60)], ['17:00 hôm nay', moc(homNay(), '17:00')], ['9:00 ngày mai', moc(mai, '09:00')], ['17:00 ngày mai', moc(mai, '17:00')], ['Không hạn', '']].filter(([, h]) => !h || h > bayGio(5));
    App.modal({
      tieuDe: 'Giao việc', nut: 'Giao việc', than: html`<label class="o ca"><span>Việc cần làm<b class="bat"> *</b></span><textarea name="nd" rows="2" maxlength="500">${nd}</textarea></label>
        <div class="cnb-han-chon"><label class="o"><span>Hạn</span><input type="datetime-local" name="han" min="${bayGio()}"></label><div class="cnb-chon-nhanh">${nhanh.map(([t, h]) => html`<button type="button" data-han="${h}">${t}</button>`)}</div></div><p class="cnb-nhan">Người làm<b class="bat"> *</b></p><div data-chon></div><p class="mo cnb-goi-y">CRM nhắc trước hạn 30 phút và khi tới hạn, ngay trong cuộc trò chuyện này.</p>`,
      mo: d => { NB.chonNguoi($('[data-chon]', d), { chon, ds: trong_ }); on(d, 'click', '[data-han]', b => { $('[name=han]', d).value = b.dataset.han; }); },
      luu: async f => { if (!f.nd) throw new Error('Ghi việc cần làm'); if (!chon.size) throw new Error('Chọn người làm việc này'); const r = await NB.goi('viec', kem({ p: p.id, nd: f.nd, ai: [...chon], han: f.han })); xong?.(); NB.nhanTin([r.tin]); NB.xuongCuoi?.(); },
    });
  };
})();

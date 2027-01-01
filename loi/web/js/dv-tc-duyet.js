'use strict';
/* Trợ lý chuyên môn, tab Chờ duyệt: hàng chờ bên trái, bài đang xem bên phải. Duyệt xong tự sang bài kế. Phím: J, K đổi bài, D đạt, T trả lại, 1 bản chốt, 2 so nháp, 3 bản kiểm. */
(() => {
  let E, ds = [], id = 0, r = null, xem = 'chot', luot = 0; const nhoBai = new Map();
  const lay = async i => { if (!nhoBai.has(i)) nhoBai.set(i, await Tc.get('/luot/mot', { id: i })); return nhoBai.get(i); };
  const hang = () => veEm($('[data-hang]', E), html`${ds.map(l => html`<button type="button" data-khoa="d-${l.id}" data-bai="${l.id}" aria-pressed="${String(l.id === id)}"><span><b>${l.de || l.ten_skill}</b><small>${[l.ten_skill, l.ten_nguoi].filter(Boolean).join(', ')}</small></span>${Tc.diem(l.diem, { nang: l.loi_nang })}</button>`)}`);
  const kiem = b => { const g = b.kiem, n = (g?.loi || []).filter(x => x.muc === 'nang').length; return html`<button type="button" class="tc-tom ${g?.dat ? 'dat' : 'chua'}" data-xem="${b.k}" aria-pressed="${String(xem === b.k)}">${Tc.diem(g?.diem, { nang: n })}<span><b>${Tc.buoc(b.k)[0]}: ${g?.dat ? 'cho đạt' : 'chưa đạt'}</b><small>${n ? `${n} lỗi nặng, ` : ''}${Tc.so(g?.loi) - n} lỗi nhẹ</small></span></button>`; };
  const veBai = () => {
    const noi = $('[data-bai-xem]', E); if (!r) return; const v = r.vong.at(-1), n = Tc.nutCua(r, v), l = r.luot, dau = `${id}|${xem}`;
    veEm($('[data-bai-dau]', E), html`<header><h2>${l.de || l.ten_skill}</h2><p class="mo">${[l.ten_skill, l.ten_nguoi, fmt.gio(l.tao), l.vong > 1 && `vòng ${l.vong}`].filter(Boolean).join(', ')} <button type="button" class="tc-lien" data-mo-luot>Xem cả sơ đồ</button></p></header>
      ${r.chuoi ? html`<p class="nhac">${icon('viec')}<span>Bước ${r.chuoi.day} trên ${r.chuoi.tong} của chuỗi. ${r.chuoi.ly}</span></p>${Tc.chuoiBai(r)}` : ''}${Tc.canhBao(r).map(([m, c]) => html`<p class="nhac ${m}">${icon('canh')}<span>${c}</span></p>`)}<div class="tc-toms">${n.kiem.filter(b => b.kiem).map(kiem)}<button type="button" class="tc-tom ${Tc.soMay(v.may) ? 'chua' : 'dat'}" data-xem="may" aria-pressed="${String(xem === 'may')}"><i>${icon('may')}</i><span><b>Máy soi</b><small>${Tc.soMay(v.may) ? `${Tc.soMay(v.may)} chỗ cần xem` : 'Không thấy vấn đề'}</small></span></button></div>
      <div class="tab" role="group" aria-label="Cách xem">${[['chot', 'Bản chốt'], ['khac', 'So với bản nháp']].map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(xem === k)}">${t}</button>`)}</div>`);
    if (noi.dataset.dau !== dau) { noi.dataset.dau = dau; Tc.noiDung(noi, r, v, xem === 'khac' ? 'chot' : xem, { khac: xem === 'khac' }); $('.tc-chuyen', noi)?.remove(); noi.classList.remove('tc-hien'); void noi.offsetWidth; noi.classList.add('tc-hien'); }
    $('[data-nut-duyet]', E).hidden = !r.quyen.duyet;
  };
  const chon = async (i, cuon = false) => {
    id = i; xem = 'chot'; hang(); const l = ++luot, khung = $('[data-khung]', E); $(`[data-bai="${i}"]`, E)?.scrollIntoView({ block: 'nearest', inline: 'center' });
    try { const x = await App.nap(khung, () => lay(i)); if (l !== luot) return; r = x; veBai(); if (cuon) scrollTo({ top: 0, behavior: 'auto' }); const sau = ds[ds.findIndex(d => d.id === i) + 1]; if (sau) lay(sau.id).catch(() => { }); }
    catch (e) { if (l === luot) { r = null; ve($('[data-bai-dau]', E), ''); const n = $('[data-bai-xem]', E); n.dataset.dau = ''; ve(n, Tc.loi(e)); } }
  };
  const di = n => { const i = ds.findIndex(d => d.id === id) + n; if (ds[i]) chon(ds[i].id, true); };
  const tai = async () => {
    const x = await Tc.get('/luot', { tt: 'cho_duyet', cua: 'het', moi_trang: 50 }); ds = x.ds; Tc.veDem?.(ds.length); const khung = $('[data-khung]', E), rong = $('[data-rong]', E);
    khung.hidden = !ds.length; rong.hidden = !!ds.length; if (!ds.length) { id = 0; r = null; return ve(rong, html`<div class="khoi">${trong('Đã duyệt hết', 'Khi một bài chạy xong hai vòng kiểm chéo, bài hiện ở đây để bạn quyết định.', html`<button type="button" class="nut" data-sang="luot">Xem lượt đang chạy</button>`)}</div>`); }
    hang(); await chon(ds.some(d => d.id === id) ? id : ds[0].id);
  };
  const quyet = dat => r?.quyen.duyet && Tc.quyet(r, dat, async () => { const cu = id, i = ds.findIndex(d => d.id === cu); nhoBai.delete(cu); ds = ds.filter(d => d.id !== cu); const ke = ds[i] || ds[i - 1]; if (ke) id = ke.id; await tai(); scrollTo({ top: 0 }); Tc.nap().then(() => Tc.veDem?.()).catch(() => { }); });

  Tc.TAB.duyet = {
    ten: 'Chờ duyệt', khi: () => Tc.duyet(),
    async dung(el) {
      E = el; nhoBai.clear(); r = null;
      ve(el, html`<div data-rong hidden></div><div class="tc-duyet" data-khung hidden><nav class="tc-hang" data-hang aria-label="Bài chờ duyệt"></nav><section class="khoi tc-nd"><div class="tc-bai-dau" data-bai-dau></div><div data-nd data-bai-xem></div><footer class="tc-quyet" data-nut-duyet><small class="mo">Phím: <kbd>J</kbd> <kbd>K</kbd> đổi bài, <kbd>D</kbd> đạt, <kbd>T</kbd> trả lại</small><button type="button" class="nut" data-quyet="0">${icon('lui')}Trả lại</button><button type="button" class="nut chinh" data-quyet="1">${icon('xong')}Đạt</button></footer></section></div>`);
      Tc.ganNoiDung(el, () => id, tai);
      on(el, 'click', '[data-bai]:is(button)', b => chon(+b.dataset.bai, true)); on(el, 'click', '[data-xem]', b => { xem = b.dataset.xem; veBai(); }); on(el, 'click', '[data-quyet]', b => quyet(b.dataset.quyet === '1')); on(el, 'click', '[data-mo-luot]', () => Tc.moLuot(id)); on(el, 'click', '[data-sang]', b => Tc.sangTab(b.dataset.sang)); on(el, 'click', '[data-tc-lai]', () => chon(id));
      const phim = e => {
        if (!el.isConnected) return document.removeEventListener('keydown', phim);
        if (el.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || $('dialog[open], .menu') || e.target.matches('input, textarea, select, [contenteditable]')) return;
        const k = e.key.toLowerCase(), soi = r && Tc.nutCua(r, r.vong.at(-1)).kiem.filter(b => b.kiem), v = { j: () => di(1), k: () => di(-1), d: () => quyet(true), t: () => quyet(false), 1: () => { xem = 'chot'; veBai(); }, 2: () => { xem = 'khac'; veBai(); }, 3: () => { if (soi?.length) { xem = soi[(soi.findIndex(b => b.k === xem) + 1) % soi.length].k; veBai(); } } }[k];
        if (v && r) { e.preventDefault(); v(); }
      };
      document.addEventListener('keydown', phim);
      await tai();
    },
    hien: () => { nhoBai.clear(); return tai(); },
  };
})();

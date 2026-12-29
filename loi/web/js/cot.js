'use strict';
/* Ba thứ dùng chung cho bảng:
   1. Thanh cuộn ngang nằm trên đầu bảng. Tự có ở mọi bảng rộng hơn khung, không màn nào phải khai gì.
   2. Xếp và lọc ngay ở tiêu đề cột. Chỉ màn nào có bảng dài, nhiều cột số cần so sánh mới gọi:
        const st = App.cot.moi();
        const COT = [{ k: 'chi', ten: 'Chi phí', v: r => r.chi }, { k: 'tt', ten: 'Trạng thái', v: r => 'Đang bật', loai: 'chon' }];
        ds = App.cot.loc(ds, COT, st);  html`<tr>${COT.map(c => App.cot.th(c, st))}</tr>`;  App.cot.the(COT, st) = hàng thẻ "đang lọc"
        App.cot.gan(host, () => ({ cot: COT, ds, st }), veLai);
      loai: 'so' (mặc định; gõ từ, đến), 'pt' (số phần trăm, v trả 0..1), 'chu' (gõ chữ để tìm), 'chon' (đánh dấu giá trị). phai: false để canh trái.
   3. Tiêu đề đứng yên khi cuộn: tự có ở mọi bảng, tự tránh thanh trên và thanh lọc đang dính. */
(() => {
  /* ---------- 1. Thanh cuộn ngang trên đầu ---------- */
  const CUON = '.bang, .bc-cuon, .nhiet, .ds-cuon, .hh-cuon, .nl-cuon, .pk-cuon', chuot = matchMedia('(pointer: fine)');
  const datThanh = c => {
    const t = $(':scope > table', c); let b = $(':scope > .cuon-tren', c);
    if (!t) return b?.remove();
    const rong = chuot.matches && c.clientWidth > 0 && t.offsetWidth > c.clientWidth + 2 && (c.classList.contains('vua-khung') || /auto|scroll/.test(getComputedStyle(c).overflowX));
    if (!rong) { if (b && c.clientWidth > 0) { b.remove(); c.classList.remove('co-cuon'); } return; }
    if (!b) {
      b = document.createElement('div'); b.className = 'cuon-tren'; b.setAttribute('aria-hidden', 'true'); b.append(document.createElement('i')); t.before(b); c.classList.add('co-cuon');
      b.addEventListener('scroll', () => { if (Math.abs(c.scrollLeft - b.scrollLeft) > 1) c.scrollLeft = b.scrollLeft; }, { passive: true });
    }
    b.style.width = c.clientWidth + 'px'; b.firstChild.style.width = c.scrollWidth + 'px';
    if (Math.abs(c.scrollLeft - b.scrollLeft) > 1) b.scrollLeft = c.scrollLeft;
    if (!c._cuonTren) { c._cuonTren = true; c.addEventListener('scroll', () => { const x = $(':scope > .cuon-tren', c); if (x && Math.abs(c.scrollLeft - x.scrollLeft) > 1) x.scrollLeft = c.scrollLeft; }, { passive: true }); }
  };

  /* ---------- Tiêu đề đứng yên ---------- */
  /* Dính bằng cách nào: '' thôi, để như cũ; 'trong' khung đã có chiều cao riêng nên dính ngay trong khung; 'vua' dính theo trang; 'doc' bảng rộng và dài, tự cuộn trong khung (điện thoại thì không, vì cuộn lồng nhau khó vuốt) */
  const kieuDinh = ({ rong, khung, cao, man, dt, rieng, tuCuon }) => rieng ? '' : tuCuon ? 'trong' : rong <= khung + 2 ? 'vua' : !dt && cao > man - 144 ? 'doc' : '';
  /* Các thanh đang dính phía trên bảng cao tới đâu, tính tới khung cuộn gần nhất */
  const caoDinh = c => {
    let cao = 0; const o = c.getBoundingClientRect();
    for (let n = c; n && n !== document.body; n = n.parentElement) {
      if (n !== c && /auto|scroll|hidden/.test(getComputedStyle(n).overflowY)) break;
      for (let s = n.previousElementSibling; s; s = s.previousElementSibling) {
        const k = getComputedStyle(s); if (k.position !== 'sticky' || k.top === 'auto' || !s.offsetHeight) continue;
        const r = s.getBoundingClientRect(); if (r.left < o.right && r.right > o.left) cao = Math.max(cao, parseFloat(k.top) + s.offsetHeight);
      }
    }
    return cao;
  };
  const datDinh = c => {
    const t = $(':scope > table', c), th = t?.tHead?.rows[0]?.cells[0]; if (!c.clientWidth) return;
    const co = th && th.getClientRects().length && !c.closest('.dang-phong'), k = co && getComputedStyle(th);
    const kieu = co ? kieuDinh({ rong: t.offsetWidth, khung: c.clientWidth, cao: t.offsetHeight, man: innerHeight, dt: dienThoai(), rieng: k.position === 'sticky' && k.top !== 'auto', tuCuon: !c.classList.contains('cuon-doc') && getComputedStyle(c).maxHeight !== 'none' }) : '';
    c.classList.toggle('vua-khung', kieu === 'vua'); c.classList.toggle('cuon-doc', kieu === 'doc'); c.classList.toggle('dinh-dau', !!kieu);
    if (kieu) c.style.setProperty('--dinh-bang', kieu === 'vua' ? caoDinh(c) + 'px' : 'var(--dinh, 0px)');
  };
  /* Thanh lọc có thể dính hay thôi dính giữa chừng (đang chọn nhiều dòng): đo lại lúc bắt đầu cuộn */
  let cuonLuc = 0; addEventListener('scroll', () => { const n = performance.now(); if (n - cuonLuc > 200) for (const c of $$('.vua-khung')) datDinh(c); cuonLuc = n; }, { passive: true, capture: true });
  const doKho = new ResizeObserver(ds => { for (const c of new Set(ds.map(d => d.target.closest(CUON)))) if (c?.isConnected) { datThanh(c); datDinh(c); } });
  let hen = 0; const daNgam = new WeakSet();
  const quet = () => { hen = 0; for (const t of $$('table')) { const c = t.parentElement; if (!c?.matches(CUON) || daNgam.has(t)) continue; daNgam.add(t); doKho.observe(t); doKho.observe(c); datThanh(c); datDinh(c); } };
  new MutationObserver(ds => { if (!hen && ds.some(m => m.addedNodes.length)) hen = requestAnimationFrame(quet); }).observe(document.body, { childList: true, subtree: true });
  quet(); /* Trung tâm tải tệp này sau, lúc đó bảng có thể đã vẽ */

  /* ---------- 2. Xếp và lọc theo cột ---------- */
  const PHEU = new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16l-6.500 7.500V19l-3-1.500v-5z"/></svg>');
  const rong = v => v === null || v === undefined || v === '', chuV = v => rong(v) ? 'Trống' : String(v), so = c => !c.loai || c.loai === 'so' || c.loai === 'pt';
  /* "100k", "1,5tr", "1.500.000", "40%" đều hiểu được */
  const docSo = (s, c) => {
    const m = String(s).trim().toLowerCase().replace(/[đ%\s]/g, '').match(/^(-?)([\d.,]+)(k|tr|n)?$/); if (!m) return null;
    const n = /^\d{1,3}(\.\d{3})+$/.test(m[2]) ? m[2].replace(/\./g, '') : m[2].replace(/\.(?=.*,)/g, '').replace(',', '.'), v = Number(n) * (m[1] ? -1 : 1) * ({ k: 1e3, n: 1e3, tr: 1e6 }[m[3]] || 1);
    return Number.isFinite(v) ? c.loai === 'pt' ? v / 100 : v : null;
  };
  const dangLoc = (st, k) => !!st.loc[k];
  const khop = (c, f, r) => {
    const v = c.v(r);
    if (f.ds) return f.ds.includes(chuV(v));
    if (f.chu) return khongDau(f.chu).split(/\s+/).every(t => khongDau(chuV(v)).includes(t));
    const tu = docSo(f.tu, c), den = docSo(f.den, c); if (tu === null && den === null) return true;
    return !rong(v) && (tu === null || v >= tu) && (den === null || v <= den);
  };
  const moi = () => ({ xep: '', giam: true, loc: {} });
  /* uu(r) = true thì dòng luôn nằm trên cùng dù xếp kiểu nào */
  const loc = (ds, cot, st, { uu, tru } = {}) => {
    const dk = cot.filter(c => c.k !== tru && st.loc[c.k]), kq = dk.length ? ds.filter(r => dk.every(c => khop(c, st.loc[c.k], r))) : ds, c = cot.find(x => x.k === st.xep);
    if (!c) return kq;
    const dau = st.giam ? -1 : 1;
    return kq.map(r => [r, c.v(r), uu?.(r) ? 1 : 0]).sort(([, a, x], [, b, y]) => y - x || (rong(a) ? rong(b) ? 0 : 1 : rong(b) ? -1 : dau * (typeof a === 'number' ? a - b : String(a).localeCompare(String(b), 'vi', { numeric: true })))).map(x => x[0]);
  };
  const th = (c, st, lop = '', them = '') => {
    const xep = st.xep === c.k, f = dangLoc(st, c.k);
    return html`<th class="cot-th ${c.phai ?? so(c) ? 'phai-chu' : ''} ${f ? 'dang-loc' : ''} ${lop}" aria-sort="${xep ? st.giam ? 'descending' : 'ascending' : 'none'}" ${them}><span><button type="button" class="cot-xep" data-cot-xep="${c.k}" title="${c.giai ? c.giai + '. ' : ''}Bấm để xếp">${c.ten}<i aria-hidden="true">${xep ? st.giam ? '▼' : '▲' : ''}</i></button><button type="button" class="cot-loc" data-cot-loc="${c.k}" aria-haspopup="dialog" aria-label="Lọc cột ${c.day || c.ten}" title="Lọc cột ${c.day || c.ten}">${PHEU}</button></span></th>`;
  };
  const chuLoc = (c, f) => `${c.day || c.ten}${f.ds ? ': ' + (f.ds.length > 2 ? `${f.ds.length} giá trị` : f.ds.join(', ')) : f.chu ? ` có "${f.chu}"` : `${f.tu ? ' từ ' + f.tu : ''}${f.den ? ' đến ' + f.den : ''}${c.loai === 'pt' ? '%' : ''}`}`;
  const the = (cot, st) => { const ds = cot.filter(c => st.loc[c.k]); return ds.length ? html`<div class="cot-the">${ds.map(c => html`<button type="button" data-cot-bo="${c.k}" aria-label="Bỏ lọc cột ${c.day || c.ten}">${chuLoc(c, st.loc[c.k])}${icon('dong')}</button>`)}${ds.length > 1 ? html`<button type="button" class="het" data-cot-bo="">Bỏ lọc cột</button>` : ''}</div>` : ''; };

  const mo = (nut, c, lay, lai) => {
    $('.cot-pop')?.remove();
    const { st, ds, cot } = lay(), f = st.loc[c.k] || {}, m = document.createElement('div'), chon1 = new Set(f.ds || []);
    /* Danh sách để chọn chỉ gồm giá trị còn lại sau khi lọc các cột khác, kèm số dòng */
    const gt = c.loai === 'chon' ? [...loc(ds, cot, { ...st, xep: '' }, { tru: c.k }).reduce((a, r) => { const v = chuV(c.v(r)); return a.set(v, (a.get(v) || 0) + 1); }, new Map([...chon1].map(v => [v, 0])))].sort((a, b) => b[1] - a[1]) : [];
    m.className = 'cot-pop'; m.popover = 'auto'; m.setAttribute('role', 'dialog'); m.setAttribute('aria-label', 'Cột ' + (c.day || c.ten));
    const xepChu = so(c) ? ['Cao xuống thấp', 'Thấp lên cao'] : ['Z đến A', 'A đến Z'];
    ve(m, html`<h2>${c.day || c.ten}</h2><div class="cot-hai">${[1, 0].map(g => html`<button type="button" class="nut be" data-xep1="${g}" aria-pressed="${String(st.xep === c.k && st.giam === !!g)}">${g ? '▼' : '▲'} ${xepChu[g ? 0 : 1]}</button>`)}</div>
      ${so(c) ? html`<div class="cot-hai">${[['tu', 'Từ'], ['den', 'Đến']].map(([k, t]) => html`<label>${t}<input name="${k}" inputmode="text" autocomplete="off" value="${f[k] || ''}" placeholder="${c.vd || (c.loai === 'pt' ? '%' : '')}"></label>`)}</div>`
        : c.loai === 'chon' ? html`<div class="cot-ds">${gt.map(([v, n]) => html`<label><input type="checkbox" value="${v}" ${chon1.has(v) ? 'checked' : ''}>${App.hinhLoc?.(c.day || c.ten, v) || ''}<span>${v}</span><small class="so">${fmt.so(n)}</small></label>`)}</div>`
        : html`<label class="cot-tim">${icon('tim')}<input type="search" name="chu" autocomplete="off" value="${f.chu || ''}" placeholder="Có chữ" aria-label="Lọc theo chữ"></label>`}
      <div class="cot-duoi"><button type="button" class="nut be phu" data-bo1>Bỏ lọc</button><button type="button" class="nut be chinh" data-xong1>Xong</button></div>`);
    (nut.closest('dialog') || document.body).append(m); m.showPopover();
    const r = nut.getBoundingClientRect(); if (!dienThoai()) { m.style.left = Math.max(8, Math.min(r.right - m.offsetWidth + 6, innerWidth - m.offsetWidth - 8)) + 'px'; m.style.top = Math.max(8, Math.min(r.bottom + 6, innerHeight - m.offsetHeight - 8)) + 'px'; }
    const dat = x => { const s = lay().st; if (x) s.loc[c.k] = x; else delete s.loc[c.k]; lai(); };
    const go = tre(() => { if (!m.isConnected) return; const tu = $('[name=tu]', m)?.value.trim(), den = $('[name=den]', m)?.value.trim(), chu = $('[name=chu]', m)?.value.trim(); dat(chu ? { chu } : tu || den ? { tu, den } : null); }, 250);
    m.addEventListener('input', e => { if (e.target.type !== 'checkbox') go(); });
    m.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('input')) { e.preventDefault(); m.hidePopover(); } });
    on(m, 'change', '[type=checkbox]', i => { chon1[i.checked ? 'add' : 'delete'](i.value); dat(chon1.size ? { ds: [...chon1] } : null); });
    on(m, 'click', '[data-xep1]', b => { const s = lay().st, g = b.dataset.xep1 === '1', bo = s.xep === c.k && s.giam === g; s.xep = bo ? '' : c.k; s.giam = g; $$('[data-xep1]', m).forEach(x => x.setAttribute('aria-pressed', String(x === b && !bo))); lai(); });
    on(m, 'click', '[data-bo1]', () => { dat(null); m.hidePopover(); }); on(m, 'click', '[data-xong1]', () => m.hidePopover());
    const dongH = () => m.hidePopover(); addEventListener('hashchange', dongH, { once: true });
    m.addEventListener('toggle', e => { if (e.newState === 'closed') { removeEventListener('hashchange', dongH); setTimeout(() => m.remove(), 300); /* chữ vừa gõ vẫn kịp lọc nốt */ } });
    if (!camUng()) ($('input:not([type=checkbox])', m) || $('button', m)).focus({ preventScroll: true });
  };

  const gan = (host, lay, veLai) => {
    /* Vẽ lại bảng thì giữ chỗ đang cuộn ngang và con trỏ bàn phím */
    const lai = () => { const c0 = $('[data-cot-xep]', host)?.closest(CUON), x = c0?.scrollLeft || 0, o1 = document.activeElement, k = host.contains(o1) && (o1.dataset.cotXep ? `[data-cot-xep="${o1.dataset.cotXep}"]` : o1.dataset.cotLoc ? `[data-cot-loc="${o1.dataset.cotLoc}"]` : ''); veLai(); const c = $('[data-cot-xep]', host)?.closest(CUON); if (c) c.scrollLeft = x; if (k) $(k, host)?.focus({ preventScroll: true }); };
    on(host, 'click', '[data-cot-xep]', b => { const { st, cot } = lay(), k = b.dataset.cotXep, dau = so(cot.find(c => c.k === k)); if (st.xep !== k) { st.xep = k; st.giam = dau; } else if (st.giam === dau) st.giam = !dau; else { st.xep = ''; st.giam = true; } lai(); });
    on(host, 'click', '[data-cot-loc]', b => { const c = lay().cot.find(x => x.k === b.dataset.cotLoc); if (c) mo(b, c, lay, lai); });
    on(host, 'click', '[data-cot-bo]', b => { const { st } = lay(); if (b.dataset.cotBo) delete st.loc[b.dataset.cotBo]; else st.loc = {}; lai(); });
  };
  App.cot = { moi, loc, th, the, gan, docSo, kieuDinh };
})();

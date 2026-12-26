'use strict';
/* Chuyển động và bộ lọc gọn, tự có ở mọi màn, không màn nào phải khai gì thêm. Kiểu ở chuyen-dong.css.
   - Đổi màn: các khối hiện lần lượt, số chính chạy tới giá trị, thanh và cột mọc lên một lần.
   - Số đổi trong lúc đang xem: ô đó chạy từ số cũ sang số mới và sáng nhẹ. Dòng mới (tr, li, article có data-id) cũng sáng nhẹ.
   - Tự làm mới ngầm mà số không đổi thì đứng yên.
   - Điện thoại: thanh .loc có từ 3 ô chọn trở lên thì gom vào tấm "Lọc". Không muốn gom: đặt data-khong-gom ở .loc.
   - Máy đặt Giảm chuyển động, máy rất yếu, hoặc người dùng tự tắt: mọi thứ hiện ngay.
   Dùng thêm ở từng màn: data-chay cho con số ngoài .o-so muốn chạy; Dong.xong(nut) khi hoàn thành một việc; kyTrong(chu) khi kỳ đang xem chưa có số. */
const Dong = (() => {
  const ht = document.documentElement, giam = matchMedia('(prefers-reduced-motion: reduce)');
  let cham = -1e9;
  for (const e of ['pointerdown', 'keydown']) addEventListener(e, () => { cham = performance.now(); }, { capture: true, passive: true });
  addEventListener('hashchange', () => { cham = performance.now(); });
  const datLop = () => ht.classList.toggle('nhe', giam.matches || navigator.deviceMemory <= 2 || nho.lay('it-dong') === '1');
  datLop(); giam.addEventListener?.('change', datLop);
  const nhe = () => ht.classList.contains('nhe'), vuaCham = () => !nhe() && performance.now() - cham < 4000;

  /* ---------- Số chạy ---------- */
  const SO = /-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?/;
  const doc = s => { const m = SO.exec(s); return m && { dau: s.slice(0, m.index), cuoi: s.slice(m.index + m[0].length), n: +m[0].replace(/\./g, '').replace(',', '.'), le: (m[0].split(',')[1] || '').length }; };
  const chuSo = e => e.childNodes.length === 1 && e.firstChild.nodeType === 3 ? e.firstChild : null;
  const chay = (e, tu) => {
    const t = chuSo(e), goc = t?.data, d = goc && doc(goc); if (!d || d.n === tu) return;
    const dau = performance.now(); let truoc = goc;
    const buoc = luc => {
      if (!e.isConnected || t.data !== truoc) return; /* màn đã tự ghi số khác */
      const k = Math.max(0, Math.min(1, (luc - dau) / 520)), v = tu + (d.n - tu) * (1 - (1 - k) ** 3);
      t.data = truoc = k >= 1 ? goc : d.dau + v.toLocaleString('vi-VN', { minimumFractionDigits: d.le, maximumFractionDigits: d.le }) + d.cuoi; /* cuối cùng luôn trả đúng chữ gốc */
      if (k < 1) requestAnimationFrame(buoc);
    };
    requestAnimationFrame(buoc);
  };
  const oSoCua = el => $$('.o-so > b, [data-chay]', el).filter(chuSo).slice(0, 16);
  const khoaSo = (e, i) => e.dataset.chay || ($('.ten', e.parentElement)?.textContent || '') + '|' + i;
  const cacDong = el => $$(':is(tr, li, article)[data-id]', el);

  /* ---------- Thay màn ---------- */
  let soCu = new Map(), idCu = new Set();
  const chup = el => { soCu = new Map(el ? oSoCua(el).map((e, i) => [khoaSo(e, i), e.textContent]) : []); idCu = new Set(el ? cacDong(el).map(e => e.dataset.id) : []); };
  const tam = (e, lop, lau) => { e.classList.add(lop); setTimeout(() => e.classList.remove(lop), lau); };
  /* moi vừa được đặt vào trang. doiMan: sang màn khác; ngam: tự làm mới, không phải do người dùng */
  const vao = (moi, { doiMan = false, ngam = false } = {}) => {
    gomLoc(moi);
    if (nhe() || document.hidden) return;
    if (doiMan) $$('.dau, .thanh-ky, .loc, .dai-so > *, .khoi, .bang.the tbody > tr, .bang:not(.the)', moi).filter(e => !e.parentElement.closest('.khoi, .bang:not(.the)') && e.getBoundingClientRect().top < innerHeight).slice(0, 14).forEach((e, i) => { e.style.setProperty('--thu', i); tam(e, 'hien-dan', 900); });
    if (doiMan || (!ngam && vuaCham())) tam(moi, 've-dan', 1000);
    oSoCua(moi).forEach((e, i) => {
      if (doiMan) return chay(e, 0);
      const cu = soCu.get(khoaSo(e, i)); if (cu === undefined || cu === e.textContent) return;
      const d = doc(cu); if (d) chay(e, d.n);
      if (ngam) tam(e.closest('.o-so') || e, 'vua-doi', 1600);
    });
    if (ngam && idCu.size) { const la = cacDong(moi).filter(e => !idCu.has(e.dataset.id)); if (la.length <= 5) la.forEach(e => tam(e, 'vua-doi', 1600)); }
  };

  /* ---------- Gom bộ lọc trên điện thoại ---------- */
  const gomLoc = vung => {
    if (!dienThoai() || !HTMLElement.prototype.showPopover) return;
    for (const l of $$('.loc:not([data-khong-gom], .da-gom)', vung)) {
      const oLoc = [...l.children].filter(e => !e.hidden && e.matches('select, input:not([type=checkbox], [type=radio]), label:has(select)')), chon_ = oLoc.filter(e => !e.matches('input'));
      if (oLoc.length < 3 || chon_.length < 2) continue;
      const cat = oLoc.length > chon_.length ? chon_ : chon_.slice(1), tamLoc = document.createElement('div'), nut = document.createElement('button'), sel = e => e.matches('select') ? e : $('select', e);
      tamLoc.className = 'loc-tam'; tamLoc.popover = 'auto'; tamLoc.setAttribute('role', 'dialog'); tamLoc.setAttribute('aria-label', 'Bộ lọc');
      ve(tamLoc, html`<div class="loc-tam-dau"><h2>Bộ lọc</h2><button type="button" class="nut be chinh" data-loc-xong>Xem kết quả</button></div>`);
      for (const e of cat) { const s = sel(e), n = document.createElement('div'), t = document.createElement('span'); n.className = 'o'; if (e === s) { t.textContent = s.getAttribute('aria-label') || s.options[0]?.textContent || 'Chọn'; n.append(t); } n.append(e); tamLoc.append(n); }
      nut.type = 'button'; nut.className = 'nut loc-nut'; nut.setAttribute('aria-haspopup', 'dialog');
      const dem = () => { const n = cat.filter(e => sel(e).selectedIndex > 0).length; ve(nut, html`${icon('loc')}Lọc${n ? html`<em>${n}</em>` : ''}`); nut.classList.toggle('dang-loc', n > 0); };
      dem(); l.classList.add('da-gom'); l.append(nut, tamLoc);
      nut.addEventListener('click', () => tamLoc.showPopover()); tamLoc.addEventListener('change', dem);
      tamLoc.addEventListener('click', e => { if (e.target.closest('[data-loc-xong]')) tamLoc.hidePopover(); });
    }
  };
  /* Thanh lọc được vẽ sau khi màn đã hiện */
  let hen = 0;
  const soi = new MutationObserver(() => { if (hen || !dienThoai()) return; hen = requestAnimationFrame(() => { hen = 0; const t = $('#trang'); if (t) gomLoc(t); }); });
  soi.observe($('#app'), { childList: true, subtree: true });

  /* Xong một việc: nút hiện dấu tích một nhịp */
  const xong = nut => { if (nut && !nhe()) tam(nut, 'vua-xong', 700); };
  return { vao, chup, xong, vuaCham, dangTat: () => nho.lay('it-dong') === '1', doi: () => { nho.dat('it-dong', nho.lay('it-dong') === '1' ? '0' : '1'); datLop(); } };
})();

/* Kỳ đang xem chưa có số: nói rõ và cho mở nhanh kỳ có số. Đặt ngay dưới thanh ngày. Màn giữ kỳ trên đường dẫn (ky.doc, ky.q) thì nút tự chạy */
const kyTrong = (chu = 'Hôm nay chưa phát sinh số liệu') => html`<div class="ky-trong">${icon('dong_ho')}<span>${chu}</span><button type="button" class="nut be" data-xem-ky="7">Xem 7 ngày</button><button type="button" class="nut be" data-xem-ky="thang">Tháng này</button></div>`;
document.addEventListener('click', e => {
  const b = e.target.closest?.('[data-xem-ky]'); if (!b) return;
  const [k, q] = location.hash.slice(1).split('?'); App.diToi(k || App.hien, { ...Object.fromEntries(new URLSearchParams(q || '')), ...ky.q(b.dataset.xemKy) });
});

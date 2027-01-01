'use strict';
/* Phóng to toàn màn hình, tự có ở mọi màn: không màn nào phải khai gì thêm.
   - Bảng nhiều số (từ 6 dòng hoặc 6 cột) và biểu đồ có nút nhỏ ở góc. Nằm trong một khối thì phóng cả khối.
   - Màn có bảng, biểu đồ như thế thì đầu màn có thêm nút "Toàn màn hình": ẩn menu và thanh trên, vẫn lọc và bấm như thường.
   - Hình trực quan (HINH bên dưới: cảnh 3D, sa bàn, bản đồ bộ não, sơ đồ, roadmap) luôn có nút ở góc trên bên phải trong hình. Hình mới thì thêm lớp của nó vào HINH.
   Khối được phóng ngay tại chỗ (thuộc tính popover đưa nó lên lớp trên cùng), không chép sang chỗ khác, nên sắp xếp, phân trang, bấm vào dòng vẫn chạy.
   Đóng bằng nút Thu nhỏ, phím Esc, hoặc Lùi trên điện thoại.
   Không muốn có nút: đặt data-khong-phong ở khối đó hoặc khối ngoài. */
(() => {
  const VUNG = '#trang, dialog[open]', CUON = '.bang, .bc-cuon, .nhiet, .ds-cuon, .hh-cuon, .nl-cuon, .pk-cuon', BIEU = '.bd svg, .pt-svg';
  const HINH = '.c5-khung, .sb-ban, .bn-san, .pl-san, .ctm-so, .rm, .tc-so-khung', NUT_HINH = '.c5-nut, .bn-nut, .bd-phai, .rm-tong > header'; // NUT_HINH: dãy nút sẵn có trong hình, nút mới đứng cùng dãy
  const ht = document.documentElement, to = new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5"/></svg>'), be = new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h5V4M20 9h-5V4M4 15h5v5M20 15h-5v5"/></svg>');
  let lon = null, caMan = '', tuMo = false, dangCho = 0; // lon = {el, ten, man, thu, thanh, cuon}; caMan = màn đang mở toàn màn hình
  const man = () => location.hash.split('?')[0], noi = () => $$(VUNG);

  /* ---------- Chọn khối nào được phóng ---------- */
  const nhieuSo = t => { const cot = Math.max(0, ...[...t.rows].slice(0, 3).map(r => r.cells.length)); return t.rows.length > 6 || (cot >= 6 && t.rows.length > 2); };
  const khoiCua = e => {
    if (e.closest('[data-khong-phong], .bd-san, .trang-ban-do')) return null;
    const k = e.closest('.khoi'); if (k) return k;
    return e.tagName === 'TABLE' ? e.closest(CUON) || e.parentElement : e.closest('.bd, .pt-bd')?.parentElement;
  };
  /* Hình kèm thanh chọn cảnh và dòng giải thích thì phóng cả khối, để lúc xem lớn vẫn đổi cảnh, vẫn đọc được */
  const khoiHinh = h => h.closest('.khoi.c5, .khoi.ctm-khoi, .sb') || h, cacHinh = vung => $$(HINH, vung);
  const cacKhoi = vung => {
    const ds = new Set();
    for (const t of $$('table', vung)) if (nhieuSo(t) || t.closest(CUON)?.querySelector('.phan-trang nav')) ds.add(khoiCua(t));
    for (const b of $$(BIEU, vung)) ds.add(khoiCua(b));
    for (const h of cacHinh(vung)) ds.add(khoiHinh(h));
    ds.delete(null); ds.delete(undefined); ds.delete(vung);
    return [...ds];
  };
  const tenKhoi = k => ($(':is(h2, h3)', k)?.textContent || k.getAttribute('aria-label') || $('th', k)?.textContent || '').trim();

  /* ---------- Đặt nút ---------- */
  const hien = e => e.getClientRects().length > 0;
  const nut = () => { const b = document.createElement('button'); b.type = 'button'; b.className = 'nut-lon'; b.dataset.phong = ''; b.title = 'Phóng to toàn màn hình'; b.setAttribute('aria-label', b.title); ve(b, to); return b; };
  const datHinh = h => {
    if ($('[data-phong-hinh]', h)) return; const day = $(NUT_HINH, h), b = nut(); b.dataset.phongHinh = '';
    if (day?.matches('.bd-phai')) { b.className = 'bd-v bd-to'; day.append(b); } else if (day?.matches('.c5-nut')) { b.className = ''; day.prepend(b); } else if (day) { if (day.matches('.bn-nut')) b.className = ''; day.append(b); } else { b.classList.add('hinh'); h.classList.add('co-nut-hinh'); h.append(b); }
  };
  const datNut = k => {
    if (k === lon?.el || $('[data-phong-hinh]', k)) return;
    const cot = $$('thead th', k), th = cot.find(x => !$('input', x)) || cot[0], cu = $$('[data-phong]', k).find(b => b.closest('.khoi') === k.closest('.khoi'));
    /* Điện thoại: bảng hiện thành thẻ dọc, hàng tiêu đề ẩn, nên nút nằm thành một dòng riêng phía trên các thẻ */
    const choTh = th && hien(th) ? 'th' : dienThoai() && k.matches('.the') ? 'hang' : 'goc';
    if (cu && (!cu.dataset.cho || cu.dataset.cho === choTh && !$(':scope > .phan-trang', k) || !hien(k))) return; /* vừa có thanh phân trang thì nút dời vào đó */ cu?.remove();
    const b = nut(), dau = $(':scope > :is(.khoi-dau, .pt-tieu), :scope > * > .pt-tieu', k), pt = k.matches('.khoi') ? null : $(':scope > .phan-trang', k);
    if (dau) dau.append(b);
    else if (pt) { if (dienThoai()) { b.classList.add('hang'); ve(b, html`${to}Xem dạng bảng`); } pt.append(b); }
    else if (k.matches('.khoi')) { b.classList.add('goc'); k.prepend(b); }
    else { b.dataset.cho = choTh; if (choTh === 'th') th.append(b); else { b.classList.add(choTh); if (choTh === 'hang') ve(b, html`${to}Xem dạng bảng`); k.prepend(b); } }
  };
  const nutMan = (vung, co) => {
    const dau = $('.dau', vung); if (!dau || vung.tagName === 'DIALOG' || $('.trang-ban-do', vung)) return;
    let b = $('[data-phong-man]', dau); if (!co && !caMan) return b?.remove();
    if (!b) { b = document.createElement('button'); b.type = 'button'; b.className = 'nut nut-lon-man'; b.dataset.phongMan = ''; dau.append(b); }
    const moi = caMan ? 'mo' : 'dong'; if (b.dataset.phongMan !== moi) { b.dataset.phongMan = moi; ve(b, html`${caMan ? be : to}<span>${caMan ? 'Thu nhỏ' : 'Toàn màn hình'}</span>`); b.title = caMan ? 'Thu nhỏ (Esc)' : 'Toàn màn hình'; b.setAttribute('aria-label', caMan ? 'Thu nhỏ' : 'Toàn màn hình'); }
  };

  /* ---------- Toàn màn hình thật của trình duyệt. Không cho (iPhone) thì chỉ phóng trong cửa sổ ---------- */
  const vaoToan = async () => { if (document.fullscreenElement || !ht.requestFullscreen || dienThoai()) return; try { await ht.requestFullscreen(); tuMo = true; } catch { /* vẫn phóng trong cửa sổ */ } };
  /* Thu nhỏ một nhịp: rời toàn màn hình trước, khối vẫn che, rồi mới trả khối về chỗ cũ (xong). Làm ngược lại thì màn bên dưới lộ ra một thoáng rồi mới co lại */
  let dangRa = false;
  const raToan = xong => {
    const ra = tuMo && document.fullscreenElement && !lon && !caMan; if (!lon && !caMan) tuMo = false;
    if (!ra) return xong();
    let roi = false; const mot = () => { if (roi) return; roi = true; dangRa = false; xong(); }; dangRa = true;
    document.exitFullscreen().then(mot, mot); setTimeout(mot, 700);
  };

  /* ---------- Phóng một khối ---------- */
  const gan = k => {
    k.classList.add('dang-phong'); k.popover = 'manual'; k.showPopover?.();
    if (dienThoai()) $$('.bang.the', k).concat(k.matches('.bang.the') ? [k] : []).forEach(b => { b.classList.remove('the'); b.classList.add('lon-the'); }); // thẻ dọc trở lại thành bảng, vuốt ngang để so các cột
  };
  const go = k => { if (k.matches(':popover-open')) k.hidePopover(); k.removeAttribute('popover'); k.classList.remove('dang-phong'); $$('.lon-the', k).concat(k.matches('.lon-the') ? [k] : []).forEach(b => { b.classList.remove('lon-the'); b.classList.add('the'); }); };
  const veThanh = h => {
    const ten = $('#trang h1')?.textContent.trim() || document.title, ngay = $('#trang .ky-gon')?.innerText.replace(/\s+/g, ' ').trim();
    ve(lon.thanh, html`<b>${h ? h.querySelector('h2')?.textContent || ten : ten}</b>${!h && ngay ? html`<span class="so">${ngay}</span>` : ''}<button type="button" class="nut" data-lon-thu aria-label="Thu nhỏ" title="Thu nhỏ (Esc)">${be}<span>Thu nhỏ</span></button>`);
  };
  /* Vào toàn màn hình thì trình duyệt đặt cả trang lên trên khối đang phóng: đưa khối và thanh lên lại ngay, trước khi vẽ ra màn */
  const lenTren = () => { const { el, thanh } = lon, [x, y] = [el.scrollLeft, el.scrollTop], dung = document.activeElement; for (const e of [el, thanh]) if (e.matches(':popover-open')) { e.hidePopover(); e.showPopover(); } el.scrollTo(x, y); dung?.focus?.({ preventScroll: true }); };
  const mo = async k => {
    if (lon || dangRa) return;
    const hop = k.closest('dialog'), ds = cacKhoi(k.closest(VUNG)), o1 = { el: k, ten: tenKhoi(k), man: man(), thu: ds.indexOf(k), hop, cuon: scrollY, thanh: document.createElement('div') };
    lon = o1;
    lon.thanh.className = 'lon-thanh'; lon.thanh.popover = 'manual'; veThanh(hop);
    lon.thanh.addEventListener('click', e => { if (e.target.closest('[data-lon-thu]')) dong(); });
    ht.classList.add('co-lon'); gan(k); (hop || document.body).append(lon.thanh); lon.thanh.showPopover?.();
    k.scrollTop = 0; $('[data-lon-thu]', lon.thanh).focus({ preventScroll: true }); lopHop();
    if (!hop) { await vaoToan(); if (lon === o1 && document.fullscreenElement) lenTren(); else raToan(() => { }); }
  };
  const dong = () => {
    if (!lon) return false;
    const { el, thanh, cuon, hop, man: m0 } = lon; lon = null; clearTimeout(dangCho); dangCho = 0;
    raToan(() => { go(el); thanh.remove(); if (!lon) ht.classList.remove('co-lon'); if (!hop && man() === m0) scrollTo(0, cuon); lopHop(); $('[data-phong]', el)?.focus({ preventScroll: true }); });
    return true;
  };
  /* Màn vẽ lại lúc đang phóng (đổi lọc, đồng bộ): tìm lại đúng khối đó và phóng tiếp, giữ chỗ đang cuộn */
  const theoKhoi = () => {
    if (!lon || !lon.thanh.isConnected && !lon.el.classList.contains('dang-phong')) return;
    if (man() !== lon.man || (lon.hop && !lon.hop.open)) return void dong();
    if (lon.el.isConnected) { if (dienThoai()) $$('.bang.the', lon.el).forEach(b => { b.classList.remove('the'); b.classList.add('lon-the'); }); return; }
    const ds = cacKhoi(lon.hop || $('#trang')), moi = ds.find(k => lon.ten && tenKhoi(k) === lon.ten) || (lon.ten ? null : ds[lon.thu]);
    if (moi) { clearTimeout(dangCho); dangCho = 0; const [x, y] = [lon.el.scrollLeft, lon.el.scrollTop]; lon.el = moi; gan(moi); if (lon.thanh.matches(':popover-open')) lon.thanh.hidePopover(); lon.thanh.showPopover?.(); if (!lon.hop) veThanh(); moi.scrollTo(x, y); }
    else dangCho ||= setTimeout(() => { dangCho = 0; if (lon && !lon.el.isConnected) dong(); }, 4000);
  };

  /* ---------- Toàn màn hình cho cả màn ---------- */
  const doiMan = async bat => {
    const doi = () => { ht.classList.toggle('ca-man', !!caMan); noi().forEach(v => nutMan(v, true)); dispatchEvent(new Event('resize')); };
    if (bat) { caMan = man(); doi(); await vaoToan(); if (!caMan) raToan(() => { }); } else { caMan = ''; raToan(doi); }
  };

  const quet = () => { for (const v of noi()) { cacHinh(v).forEach(datHinh); const ds = cacKhoi(v); ds.forEach(datNut); nutMan(v, ds.some(k => !$('[data-phong-hinh]', k)) || !!$('[data-phong-ca]', v)); } theoKhoi(); };
  /* Chỉ quét khi có phần tử được thêm bớt; bỏ qua chữ chạy trên bản đồ và nút do chính mình đặt */
  new MutationObserver(ds => { if (ds.some(m => m.target.nodeType === 1 && !m.target.closest('svg, .bd, .bd-san, .pt-bd, .nut-lon, .nut-lon-man, .lon-thanh, .c5-nhan, .sb-bay-ds, #toast') || [...m.addedNodes].some(n => n.nodeName === 'svg'))) quet(); }).observe(document.body, { childList: true, subtree: true });

  document.addEventListener('click', e => {
    const b = e.target.closest?.('[data-phong]'); if (b) { e.preventDefault(); e.stopPropagation(); const h = 'phongHinh' in b.dataset && b.closest(HINH), k = h ? khoiHinh(h) : khoiCua(b.closest('table') || b) || b.closest(CUON) || b.parentElement; return lon ? dong() : mo(k); }
    if (e.target.closest?.('[data-phong-man]')) doiMan(!caMan);
  }, true);
  addEventListener('keydown', e => {
    if (e.key !== 'Escape' || e.isComposing || (!lon && !caMan) || $('[popover=auto]:popover-open')) return;
    if ($$('dialog[open]').some(d => d !== lon?.hop)) return; // Esc của hộp đang mở phía trên
    e.preventDefault(); e.stopImmediatePropagation(); if (!dong()) doiMan(false);
  }, true);
  /* Thoát toàn màn hình bằng Esc của trình duyệt: thu nhỏ theo, trừ khi đang có hộp mở phía trên */
  document.addEventListener('fullscreenchange', () => { if (document.fullscreenElement || !tuMo) return; tuMo = false; if ($$('dialog[open]').some(d => d !== lon?.hop)) return; dong(); if (caMan) doiMan(false); });
  addEventListener('hashchange', () => { if (lon && man() !== lon.man) dong(); if (caMan && man() !== caMan) doiMan(false); });
  matchMedia('(max-width: 860px)').addEventListener('change', quet);
  App.dangLon = () => !!lon; App.thuNho = dong; App.phongHinh = h => lon ? dong() : mo(h); /* iPhone không cho trang mở toàn màn hình: Văn phòng, bản đồ giao hàng gọi hàm này thay thế */
  quet(); /* khu Trung tâm tải tệp này sau, lúc màn đã vẽ xong */
})();

/* Nút về đầu trang ở góc dưới bên phải, tự có ở mọi màn của mọi dự án. Chỉ hiện khi đã cuộn quá một màn hình. */
(() => {
  const b = document.createElement('button'); let cho = 0;
  b.type = 'button'; b.className = 've-dau'; b.hidden = true; b.title = 'Về đầu trang'; b.setAttribute('aria-label', 'Về đầu trang');
  b.innerHTML = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>';
  const xem = () => { cho = 0; b.hidden = scrollY < Math.min(innerHeight, 700); };
  b.addEventListener('click', () => { scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); });
  addEventListener('scroll', () => { cho ||= requestAnimationFrame(xem); }, { passive: true });
  addEventListener('hashchange', xem); document.body.append(b);
})();

'use strict';
/* Chat nội bộ: cử chỉ trên điện thoại (chạm giữ, kéo sang phải để trả lời), thanh nút cạnh tin và phím tắt trên máy tính, dòng "đang soạn tin" */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V;

  /* ---------- Đang soạn tin ---------- */
  const soan = new Map(); let hen = 0, lanBao = 0; /* 'phòng:người' -> lúc thấy gần nhất */
  /* Chỉ báo khi trong phòng có người khác đang mở CRM, 2,5 giây một lần; nhóm trên 20 người thì thôi */
  NB.baoSoan = pid => { const p = S.phong.get(pid), t = Date.now(); if (!p || t - lanBao < 2500 || p.tv.length > 20 || !p.tv.some(v => v[0] !== S.toi && NB.on.has(v[0]))) return; lanBao = t; NB.goi('soan', { p: pid }).catch(() => { }); };
  NB.aiSoan = pid => { const han = Date.now() - 5000, ds = [...soan].filter(([k, t]) => t > han && k.startsWith(pid + ':')).map(([k]) => V.ten(+k.split(':')[1])); return !ds.length ? '' : ds.length > 2 ? `${ds.length} người đang soạn tin` : `${ds.join(', ')} đang soạn tin`; };
  NB.nghe.add(r => {
    for (const t of r.tin || []) soan.delete(t.p + ':' + t.tk_id); /* đã gửi: hết soạn */
    for (const [p, i] of r.soan || []) soan.set(p + ':' + i, Date.now());
    if (r.soan || r.tin && hen) { clearTimeout(hen); hen = setTimeout(() => { hen = 0; NB.vePhong?.(); }, 5100); NB.vePhong?.(); }
  });

  NB.ganCuChi = (goc, { tinO, nhomO }) => {
    /* ---------- Điện thoại ---------- */
    let henGiu = 0, x0 = 0, y0 = 0, keo = null, chanBam = 0; const thoi = () => clearTimeout(henGiu);
    const buong = tl => { if (!keo) return; const { h, t, x } = keo; keo = null; h.style.transition = 'translate .16s ease-out'; h.style.translate = ''; h.classList.remove('dang-keo', 'du-keo'); setTimeout(() => { h.style.transition = ''; }, 200); if (tl && x > 54) NB.o.trich(t, nhomO(h)); };
    goc.addEventListener('touchstart', e => {
      thoi(); buong(false); if (S.chon || e.touches.length > 1) return; [x0, y0] = [e.touches[0].clientX, e.touches[0].clientY];
      const p = e.target.closest('[data-ds] [data-p]'); if (p) { henGiu = setTimeout(() => { navigator.vibrate?.(12); chanBam = Date.now(); NB.menuPhong(p); }, 460); return; }
      const h = e.target.closest('.cnb-tin'); if (!h || e.target.closest('a, input, label')) return;
      const t = tinO(h), duoc = t && !t.an && typeof t.id === 'number'; keo = duoc && !t.xoa && t.kieu !== 'dong' && x0 > 28 ? { h, t, x: 0, theo: 0 } : null;
      henGiu = setTimeout(() => { if (!duoc) return; keo = null; chanBam = Date.now(); navigator.vibrate?.(12); document.activeElement?.blur(); NB.moLenh(t, nhomO(h)); }, 430);
    }, { passive: true });
    goc.addEventListener('touchmove', e => {
      const x = e.touches[0].clientX - x0, y = e.touches[0].clientY - y0; if (Math.hypot(x, y) > 10) thoi(); if (!keo) return;
      if (!keo.theo) { if (Math.abs(y) > 9 || x < -9) { keo = null; return; } if (x < 14) return; keo.theo = 1; keo.h.classList.add('dang-keo'); }
      keo.x = Math.min(76, Math.max(0, x - 10)); keo.h.style.translate = keo.x + 'px'; const du = keo.x > 54; if (du !== keo.h.classList.contains('du-keo')) { keo.h.classList.toggle('du-keo', du); if (du) navigator.vibrate?.(8); }
    }, { passive: true });
    goc.addEventListener('touchend', () => { thoi(); buong(true); }, { passive: true }); goc.addEventListener('touchcancel', () => { thoi(); buong(false); }, { passive: true });
    goc.addEventListener('click', e => { if (Date.now() - chanBam < 700) { chanBam = 0; e.preventDefault(); e.stopPropagation(); } }, true); /* nhấc tay sau khi chạm giữ: không mở nhầm phòng */
    goc.addEventListener('contextmenu', e => {
      if (camUng() && e.target.closest('.cnb-tin') && !e.target.closest('a')) return e.preventDefault();
      const h = e.target.closest('.cnb-tin'), t = !camUng() && !S.chon && h && !e.target.closest('a, img, input') && String(getSelection()) === '' && tinO(h); if (!t || t.an || typeof t.id !== 'number') return; e.preventDefault(); NB.moLenh(t, nhomO(h), { x: e.clientX, y: e.clientY });
    }); /* máy tính: bấm phải. Đang bôi chữ thì để menu của trình duyệt */

    /* ---------- Máy tính: thanh thả icon, trả lời nằm sát cạnh tin; hết chỗ thì nằm ngay trên góc tin ---------- */
    taiJs('/tt/js/ten-nhanh.js').catch(() => { }); /* tên từng nút hiện ngay khi rê chuột hoặc đi tới bằng phím Tab */
    let tinCong = null;
    const canhCong = e => {
      const h = e.target.closest('.cnb-tin'); if (h === tinCong) return; tinCong = h;
      const c = h && $(':scope > .cnb-cong', h), o = c && $(':scope > .cnb-than > :is(.cnb-vung, .cnb-xoa)', h); if (!o) return;
      const r = o.getBoundingClientRect(), k = h.getBoundingClientRect(), w = c.offsetWidth, cao = c.offsetHeight, minh = h.classList.contains('minh'), trai = r.left - k.left, phai = r.right - k.left, tren = r.top - k.top, x = minh ? trai - w - 6 : phai + 6, vua = x >= 6 && x + w <= k.width - 6;
      c.style.right = 'auto'; c.style.left = Math.max(6, Math.min(vua ? x : minh ? trai : phai - w, k.width - w - 6)) + 'px'; c.style.top = (vua ? tren + (Math.min(r.height, 40) - cao) / 2 : tren - cao + 8) + 'px';
    };
    goc.addEventListener('mouseover', canhCong); goc.addEventListener('focusin', canhCong);
    /* Mở, đóng chủ đề làm cột tin đổi bề rộng dưới con trỏ: canh lại, không thì thanh văng ra ngoài cột */
    const canhLai = new ResizeObserver(() => { const h = tinCong; tinCong = null; if (h?.isConnected && $(':scope > .cnb-cong', h)?.offsetWidth) canhCong({ target: h }); }), giua = $('[data-giua]', goc); if (giua) canhLai.observe(giua);

    /* ---------- Phím tắt ---------- */
    goc.ownerDocument.addEventListener('keydown', e => {
      if (!goc.isConnected || $('dialog[open]')) return;
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'k') { e.preventDefault(); const i = $('[data-tim]', goc); i.focus(); i.select(); return; }
      if (e.altKey && !e.ctrlKey && ['ArrowDown', 'ArrowUp'].includes(e.key)) {
        const ds = $$('[data-ds] [data-p]', goc), i = ds.findIndex(b => +b.dataset.p === S.p), b = ds[i < 0 ? 0 : i + (e.key === 'ArrowDown' ? 1 : -1)]; if (!b) return;
        e.preventDefault(); NB.den({ p: +b.dataset.p }); saukhi(() => $(`[data-ds] [data-p="${S.p}"]`, goc)?.scrollIntoView({ block: 'nearest' }));
      }
    });
  };
  const saukhi = fn => setTimeout(fn);
})();

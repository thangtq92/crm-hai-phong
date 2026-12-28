'use strict';
/* Màn Văn phòng, phần 13: bối cảnh làm việc. Mặt bằng một tầng là bối cảnh gốc; các tòa nhà nhiều tầng tải riêng khi chọn.
   Mọi bối cảnh dùng chung phòng, người, số liệu; chỉ khác vỏ nhà và chỗ đặt từng phòng. Lựa chọn nhớ theo từng người trên máy này. */
(() => {
  const VP = window.VP, GOC = ['Hải', 'Phong'].join(' '), TEN = 'Hải Phong Global'; // bản của khách thuê: máy chủ đổi chữ ở TEN thành tên khách (loi/crm/nhan.py)
  VP.BOI_CANH = [
    { ma: 'ngang', ten: 'Mặt bằng một tầng', mo: 'Nhìn từ trên xuống, thấy cả văn phòng' },
    { ma: 'thap', ten: 'Tháp kính mặt phố', mo: 'Năm tầng kính, sảnh cao, ban ngày' },
    { ma: 'co', ten: 'Khách sạn cổ điển', mo: 'Đá sáng, mái đón, đèn vàng lúc chiều' },
    { ma: 'cang', ten: 'Nhà vườn bên cảng', mo: 'Vườn trên từng bậc, bến thuyền, hoàng hôn' },
  ];
  /* ---------- Tên và logo công ty ---------- */
  VP.tenCty = () => { const c = typeof CTY === 'string' ? CTY.trim() : ''; return TEN.startsWith(GOC) && c && !c.startsWith(GOC) ? c : TEN; };
  const chuDauCty = t => { const a = t.split(/[\s.,&()-]+/).filter(Boolean); return (a.length > 1 ? a[0][0] + a.at(-1)[0] : t.slice(0, 2)).toUpperCase(); };
  const viet = (g, t, x, y, w, co, m, giua) => { g.fillStyle = m; g.textAlign = giua ? 'center' : 'left'; g.textBaseline = 'middle'; do g.font = `700 ${co}px "Be Vietnam Pro",system-ui,sans-serif`; while (g.measureText(t).width > w && (co -= 2) > 14); g.fillText(t, x, y); return co; };
  /* Công ty khác thì vẽ logo chữ vào đúng các ô của vp-logo.png và logo-trang.png, nên mọi chỗ in logo trong phòng tự đổi theo */
  VP.logoRieng = A => {
    const t = VP.tenCty(); if (t.startsWith(GOC)) return A; const tam = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
    const [c, g] = tam(1024, 612), o = (x, y, a, m) => { const [k, q] = tam(a, a); q.fillStyle = m; q.beginPath(); q.roundRect(a * .06, a * .06, a * .88, a * .88, a * .2); q.fill(); q.globalCompositeOperation = 'destination-out'; viet(q, chuDauCty(t), a / 2, a * .53, a * .7, a * .44 | 0, '#000', 1); g.drawImage(k, x, y); };
    o(22, 10, 261, '#C99D3E'); viet(g, t, 312, 142, 680, 128, '#0D2B4D'); o(182, 300, 160, '#fff'); viet(g, t, 262, 530, 460, 84, '#fff', 1);
    const [d, k] = tam(512, 137); viet(k, t, 256, 64, 480, 64, '#fff', 1); k.fillStyle = '#C99D3E'; k.fillRect(206, 112, 100, 5); return { ...A, nd: c, logo: d };
  };

  /* ---------- Tải và dựng ---------- */
  const KHOA = () => 'hp-vp-canh-' + (App.me?.id || ''), the = t => new Promise((ok, hong) => { const e = Object.assign(document.createElement('script'), { src: `/tt/js/${t}.js`, async: false }); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error('tải')); }; document.head.append(e); });
  VP.canhNho = v => { try { if (v) localStorage.setItem(KHOA(), v); const m = localStorage.getItem(KHOA()); return VP.BOI_CANH.some(b => b.ma === m) ? m : 'ngang'; } catch { return v || 'ngang'; } };
  let bo = null; const tep = {};
  VP.layCanh = async ma => {
    await (bo ||= Promise.all(['vp-toa-to', 'vp-toa', 'vp-toa-ve', 'vp-toa-di'].map(the)).catch(e => { bo = null; throw e; })); await (tep[ma] ||= the('vp-toa-' + ma).catch(e => { delete tep[ma]; throw e; }));
    const bc = VP.datPhong(VP['toa_' + ma]()), T = new VP.Toa(); bc.ma = ma; bc.dung(T, bc); return { bc, hinh: T.xong() };
  };

  /* ---------- Bảng chọn ngay trên màn ---------- */
  VP.chonCanh = (goc, doi) => {
    const nut = $('[data-canh]', goc), bang = document.createElement('div'); bang.className = 'vp-canh'; bang.hidden = true; bang.setAttribute('role', 'group'); bang.setAttribute('aria-label', 'Chọn bối cảnh'); nut.after(bang);
    const dong = () => { bang.hidden = true; nut.setAttribute('aria-expanded', 'false'); }, ve_ = () => ve(bang, html`${VP.BOI_CANH.map(b => html`<button type="button" data-bc="${b.ma}" aria-pressed="${String(b.ma === VP.canhNho())}"><img src="/tt/img/vp-canh-${b.ma}.jpg" alt="" width="104" height="66"><span><b>${b.ten}</b><small>${b.mo}</small></span></button>`)}`);
    nut.onclick = () => { if (!bang.hidden) return dong(); ve_(); bang.hidden = false; nut.setAttribute('aria-expanded', 'true'); };
    on(bang, 'click', '[data-bc]', async b => { const ma = b.dataset.bc; dong(); if (ma !== VP.canhNho()) await doi(ma); }); goc.addEventListener('pointerdown', e => { if (!bang.hidden && !bang.contains(e.target) && !nut.contains(e.target)) dong(); }); goc.addEventListener('keydown', e => { if (e.key === 'Escape' && !bang.hidden) { dong(); nut.focus(); } });
  };
})();

'use strict';
/* Tìm bài ngay trên máy người đọc, gõ có dấu hay không dấu đều được. Danh sách chỉ tải khi bấm vào ô tìm */
(() => {
  const o = document.querySelector('.tim input'), ra = document.querySelector('.tim-ra');
  const gon = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  let ds, chon = -1;
  const nap = () => ds ||= fetch('tim.json').then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => d.map(([ma, ten, hoi, than]) => ({ ma, ten, hoi, t: gon(ten + ' ' + hoi), n: gon(than) }))).catch(() => { ds = null; return null; });
  const dong = (chu, the = 'span') => { const e = document.createElement(the); e.textContent = chu; return e; };
  const tim = async () => {
    const tu = gon(o.value.trim()).split(/\s+/).filter(Boolean);
    if (!tu.length) { ra.hidden = true; return; }
    const d = await nap(), diem = b => tu.reduce((s, x) => s + (b.t.includes(x) ? 5 : b.n.includes(x) ? 1 : -9), 0);
    if (gon(o.value.trim()).split(/\s+/).join(' ') !== tu.join(' ')) return;
    const kq = d && d.map(b => [diem(b), b]).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0]).slice(0, 7);
    chon = -1; ra.hidden = false;
    ra.replaceChildren(...(!d ? [dong('Chưa tải được danh sách bài. Kiểm tra mạng rồi gõ lại.', 'p')] : !kq.length ? [dong('Chưa có bài nào khớp. Thử từ ngắn hơn, ví dụ “hoàn”.', 'p')]
      : kq.map(([, b]) => { const a = document.createElement('a'); a.href = b.ma + '.html'; a.append(dong(b.ten, 'b'), dong(b.hoi)); return a; })));
  };
  o.addEventListener('focus', nap, { once: true });
  o.addEventListener('input', tim);
  o.form?.addEventListener('submit', e => { e.preventDefault(); (ra.querySelector('.chon') || ra.querySelector('a'))?.click(); });
  o.addEventListener('keydown', e => {
    const a = [...ra.querySelectorAll('a')];
    if (e.key === 'Escape') ra.hidden = true;
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && a.length) { e.preventDefault(); chon = (chon + (e.key === 'ArrowDown' ? 1 : -1) + a.length) % a.length; a.forEach((x, i) => x.classList.toggle('chon', i === chon)); }
  });
  document.addEventListener('click', e => { if (!e.target.closest('.tim')) ra.hidden = true; });
  /* Ảnh có số: rê, chạm hoặc Tab tới mục nào thì khung sáng trượt tới số đó trên ảnh; rê, chạm số nào thì mục đó sáng. Bấm chỗ khác trên ảnh thì phóng to */
  document.querySelectorAll('.hinh').forEach(h => {
    const khung = h.querySelector('.khung-hinh'), so = [...khung.querySelectorAll('i')], muc = [...h.querySelectorAll('.cham li')];
    const lop = document.createElement('span'), toi = document.createElement('span'), vien = document.createElement('b');
    lop.className = 'lop-sang'; toi.append(document.createElement('b')); lop.append(toi, vien); khung.querySelector('img').after(lop);
    let re = -1, ghim = -1; // đang rê vào, đang giữ (chạm, bấm, Tab)
    const dat = i => { // có khổ thật lúc chụp thì ôm đúng khối, không thì là vòng tròn quanh số
      const s = so[i], k = s.dataset.khung?.split(' ');
      const o = k ? [`calc(${k[0]}% - 4px)`, `calc(${k[1]}% - 4px)`, `calc(${k[2]}% + 8px)`, `calc(${k[3]}% + 8px)`, '12px'] : [`calc(${s.style.left} - 32px)`, `calc(${s.style.top} - 32px)`, '64px', '64px', '32px'];
      ['x', 'y', 'w', 'h', 'r'].forEach((t, j) => lop.style.setProperty('--' + t, o[j]));
    };
    const ve = () => {
      const i = [re, ghim].find(x => so[x]) ?? -1; // mục không có số trên ảnh thì thôi
      so.forEach((x, j) => x.classList.toggle('sang', j === i)); muc.forEach((x, j) => x.classList.toggle('sang', j === i));
      if (i >= 0) dat(i); // lần đầu hiện ngay tại chỗ (chưa có --x nên không trượt), từ lần sau mới trượt
      lop.classList.toggle('hien', i >= 0);
    };
    const giu = i => { if (ghim !== i) { ghim = i; ve(); } };
    const dau = document.querySelector('.dau'), dinh = () => getComputedStyle(khung).position === 'sticky';
    // Ảnh chỉ đứng lại khi còn đủ chỗ đọc các mục bên dưới, ảnh cao thì trôi theo trang
    const vua = () => khung.classList.toggle('dinh', khung.offsetHeight <= (document.documentElement.clientHeight - dau.offsetHeight) * .6);
    new ResizeObserver(vua).observe(khung); addEventListener('resize', vua);
    const hien = e => { // mục nằm khuất sau ảnh đang đứng cũng là chưa thấy
      if (!e) return;
      const r = e.getBoundingClientRect(), che = muc.includes(e) && dinh() ? khung.offsetHeight : 0;
      if (r.top < dau.offsetHeight + che || r.bottom > innerHeight) e.scrollIntoView({ block: che ? 'end' : 'center' });
    };
    const gan = e => { // hai số sát nhau thì lấy số gần con trỏ nhất, không để vùng bấm của số sau đè số trước
      let kq = -1, xa = 22;
      so.forEach((x, i) => { const r = x.getBoundingClientRect(), d = Math.hypot(e.clientX - r.x - r.width / 2, e.clientY - r.y - r.height / 2); if (d < xa) { xa = d; kq = i; } });
      return kq < 0 ? so.indexOf(e.target) : kq;
    };
    const doi = i => { if (re !== i) { re = i; ve(); } };
    khung.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') doi(gan(e)); });
    muc.forEach((x, i) => x.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') doi(i); }));
    [khung, ...muc].forEach(x => x.addEventListener('pointerleave', () => doi(-1)));
    muc.forEach((li, i) => {
      li.tabIndex = 0;
      li.addEventListener('focus', () => { if (li.matches(':focus-visible')) { giu(i); hien(dinh() ? li : so[i]); } });
      li.addEventListener('click', e => { if (!e.target.closest('a')) { giu(i); hien(dinh() ? li : so[i]); } });
    });
    h.addEventListener('focusout', e => { if (e.relatedTarget && !h.contains(e.relatedTarget)) giu(-1); });
    h.addEventListener('keydown', e => { if (e.key === 'Escape') giu(-1); });
    document.addEventListener('click', e => { if (!h.contains(e.target)) giu(-1); });
    khung.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey) return;
      const i = gan(e);
      if (i >= 0) { e.preventDefault(); giu(i); hien(muc[i]); return; }
      if (!window.HTMLDialogElement) return;
      e.preventDefault();
      const d = document.createElement('dialog'), b = document.createElement('button'), a = khung.cloneNode(true);
      a.querySelector('.lop-sang').remove(); a.querySelectorAll('.sang').forEach(x => x.classList.remove('sang'));
      d.className = 'xem-hinh'; b.type = 'button'; b.textContent = 'Đóng'; a.classList.toggle('dt', h.classList.contains('dt')); a.removeAttribute('title');
      d.append(b, a); d.addEventListener('click', x => { x.preventDefault(); d.close(); }); d.addEventListener('close', () => { d.remove(); khung.focus({ preventScroll: true }); });
      document.body.append(d); d.showModal();
    });
  });
  /* Cây mục lục: nhớ chương người đọc đã mở khi sang bài khác; điện thoại thì gập cả cây */
  const cay = document.querySelector('.ca-cay'), nhanh = cay ? [...cay.querySelectorAll('.nhanh')] : [], KHOA = 'huong-dan-mo';
  let mo = []; try { mo = JSON.parse(sessionStorage.getItem(KHOA)) || []; } catch { }
  nhanh.forEach(n => {
    if (mo.includes(n.dataset.chuong)) n.open = true;
    n.addEventListener('toggle', () => { try { sessionStorage.setItem(KHOA, JSON.stringify(nhanh.filter(x => x.open).map(x => x.dataset.chuong))); } catch { } });
  });
  if (cay && matchMedia('(max-width:900px)').matches) cay.open = false;
  else if (cay) { const b = cay.parentElement, a = cay.querySelector('[aria-current]'); if (a) b.scrollTop = a.getBoundingClientRect().top - b.getBoundingClientRect().top - b.clientHeight / 3; }
  /* Cuộn tới mục nào thì mục đó sáng ở cây bên trái, cây tự trượt theo. Điện thoại không bày mục trong cây nên không phải tính */
  const nutMuc = cay ? [...cay.querySelectorAll('.phan a')] : [], tieuDe = nutMuc.map(a => document.getElementById(a.hash.slice(1)));
  if (nutMuc.length && tieuDe.every(Boolean)) {
    const ben = cay.parentElement, goc = document.documentElement;
    let dang = -1, chot = -1, cho = 0; // mục đang sáng; mục vừa bấm, giữ tới khi người đọc tự cuộn
    const mucDang = () => {
      const het = goc.scrollHeight - goc.clientHeight, le = parseFloat(getComputedStyle(goc).scrollPaddingTop) + 8;
      const moc = tieuDe.map(h => h.getBoundingClientRect().top + scrollY - le); // cuộn tới đây thì tiêu đề lên sát dưới đầu trang
      // Các mục cuối bài không lên tới đầu trang được: chia đều đoạn cuộn còn lại cho chúng, hết trang thì sáng mục cuối
      const n = moc.filter(m => m <= het).length, dau = Math.max(0, moc[n - 1] || 0);
      for (let i = n; i < moc.length; i++) moc[i] = dau + (het - dau) * (i - n + 1) / (moc.length - n);
      return moc.filter(m => m <= scrollY + 1).length - 1;
    };
    const sang = () => {
      cho = 0;
      const i = chot >= 0 ? chot : mucDang();
      if (i === dang) return;
      nutMuc[dang]?.removeAttribute('aria-current'); dang = i;
      const a = nutMuc[i]; if (!a) return;
      a.setAttribute('aria-current', 'location');
      const r = a.getBoundingClientRect(), b = ben.getBoundingClientRect();
      if (r.height && (r.top < b.top + 40 || r.bottom > b.bottom - 40)) ben.scrollTop += r.top - b.top - b.height / 3;
    };
    const hen = () => { cho ||= requestAnimationFrame(sang); };
    ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(t => addEventListener(t, () => { chot = -1; }, { passive: true }));
    document.addEventListener('click', e => { const h = e.target.closest('a[href^="#"]')?.hash, i = h ? nutMuc.findIndex(a => a.hash === h) : -1; if (i >= 0) { chot = i; hen(); } });
    addEventListener('scroll', hen, { passive: true }); addEventListener('resize', hen);
    addEventListener('load', () => { // mở thẳng vào một mục ở cuối bài: sáng đúng mục đó, miễn là nó đang nằm trên màn
      const i = location.hash ? nutMuc.findIndex(a => a.hash === location.hash) : -1, y = i < 0 ? -1 : tieuDe[i].getBoundingClientRect().top;
      if (y >= 0 && y < innerHeight) chot = i;
      hen();
    });
    hen();
  }
})();

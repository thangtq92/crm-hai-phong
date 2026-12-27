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
  /* Ảnh có số: rê vào dòng nào thì số đó nổi lên, bấm ảnh thì phóng to còn nguyên số */
  document.querySelectorAll('.hinh').forEach(h => {
    const so = h.querySelectorAll('.khung-hinh i'), khung = h.querySelector('.khung-hinh');
    h.querySelectorAll('.cham li').forEach((li, i) => { li.addEventListener('mouseenter', () => so[i]?.classList.add('sang')); li.addEventListener('mouseleave', () => so[i]?.classList.remove('sang')); });
    khung.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || !window.HTMLDialogElement) return;
      e.preventDefault();
      const d = document.createElement('dialog'), b = document.createElement('button'), a = khung.cloneNode(true);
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
})();

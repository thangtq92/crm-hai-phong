'use strict';
/* Trang Một ngày: đồng hồ chạy theo chỗ đang đọc, lớp nhà xa gần, bảng xếp việc, nút dưới trên điện thoại. */
{
  const gio = p => `${Math.floor(p / 60)}:${String(Math.round(p) % 60).padStart(2, '0')}`;
  const it = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const thuoc = lay('.thuoc'), kim = lay('[data-kim]'), nho = lay('[data-kim-nho]'), lop = het('.canh [data-sau]');
  const DAU = 360, CUOI = 1380, cho = p => (p - DAU) / (CUOI - DAU);
  for (const m of het('[data-moc]')) m.style.top = cho(+m.dataset.moc) * 100 + '%';

  /* Mốc: giữa mỗi khối là đúng giờ của khối đó, ở giữa hai khối thì chia đều, làm tròn 5 phút */
  let moc = [], cao = 0;
  const do_ = () => {
    cao = thuoc.clientHeight;
    moc = het('[data-gio]').map(e => { const r = e.getBoundingClientRect(); return [r.top + scrollY + Math.min(r.height / 2, innerHeight / 2), +e.dataset.gio]; });
  };
  let cu = -1, doiCho = false;
  const ve = () => {
    doiCho = false;
    const y = scrollY + innerHeight / 2;
    let i = moc.findIndex(m => m[0] > y);
    if (i < 0) i = moc.length;
    const a = moc[Math.max(0, i - 1)], b = moc[Math.min(i, moc.length - 1)];
    const t = b[0] > a[0] ? Math.min(1, Math.max(0, (y - a[0]) / (b[0] - a[0]))) : 0;
    const p = a[1] + (b[1] - a[1]) * t, chu = gio(Math.round(p / 5) * 5);
    if (p !== cu) {
      cu = p; kim.textContent = nho.textContent = chu;
      kim.style.transform = `translate(-50%,-50%) translateY(${cho(p) * cao}px)`;
      kim.classList.toggle('trang-len', p > 1110);
    }
    if (!it && scrollY < innerHeight) for (const l of lop) l.style.transform = `translateY(${scrollY * l.dataset.sau}px)`;
  };
  const hen = () => { if (!doiCho) { doiCho = true; requestAnimationFrame(ve); } };
  addEventListener('scroll', hen, { passive: true });
  new ResizeObserver(() => { do_(); hen(); }).observe(document.body);
  addEventListener('resize', () => { do_(); hen(); });
  do_(); ve();

  /* Xếp việc vào ba khay. Chữ nằm sẵn trong HTML, ở đây chỉ ẩn hiện và đếm đúng số ô người xem tích */
  const o = het('[data-viec]'), khay = het('.khay'), tom = lay('[data-tom]');
  const xep = () => {
    for (const x of o) lay(`[data-kq="${x.dataset.viec}"]`).hidden = !x.checked;
    const dem = khay.map(k => het('li:not([hidden])', k).length), tong = dem[0] + dem[1] + dem[2];
    khay.forEach((k, i) => k.classList.toggle('trong', !dem[i]));
    const cau = [dem[0] && `CRM gánh được ${dem[0]}`, dem[1] && `đỡ một phần ${dem[1]}`, dem[2] && `${dem[2]} việc vẫn là của anh chị`].filter(Boolean).join(', ');
    tom.textContent = tong ? `Anh chị tích ${tong} việc: ${cau}.` : 'Tích một việc để xem ai gánh được.';
  };
  for (const x of o) x.addEventListener('change', xep);
  xep();

  /* Gạch câu hỏi khi đọc tới. Không có phần này thì câu vẫn gạch sẵn */
  if (!it) {
    const xem = new IntersectionObserver(ds => { for (const d of ds) if (d.isIntersecting) { d.target.classList.remove('cho'); xem.unobserve(d.target); } }, { rootMargin: '0px 0px -25% 0px' });
    for (const h of het('.hoi')) { h.classList.add('cho'); xem.observe(h); }
  }

  /* Nút dính dưới màn điện thoại: hiện khi nút đầu trang đã khuất, ẩn khi mẫu đang hiện */
  const duoi = lay('[data-duoi]'), thay = new Map();
  const nut = lay('.loi-dau .nut'), mau = lay('#dang-ky');
  const canh = new IntersectionObserver(ds => {
    for (const d of ds) thay.set(d.target, d.isIntersecting);
    duoi.classList.toggle('hien', !thay.get(nut) && !thay.get(mau) && scrollY > 200);
  });
  canh.observe(nut); canh.observe(mau);
}

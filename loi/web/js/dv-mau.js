'use strict';
/* Chế độ xem mẫu, tự có ở mọi màn của dự án Dịch vụ: không màn nào phải khai gì thêm.
   - Nút "Xem dữ liệu mẫu" ở đầu màn, và nút lớn trong khung trống đầu tiên của màn.
   - Đang xem mẫu: mọi lời gọi /api/ của thẻ này kèm X-Mau: 1, máy chủ đọc và ghi ở kho mẫu riêng của người đó (crm/kho_mau.py). Dữ liệu thật không đổi.
   - Chỉ nhớ trong thẻ (sessionStorage). Đổi chế độ là tải lại trang, nên những gì trang đang nhớ không lẫn hai bên. Thẻ mới luôn là dữ liệu thật. */
(() => {
  const KHOA = 'mau:' + document.documentElement.dataset.ma, NGOAI = /^\/api\/(me|login|logout|setup|password|dv\/mau)(\?|$)/, BO = ['#cai-dat', '#chat-nb'];
  const doi = bat => { try { if (bat) sessionStorage.setItem(KHOA, '1'); else sessionStorage.removeItem(KHOA); } catch { return App.toast('Trình duyệt đang chặn chỗ nhớ tạm nên chưa mở được dữ liệu mẫu', 'loi'); } location.reload(); };
  const tao = (b, lam_lai) => App.lam(b, async () => { await api.post('/api/dv/mau', lam_lai ? { lam_lai } : {}); doi(true); });

  if (dangMau) {
    document.documentElement.classList.add('xem-mau');
    const that = window.fetch.bind(window);
    window.fetch = async (u, o = {}) => {
      const d = typeof u === 'string' ? u : u?.url || '';
      /* Cổng đối tác ở Trung tâm luôn là thật, mà mã người, mã hạng mục ở đây là của kho mẫu: không cho đi */
      if (d.startsWith('/tt/api/doi-tac')) return new Response(JSON.stringify({ loi: 'Đang xem dữ liệu mẫu nên không dùng được cổng đối tác' }), { status: 403, headers: { 'Content-Type': 'application/json' } });
      const p = d.startsWith(GOC + '/api/') ? d.slice(GOC.length) : '';
      if (!p || NGOAI.test(p)) return that(u, o);
      const h = new Headers(o.headers || {}); h.set('X-Mau', '1');
      const r = await that(u, { ...o, headers: h });
      /* Máy chủ không nhận ra chế độ mẫu (bản cũ, lớp giữa bỏ mất dấu): đừng hiện số thật dưới dải chữ mẫu */
      if (r.ok && r.headers.get('X-Mau') !== '1') { doi(false); throw new Error('Chưa mở được dữ liệu mẫu, đang quay về dữ liệu thật'); }
      return r;
    };
    const dai = document.createElement('div'); dai.className = 'dai-mau'; dai.setAttribute('role', 'status');
    ve(dai, html`<p><b>Đang xem dữ liệu mẫu.</b> Bấm thử thoải mái, dữ liệu thật không đổi.</p><div><button type="button" class="nut" data-mau-lai>Làm lại mẫu</button><button type="button" class="nut chinh" data-mau-thoat>Về dữ liệu thật</button></div>`);
    on(dai, 'click', '[data-mau-thoat]', () => doi(false));
    on(dai, 'click', '[data-mau-lai]', async b => { if (await App.hoi('Làm lại bộ mẫu từ đầu?', { nut: 'Làm lại mẫu', giaiThich: 'Những gì bạn vừa thử trong dữ liệu mẫu sẽ mất. Dữ liệu thật không đổi.' })) await tao(b, true); });
    /* Chưa đăng nhập thì chưa hiện dải */
    const hien = () => { if (App.me && !dai.isConnected) document.body.append(dai); else if (!App.me && dai.isConnected) dai.remove(); };
    new MutationObserver(hien).observe(document.body, { childList: true, subtree: true }); return;
  }

  const nut = (lop, chu) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'nut ' + lop; b.dataset.xemMau = ''; b.textContent = chu; b.title = 'Mở bộ dữ liệu bịa để xem thử, dữ liệu thật không đổi'; b.addEventListener('click', () => tao(b)); return b; };
  let cho = 0;
  const dat = () => {
    cho = 0; const trang = $('#trang'); if (!trang || !App.me || !App.meta || BO.includes(location.hash.split('?')[0])) return;
    const dau = $('.dau', trang), rong = $$('.trong', trang).find(e => !$('[data-thu-lai]', e) && e.getClientRects().length);
    if (dau && !$('[data-xem-mau]', dau)) dau.append(nut('nut-xem-mau', 'Xem dữ liệu mẫu'));
    for (const b of $$('.trong [data-xem-mau]', trang)) if (!rong?.contains(b)) b.remove();
    if (rong && !$('[data-xem-mau]', rong)) rong.append(nut('chinh nut-mau-lon', 'Xem dữ liệu mẫu'));
  };
  new MutationObserver(() => { cho ||= requestAnimationFrame(dat); }).observe(document.body, { childList: true, subtree: true });
})();

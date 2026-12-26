'use strict';
/* Khung màn Báo cáo: tab mục con, kỳ xem, nhân viên. Mỗi mục một tệp bc-*.js, đăng ký:
   App.baoCao('doanh-so', { ten:'Doanh số', quyen:'bc_doanh_so', async ve(than, st) {...} })
   st = { tu, den, ky, owner ('' = tất cả), q (tham số khác trên đường dẫn), di({...}) đổi tham số }. Tự gọi api rồi vẽ vào than.
   st.rong('đơn nào') = dòng báo kỳ này chưa có số kèm nút sang Tháng này, đặt đầu báo cáo khi kỳ đang xem trống. */
(() => {
  const THU_TU = ['tong-quan', 'khach-vang', 'tuy-chinh', 'doanh-so', 'pos-ban', 'khach-hang', 'san-pham', 'pos-hoan', 'hieu-qua', 'nhan-su', 'hoi-thoai'], MUC = {};
  App.baoCao = (id, def) => { MUC[id] = def; };

  App.page('bao-cao', {
    ten: 'Báo cáo', icon: 'bieudo', quyen: ['bc_tong_quan', 'bc_doanh_so', 'bc_khach_hang', 'bc_san_pham', 'bc_hieu_qua', 'bc_nhan_su', 'bc_hoi_thoai'],
    async render(el, q) {
      const ds = THU_TU.filter(m => MUC[m] && App.co(...[MUC[m].quyen].flat())), muc = ds.includes(q.muc) ? q.muc : ds[0];
      const [k, tu, den] = ky.doc(q), owner = App.co('xem_het') ? q.owner || '' : '';
      const di = them => App.diToi('bao-cao', Object.fromEntries(Object.entries({ ...q, muc, ky: k, ...them }).filter(([, v]) => v !== '' && v != null)));
      const goi = tu !== den ? 'Kỳ này' : tu === homNay() ? 'Hôm nay' : tu === congNgay(homNay(), -1) ? 'Hôm qua' : 'Ngày này';
      const rong = gi => html`<div class="nhac bc-rong">${icon('lich')}<span>${goi} chưa có ${gi}.</span>${k === 'thang' ? '' : html`<button type="button" class="nut be" data-sang-thang>Xem tháng này</button>`}</div>`;
      ve(el, html`<div class="dau bc-dau-trang"><div><h1>Báo cáo</h1>${App.co('xem_het') ? '' : html`<p>Số của bạn</p>`}</div></div>
        ${thanhKy(k, tu, den, { them: App.co('xem_het') ? chon('owner', App.meta.users.map(u => [u.id, u.name + (u.active ? '' : ' (đã khóa)')]), owner, { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : '' })}
        ${App.meta.du_an.luu_y_bao_cao ? html`<p class="nhac vang bc-luu-y">${App.meta.du_an.luu_y_bao_cao}</p>` : ''}<div class="tab gach" role="group" aria-label="Loại báo cáo">${ds.map(m => html`<button type="button" data-muc="${m}" aria-pressed="${String(m === muc)}">${MUC[m].ten}</button>`)}</div>
        <div class="bc-than"></div>`);
      on(el, 'click', '.tab.gach > [data-muc]', b => App.diToi('bao-cao', Object.fromEntries(Object.entries({ muc: b.dataset.muc, ky: k, ...(k === 'chon' ? { tu, den } : {}), owner }).filter(([, v]) => v))));
      on(el, 'change', '.thanh-ky [name=owner]', s => di({ owner: s.value }));
      on(el, 'click', '[data-sang-thang]', () => di(ky.q('thang')));
      ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
      el.addEventListener('click', e => chamNhiet(el, e.target.closest('.nhiet td[title]')));
      await MUC[muc].ve($('.bc-than', el), { tu, den, ky: k, owner, q, di, rong });
    },
  });

  /* Máy cảm ứng không rê chuột được: chạm vào ô bảng nhiệt thì hiện chú thích, chạm chỗ khác thì ẩn */
  function chamNhiet(el, td) {
    const dang = td?.classList.contains('bc-dang');
    $$('.bc-chu-thich', el).forEach(t => t.remove()); $$('.bc-dang', el).forEach(t => t.classList.remove('bc-dang'));
    if (!td || dang || !camUng()) return;
    td.classList.add('bc-dang');
    const t = document.createElement('div'); t.className = 'bd-tip bc-chu-thich'; t.setAttribute('role', 'status'); t.textContent = td.title; el.append(t);
    const k = el.getBoundingClientRect(), r = td.getBoundingClientRect(), tren = r.top - t.offsetHeight - 6;
    t.style.left = Math.max(8, Math.min(k.width - t.offsetWidth - 8, r.left - k.left + (r.width - t.offsetWidth) / 2)) + 'px';
    t.style.top = (tren > 60 ? tren : r.bottom + 6) - k.top + 'px';
  }
})();

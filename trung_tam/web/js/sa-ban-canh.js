'use strict';
/* Bối cảnh của hình phòng máy, dùng chung cho Sức khỏe hệ thống và Phòng Claude: đổi ở màn này thì màn kia theo. Chỉ tải ảnh của cảnh đang chọn. Cách nhớ, cách đặt mặc định: canh-nho.js.
   Ảnh do ban-cat/ve-phong-may.js tính sẵn, mã cảnh khớp với ban-cat/phong-may-tranh.js và boi_canh.py. */
window.SaBanCanh = (() => {
  _i.hinh ??= 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 9h.1';
  const DS = [
    { ma: 'goc', ten: 'Phòng máy xanh', mo: 'Tường xanh, đèn trần trắng' },
    { ma: 'cang', ten: 'Cảng lúc hoàng hôn', mo: 'Cẩu bờ, cầu dây văng, nắng chiều' },
    { ma: 'dem', ten: 'Thành phố về đêm', mo: 'Nhà cao tầng lên đèn, sàn bóng' },
    { ma: 'vuon', ten: 'Vườn sương sớm', mo: 'Rừng cây, sàn gỗ, ánh sáng dịu' },
  ];
  const nho = CanhNho('phong-may', () => 'hp-pm-canh-' + (App.me?.id || ''), () => DS, 'goc'), nay = nho.nay(); new Image().src = `/tt/img/phong-${innerWidth < 700 ? 'doc' : 'ngang'}${nay === 'goc' ? '' : '-' + nay}.webp`; // tải trước, khỏi chờ bộ vẽ
  return {
    nay: () => nho.nay(),
    /* Nút và bảng chọn trong khung hình. doi(mã): đổi ảnh, hỏng thì ném lỗi */
    gan(ban, doi) {
      const nut = Object.assign(document.createElement('button'), { type: 'button', className: 'sb-canh-nut', title: 'Đổi bối cảnh' }), bang = Object.assign(document.createElement('div'), { className: 'sb-bc', hidden: true }); ve(nut, html`${icon('hinh')}<span>Bối cảnh</span>`);
      nut.setAttribute('aria-expanded', 'false'); nut.setAttribute('aria-label', 'Đổi bối cảnh'); bang.setAttribute('role', 'group'); bang.setAttribute('aria-label', 'Chọn bối cảnh'); ban.append(nut, bang);
      const dong = () => { bang.hidden = true; nut.setAttribute('aria-expanded', 'false'); }, ve_ = () => ve(bang, html`${DS.map(b => html`<div class="canh-o"><button type="button" data-bc="${b.ma}" aria-pressed="${String(b.ma === nho.nay())}"><img src="/tt/img/phong-${b.ma}-nho.webp" alt="" width="160" height="90"><span><b>${b.ten}</b><small>${b.mo}</small></span></button>${nho.nut(b)}</div>`)}`);
      const mo = async ma => { dong(); nut.classList.add('cho'); try { await doi(ma); nho.chon(ma); } catch { App.toast('Chưa tải được bối cảnh này, kiểm tra mạng rồi thử lại', 'loi'); } nut.classList.remove('cho'); };
      nut.onclick = () => { if (!bang.hidden) return dong(); ve_(); bang.hidden = false; nut.setAttribute('aria-expanded', 'true'); };
      on(bang, 'click', '[data-md]', b => nho.bam(b, mo).then(() => { if (!bang.hidden) ve_(); })); on(bang, 'click', '[data-bc]', b => b.dataset.bc === nho.nay() ? dong() : mo(b.dataset.bc));
      ban.addEventListener('pointerdown', e => { if (!bang.hidden && !bang.contains(e.target) && !nut.contains(e.target)) dong(); }); ban.addEventListener('keydown', e => { if (e.key === 'Escape' && !bang.hidden) { dong(); nut.focus(); } });
    },
  };
})();

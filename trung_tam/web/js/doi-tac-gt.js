'use strict';
/* Cổng đối tác, trang của đối tác giới thiệu: doanh số, hoa hồng, khách của mình, chính sách. Chỉ xem. Máy chủ đã lọc đúng người theo phiên (gt_cong.py); ở đây chỉ vẽ.
   Địa chỉ: #gt=1&m=tong|chinh-sach&thang=2026-12&trang=2, thêm &nhu=<mã đối tác> khi Chủ hệ thống xem như đối tác */
(() => {
  let lan = 0;
  const tien = n => (n < 0 ? '-' : '') + so(Math.abs(n)) + 'đ', pt = n => (n / 100).toLocaleString('vi-VN') + '%', ten = t => `Tháng ${t.slice(5)}/${t.slice(0, 4)}`;
  const MAU = { cho: 'vang', duyet: 'xanh', tra: 'tot' }, MAU_HD = { hieu_luc: 'tot', chua: 'vang' };
  const dia = (them = {}) => { const q = new URLSearchParams({ gt: 1 }); for (const [k, v] of Object.entries({ nhu: Cong.nhu(), m: Cong.q().get('m'), ...them })) if (v) q.set(k, v); return '#' + q; };
  const lay = (viec, b = {}) => { const q = new URLSearchParams({ viec }); for (const [k, v] of Object.entries(b)) if (v) q.set(k, v); if (Cong.nhu()) { q.set('dt', Cong.nhu()); return Cong.hoi('/tt/api/gioi-thieu/xem?' + q); } return Cong.hoi('/dt/api/gioi-thieu?' + q); };
  const chan = d => { const n = Math.ceil(d.tong / d.moi); return n < 2 ? '' : html`<p class="trang-so"><button type="button" class="nut-icon" data-trang="${d.trang - 1}" ${d.trang < 2 ? 'disabled' : ''} aria-label="Trang trước">${icon('lui')}</button>Trang ${d.trang}/${n}, ${so(d.tong)} khách<button type="button" class="nut-icon" data-trang="${d.trang + 1}" ${d.trang >= n ? 'disabled' : ''} aria-label="Trang sau">${icon('toi')}</button></p>`; };

  const khung = T => {
    const nhu = Cong.nhu(); document.body.className = 'trong-cong' + (nhu ? ' nhu' : '');
    ve($('#app'), html`${nhu ? html`<p class="dai-nhu">${icon('mat')}<span>Xem như <b>${T.ten}</b>. Đây đúng là những gì đối tác thấy.</span></p>` : ''}
      <header class="dau"><img src="${document.body.dataset.logo}" alt="Hải Phong Global" width="120" height="32"><b class="ten-da">Đối tác giới thiệu</b><button type="button" class="nut-toi" data-toi-gt aria-haspopup="dialog">${icon('nguoi')}<span>${T.ten}</span></button></header>
      <nav class="thanh" aria-label="Các phần">${[['tong', 'Doanh số', 'so'], ['chinh-sach', 'Chính sách', 'hd']].map(([m, t, i]) => html`<a href="${dia({ m })}" data-m="${m}">${icon(i)}<span>${t}</span></a>`)}</nav><main id="man" tabindex="-1"></main>`);
  };

  const dong = k => html`<tr class="${k.loai === 'hoan' ? 'gt-am' : ''}"><td><b>${k.ten_loai}</b><small>${ngay(k.ngay)}</small></td><td data-nhan="Trước VAT">${tien(k.truoc_vat)}</td><td data-nhan="Hoa hồng ${pt(k.ty_le)}">${tien(k.hoa_hong)}</td><td data-nhan="Thuế">${tien(k.thue)}</td><td data-nhan="Thực nhận"><b>${tien(k.thuc_nhan)}</b></td><td class="gt-tt"><span class="the ${k.ten_tt === 'Không tính' ? 'xam' : MAU[k.tt]}">${k.ten_tt}</span>${k.tra_ngay ? html`<small>${ngay(k.tra_ngay)}</small>` : ''}</td></tr>`;
  const motKhach = k => { const ky = k.khoan.filter(x => x.loai === 'moi'), gh = k.khoan.filter(x => x.loai === 'gia_han').length;
    return html`<section class="khoi gt-khach"><header><h2>${k.ten}</h2><small>Giới thiệu ${ngay(k.ngay)}</small></header>
      ${k.khoan.length ? html`<p class="mo">${[ky.length && `Ký ${tien(ky.reduce((t, x) => t + x.truoc_vat, 0))}`, gh && `gia hạn ${gh} lần`].filter(Boolean).join(', ')}</p><table class="gt-bang"><thead><tr><th>Khoản</th><th>Trước VAT</th><th>Hoa hồng</th><th>Thuế</th><th>Thực nhận</th><th>Chi trả</th></tr></thead><tbody>${k.khoan.map(dong)}</tbody></table>` : html`<p class="mo">Chưa có khoản thu nào.</p>`}</section>`; };

  const tongMan = async (el, q) => {
    const thang = q.get('thang') || '', [T, K] = await Promise.all([lay('tong', { thang }), lay('khach', { thang, trang: q.get('trang') })]), s = T.so;
    ve(el, html`<div class="dau-man"><h1>Doanh số và hoa hồng</h1><label class="gt-thang"><span class="an-chu">Tháng</span><select data-thang><option value="">Từ đầu tới nay</option>${[...new Set([...T.thang, thang])].filter(Boolean).map(t => html`<option value="${t}" ${t === thang ? 'selected' : ''}>${ten(t)}</option>`)}</select></label></div>
      <section class="khoi gt-so"><div class="gt-chinh"><span>${s.con_lai < 0 ? 'Trừ vào lần trả sau' : 'Còn lại chưa trả'}</span><b>${tien(s.con_lai)}</b><small>Đã trả ${tien(s.da_tra)}${s.khong_tinh ? `. Không tính ${tien(s.khong_tinh)} thu sau ngày chấm dứt hợp đồng` : ''}</small></div>
        <dl><div><dt>Doanh số trước VAT</dt><dd>${tien(s.doanh_so)}</dd></div><div><dt>Hoa hồng</dt><dd>${tien(s.hoa_hong)}</dd></div><div><dt>Thuế khấu trừ</dt><dd>${tien(-s.thue)}</dd></div><div class="gt-cong"><dt>Thực nhận</dt><dd>${tien(s.thuc_nhan)}</dd></div></dl></section>
      <div class="dau-man gt-dau"><h2>${thang ? `Khách có khoản thu, ${ten(thang).toLowerCase()}` : `Khách của bạn (${so(T.khach)})`}</h2>${chan(K)}</div>
      ${K.ds.length ? K.ds.map(motKhach) : html`<div class="khoi trong"><b>${thang ? 'Tháng này chưa có khoản nào' : 'Chưa có khách nào'}</b><p>${thang ? 'Chọn tháng khác để xem.' : 'Khách bạn giới thiệu sẽ hiện ở đây sau khi công ty ghi nhận.'}</p></div>`}`);
    $('[data-thang]', el).addEventListener('change', e => { location.hash = dia({ thang: e.target.value }); });
    on(el, 'click', '[data-trang]', b => { location.hash = dia({ thang, trang: b.dataset.trang }); });
  };
  const chinhSachMan = async el => { const [C, T] = await Promise.all([lay('chinh_sach'), lay('tong')]), m = C.muc;
    ve(el, html`<div class="dau-man"><h1>Chính sách hợp tác</h1>${C.tu_ngay ? html`<small>Áp dụng từ ${ngay(C.tu_ngay)}</small>` : ''}</div>
      <ul class="gt-muc"><li><span>Đơn hàng đầu tiên</span><b>${pt(m.moi)}</b><small>trên tiền trước VAT</small></li><li><span>Mỗi lần gia hạn</span><b>${pt(m.gia_han)}</b><small>trên tiền trước VAT</small></li><li><span>Thuế khấu trừ</span><b>${pt(m.thue)}</b><small>trên tiền hoa hồng</small></li></ul>
      <section class="khoi"><div class="chu">${C.nd}</div></section>
      <section class="khoi gt-hd"><header><h2>Hợp đồng của bạn</h2><span class="the ${MAU_HD[T.hd.tt] || 'xam'}">${T.hd.ten_tt}</span></header><p class="mo">${T.hd.so ? `Số ${T.hd.so}, ký ngày ${ngay(T.hd.ngay_ky)}${T.hd.ngay_het ? `, chấm dứt ngày ${ngay(T.hd.ngay_het)}. Khoản thu tới hết ngày đó vẫn được trả` : ''}` : 'Công ty sẽ liên hệ để ký hợp đồng cộng tác viên.'}</p></section>`); };

  const MAN = { tong: tongMan, 'chinh-sach': chinhSachMan };
  const di = async moi => {
    if (!Cong.toi || Cong.q().get('moi')) return Cong.mo();
    const q = Cong.q(), m = MAN[q.get('m')] ? q.get('m') : 'tong', toi = ++lan;
    if (moi || !$('#man')) { let T; try { T = await lay('tong'); } catch (e) { return Cong.toi && Cong.hong(e); } if (toi !== lan) return; Cong._gt = T; khung(T); }
    for (const a of $$('.thanh a')) a.dataset.m === m ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
    const el = $('#man'), div = document.createElement('div'); el.classList.add('dang');
    try { await MAN[m](div, q); } catch (e) { ve(div, html`<div class="trong"><b>Chưa xem được phần này</b><p>${e.message}.</p><button type="button" class="nut" data-thu>Thử lại</button></div>`); on(div, 'click', '[data-thu]', () => di()); }
    if (toi === lan && el.isConnected) { el.classList.remove('dang'); el.replaceChildren(div); scrollTo(0, 0); }
  };
  Cong.chay = () => di(true);
  on(document, 'click', '[data-toi-gt]', () => Cong.hop(Cong._gt.ten, Cong.nhu() ? html`<p class="mo">Đang xem như đối tác.</p>` : html`<p class="mo">Đăng nhập bằng ${Cong.toi.ten_dang_nhap}</p><p class="doc">${Cong.haiPhan ? html`<button type="button" class="nut" data-phan="m=tong">Mở phần dự án</button>` : ''}<button type="button" class="nut" data-doi-mk>Đổi mật khẩu</button><button type="button" class="nut" data-ra data-dong>Đăng xuất</button></p>`));
  addEventListener('hashchange', () => di());
})();

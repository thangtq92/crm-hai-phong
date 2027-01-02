'use strict';
/* Duyệt đưa bản mới lên: dải ở đầu thẻ Lịch sử Golive (golive.js gọi). Máy chủ tự kiểm lại rồi mới đổi bản */
/* Link tới một màn nêu trong ghi chú bản. golive.js cũng dùng */
const lkMan = (l, lop = '') => html`<a class="lk-man ${lop}" href="${l.duong}" target="_blank" rel="noopener" title="Mở ${l.ten} ở thẻ mới">${l.ten}${icon('phai')}</a>`;
const veLenBan = async kh => {
  const D = '/tt/api/len-ban'; let S, hen = 0, rinh = 0;
  const oMk = (goi = 'Nhập lại để chắc là bạn đang duyệt') => o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi });
  const ghiChu = s => s.split('\n').filter(d => d.trim()).map(d => { const t = d.replace(/^[-*]\s+/, '').replace(/`/g, ''), m = t.match(/^\*\*(.+?)\*\*$/); return m ? html`<h3>${m[1]}</h3>` : html`<p>${t.replace(/\*\*/g, '')}</p>`; });
  const gui = async (viec, ma, f) => { await api.post(D, { viec, ma, cu: S.dang, mat_khau: f.mat_khau }); App.toast('Đã gửi máy chủ, CRM sẽ ngắt khoảng nửa phút'); S.lam = { ...S.lam, dang: true, viec }; ve_(); theo(); };
  /* Hộp duyệt: nhìn đầu hộp là đủ quyết. Mỗi mục một dòng, bấm mới mở chi tiết. Chỉ nêu phần mới so với bản đang chạy, phần đã có gom vào cuối */
  /* Link tới màn vừa đổi, mở thẻ mới để hộp duyệt và mật khẩu đang gõ còn nguyên. Nhiều nơi: nút đầu hàng mở nơi đầu, đủ cả khi bung mục */
  const muc1 = mac => d => {
    const hinh = html`<i class="lb-hinh">${icon(d.hinh || mac)}</i>`, mo = d.mo || [], dai = d.ct || mo.length > 1;
    const noi = mo.length ? html`${lkMan(mo[0], 'lb-noi')}${mo.length > 1 ? html`<small class="lb-them-noi">+${mo.length - 1}</small>` : ''}${d.sau ? html`<small class="lb-them-noi">còn màn có sau khi lên</small>` : ''}` : d.sau ? html`<small class="lb-noi sau">Có sau khi lên</small>` : d.noi.length ? html`<small class="lb-noi">${d.noi.slice(0, 2).join(', ')}${d.noi.length > 2 ? ` +${d.noi.length - 2}` : ''}</small>` : '';
    return html`<li>${dai ? html`<details><summary>${hinh}<span>${d.ten}</span>${icon('xuong')}</summary>${d.ct ? html`<p>${d.ct}</p>` : ''}${mo.length > 1 ? html`<p class="lb-mo">${mo.map(l => lkMan(l))}</p>` : ''}</details>` : html`<div>${hinh}<span>${d.ten}</span></div>`}${noi ? html`<aside>${noi}</aside>` : ''}</li>`;
  };
  const nhomMuc = (ten, hinh, mau, ds, hien = 5) => ds.length ? html`<section class="lb-nhom ${mau}"><h3>${ten}<em>${ds.length}</em>${ds.filter(d => d.ct).length > 1 ? html`<button type="button" data-lb-het aria-expanded="false">Mở hết</button>` : ''}</h3><ul>${ds.slice(0, hien).map(muc1(hinh))}</ul>${ds.length > hien ? html`<details class="lb-con"><summary>Xem thêm ${ds.length - hien} mục</summary><ul>${ds.slice(hien).map(muc1(hinh))}</ul></details>` : ''}</section>` : '';
  const duyet = () => { const m = S.moi, g = m.gon; return App.modal({ tieuDe: 'Duyệt bản mới', nut: 'Duyệt đưa lên', huy: 'Để sau', rong: 'lb-hop', mo: d => on(d, 'click', '[data-lb-het]', b => { const mo = b.getAttribute('aria-expanded') !== 'true'; b.setAttribute('aria-expanded', String(mo)); b.textContent = mo ? 'Thu gọn' : 'Mở hết'; $$('details', b.closest('.lb-nhom')).forEach(x => { x.open = mo; }); }), luu: f => gui('len', m.ma, f), than: html`
    <div class="lb-dau"><div class="lb-doi">${g.tu ? html`<span>Đang chạy <b>${g.tu}</b></span>${icon('phai')}` : ''}<span class="moi">Bản mới <b>${m.so}</b></span></div><p>${g.tom}</p></div>
    <dl class="lb-so"><div>${icon('them')}<dt>Cập nhật mới</dt><dd>${fmt.so(g.moi.length)}</dd></div><div>${icon('xong')}<dt>Lỗi đã sửa</dt><dd>${fmt.so(g.sua.length)}</dd></div><div class="tot">${icon('khoa')}<dt>Phép kiểm đạt</dt><dd>${fmt.so(m.phep)}</dd></div><div>${icon('dong_ho')}<dt>Tạm ngắt</dt><dd>30 giây</dd></div></dl>
    ${m.hoi ? html`<div class="lb-hoi">${icon('canh')}<details><summary>Vì sao bản này cần bạn duyệt${icon('xuong')}</summary><p>${m.hoi}</p></details></div>` : ''}
    ${nhomMuc('Có gì mới', 'them', 'tot', g.moi)}${nhomMuc('Đã sửa lỗi', 'xong', 'xanh', g.sua, 3)}${nhomMuc('Cần biết trước khi lên', 'canh', 'cho', [...g.nguy, ...g.ton], 3)}
    ${g.moi.length + g.sua.length ? '' : html`<p class="mo">Bản này không có mục mới so với bản đang chạy.</p>`}
    <div class="lb-them">${g.cu.length ? html`<details><summary>Đã có từ bản trước<em>${g.cu.length}</em>${icon('xuong')}</summary><ul>${g.cu.map(d => html`<li>${d}</li>`)}</ul></details>` : ''}
      <details><summary>Ghi chú đầy đủ${icon('xuong')}</summary><div class="lb-ghi">${ghiChu(m.ghi)}</div></details>
      ${m.sua.length ? html`<details><summary>Các lần sửa mã<em>${m.sua.length}</em>${icon('xuong')}</summary><ul>${m.sua.map(d => html`<li>${d}</li>`)}</ul></details>` : ''}</div>
    <div class="lb-mk">${oMk('')}<small>${icon('khoa')}Máy chủ sao lưu trước khi đổi, hỏng thì tự về bản ${g.tu || 'cũ'}.</small></div>` }); };
  const quay = () => App.modal({ tieuDe: 'Quay lại bản trước', nut: 'Quay lại', rong: 'nho', luu: f => gui('quay', S.truoc, f), than: html`<p>CRM về bản đang cất trên máy chủ. Đơn, khách, tin nhắn giữ nguyên.</p>${oMk()}` });
  /* Ba mức. Máy chủ cũ chưa có mức tất cả thì tu_het là null, không cho chọn */
  const TU = [['tat', 'Tắt', 'Bản nào cũng chờ bạn bấm duyệt'], ['thuong', 'Tự lên, hỏi bản nhạy cảm', 'Bản đụng quyền, lương, gói bán, tiền quảng cáo vẫn chờ bạn duyệt'], ['het', 'Tự lên tất cả', 'Không chờ duyệt. Claude chỉ hỏi khi việc đó bạn chưa quyết']];
  const muc = () => !S.tu ? 'tat' : S.tu_het ? 'het' : 'thuong';
  const tu = () => App.modal({ tieuDe: 'Tự đưa bản mới lên', nut: 'Lưu', rong: 'nho', than: html`<div class="lb-muc" role="radiogroup" aria-label="Mức tự đưa lên">${TU.map(([k, t, p]) => k === 'het' && S.tu_het == null ? html`<p class="mo">Mức Tự lên tất cả chưa cài trên máy chủ.</p>` : html`<label><input type="radio" name="muc" value="${k}" ${k === muc() ? 'checked' : ''}><span><b>${t}</b><small>${p}</small></span></label>`)}</div>
    <p class="mo">Bản nào cũng phải kiểm đạt trên GitHub. Máy chủ sao lưu trước khi đổi, hỏng thì tự về bản cũ. Mỗi lần đổi bản CRM ngắt khoảng nửa phút.</p>${oMk()}`,
    luu: async f => { const bat = f.muc !== 'tat', het = f.muc === 'het'; await api.post(D, { viec: 'tu', bat, het, mat_khau: f.mat_khau }); S.tu = bat; if (S.tu_het != null) S.tu_het = het; ve_(); App.toast('Đã lưu'); } });
  /* Không có gì phải làm thì dải này ẩn được thành một dòng nhỏ, nhớ lựa chọn. Có bản chờ, đang đổi bản hay vướng thì luôn hiện đủ */
  const gon = chu => html`<button type="button" class="lb-gon" data-lb-gon="" aria-expanded="false">${icon('xuong')}${chu}</button>`, nutAn = html`<button type="button" class="nut-icon" data-lb-gon="1" aria-label="Ẩn thanh này" title="Ẩn thanh này">${icon('dong')}</button>`;
  const ve_ = () => {
    if (!S.duoc) return ve(kh, '');
    const an = nho.lay('lb-an') === '1';
    if (!S.co) return ve(kh, an ? gon('Tự đưa bản lên: máy chủ chưa cài') : html`<section class="khoi lb-dai">${icon('len')}<div><b>Máy chủ chưa cài phần tự lấy bản mới</b><small>Đưa bản lên vẫn làm từ máy tính.</small></div>${nutAn}</section>`);
    const l = S.lam, m = S.moi, yen = !l.dang && !m && !S.vuong && !S.dang_kiem && !S.loi && l.chay !== 'hong' && !l.canh.length;
    if (yen && an) return ve(kh, gon(`Đang ở bản mới nhất, tự đưa lên đang ${S.tu ? 'bật' : 'tắt'}`));
    const chu = l.dang ? ['dong_ho', l.viec === 'quay' ? 'Đang quay lại bản trước' : 'Đang đưa bản mới lên', 'CRM ngắt khoảng nửa phút rồi tự nối lại'] : m ? ['len', S.tu && !m.hoi ? `Bản ${m.so} sắp tự lên` : `Bản ${m.so} chờ bạn duyệt`, [m.gon.tom, m.gon.moi.length && `${m.gon.moi.length} cập nhật`, m.gon.sua.length && `${m.gon.sua.length} lỗi đã sửa`].filter(Boolean).join(' · ')]
      : S.vuong ? ['canh', 'Bản mới chưa lên được', S.vuong] : S.dang_kiem ? ['dong_ho', 'GitHub đang kiểm bản mới', `${S.dang_kiem} lần sửa chưa kiểm xong`] : ['xong', 'Đang ở bản mới nhất', ''], tim = S.kiem_ngay === 'dang';
    const luc = l.dang ? '' : tim ? 'Đang hỏi GitHub' : S.xem_luc ? `Kiểm lúc ${S.xem_luc.slice(0, 10) === homNay() ? S.xem_luc.slice(11, 16) : fmt.gio(S.xem_luc)}` : '';
    ve(kh, html`<section class="khoi lb-dai ${m && !l.dang ? 'co' : ''}" aria-live="polite">${icon(chu[0])}<div><b>${chu[1]}</b><small>${chu[2]}${chu[2] && luc ? '. ' : ''}${luc}</small></div>
      <span class="lb-nut">${l.dang ? '' : html`<button type="button" class="nut" data-kiem ${tim ? 'disabled' : ''}>${icon('lap')}<span>${tim ? 'Đang kiểm tra' : 'Kiểm tra bản mới'}</span></button>`}<button type="button" class="nut" data-tu aria-pressed="${String(!!S.tu)}">${{ tat: 'Bật tự đưa lên', thuong: 'Tự đưa lên: đang bật', het: 'Tự đưa lên: tất cả' }[muc()]}</button>${S.truoc && !l.dang ? html`<button type="button" class="nut" data-quay>Quay lại bản trước</button>` : ''}${m && !l.dang ? html`<button type="button" class="nut chinh" data-duyet>Xem và duyệt</button>` : ''}</span>${yen ? nutAn : ''}</section>
      ${S.loi ? html`<p class="nhac vang">${icon('canh')}<span>${S.loi}. Máy chủ tự thử lại sau 3 phút.</span></p>` : ''}
      ${!l.dang && l.chay === 'hong' ? html`<p class="nhac vang">${icon('canh')}<span>Lần gần nhất: ${l.ket}</span></p>` : ''}${!l.dang ? l.canh.map(c => html`<p class="nhac vang">${icon('canh')}<span>${c}</span></p>`) : ''}`);
  };
  /* Nhờ máy chủ hỏi GitHub ngay. Trả lời xong thì báo kết quả tại chỗ */
  const ketQua = () => S.kiem_ngay === 'im' ? ['Máy chủ chưa trả lời, lát nữa thử lại', 'loi'] : S.loi ? [S.loi, 'loi'] : S.moi ? [`Có bản mới ${S.moi.so}`] : S.vuong ? ['Có bản mới nhưng chưa lên được', 'loi'] : S.dang_kiem ? [`Có ${fmt.so(S.dang_kiem)} lần sửa mới, GitHub đang kiểm`] : ['Không có bản mới'];
  const choKiem = () => { clearTimeout(hen); hen = setTimeout(async () => {
    if (!kh.isConnected) return;
    try { S = await api.get(D); } catch { return choKiem(); }
    ve_(); if (S.kiem_ngay === 'dang') return choKiem();
    App.toast(...ketQua()); if (S.lam?.dang) theo(); else if (S.tu && S.moi && !S.moi.hoi) { rinh = 8; theo(); }
  }, 2000); };
  const kiem = b => App.lam(b, async () => { await api.post(D, { viec: 'xem' }); S.kiem_ngay = 'dang'; ve_(); choKiem(); });
  /* rinh: bản vừa thấy sắp tự lên, hỏi thêm vài lượt để kịp hiện lúc máy chủ bắt đầu đổi bản.
     Đang đổi bản thì CRM tắt nửa phút: hỏi hỏng là bình thường, hỏi tiếp tới khi có kết quả */
  const theo = () => { clearTimeout(hen); hen = setTimeout(async () => {
    if (!kh.isConnected) return;
    try { S = await api.get(D); } catch { return theo(); }
    ve_(); if (S.lam?.dang) { rinh = 0; return theo(); } if (rinh) return --rinh && theo();
    App.toast(S.lam.ket || 'Máy chủ chưa nhận được yêu cầu', S.lam.chay === 'xong' ? '' : 'loi'); if (S.lam.chay === 'xong') App.lamMoi();
  }, 4000); };
  try { S = await api.get(D); } catch { return; }
  ve_(); if (S.lam?.dang) theo(); else if (S.kiem_ngay === 'dang') choKiem();
  on(kh, 'click', '[data-kiem]', kiem); on(kh, 'click', '[data-duyet]', duyet); on(kh, 'click', '[data-quay]', quay); on(kh, 'click', '[data-tu]', tu); on(kh, 'click', '[data-lb-gon]', b => { nho.dat('lb-an', b.dataset.lbGon); ve_(); });
};

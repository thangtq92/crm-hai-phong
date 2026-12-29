'use strict';
/* Duyệt đưa bản mới lên: dải ở đầu thẻ Lịch sử Golive (golive.js gọi). Máy chủ tự kiểm lại rồi mới đổi bản */
const veLenBan = async kh => {
  const D = '/tt/api/len-ban'; let S, hen = 0, rinh = 0;
  const oMk = () => o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn đang duyệt' });
  const ghiChu = s => s.split('\n').filter(d => d.trim()).map(d => { const t = d.replace(/^[-*]\s+/, '').replace(/`/g, ''), m = t.match(/^\*\*(.+?)\*\*$/); return m ? html`<h3>${m[1]}</h3>` : html`<p>${t.replace(/\*\*/g, '')}</p>`; });
  const gui = async (viec, ma, f) => { await api.post(D, { viec, ma, cu: S.dang, mat_khau: f.mat_khau }); App.toast('Đã gửi máy chủ, CRM sẽ ngắt khoảng nửa phút'); S.lam = { ...S.lam, dang: true, viec }; ve_(); theo(); };
  const duyet = () => App.modal({ tieuDe: `Đưa bản ${S.moi.so} lên`, nut: 'Duyệt đưa lên', luu: f => gui('len', S.moi.ma, f), than: html`<p><b>${S.moi.tom}</b></p>
    <p class="mo">Đã kiểm ${fmt.so(S.moi.phep)} phép trong ${S.moi.bo} bộ. Máy chủ sao lưu trước khi đổi, hỏng thì tự về bản cũ.</p><div class="lb-ghi">${ghiChu(S.moi.ghi)}</div>
    ${S.moi.sua.length ? html`<details><summary>${S.moi.sua.length} lần sửa mã</summary><ul>${S.moi.sua.map(d => html`<li>${d}</li>`)}</ul></details>` : ''}${oMk()}` });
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
    const chu = l.dang ? ['dong_ho', l.viec === 'quay' ? 'Đang quay lại bản trước' : 'Đang đưa bản mới lên', 'CRM ngắt khoảng nửa phút rồi tự nối lại'] : m ? ['len', S.tu && !m.hoi ? `Bản ${m.so} sắp tự lên` : `Bản ${m.so} chờ bạn duyệt`, S.tu && m.hoi ? `${m.tom}. Phải hỏi vì: ${m.hoi}` : m.tom]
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

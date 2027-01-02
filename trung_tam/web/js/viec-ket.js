'use strict';
/* Ở tab Việc của tôi: việc giao trong nhóm chat mà người giao, người nhận đều không còn ở nhóm. Trưởng nhóm và Chủ hệ thống đóng hoặc giao lại. Dữ liệu: viec_ket.py */
(() => {
  const U = '/tt/api/tc/viec/ket';
  const han = v => !v.han ? 'Không hạn' : `${v.tre ? 'Trễ' : 'Hạn'} ${v.han.slice(11)} ${fmt.ngayNgan(v.han)}`;
  const ten = v => v.ten || 'Việc trong nhóm bạn không tham gia';
  const the = (v, i) => html`<article class="mt-v ${v.tre ? 'tre' : ''}"><p class="mt-v-ten">${ten(v)}</p><small>${icon('chat')}<span>${v.phong}</span></small>
    <footer><span>${v.giao?.ten || 'Người giao'} giao ${v.ai?.ten || 'người nhận'}</span><time class="so">${han(v)}</time></footer>
    <div class="mt-nut">${v.chon.length ? html`<button type="button" class="nut be chinh" data-ket-giao="${i}">Giao lại</button>` : ''}<button type="button" class="nut be" data-ket-dong="${i}">Đóng việc</button></div></article>`;
  const bayGio = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  MT.veKet = async (el, trang = 1) => {
    const moi = soDong(), D = await api.get(U, { trang, moi }), lai = () => MT.veKet(el, D.ds.length > 1 ? trang : Math.max(1, trang - 1)).catch(e => App.toast(e.message, 'loi'));
    if (!el.isConnected) return;
    ve(el, D.tong ? html`<section><h2>Việc nhóm không còn ai theo ${dem(D.tong)}</h2><p class="mo nho-chu">Người giao và người nhận đều không còn ở nhóm. Giao lại cho người trong nhóm, hoặc đóng nếu không cần làm nữa.</p><div class="mt-luoi">${D.ds.map(the)}</div>${D.tong > moi || trang > 1 ? phanTrang({ tong: D.tong, trang, moi }) : ''}</section>` : '');
    if (el.dataset.gan) { el.ketDS = D.ds; el.ketLai = lai; return; }
    el.dataset.gan = 1; el.ketDS = D.ds; el.ketLai = lai;
    const gui = async (v, them, chu) => { await api.post(U, { tin: v.tin, nguoi: v.ai.id, ...them }); App.toast(chu); el.ketLai(); };
    on(el, 'click', '[data-trang]', b => MT.veKet(el, +b.dataset.trang).catch(e => App.toast(e.message, 'loi')));
    on(el, 'change', '[name=moi]', () => MT.veKet(el).catch(e => App.toast(e.message, 'loi')));
    on(el, 'click', '[data-ket-dong]', b => { const v = el.ketDS[+b.dataset.ketDong]; App.modal({ tieuDe: 'Đóng việc này?', huongDan: 'viec-duoc-giao', rong: 'nho', nut: 'Đóng việc', than: html`<p class="mt-hop-ten"><b>${ten(v)}</b></p><p class="mo">Việc thôi nhắc hạn, không tính là đã làm xong.</p>${o('Lý do', html`<textarea name="ly_do" rows="2" maxlength="200"></textarea>`, { bat: true })}`, luu: f => gui(v, { viec: 'dong', ly_do: f.ly_do }, 'Đã đóng việc') }); });
    on(el, 'click', '[data-ket-giao]', b => { const v = el.ketDS[+b.dataset.ketGiao]; App.modal({ tieuDe: 'Giao lại việc', huongDan: 'viec-duoc-giao', rong: 'nho', nut: 'Giao lại', than: html`<p class="mt-hop-ten"><b>${ten(v)}</b></p>${o('Người nhận', chon('sang', v.chon.map(n => [n.id, n.ten]), '', { rong: 'Chọn người trong nhóm' }))}${o('Hạn mới', html`<input type="datetime-local" name="han" min="${bayGio()}">`, { bat: v.tre, goi: v.tre ? '' : 'Để trống thì giữ hạn cũ' })}`, luu: f => { if (!f.sang) throw new Error('Chọn người nhận'); return gui(v, { viec: 'giao', sang: +f.sang, han: f.han || '' }, 'Đã giao lại, người nhận có chuông'); } }); });
  };
})();

'use strict';
/* Hộp thêm, sửa một báo cho Tin tức ngoài giờ: tên, tên miền, các link RSS kèm chủ đề, lấy thử từng link trước khi lưu. D: tình trạng ở /tt/api/tin-tuc/cai-dat; b: báo đang sửa, trống là thêm */
App.hopBaoTin = (D, b, xong) => {
  const ds = b ? b.kenh.map(([chu_de, link]) => ({ chu_de, link })) : [{ chu_de: '', link: '' }]; let d;
  const oVe = () => ve($('[data-kenh]', d), html`${ds.map((k, i) => html`<div class="ctb-kenh" data-i="${i}"><div class="ctb-hang"><input name="link" type="url" inputmode="url" maxlength="1000" value="${k.link}" placeholder="https://tenbao.vn/rss/kinh-te.rss" aria-label="Link RSS ${i + 1}" autocomplete="off">${chon('chu_de', D.chu_de, k.chu_de, { rong: 'Chủ đề', nhan: `Chủ đề của link ${i + 1}` })}<button type="button" class="nut" data-thu>Lấy thử</button>${ds.length > 1 ? html`<button type="button" class="nut-icon" data-bot title="Bỏ link này" aria-label="Bỏ link này">${icon('dong')}</button>` : ''}</div><div class="ctb-kq" role="status">${k.kq || ''}</div></div>`)}${ds.length < D.kenh_toi_da ? html`<button type="button" class="nut be" data-them-kenh>${icon('them')}Thêm link RSS</button>` : ''}`);
  const nhat = () => $$('.ctb-kenh', d).forEach((h, i) => { ds[i].link = $('[name=link]', h).value.trim(); ds[i].chu_de = $('[name=chu_de]', h).value; });
  const ketQua = r => html`${r.vi ? html`<p class="ctb-vi">${icon('canh')}<span>${r.vi}</span></p>` : html`<p class="ctb-tot">${icon('xong')}<span>Lấy được ${fmt.so(r.so)} tin${r.loc ? `, bộ lọc sẽ bỏ ${fmt.so(r.loc)}` : ''}</span></p>`}
    ${r.goi_y.length ? html`<div class="ctb-goi">${r.goi_y.map(g => html`<button type="button" class="nut be" data-dung="${g.link}"><b>${g.ten || 'Link RSS'}</b><small>${g.link}</small></button>`)}</div>` : ''}
    ${r.ds.length ? html`<ul class="ctt-bo">${r.ds.map(t => html`<li>${t.tieu}<small>${fmt.gio(t.luc)}${t.bo ? `, bị lọc vì có từ “${t.bo}”` : ''}</small></li>`)}</ul>` : ''}`;
  d = App.modal({ tieuDe: b ? `Sửa ${b.ten}` : 'Thêm báo', rong: 'ctb', nut: b ? 'Lưu' : 'Thêm báo',
    than: html`<div class="luoi">${o('Tên báo', html`<input name="ten" maxlength="40" value="${b?.ten || ''}" autocomplete="off">`, { bat: true })}${o('Tên miền', html`<input name="may" maxlength="300" value="${b?.may || ''}" placeholder="tenbao.vn" autocapitalize="none" autocomplete="off">`, { bat: true })}</div>
      <h3>Link RSS và chủ đề</h3><p class="mo">Link RSS thường nằm ở mục RSS cuối trang báo. Chưa có thì dán link trang chủ rồi bấm Lấy thử, CRM tìm giúp.</p><div data-kenh></div>${b ? html`<p class="mo">Lưu xong, tin cũ của báo này được lấy lại từ đầu.</p>` : ''}`,
    luu: async f => { nhat(); const r = await api.post('/tt/api/tin-tuc/nguon', { ma: b?.ma || '', ten: f.ten, may: f.may, kenh: ds.map(({ chu_de, link }) => ({ chu_de, link })) }); App.toast(b ? 'Đã lưu' : `Đã thêm ${f.ten}`); xong(r); } });
  oVe();
  on(d, 'click', '[data-them-kenh]', () => { nhat(); ds.push({ chu_de: '', link: '' }); oVe(); $$('[name=link]', d).at(-1).focus(); });
  on(d, 'click', '[data-bot]', n => { nhat(); ds.splice(+n.closest('[data-i]').dataset.i, 1); oVe(); });
  const thu = (n, i) => App.lam(n, async () => { nhat(); const k = ds[i], link = k.link; ve($$('.ctb-kq', d)[i], html`<p class="mo">Đang lấy thử</p>`); try { k.kq = ketQua(await api.post('/tt/api/tin-tuc/nguon/thu', { may: $('[name=may]', d).value || link, link })); } catch (e) { k.kq = html`<p class="ctb-vi">${icon('canh')}<span>${e.message}</span></p>`; } const o1 = ds.indexOf(k); if (d.isConnected && o1 >= 0) ve($$('.ctb-kq', d)[o1], k.kq); });
  on(d, 'click', '[data-thu]', n => thu(n, +n.closest('[data-i]').dataset.i));
  on(d, 'click', '[data-dung]', n => { const i = +n.closest('[data-i]').dataset.i; nhat(); ds[i].link = n.dataset.dung; ds[i].kq = ''; oVe(); thu($$('[data-thu]', d)[i], i); });
};

'use strict';
/* Bài luyện tuần này, mở từ màn Chấm điểm. Máy chủ chỉ trả bài của chính mình; người chấm điểm, xem cả đội thì thấy cả đội, xếp theo tên */
(() => {
  const diem1 = d => html`<section class="lc-diem"><h3>${d.ten}</h3><p class="lc-so">Đạt <b class="so">${d.dat}%</b>, yếu ở ${d.lan} trên ${d.so} phiếu</p>
      ${d.chuan ? html`<p><b>Làm đủ là:</b> ${d.chuan}</p>` : ''}${d.gop_y ? html`<p class="lc-gop xuong"><b>Góp ý ngày ${fmt.ngayNgan(d.gop_ngay)}:</b> ${d.gop_y}</p>` : ''}
      ${d.cau.length ? html`<details><summary>Câu mẫu để tập nói</summary>${d.cau.map(c => html`<p class="lc-mau"><b>${c.ten}</b>${App.dienLoi(c.loi)}</p>`)}</details>` : ''}</section>`;
  const mot = n => !n.so ? html`<p class="mo">Chưa có phiếu chấm nào trong bốn tuần qua nên chưa có bài luyện.</p>`
    : !n.diem.length ? html`<p>Không có tiêu chí nào hay bị dưới 70%. Tuần này giữ như đang làm.</p>`
      : html`${n.so < 3 ? html`<p class="mo nho-chu">Mới có ${n.so} phiếu, coi như gợi ý.</p>` : ''}<div class="lc-hai">${n.diem.map(d => diem1({ ...d, so: n.so }))}</div>`;

  App.baiLuyen = async (nv = '') => {
    const loc = { user_id: nv, trang: 1, moi_trang: 10 }, tai = () => api.get('/api/diem/bai_luyen', loc);
    let k; try { k = await tai(); } catch (e) { return App.toast(e.message, 'loi'); }
    const h = App.modal({ tieuDe: 'Bài luyện tuần này', rong: 'lc-hop', than: html`<p class="mo lc-dau">Tuần ${fmt.ngayNgan(k.tu)} đến ${fmt.ngayNgan(k.den)}. ${k.ca_doi ? 'Chỉ người đó và quản lý thấy.' : 'Chỉ bạn và quản lý thấy.'} Bài này để tập, không xếp hạng, không dùng tính lương hay thưởng.</p><div data-ds></div>` });
    const host = $('[data-ds]', h);
    const veDs = () => ve(host, k.ca_doi ? html`${phanTrang({ tong: k.tong, trang: k.trang, moi: loc.moi_trang })}${k.ds.map(n => html`<article class="lc-nguoi"><h2>${n.ten}</h2>${mot(n)}</article>`)}` : mot(k.ds[0]));
    const doi = async moi => { Object.assign(loc, moi); try { k = await App.nap(host, tai); veDs(); } catch (e) { App.toast(e.message, 'loi'); } };
    on(host, 'click', '[data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(host, 'change', '[name=moi]', s => doi({ moi_trang: +s.value, trang: 1 }));
    veDs();
  };
})();

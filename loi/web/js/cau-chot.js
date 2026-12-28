'use strict';
/* Câu sale hay nói ở các hội thoại có đơn chốt, mở từ màn Chấm điểm. Quản lý duyệt câu nào thì câu đó mới vào phần Chốt đơn của Trợ lý cuộc gọi */
(() => {
  const MUC = [['hay', 'Hay đi cùng đơn chốt'], ['it', 'Chưa đủ số'], ['khong', 'Không khác biệt'], ['duyet', 'Đã vào kịch bản']];
  const TRONG = { hay: ['Chưa có câu nào đủ rõ', 'Khi có thêm hội thoại, câu nào có tỷ lệ chốt cao hơn hẳn sẽ hiện ở đây.'], it: ['Không có câu nào', ''], khong: ['Không có câu nào', ''], duyet: ['Chưa duyệt câu nào', 'Chọn câu ở mục đầu rồi bấm Đưa vào kịch bản.'] };

  const duyet = (c, xong) => App.modal({
    tieuDe: 'Đưa câu vào kịch bản', nut: 'Đưa vào kịch bản',
    than: html`<div class="luoi mot">${o('Câu sale sẽ thấy', html`<textarea name="cau" rows="4" maxlength="300">${c.cau}</textarea>`, { bat: true, goi: 'Xem lại giá, lời hứa. Sửa được trước khi đưa vào.' })}
      ${o('Dùng khi nào', html`<input name="khi" maxlength="60" placeholder="khách hỏi giá, còn phân vân" autocomplete="off">`, { bat: true })}</div>`,
    luu: async f => { await api.post('/api/cau_chot/duyet', { khoa: c.khoa, ...f }); await xong('Đã đưa vào phần Chốt đơn. Người đang mở CRM tải lại trang sẽ thấy'); },
  });

  App.cauChot = async () => {
    const loc = { loc: 'hay', trang: 1, moi_trang: 10 };
    let k = null, muc = 'hay';
    const h = App.modal({ tieuDe: 'Câu hay đi cùng đơn chốt', rong: 'lc-hop', than: html`<div data-nd>${trong('Đang đếm tin nhắn', 'Lần mở đầu trong ngày chờ khoảng một phút.')}</div>` }), nd = $('[data-nd]', h);

    const dong = c => html`<li><p>${c.cau}</p><div class="lc-chan"><span>${muc === 'duyet' ? `Chốt khi ${c.khi}. ${c.boi || 'Quản lý'} duyệt ${fmt.ngayNgan(c.luc)}` : muc === 'it' ? html`<b>Chưa đủ số:</b> ${fmt.so(c.co)} khách nghe câu này, ${fmt.so(c.chot)} khách chốt`
      : html`Có câu này: <b class="so">${fmt.so(c.tl)}%</b> chốt. Không có: <b class="so">${fmt.so(c.tl_khac)}%</b>. ${fmt.so(c.co)} khách, ${fmt.so(c.sale)} người dùng`}</span>
      ${!k.duoc_duyet ? '' : muc === 'duyet' ? html`<button type="button" class="nut be" data-rut="${c.khoa}">Rút ra</button>` : muc !== 'hay' ? '' : k.da_duyet.some(x => x.khoa === c.khoa) ? html`<span class="tt tot">Đã vào kịch bản</span>` : html`<button type="button" class="nut be" data-duyet="${c.khoa}">Đưa vào kịch bản</button>`}</div></li>`;
    const veNd = () => {
      const ds = muc === 'duyet' ? k.da_duyet : k.ds, dem = { ...k.dem, duyet: k.da_duyet.length };
      ve(nd, html`<p class="lc-dau">${fmt.so(k.chot)} khách chốt, ${fmt.so(k.khong)} khách không chốt, hỏi từ ${fmt.ngayNgan(k.tu)} đến ${fmt.ngayNgan(k.den)}. Hay đi cùng không có nghĩa là câu đó làm khách chốt.</p>
        ${k.du ? '' : html`<p class="nhac vang">Chưa đủ số để so. Cần ít nhất ${k.can} khách mỗi bên.</p>`}
        <div class="tab" role="group" aria-label="Loại câu">${MUC.map(([m, ten]) => html`<button type="button" data-muc="${m}" aria-pressed="${String(m === muc)}">${ten} <span class="so">${fmt.so(dem[m])}</span></button>`)}</div>
        ${muc === 'duyet' ? '' : phanTrang({ tong: k.tong, trang: k.trang, moi: loc.moi_trang })}
        ${ds.length ? html`<ul class="lc-ds">${ds.map(dong)}</ul>` : trong(...TRONG[muc])}
        <details class="lc-cach"><summary>Cách đếm</summary><p>Đây là số đếm để tham khảo: khách đã muốn mua thì sale cũng dễ nói câu đó hơn.</p>
          <p>Chỉ lấy câu nhân viên gửi trước lúc khách cho số, địa chỉ, nói lấy hàng hoặc có đơn. Câu hiện ra có ở ít nhất ${k.rieng} khách khác nhau, tên khách đã che, câu có số điện thoại, địa chỉ, mã đơn thì bỏ hẳn.</p>
          <p>Không tính: ${fmt.so(k.bo.cu)} khách đã mua từ trước, ${fmt.so(k.bo.huy)} khách có đơn hủy, ${fmt.so(k.bo.trong)} hội thoại nhân viên chưa nhắn gì trước lúc chốt, ${fmt.so(k.bo.la)} tin không rõ ai gửi, khách mới hỏi chưa đủ ${k.cho} ngày.</p></details>`);
      $('[data-muc][aria-pressed=true]', nd).scrollIntoView({ block: 'nearest', inline: 'nearest' }); /* điện thoại: hàng nút vuốt ngang, vẽ lại thì về đầu */
    };
    const tai = async () => {
      for (; h.isConnected && h.open;) {
        const d = await api.get('/api/cau_chot', loc);
        if (!d.dang) { k = d; loc.trang = d.trang; return veNd(); }
        await new Promise(r => setTimeout(r, 1500));
      }
    };
    const doi = async moi => { Object.assign(loc, moi); try { await App.nap(nd, tai); } catch (e) { App.toast(e.message, 'loi'); } };
    const xong = async cau => { await Promise.all([tai(), App.taiMeta()]); App.toast(cau); };
    on(nd, 'click', '[data-muc]', b => { muc = b.dataset.muc; if (muc === 'duyet') veNd(); else doi({ loc: muc, trang: 1 }); });
    on(nd, 'click', '[data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(nd, 'change', '[name=moi]', s => doi({ moi_trang: +s.value, trang: 1 }));
    on(nd, 'click', '[data-duyet]', b => duyet(k.ds.find(c => c.khoa === b.dataset.duyet), xong));
    on(nd, 'click', '[data-rut]', async b => {
      if (!await App.hoi('Rút câu này khỏi kịch bản?', { nut: 'Rút ra', giaiThich: 'Sale sẽ không thấy câu này ở Trợ lý cuộc gọi nữa. Duyệt lại được sau.' })) return;
      App.lam(b, async () => { await api.post('/api/cau_chot/rut', { khoa: b.dataset.rut }); await xong('Đã rút câu ra'); });
    });
    const dau = async () => { try { await tai(); } catch (e) { ve(nd, trong('Chưa xem được', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)); } };
    on(nd, 'click', '[data-lai]', dau);
    dau();
  };
})();

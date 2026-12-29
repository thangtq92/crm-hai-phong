'use strict';
/* Sổ khiếu nại theo lô: gom sự cố theo sản phẩm và loại lỗi. Đủ số khách thì báo, còn dừng bán hay không do người quyết */
(() => {
  const ngay = (a, b) => a === b ? fmt.ngayNgan(a) : `${fmt.ngayNgan(a)} đến ${fmt.ngayNgan(b)}`;
  const tenLo = lo => !lo ? 'Chưa ghi lô' : /^(l[oô]|đợt|hàng) /i.test(lo) ? lo : `Lô ${lo}`; /* người ghi đã viết sẵn chữ lô thì thôi */
  const cacLo = ds => ds.slice(0, 4).map(l => `${tenLo(l.lo)}: ${fmt.so(l.khach)} khách`).join(', ') + (ds.length > 4 ? ` và ${fmt.so(ds.length - 4)} lô khác` : '');
  const sp = g => html`<span class="co-dd">${anhSP(g.ma || '', 'be')}<b>${g.ten}</b></span>`;

  App.page('so-khieu-nai', {
    ten: 'Sổ khiếu nại', icon: 'canh', quyen: ['su_co_xong'], nhom: 'Đơn và kho',
    async render(el, q) {
      const moi = soDong(), chiBao = q.bao === '1', d = await api.get('/api/su_co/so', { bao: q.bao, trang: q.trang, moi_trang: moi });
      const di = them => App.diToi('so-khieu-nai', Object.fromEntries(Object.entries({ ...q, ...them }).filter(([, v]) => v)));
      const the = g => html`<section class="khoi skn-bao" data-khoa="${g.khoa}"><div class="khoi-dau"><div><h2>${sp(g)}</h2></div><span class="tt xau">${fmt.so(g.bao.khach)} khách cùng báo</span></div>
        <p><b>${g.loai}</b>, từ ${ngay(g.bao.tu, g.bao.den)}</p><p class="mo">${cacLo(g.bao.lo)}</p>${g.xu_ly ? html`<p class="mo">Lần trước đã xử lý ngày ${fmt.ngay(g.xu_ly.luc)}: ${g.xu_ly.ghi_chu}</p>` : ''}
        <div class="nhom-nut"><button type="button" class="nut" data-khach-cua>Xem từng khách</button>${App.duocVao('san-pham') ? html`<a class="nut" href="#san-pham">Mở Sản phẩm để dừng bán</a>` : ''}<button type="button" class="nut chinh" data-xu-ly>Đã xử lý</button></div></section>`;
      const dong = g => html`<tr data-khoa="${g.khoa}"><td class="dau-the">${sp(g)}</td><td data-nhan="Loại lỗi">${g.loai}</td><td data-nhan="Khách" class="phai-chu"><b class="so">${fmt.so(g.khach)}</b></td><td data-nhan="Nặng" class="phai-chu so">${g.nang ? html`<span class="qua-han">${g.nang}</span>` : 0}</td>
        <td data-nhan="Lô" class="ca-dong">${cacLo(g.lo)}</td><td data-nhan="Ngày báo" class="so">${ngay(g.dau, g.cuoi)}</td><td data-nhan="Tình trạng">${g.bao ? html`<span class="tt xau">Cần xử lý</span>` : g.xu_ly ? html`<span class="tt tot" title="${g.xu_ly.ghi_chu}">Đã xử lý</span>${g.xu_ly.them ? html`<small>thêm ${fmt.so(g.xu_ly.them)} khách từ đó</small>` : ''}` : html`<span class="tt">Theo dõi</span>`}</td>
        <td><button type="button" class="nut be" data-khach-cua>Từng khách</button></td></tr>`;
      const canhBao = !chiBao && !q.trang ? d.ds.filter(g => g.bao) : [];
      ve(el, html`<div class="dau"><div><h1>Sổ khiếu nại</h1><p>Từ ${d.nguong} khách cùng báo một lỗi ở một sản phẩm trong ${d.ngay} ngày thì CRM báo ở đây và trên chuông. CRM không tự tắt bán.${App.co('xem_het') ? '' : ' Chỉ tính khách của bạn.'}</p></div></div>
        ${canhBao.map(the)}
        <section class="khoi"><div class="khoi-dau"><h2>${chiBao ? 'Đang cần xử lý' : `Mọi lỗi trong ${d.xem} ngày`}</h2><div class="tab" role="group" aria-label="Lọc"><button type="button" data-bao="" aria-pressed="${String(!chiBao)}">Tất cả ${dem(d.so_nhom)}</button><button type="button" data-bao="1" aria-pressed="${String(chiBao)}">Cần xử lý ${dem(d.so_bao)}</button></div></div>
          ${d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi })}<div class="bang the"><table><thead><tr><th>Sản phẩm</th><th>Loại lỗi</th><th class="phai-chu">Khách</th><th class="phai-chu">Nặng</th><th>Lô</th><th>Ngày báo</th><th>Tình trạng</th><th><span class="an-chu">Xem</span></th></tr></thead><tbody>${d.ds.map(dong)}</tbody></table></div>`
            : trong(chiBao ? 'Không có lỗi nào cần xử lý' : 'Chưa có khiếu nại nào được ghi loại lỗi', 'Phiếu sự cố trong hồ sơ khách có chọn loại lỗi sẽ được gom ở đây.')}</section>`);
      const cua = n => d.ds.find(g => g.khoa === n.closest('[data-khoa]').dataset.khoa);
      on(el, 'click', '[data-bao]', b => di({ bao: b.dataset.bao, trang: '' }));
      on(el, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => q.trang ? di({ trang: '' }) : App.lamMoi());
      on(el, 'click', '[data-khach-cua]', b => App.lam(b, () => tungKhach(cua(b))));
      on(el, 'click', '[data-xu-ly]', b => { const g = cua(b);
        App.modal({ tieuDe: 'Đã xử lý lỗi này', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><p><b>${g.ten}</b>, ${g.loai.toLowerCase()}</p>${o('Đã xử lý thế nào', html`<textarea name="ghi_chu" rows="3" maxlength="1000"></textarea>`, { bat: true, goi: `Lời báo sẽ tắt. Có thêm ${d.nguong} khách báo nữa thì CRM báo lại` })}</div>`,
          luu: async f => { if (!f.ghi_chu) throw new Error('Ghi đã xử lý thế nào'); await api.post('/api/su_co/so/xong', { khoa: g.khoa, ghi_chu: f.ghi_chu }); App.toast('Đã ghi vào sổ'); App.lamMoi(); } }); });
    },
  });

  async function tungKhach(g) {
    let trang = 1;
    const lay = () => api.get('/api/su_co/so/khach', { khoa: g.khoa, trang, moi_trang: 10 });
    const d0 = await lay(), h = App.modal({ tieuDe: `${g.ten}: ${g.loai.toLowerCase()}`, rong: 'rong', than: html`<div data-ds></div>` }), noi = $('[data-ds]', h);
    const veDs = d => ve(noi, html`${phanTrang({ tong: d.tong, trang: d.trang, moi: 10, coTrang: [10] })}<ul class="skn-ds">${d.ds.map(r => html`<li><div><button type="button" class="viec-lien ten-nguoi" data-khach="${r.customer_id}">${r.name}</button> <span class="so mo">${soMang(r.phone)}</span></div><p>${r.description}</p>
      <small class="mo">${tenLo(r.lot)}, mức ${r.severity.toLowerCase()}, báo ngày ${fmt.ngay(r.created)}. ${r.status}</small></li>`)}</ul>`);
    veDs(d0);
    on(h, 'click', '[data-trang]', b => App.lam(b, async () => { trang = +b.dataset.trang; veDs(await lay()); }));
    on(h, 'click', '[data-khach]', b => { h.dong(); App.moKhach(+b.dataset.khach); });
  }
})();
